import streamlit as st
import json
import os
import requests
import easyocr
from PIL import Image
import numpy as np

# ---------------- CONFIG ----------------
HISTORY_FILE = "chat_history.json"
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gemma3:4b"

# ---------------- PAGE SETTINGS ----------------
st.set_page_config(page_title="💬 Ollama Chatbot", page_icon="🤖", layout="wide")

# ---------------- CUSTOM STYLE ----------------
st.markdown("""
<style>
body {background:#f5f7fa; color:#1c1c1c; font-family:"Segoe UI",sans-serif;}
.main-title {text-align:center; color:#2563eb; margin-bottom:.5rem;}
.chat-message {padding:.8rem 1rem; border-radius:1rem; margin-bottom:.5rem; max-width:85%; line-height:1.5; box-shadow:0 2px 6px rgba(0,0,0,0.08);}
.user {background:#2563eb; color:white; margin-left:auto;}
.assistant {background:#e9eef9; color:#1c1c1c; margin-right:auto;}
.chat-container {display:flex; flex-direction:column; padding:.5rem; border-radius:1rem; background:#fff; box-shadow:0 2px 8px rgba(0,0,0,0.05); min-height:350px; max-height:600px; overflow-y:auto;}
.stButton>button {background:#2563eb; color:white; border:none; padding:.6rem 1.2rem; border-radius:.6rem; font-weight:600; box-shadow:0 2px 6px rgba(0,0,0,0.1);}
.stButton>button:hover {background:#1d4ed8;}
.block-container {background:#f5f7fa; padding:2rem 1rem;}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------
st.markdown("<h1 class='main-title'>💬 Ollama Chatbot (Gemma3)</h1>", unsafe_allow_html=True)
st.caption("Connected to Ollama locally — powered by gemma3:4b ⚡")

# ---------------- SESSION STATE ----------------
st.session_state.setdefault("messages", [])
st.session_state.setdefault("history", [])

# ---------------- LOAD PREVIOUS HISTORY ----------------
if os.path.exists(HISTORY_FILE) and not st.session_state.history:
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            st.session_state.history = json.load(f)
    except json.JSONDecodeError:
        st.session_state.history = []

# ---------------- FUNCTION: STREAMING RESPONSE ----------------
def stream_ollama_response(prompt, mode):
    try:
        if mode == "Code Mode" or any(word in prompt.lower() for word in ["code", "python", "program", "script", "java", "c++", "html", "sql"]):
            system_prompt = (
                "You are a helpful coding assistant. Respond immediately with correct code. "
                "Use triple backticks for code blocks and add a short explanation."
            )
        else:
            system_prompt = "You are a helpful AI assistant. Answer clearly and naturally."

        full_prompt = f"{system_prompt}\n\nUser: {prompt}"
        payload = {"model": MODEL_NAME, "prompt": full_prompt, "stream": True}
        response = requests.post(OLLAMA_URL, json=payload, stream=True)
        full_reply = ""

        for line in response.iter_lines():
            if line:
                data = json.loads(line.decode("utf-8"))
                if "response" in data:
                    chunk = data["response"]
                    full_reply += chunk
                    yield chunk

        return full_reply
    except Exception as e:
        yield f"⚠ Error connecting to Ollama: {e}"

# ---------------- LAYOUT ----------------
chat_col, side_col = st.columns([2.5, 1.2])

# -------- LEFT COLUMN: CHAT --------
with chat_col:
    st.subheader("💭 Conversation")
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)

    if st.session_state.messages:
        for msg in st.session_state.messages:
            role_class = "user" if msg["role"] == "user" else "assistant"
            st.markdown(f'<div class="chat-message {role_class}"><b>{msg["role"].capitalize()}:</b><br>{msg["content"]}</div>', unsafe_allow_html=True)
    else:
        st.info("Start chatting below 👇")

    st.markdown('</div>', unsafe_allow_html=True)

    user_input = st.chat_input("💬 Type your message...")
    chat_mode = st.session_state.get("chat_mode", "Normal Mode")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.history.append({"role": "user", "content": user_input})

        message_placeholder = st.empty()
        full_response = ""

        for chunk in stream_ollama_response(user_input, chat_mode):
            full_response += chunk
            message_placeholder.markdown(f'<div class="chat-message assistant"><b>Assistant:</b><br>{full_response}</div>', unsafe_allow_html=True)

        st.session_state.messages.append({"role": "assistant", "content": full_response})
        st.session_state.history.append({"role": "assistant", "content": full_response})

        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(st.session_state.history, f, ensure_ascii=False, indent=2)

        st.rerun()

# -------- RIGHT COLUMN: FILE UPLOAD --------
with side_col:
    st.subheader("⚙ Settings & Options")
    mode = st.radio("Select Chat Mode:", ["Normal Mode", "Code Mode"], index=0)
    st.session_state.chat_mode = mode
    st.markdown(f"💡 *Current Mode:* {mode}")

    st.markdown("---")
    st.subheader("📁 Upload File")

    uploaded_file = st.file_uploader("Upload your file", type=["txt", "pdf", "png", "jpg", "jpeg"])

    if uploaded_file:
        st.success(f"✅ '{uploaded_file.name}' uploaded!")

        if uploaded_file.type.startswith("image/"):
            img = Image.open(uploaded_file)
            img_np = np.array(img)
            st.image(img, caption=uploaded_file.name, width='stretch')

            reader = easyocr.Reader(["en"])
            result = reader.readtext(img_np)
            extracted_text = " ".join([text for (_, text, _) in result])

            st.markdown("📄 Extracted Text from Image:")

            # 🔥 FIXED text_area (no crash)
            st.text_area(
                label="Extracted Text",
                value=extracted_text,
                height=200,
                label_visibility="collapsed"
            )

            st.session_state.messages.append({"role": "user", "content": extracted_text})
            st.session_state.history.append({"role": "user", "content": extracted_text})

            # Stream response
            message_placeholder = st.empty()
            full_response = ""
            for chunk in stream_ollama_response(extracted_text, st.session_state.chat_mode):
                full_response += chunk
                message_placeholder.markdown(f'<div class="chat-message assistant"><b>Assistant:</b><br>{full_response}</div>', unsafe_allow_html=True)

            st.session_state.messages.append({"role": "assistant", "content": full_response})
            st.session_state.history.append({"role": "assistant", "content": full_response})

        elif uploaded_file.type == "text/plain":
            content = uploaded_file.read().decode("utf-8")
            st.text_area("📄 File Content:", content, height=200)
            st.session_state.messages.append({"role": "user", "content": content})
            st.session_state.history.append({"role": "user", "content": content})

        else:
            st.info("Preview not supported for this file type.")

    st.markdown("---")
    if st.button("📜 Load Previous Chat"):
        if st.session_state.history:
            st.session_state.messages = st.session_state.history.copy()
            st.success("🕘 Previous chat loaded!")
            st.rerun()
        else:
            st.info("No previous chat history found.")

    if st.button("🗑 Clear Chat"):
        st.session_state.messages = []
        st.success("Chat cleared!")
