import sqlite3
import json

def save_schema_with_fks(db_path, schema_file="schema.txt"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall() if row[0] != "sqlite_sequence"]

    schema = {}

    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        columns = [{"name": col[1], "type": col[2]} for col in cursor.fetchall()]

        cursor.execute(f"PRAGMA foreign_key_list({table});")
        fks = [
            {
                "column": fk[3],
                "ref_table": fk[2],
                "ref_column": fk[4],
                "on_update": fk[5],
                "on_delete": fk[6],
            }
            for fk in cursor.fetchall()
        ]

        schema[table] = {"columns": columns, "foreign_keys": fks}

    with open(schema_file, "w", encoding="utf-8") as f:
        f.write(json.dumps(schema, indent=2))  # compact JSON schema

    conn.close()
    print(f"Schema saved to {schema_file}")
