# SQL Assistant with FastAPI & Streamlit

An intelligent SQL assistant that converts natural language queries into valid **SQLite SQL** queries using **LangChain + OpenAI**.  
It supports **follow-up questions** with conversation memory (last 5 turns retained).  

---

## 🚀 Features
- Natural language → SQL (for SQLite database)
- Keeps track of last 5 queries for follow-ups
- Schema-driven (no hallucinated columns/tables)
- Interactive frontend using **Streamlit**
- Backend powered by **FastAPI**
- Safe query validation (only `SELECT` allowed)

---

## 📋 Prerequisites  

Before setting up the project, make sure you have the following installed:  

- **Python 3.9+** → [Download Python](https://www.python.org/downloads/)  
- **pip** (comes with Python)  
- **Visual Studio Build Tools (Windows only)** → Required for some Python packages with C extensions  
  - Download: [Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/)  
- **Git** (optional, for cloning repository) → [Download Git](https://git-scm.com/downloads)  

## 🛠️ Setup Instructions

### 1. Navigate to Code Directory
```bash
cd code/src
```
### 2. Install Dependencies
```bash
pip install -r requirements.txt
```
### 3. Setup Database (create tables & seed data)
bash
```bash
python db_setup.py
```
### 4. Start Frontend (Streamlit UI)
```bash
streamlit run frontend.py
```
### 5. Start Backend (FastAPI)
```bash
uvicorn backend:app --reload --port 8000
```
📂 Project Structure
```bash
Copy code
code/src/
│── backend.py         # FastAPI backend
│── frontend.py        # Streamlit frontend
│── db_setup.py        # Script to build DB tables & load data
│── schema.txt         # Database schema definition
│── openai_api_key.txt # API key file
│── requirements.txt   # Python dependencies
```
## 👨‍💻 Team Members  

- Nayeem  
- Yasin
- Prashanth
- Amlan
- Mohan


🔑 API Key Setup
Place your OpenAI API key inside a file called `openai_api_key.txt` in the `code/src/` directory.
```bash
Example: sk-xxxxxxxxxxxxxxxxxxxx
```
📡 API Endpoints

`POST /generate_query`

Convert a natural language request into SQL and return results.


Request:

```json
{
  "query": "Show all branches in New York"
}
```
Response:

```json
{
  "sql": "SELECT * FROM branches WHERE LOWER(city) = 'new york';",
  "results": [["101", "Main Branch", "New York"]],
  "columns": ["id", "name", "city"],
  "error": null
}
```
`GET /history`

Get the last 5 queries + responses stored in memory.

Response:

```json
{
  "history": [
    {"input": "Show all branches", "output": "SELECT * FROM branches;"},
    {"input": "Show customers in New York", "output": "SELECT * FROM customers WHERE city='New York';"}
  ]
}
```

## 🧪 Example Usage

1. **Start both frontend and backend**

2. **Enter natural language query like:**
   ```text
   Show all accounts with balance greater than 5000
   ```

3. **Get:**

   - ✅ Generated SQL  
   - 📊 Query Results  
   - 📑 Columns returned  

## 📜 License  

This project is for **educational and internal use only**.  
