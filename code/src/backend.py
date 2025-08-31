from fastapi import FastAPI, Query
from pydantic import BaseModel
import sqlite3
import logging
import re
import json
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.memory import ConversationBufferWindowMemory

from schema_builder import save_schema_with_fks

# ---------------- Logging ----------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------- FastAPI ----------------
app = FastAPI()

# ---------------- LLM Init (API key from file) ----------------
try:
    with open("openai_api_key.txt", "r", encoding="utf-8") as f:
        api_key = f.read().strip()
    llm = ChatOpenAI(model="gpt-4o-mini", api_key=api_key, temperature=0)
    logger.info("ChatOpenAI initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize ChatOpenAI: {str(e)}")
    raise

# ---------------- Memory (last 5 turns) ----------------
memory = ConversationBufferWindowMemory(k=5)
# ---------------- Save schema with FKs ----------------
DB_PATH = "bank.db"
SCHEMA_PATH = "schema.txt"

save_schema_with_fks(DB_PATH, SCHEMA_PATH)
# ---------------- Schema Load (JSON) ----------------
def load_schema_dict(path: str = SCHEMA_PATH) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        logger.info("Schema (JSON) loaded successfully")
        return data
    except Exception as e:
        logger.error(f"Failed to load schema JSON from {path}: {e}")
        return {}

SCHEMA_DICT = load_schema_dict()

# ---------------- Optional: schema filter ----------------
def filter_schema_for_query(schema: dict, query: str, max_tables: int = 12) -> dict:
    if not schema or not query:
        return schema
    q_words = {w.lower() for w in re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", query)}
    matched = set()
    for tname, tinfo in schema.items():
        if tname.lower() in q_words:
            matched.add(tname)
            continue
        cols = tinfo.get("columns", [])
        for c in cols:
            if c.get("name", "").lower() in q_words:
                matched.add(tname)
                break
    neighbors = set()
    for tname in list(matched):
        fks = schema.get(tname, {}).get("foreign_keys", [])
        for fk in fks:
            neighbors.add(fk.get("ref_table"))
    matched |= neighbors
    if not matched:
        return schema
    selected = {k: schema[k] for k in schema.keys() if k in matched}
    if len(selected) > max_tables:
        selected = {k: selected[k] for k in sorted(selected.keys())[:max_tables]}
    return selected

# ---------------- Request Model ----------------
class QueryRequest(BaseModel):
    query: str

# ---------------- SQL Validation ----------------
def validate_sql(sql: str) -> bool:
    s = sql.strip().lower()
    if s.startswith("```sql") or s.endswith("```"):
        return False
    if not s.startswith("select"):
        return False
    if any(bad in s for bad in [" delete ", " update ", " insert ", " drop ", " alter ", " truncate "]):
        return False
    if " ilike " in f" {s} ":
        return False
    return True

# ---------------- Core Endpoint ----------------
@app.post("/generate_query")
async def generate_query(request: QueryRequest):
    try:
        logger.info(f"Received query: {request.query}")
        context = memory.load_memory_variables({}).get("history", "")
        filtered_schema = filter_schema_for_query(SCHEMA_DICT, request.query)
        schema_compact = json.dumps(filtered_schema, separators=(",", ":"), ensure_ascii=False)

        system_message = (
            "You are an expert SQL assistant for SQLite.\n"
            "- Use only tables/columns from the provided JSON schema.\n"
            "- Use explicit JOINs based on relationships; qualify columns when joining.\n"
            "- For case-insensitive string search use LOWER(col) LIKE LOWER('%val%').\n"
            "- Return ONLY the raw SQL (no comments/backticks)."
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("user",
            f"Database schema (JSON): {{{{schema}}}}\n\n"
            f"Conversation so far:\n{{{{context}}}}\n\n"
            f"User request: {request.query}\n"
            "Return only SQL.")
        ])

        chain = prompt | llm
        ai_msg = chain.invoke({
            "schema": schema_compact,
            "context": context
        })
        sql = ai_msg.content.strip()
        sql = re.sub(r"^```(?:sql)?\s*|\s*```$", "", sql, flags=re.IGNORECASE | re.MULTILINE).strip()

        memory.save_context({"input": request.query}, {"output": sql})
        if not validate_sql(sql):
            raise ValueError("Invalid SQL generated.")

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        return {"sql": sql, "results": rows, "columns": columns, "error": None}
    except Exception as e:
        logger.error(f"Error: {e}")
        return {"sql": "", "results": None, "columns": None, "error": str(e)}

# ---------------- Debug / Helper Endpoints ----------------
@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/schema")
async def get_schema(q: str = Query(None, description="Optional query to filter schema")):
    if q:
        filtered = filter_schema_for_query(SCHEMA_DICT, q)
        return filtered
    return SCHEMA_DICT

@app.get("/history")
async def get_history():
    return {"history": memory.load_memory_variables({}).get("history", "")}
