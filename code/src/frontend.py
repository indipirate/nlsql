import streamlit as st
import requests
import pandas as pd
from datetime import datetime

# ----------------- Page Setup -----------------
st.set_page_config(page_title="Banking Query AI", layout="wide")
st.title("🏦 Banking Query AI - NL to SQL")

# ----------------- Session State -----------------
if "messages" not in st.session_state:
    st.session_state.messages = []

if "is_typing" not in st.session_state:
    st.session_state.is_typing = False

# ----------------- CSS -----------------
st.markdown("""
<style>
.chat-box {
    max-height: 500px;
    overflow-y: auto;
    padding: 10px;
    border-radius: 8px;
    background-color: #121212; 
}
.ai-msg, .user-msg {
    padding: 10px;
    border-radius: 10px;
    margin: 5px 0;
    max-width: 60%;
    clear: both;
    position: relative;
    word-wrap: break-word;
}
.ai-msg {
    background-color: #2c2c2c;
    color: white;
    float: left;
}
.user-msg {
    background-color: #0078D7;
    color: white;
    float: right;
}
.ai-msg + .timestamp {
    text-align: left;
    color: #b3b3b3;
    font-size: 0.7em;
    margin-top: 2px;
    clear: both;
}
.user-msg + .timestamp {
    text-align: right;
    color: #cce6ff;
    font-size: 0.7em;
    margin-top: 2px;
    clear: both;
}
.typing {
    font-style: italic;
    color: #b3b3b3;
    margin: 5px 0;
}
#scroll-btn {
    position: fixed;
    bottom: 20px;
    right: 20px;
    z-index: 9999;
}
</style>
""", unsafe_allow_html=True)

# ----------------- Chat Placeholder -----------------
chat_placeholder = st.empty()

def render_chat():
    with chat_placeholder.container():
        st.markdown("<div class='chat-box' id='chat-box'>", unsafe_allow_html=True)
        for msg in st.session_state.messages:
            timestamp = msg.get("timestamp", "")
            if msg["role"] == "user":
                st.markdown(
                    f"<div class='user-msg'>{msg['content']}</div>"
                    f"<div class='timestamp'>{timestamp}</div>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"<div class='ai-msg'>{msg.get('content', '')}</div>"
                    f"<div class='timestamp'>{timestamp}</div>",
                    unsafe_allow_html=True
                )
                # Display SQL + DataFrame below AI message
                if "data" in msg:
                    data = msg["data"]

                    # Collapsible "See SQL" with Copy button
                    with st.expander("📜 See SQL"):
                        st.code(data["sql"], language="sql")
                        st.button("📋 Copy SQL", on_click=lambda s=data["sql"]: st.session_state.update({"copied_sql": s}))

                    if data["results"]:
                        df = pd.DataFrame(data["results"], columns=data["columns"])
                        st.write("**Results:**")
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.info("No results found.")

        # Typing indicator
        if st.session_state.is_typing:
            st.markdown("<div class='typing'>AI is typing<span id='dots'>...</span></div>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # Auto-scroll to latest message
        st.markdown("""
        <script>
        var chatBox = document.getElementById('chat-box');
        if (chatBox) { chatBox.scrollTop = chatBox.scrollHeight; }
        </script>
        """, unsafe_allow_html=True)

# ----------------- Initial Render -----------------
render_chat()

# ----------------- Fixed Scroll-to-Bottom Button -----------------
st.markdown("""
<button id="scroll-btn" onclick="
var chatBox = document.getElementById('chat-box');
if(chatBox) { chatBox.scrollTop = chatBox.scrollHeight; }">
⬇ Scroll to Bottom
</button>
""", unsafe_allow_html=True)

# ----------------- Input -----------------
query = st.chat_input("Enter your natural language query:")

if query:
    timestamp_user = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.messages.append({
        "role": "user",
        "content": query,
        "timestamp": timestamp_user
    })
    render_chat()

    st.session_state.is_typing = True
    render_chat()

    # ----------------- Backend Request -----------------
    try:
        response = requests.post(
            "http://localhost:8000/generate_query",
            json={"query": query},
            timeout=30
        )
        st.session_state.is_typing = False
        timestamp_ai = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if response.status_code == 200:
            data = response.json()
            if data["error"]:
                assistant_msg = {
                    "role": "assistant",
                    "content": f"❌ Error: {data['error']}",
                    "timestamp": timestamp_ai
                }
            else:
                assistant_msg = {
                    "role": "assistant",
                    "content": "Here are the results:",
                    "data": data,
                    "timestamp": timestamp_ai
                }
        else:
            assistant_msg = {
                "role": "assistant",
                "content": "⚠️ Backend error.",
                "timestamp": timestamp_ai
            }

    except Exception as e:
        st.session_state.is_typing = False
        timestamp_ai = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        assistant_msg = {
            "role": "assistant",
            "content": f"⚠️ Backend exception: {str(e)}",
            "timestamp": timestamp_ai
        }

    st.session_state.messages.append(assistant_msg)
    render_chat()

# ----------------- Handle Copy Feedback -----------------
if "copied_sql" in st.session_state:
    st.success("✅ SQL copied to clipboard!")
    st.write(st.session_state.copied_sql)
    del st.session_state["copied_sql"]
