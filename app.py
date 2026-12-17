import time
import json
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="All India Exam AI Predictor & Quiz", page_icon="🎯", layout="wide")
st.title("🎯 All India Competitive Exam AI Predictor & Study Hub")
st.caption("TNPSC | SSC | RRB | UPSC - 15 வருட வினாக்கள், Reasoning, Daily Current Affairs, Live Quiz & PDF Notes")

with st.sidebar:
    st.header("⚙️ அமைப்புகள் (Settings)")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_choice = st.selectbox(
        "📚 பிரபலமான தேர்வுகள்:",
        ["TNPSC (Group 1, 2, 4)", "SSC (CGL, CHSL, MTS, GD)", "RRB (NTPC, Group D, ALP)", "UPSC (Civil Services / CSAT)", "மற்ற தேர்வுகள் (கீழே டைப் செய்யவும்)"]
    )
    custom_query = st.text_input("🔍 குறிப்பிட்ட தேர்வு / பாடம் (Optional):", placeholder="உதா: TNPSC Group 4, SSC CGL...")
    lang = st.radio("🌐 மொழி (Language):", ["தமிழ் (Tamil)", "ஆங்கிலம் (English)"], horizontal=True)
    st.divider()
    uploaded_files = st.file_uploader("📄 பழைய வினாத்தாள் PDF (Optional)", type="pdf", accept_multiple_files=True)

target_exam = custom_query if custom_query.strip() != "" else exam_choice

def get_pdf_text(files):
    text = ""
    if files:
        for pdf in files:
            try:
                reader = PdfReader(pdf)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            except Exception as e:
                st.warning(f"PDF படிப்பதில் சிறிய சிக்கல்: {e}")
    return text

def generate_smart(api_key, prompt, is_json=False):
    client = genai.Client(api_key=api_key)
    available_models = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and "flash" in name and "image" not in name and "audio" not in name:
                available_models.append(name)
    except Exception:
        pass

    fallback_list = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]
    models_to_try = list(dict.fromkeys(available_models + fallback_list))
    last_error = None
    for model_name in models_to_try:
        for attempt in range(2):
            try:
                config = {"response_mime_type": "application/json"} if is_json else None
                response = client.models.generate_content(model=model_name, contents=prompt, config=config)
                return response.text
            except Exception as e:
                last_error = e
                if "503" in str(e) or "UNAVAILABLE" in str(e) or "429" in str(e):
                    time.sleep(2)
                    continue
                break
    raise last_error

def create_pdf_bytes(title, content_text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    clean_text = content_text.replace("**", "").replace("###", "").replace("##", "").replace("#", "")
    pdf.set_font("Helvetica", "B", 14)
    safe_title = title.encode('latin-1', 'replace').decode('latin-1')
    pdf.cell(0, 10, safe_title, ln=True, align="C")
    pdf.ln(5)
    pdf.set_font("Helvetica", size=11)
    safe_body = clean_text.encode('latin-1', 'replace').decode('latin-1')
    pdf.multi_cell(0, 7, safe_body)
    return bytes(pdf.output())

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🔮 மாடல் & கணிப்பு",
    "📜 15 வருட வினாக்கள்",
    "🧠 Reasoning",
    "📖 முக்கிய கேள்விகள்",
    "📰 Daily Current Affairs",
    "📝 Live Quiz & PDF Study"
])

