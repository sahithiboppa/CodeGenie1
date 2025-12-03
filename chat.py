import streamlit as st
import requests
import json

# ---------------- CONFIG ----------------
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gemma3:4b"

# ---------------- STREAM FUNCTION ----------------
def stream_ollama_response(prompt):
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": True
    }

    response = requests.post(OLLAMA_URL, json=payload, stream=True)
    reply = ""

    # Create placeholder for live updates
    message_placeholder = st.empty()

    # Stream response line by line
    for line in response.iter_lines():
        if line:
            data = json.loads(line.decode("utf-8"))
            if "response" in data:
                reply += data["response"]
                # Live update message
                message_placeholder.markdown(reply + "▌")
            if data.get("done"):
                break

    # Final clean-up
    message_placeholder.markdown(reply)
    return reply

# ---------------- UI SETUP ----------------
st.set_page_config(page_title="💬 AI Chat", page_icon="💡", layout="wide")
st.title("🤖 Chat with Ollama (Gemma 3)")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---------------- USER INPUT ----------------
user_input = st.chat_input("Ask anything...")

if user_input:
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)

    st.session_state.messages.append({"role": "user", "content": user_input})

    # Stream the model's response
    with st.chat_message("assistant"):
        reply = stream_ollama_response(user_input)

    # Save assistant message
    st.session_state.messages.append({"role": "assistant", "content": reply})
