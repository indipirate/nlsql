from fastapi import FastAPI, Query
from pydantic import BaseModel
import sqlite3
import logging
import re
import json
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.memory import ConversationBufferWindowMemory
from datetime import datetime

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
AUDIT_DB_PATH = "audit.db"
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


def normalize(word: str) -> str:
    """Normalize words for matching: lowercase and strip plural 's'."""
    w = word.lower()
    if w.endswith("s"):
        w = w[:-1]
    return w

# ---------------- Optional: schema filter ----------------
import re
import logging

logger = logging.getLogger(__name__)

def normalize(word: str) -> str:
    """Normalize words for matching: lowercase and strip plural 's'."""
    w = word.lower()
    if w.endswith("s"):
        w = w[:-1]
    return w

def filter_schema_for_query(schema: dict, query: str, max_tables: int = 12) -> dict:
    if not schema or not query:
        return schema

    # Extract query words (tokens)
    q_words = {normalize(w) for w in re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", query)}
    logger.debug(f"Normalized query words: {q_words}")

    matched = set()
    reasons = {}  # keep track of why a table was matched

    for tname, tinfo in schema.items():
        tnorm = normalize(tname)

        # Direct or fuzzy table name match
        if tnorm in q_words or any(tnorm in qw or qw in tnorm for qw in q_words):
            matched.add(tname)
            reasons[tname] = f"matched by table name ({tname})"
            continue

        # Column name match
        cols = tinfo.get("columns", [])
        for c in cols:
            cname = normalize(c.get("name", ""))
            if cname in q_words or any(cname in qw or qw in cname for qw in q_words):
                matched.add(tname)
                reasons[tname] = f"matched by column name ({c['name']})"
                break

    # Add neighbor tables via foreign keys
    neighbors = set()
    for tname in list(matched):
        fks = schema.get(tname, {}).get("foreign_keys", [])
        for fk in fks:
            ref_table = fk.get("ref_table")
            if ref_table:
                neighbors.add(ref_table)
                if ref_table not in reasons:
                    reasons[ref_table] = f"matched as neighbor via FK from {tname}"

    matched |= neighbors

    # If nothing matched, fallback to whole schema
    if not matched:
        logger.info("No matches found, returning full schema")
        return schema

    # Limit to max_tables
    selected = {k: schema[k] for k in schema.keys() if k in matched}
    if len(selected) > max_tables:
        selected = {k: selected[k] for k in sorted(selected.keys())[:max_tables]}

    logger.info(f"Selected tables: {list(selected.keys())}")
    for tname in selected.keys():
        logger.info(f"Reason for selecting {tname}: {reasons.get(tname, 'unknown')}")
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

def log_audit(user_query, prompt_sent, sql_generated):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(AUDIT_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO audit_logs (user_query, prompt_sent, sql_generated, timestamp)
        VALUES (?, ?, ?, ?)
    """, (user_query, prompt_sent, sql_generated, timestamp))
    conn.commit()
    conn.close()

# ---------------- Core Endpoint ----------------
@app.post("/generate_query")
async def generate_query(request: QueryRequest):
    try:
        logger.info(f"Received query: {request.query}")
        context = memory.load_memory_variables({}).get("history", "")
        filtered_schema = filter_schema_for_query(SCHEMA_DICT, request.query)
        logger.debug(f"Filtered schema tables: {filtered_schema}")
        schema_compact = json.dumps(filtered_schema, separators=(",", ":"), ensure_ascii=False)
        logger.debug(f"Compact schema: {schema_compact}")

        system_message = (
            "You are an expert SQL assistant for SQLite.\n"
            "- The provided JSON schema is the ONLY source of truth.\n"
            "- Do not assume or invent any tables, columns, or relationships beyond what is explicitly listed in the schema.\n"
            "- If a user request cannot be satisfied with the schema, respond with a valid SQL query that only uses available tables/columns (even if it means omitting requested info).\n"
            "- Use explicit JOINs based only on foreign_keys provided in the schema.\n"
            "- Always qualify columns when joining.\n"
            "- For case-insensitive string search use LOWER(col) LIKE LOWER('%val%').\n"
            "- Return ONLY the raw SQL (no comments, no explanations, no backticks)."
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("user",
            "Database schema (JSON): {schema}\n\n"
            "Conversation so far:\n{context}\n\n"
            f"User request: {request.query}\n"
            "Return only SQL.")
        ])


        # ✅ Render prompt with actual values
        rendered_messages = prompt.format_messages(
            schema=schema_compact,
            context=context
        )

        # Turn into a string for logging
        full_prompt_str = "\n".join(
            f"{m.type.capitalize()}: {m.content}"
            for m in rendered_messages
        )

        # Call LLM
        chain = prompt | llm
        ai_msg = chain.invoke({
            "schema": schema_compact,
            "context": context
        })
        sql = ai_msg.content.strip()

        log_audit(user_query=request.query, prompt_sent=full_prompt_str, sql_generated=sql)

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
# ------------------ audit endpoints ------------------

@app.get("/audit")
async def get_audit_logs(limit: int = 50):
    conn = sqlite3.connect(AUDIT_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, user_query, prompt_sent, sql_generated, timestamp
        FROM audit_logs
        ORDER BY timestamp DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()

    logs = [
        {
            "id": r[0],
            "user_query": r[1],
            "full_prompt": r[2],
            "generated_sql": r[3],
            "timestamp": r[4],
        }
        for r in rows
    ]
    return {"logs": logs}
