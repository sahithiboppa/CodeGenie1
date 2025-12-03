import easyocr
from PIL import Image

# -------- RIGHT COLUMN: FILE UPLOAD + OPTIONS --------
with side_col:
    st.subheader("⚙️ Settings & Options")

    # Mode toggle
    mode = st.radio("Select Chat Mode:", ["Normal Mode", "Code Mode"], index=0)
    st.session_state.chat_mode = mode
    st.markdown(f"💡 **Current Mode:** `{mode}`")

    st.markdown("---")
    st.subheader("📁 Upload File")
    uploaded_file = st.file_uploader("", type=["txt", "pdf", "png", "jpg", "jpeg"], label_visibility="collapsed")
    
    if uploaded_file:
        st.success(f"✅ '{uploaded_file.name}' uploaded!")
        
        if uploaded_file.type.startswith("image/"):
            st.image(uploaded_file, caption=uploaded_file.name, use_container_width=True)
            
            # ---------------- EASYOCR PROCESSING ----------------
            reader = easyocr.Reader(['en'])
            result = reader.readtext(uploaded_file)

            extracted_text = " ".join([text for (_, text, _) in result])
            st.markdown("**📄 Extracted Text from Image:**")
            st.text_area("", extracted_text, height=200)
            
            # Automatically add extracted text to chat as user message
            st.session_state.messages.append({"role": "user", "content": extracted_text})
            st.session_state.history.append({"role": "user", "content": extracted_text})
            
            # Stream Ollama response for extracted text
            message_placeholder = st.empty()
            full_response = ""
            for chunk in stream_ollama_response(extracted_text, st.session_state.chat_mode):
                full_response += chunk
                message_placeholder.markdown(
                    f'<div class="chat-message assistant"><b>Assistant:</b><br>{full_response}</div>',
                    unsafe_allow_html=True,
                )
            st.session_state.messages.append({"role": "assistant", "content": full_response})
            st.session_state.history.append({"role": "assistant", "content": full_response})

        elif uploaded_file.type == "text/plain":
            content = uploaded_file.read().decode("utf-8")
            st.text_area("📄 File Content:", content, height=200)
            
            # Optional: Send text file content to chat automatically
            st.session_state.messages.append({"role": "user", "content": content})
            st.session_state.history.append({"role": "user", "content": content})

        else:
            st.info("Preview not supported for this file type.")
