import streamlit as st
import requests
import pandas as pd
from datetime import datetime

# ----------------- Page Setup -----------------
st.set_page_config(page_title="Banking Query AI", layout="wide")
st.title("🏦 Banking Query AI")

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
    min-height: 50px;
    overflow-y: auto;
    padding: 10px;
    border-radius: 8px;
    background-color: #121212; 
    position: relative;
}
.ai-msg, .user-msg {
    padding: 10px;
    border-radius: 10px;
    margin: 5px;
    max-width: 60%;
    clear: both;
    position: relative;
}
.ai-msg {
    background-color: #2c2c2c;
    color: white;
    text-align: left;
    float: left;
}
.user-msg {
    background-color: #0078D7;
    color: white;
    text-align: right;
    float: right;
}
.ai-msg + .timestamp {
    text-align: left;
    color: #b3b3b3;
    font-size: 0.7em;
    margin-top: 2px;
}
.user-msg + .timestamp {
    text-align: right;
    color: #cce6ff;
    font-size: 0.7em;
    margin-top: 2px;
}
.typing {
    font-style: italic;
    color: #b3b3b3;
    margin: 5px;
}
#scroll-btn {
    position: fixed;
    bottom: 20px;
    right: 20px;
    z-index: 9999;
}
</style>
""", unsafe_allow_html=True)

# ----------------- Placeholder -----------------
chat_placeholder = st.empty()

def render_chat():
    with chat_placeholder.container():
        st.markdown("<div class='chat-box' id='chat-box'>", unsafe_allow_html=True)

        for msg in st.session_state.messages:
            timestamp = msg.get("timestamp", "")
            if msg["role"] == "user":
                st.markdown(
                    f"<div class='user-msg'>{msg['content']}</div>",
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"<div class='ai-msg'>{msg.get('content', '')}</div>",
                    unsafe_allow_html=True
                )
                if "data" in msg:
                    st.write("**Generated SQL:**")
                    st.code(msg["data"]["sql"], language="sql")
                    if msg["data"]["results"]:
                        df = pd.DataFrame(msg["data"]["results"], columns=msg["data"]["columns"])
                        st.write("**Results:**")
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.info("No results found.")

        # Typing indicator
        if st.session_state.is_typing:
            st.markdown("<div class='typing'>AI is typing...</div>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # Auto-scroll for new messages
        st.markdown("""
        <script>
        var chatBox = document.getElementById('chat-box');
        if (chatBox) { chatBox.scrollTop = chatBox.scrollHeight; }
        </script>
        """, unsafe_allow_html=True)

# ----------------- Initial Render -----------------
render_chat()

# ----------------- Scroll to Bottom Button (Fixed) -----------------
if st.button("⬇ Scroll to Bottom", key="scroll_to_bottom_fixed"):
    st.markdown("""
    <script>
    var chatBox = document.getElementById('chat-box');
    if (chatBox) { chatBox.scrollTop = chatBox.scrollHeight; }
    </script>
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