with tab1:
    st.info(f"**{target_exam}** தேர்வில் எந்தெந்த மாடல் கேள்விகள் எத்தனை முறை கேட்கப்பட்டுள்ளன மற்றும் புதிய Pattern கணிப்பு.")
    if st.button("🚀 மாடல் எண்ணிக்கை & முக்கிய கேள்விகளைக் கணி", use_container_width=True):
        if not api_key:
            st.error("⚠️ இடதுபுறம் உள்ள Sidebar-ல் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("15 வருட மாடல் எண்ணிக்கை மற்றும் Pattern ஆய்வு செய்யப்படுகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"நீ இந்தியாவின் மிகச்சிறந்த போட்டித் தேர்வு தரவு ஆய்வாளர். தேர்வு: {target_exam}, மொழி: {lang}. கடந்த 15 வருட வினாத்தாள்களை (2011–2026) ஆய்வு செய்து: 1. கேள்வி மாடல்கள் & 15 வருட எண்ணிக்கை (Markdown Table), 2. தற்போதைய புதிய Pattern, 3. அதிகம் திரும்பக் கேட்கப்பட்ட 10 கேள்விகள் (பதிலுடன்), 4. அடுத்து வர வாய்ப்புள்ள 15 மாதிரி வினாக்கள் (4 Options + பதில் + விளக்கம்), 5. முதலில் படிக்க வேண்டிய 5 முக்கிய பாடப்பகுதிகள் ஆகியவற்றைத் தெளிவாகத் தா. {f'PDF தரவு: {pdf_text[:30000]}' if pdf_text else ''}"
                    result = generate_smart(api_key, prompt)
                    st.success("✅ ஆய்வு முடிந்தது!")
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab2:
    st.info("கடந்த 15 வருடங்களில் கேட்கப்பட்ட முக்கிய வினாத்தாள் கேள்விகள் (முழுமையான விடை மற்றும் விளக்கத்துடன்).")
    num_q = st.slider("எத்தனை கேள்விகள் வேண்டும்?", 10, 30, 15, 5)
    if st.button("📚 15 வருட வினாத்தாள் கேள்விகளை எடு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("15 வருட வினாத்தாள் தொகுப்பு தயாராகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"நீ போட்டித் தேர்வு ஆசிரியர். தேர்வு: {target_exam}, மொழி: {lang}. கடந்த 15 வருடங்களில் (2011–2026) கேட்கப்பட்ட மிக முக்கியமான {num_q} முந்தைய வருட வினாக்களைத் தொகுத்துத் தா. ஒவ்வொரு கேள்விக்கும் கேள்வி எண், வருடம், 4 Options, சரியான விடை மற்றும் சுருக்கமான விளக்கம் கொடு. {f'PDF தரவு: {pdf_text[:30000]}' if pdf_text else ''}"
                    result = generate_smart(api_key, prompt)
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab3:
    st.info("கடந்த 15 வருடங்களில் கேட்கப்பட்ட Reasoning மாடல்கள், கேள்விகள் மற்றும் Shortcut தீர்வுகள்.")
    reasoning_topic = st.selectbox(
        "Reasoning தலைப்பைத் தேர்ந்தெடுக்கவும்:",
        [
            "அனைத்து முக்கிய Reasoning தலைப்புகள் (All Topics)",
            "Coding - Decoding (குறியீட்டாக்கம்)",
            "Number & Alphabet Series (எண் மற்றும் எழுத்துத் தொடர்)",
            "Blood Relations (இரத்த உறவுகள்)",
            "Direction Sense (திசைகள் சார்ந்த கணக்குகள்)",
            "Syllogism & Statements (கூற்று மற்றும் முடிவுகள்)",
            "Seating Arrangement & Puzzles (இருக்கை அமைப்பு)",
            "Analogy & Classification (ஒப்புமை)",
            "Dice, Cube & Mirror Image (பகடை மற்றும் கண்ணாடி பிம்பம்)"
        ]
    )
    if st.button("🧠 Reasoning கேள்விகள் & Shortcuts எடு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("Reasoning ஆய்வு செய்யப்படுகிறது..."):
                try:
                    prompt = f"நீ Reasoning நிபுணர். தேர்வு: {target_exam}, தலைப்பு: {reasoning_topic}, மொழி: {lang}. கடந்த 15 வருட வினாக்களை ஆய்வு செய்து: 1. Reasoning மாடல்கள் & எண்ணிக்கை அட்டவணை (Markdown Table), 2. சூப்பர் Shortcuts & Tricks, 3. 15 வருடங்களில் கேட்கப்பட்ட 10 முக்கிய கேள்விகள் (Options + Step-by-Step Shortcut தீர்வு), 4. அடுத்த தேர்வில் எதிர்பார்க்கப்படும் 5 மாதிரி கேள்விகள் ஆகியவற்றைத் தா."
                    result = generate_smart(api_key, prompt)
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab4:
    st.info("தேர்வுக்கு முன் கட்டாயம் படிக்க வேண்டிய அதிமுக்கிய One-Liners மற்றும் குறிப்புகள்.")
    subject_focus = st.text_input("குறிப்பிட்ட பாடம் (உதா: இந்திய அரசியலமைப்பு, வரலாறு, பொது அறிவியல்):", value="அனைத்து முக்கிய பாடங்கள் (General Studies)")
    if st.button("📖 Must-Study முக்கிய கேள்விகளைத் தயார் செய்", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("முக்கிய கேள்விகள் தொகுக்கப்படுகின்றன..."):
                try:
                    prompt = f"தேர்வு: {target_exam}, பாடம்: {subject_focus}, மொழி: {lang}. தேர்வுக்குச் செல்லும் முன் மாணவர்கள் கட்டாயம் படிக்க வேண்டிய 30 அதிமுக்கிய கேள்வி-பதில்களை (Must-Study One-Liners & Key Facts) தலைப்பு வாரியாகப் பிரித்துத் தெளிவாகக் கொடு."
                    result = generate_smart(api_key, prompt)
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab5:
    st.info("போட்டித் தேர்வுகளுக்கான இன்றைய மற்றும் சமீபத்திய முக்கிய நடப்பு நிகழ்வுகள் (Daily Current Affairs).")
    ca_date = st.date_input("தேதியைத் தேர்ந்தெடுக்கவும்:", datetime.date.today())
    if st.button("📰 இன்றைய முக்கிய Current Affairs எடு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner(f"{ca_date} தேதிக்கான நடப்பு நிகழ்வுகள் தயாராகின்றன..."):
                try:
                    prompt = f"தேதி: {ca_date}. இலக்கு தேர்வு: {target_exam}. மொழி: {lang}. போட்டித் தேர்வுகளுக்கு மிக முக்கியமான நடப்பு நிகழ்வுகளை: 1. தேசிய & மாநில முக்கிய நிகழ்வுகள், 2. விளையாட்டு, விருதுகள் & நியமனங்கள், 3. அரசுத் திட்டங்கள் & அறிவியல், 4. இன்றைய Current Affairs-லிருந்து 5 மாதிரி MCQ கேள்விகள் (விடையுடன்) எனத் தொகுத்துத் தா."
                    result = generate_smart(api_key, prompt)
                    st.session_state["ca_notes"] = result
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab6:
    st.subheader("📝 Interactive Live Quiz & படிப்பதற்கான PDF Notes")
    quiz_topic = st.text_input("Quiz & Study PDF தலைப்பு:", value=f"{target_exam} - General Studies & Current Affairs")
    quiz_count = st.selectbox("கேள்விகள் எண்ணிக்கை:", [5, 10, 15], index=0)
