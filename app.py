import re
import streamlit as st
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
from gtts import gTTS
import base64
import pdfplumber
import docx
from pptx import Presentation
import os


@st.cache_resource
def load_model():
    model_name = "t5-base"  # use "t5-small" for speed on low RAM
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    return pipeline("text2text-generation", model=model, tokenizer=tokenizer)

generator = load_model()


def rule_based_simplify(text: str) -> str:
    sentences = re.split(r'(?<=[.!?]) +', text)
    short_sentences = []
    for s in sentences:
        if len(s.split()) > 15:
            parts = s.split(",")
            short_sentences.extend(parts)
        else:
            short_sentences.append(s)
    return " ".join(short_sentences)


def llm_simplify(text: str) -> str:
    prompt = f"simplify: {text}"
    output = generator(prompt, max_length=512, do_sample=False)
    return output[0]['generated_text']


def text_to_speech(text: str, filename="output.mp3"):
    tts = gTTS(text=text, lang="en")
    tts.save(filename)
    with open(filename, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f'<audio controls src="data:audio/mp3;base64,{b64}"></audio>'


def extract_text_from_pdf(file) -> str:
    text = ""
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text += page.extract_text() + "\n"
    return text

def extract_text_from_docx(file) -> str:
    doc = docx.Document(file)
    return "\n".join([para.text for para in doc.paragraphs])

def extract_text_from_pptx(file) -> str:
    prs = Presentation(file)
    text = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text.append(shape.text)
    return "\n".join(text)


st.set_page_config(page_title="Dyslexia Study Simplifier", layout="wide")

st.markdown(
    """
    <style>
    @font-face {
        font-family: OpenDyslexic;
        src: url('assets/OpenDyslexic-Regular.ttf');
    }
    .dyslexia-text {
        font-family: OpenDyslexic, sans-serif;
        line-height: 1.6;
        font-size: 18px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("📚 Dyslexia-Friendly Study Material Simplifier")
st.write("Paste text or upload study files (PDF, DOCX, PPTX, TXT). The app will simplify them and provide audio output.")

# Input options
tab1, tab2 = st.tabs(["✏️ Paste Text", "📂 Upload File"])

input_text = ""

with tab1:
    input_text = st.text_area("Paste your study material here:")

with tab2:
    uploaded_file = st.file_uploader("Upload a file", type=["pdf", "docx", "pptx", "txt"])
    if uploaded_file:
        if uploaded_file.type == "application/pdf":
            input_text = extract_text_from_pdf(uploaded_file)
        elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            input_text = extract_text_from_docx(uploaded_file)
        elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.presentationml.presentation":
            input_text = extract_text_from_pptx(uploaded_file)
        elif uploaded_file.type == "text/plain":
            input_text = uploaded_file.read().decode("utf-8")
        st.success("✅ File uploaded and text extracted!")

if st.button("Simplify"):
    if input_text.strip():
        # Rule-based simplification
        rb_simplified = rule_based_simplify(input_text)
        st.subheader("✨ Rule-based Simplification")
        st.markdown(f"<div class='dyslexia-text'>{rb_simplified}</div>", unsafe_allow_html=True)

        # AI simplification
        ai_simplified = llm_simplify(rb_simplified)
        st.subheader("🤖 AI Simplified Version")
        st.markdown(f"<div class='dyslexia-text'>{ai_simplified}</div>", unsafe_allow_html=True)

        # Audio
        st.subheader("🔊 Listen to the Simplified Version")
        audio_html = text_to_speech(ai_simplified)
        st.markdown(audio_html, unsafe_allow_html=True)

        # Download Audio
        with open("output.mp3", "rb") as f:
            st.download_button("⬇️ Download Audio", f, file_name="simplified_audio.mp3")

    else:
        st.warning("⚠️ Please paste text or upload a file first!")
