import streamlit as st
import requests
import pandas as pd

st.title("Banking Query AI - NL to SQL")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

query = st.chat_input("Enter your natural language query (e.g., 'Show all transactions for John Doe'):")

if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        response = requests.post("http://localhost:8000/generate_query", json={"query": query})
        if response.status_code == 200:
            data = response.json()
            if data["error"]:
                st.error(f"Error: {data['error']}")
            else:
                st.write("Generated SQL:")
                st.code(data["sql"], language="sql")
                if data["results"]:
                    df = pd.DataFrame(data["results"], columns=data["columns"])
                    st.write("Results:")
                    st.dataframe(df)
                else:
                    st.info("No results found.")
        else:
            st.error("Backend error.")

    st.session_state.messages.append({"role": "assistant", "content": "Response processed."})