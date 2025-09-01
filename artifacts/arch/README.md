## 🏗️ System Architecture

# <img src="nl_to_sql_arch.png" alt="System Architecture" width="600">


# <img src="nl_to_sql_sequence.png" alt="System Architecture" width="600">

This diagram shows:  
- The **Streamlit UI** sends natural language queries.  
- **FastAPI Backend** processes queries via LangChain + OpenAI.  
- The backend fetches schema, ensures SQL validity, executes on **SQLite DB**, and returns results.  
- Conversation **memory** keeps last 5 queries.  
- A separate `/history` endpoint lets users view their past queries.  

