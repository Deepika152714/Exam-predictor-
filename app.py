import time
import json
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="All India Exam AI Predictor & Topic PDF Hub", page_icon="🎯", layout="wide")
st.title("🎯 All India Competitive Exam AI Predictor & Topic-Wise Question Bank")
st.caption("TNPSC | SSC | RRB | UPSC - 15 வருட வினாக்கள், Topic-Wise 500+ Questions PDF, Reasoning, Current Affairs & Live Quiz")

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
    pdf.set_font("Helvetica", size=10)
    safe_body = clean_text.encode('latin-1', 'replace').decode('latin-1')
    pdf.multi_cell(0, 6, safe_body)
    return bytes(pdf.output())

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🔮 மாடல் & கணிப்பு",
    "📚 Topic-Wise Full PDF (500+ Qs)",
    "📜 15 வருட வினாக்கள்",
    "🧠 Reasoning",
    "📰 Current Affairs",
    "📝 Live Quiz & Notes"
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
    st.subheader("📚 Topic-Wise Full Question Bank & தனித்தனி PDF (15 வருடத் தொகுப்பு)")
    st.info("கடந்த 15 வருடங்களில் ஒவ்வொரு டாபிக்கிலிருந்தும் கேட்கப்பட்ட நூற்றுக்கணக்கான (100 - 500) கேள்விகளை டாபிக் வாரியாகப் பிரித்துத் தனித்தனி PDF ஆகப் பதிவிறக்கவும்.")

    if st.button("📊 1. அனைத்து டாபிக்குகளிலும் கேட்கப்பட்ட கேள்விகள் எண்ணிக்கையைக் காட்டு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner(f"{target_exam} தேர்வின் 15 வருட டாபிக் வாரியான கேள்வி எண்ணிக்கை கணக்கிடப்படுகிறது..."):
                try:
                    count_prompt = f"""
                    தேர்வு: "{target_exam}", மொழி: {lang}.
                    கடந்த 15 வருடங்களில் (2011–2026) "{target_exam}" தேர்வில் ஒவ்வொரு பாடப்பிரிவு மற்றும் துணைத் தலைப்புகளிலிருந்தும் (Topics & Sub-topics - General Awareness, Indian Polity, History, Geography, Economy, General Science, Current Affairs, Quantitative Aptitude, Reasoning, Language) மொத்தம் எத்தனை கேள்விகள் கேட்கப்பட்டுள்ளன (உதா: 450 கேள்விகள், 500 கேள்விகள்) என்பதை ஒரு தெளிவான **Markdown அட்டவணையாக (Table)** கொடுக்கவும்.
                    """
                    topic_summary = generate_smart(api_key, count_prompt)
                    st.session_state["topic_summary"] = topic_summary
                except Exception as e:
                    st.error(f"பிழை: {e}")

    if "topic_summary" in st.session_state:
        with st.expander("📈 15 வருட டாபிக் வாரியான கேள்விகள் எண்ணிக்கை அட்டவணை", expanded=True):
            st.markdown(st.session_state["topic_summary"])

    st.divider()
    st.markdown("### 📥 2. குறிப்பிட்ட டாபிக்கிற்கான தனி PDF உருவாக்கு (Download Separate Topic PDF)")

    t_col1, t_col2, t_col3 = st.columns([2, 2, 1])
    with t_col1:
        topic_choice = st.selectbox(
            "டாபிக்கைத் தேர்ந்தெடுக்கவும்:",
            [
                "General Awareness & Static GK (பொது அறிவு)",
                "Indian Polity & Constitution (இந்திய அரசியலமைப்பு)",
                "Indian History & National Movement (வரலாறு)",
                "Geography - India & World (புவியியல்)",
                "Indian Economy (பொருளாதாரம்)",
                "General Science - Physics, Chemistry, Biology (அறிவியல்)",
                "Quantitative Aptitude & Maths (கணிதம்)",
                "Reasoning & Mental Ability (காரணவியல்)",
                "Tamil / English Grammar & Literature (மொழிப்பாடம்)",
                "மற்ற தனிப்பட்ட டாபிக் (வலதுபுறம் டைப் செய்யவும்)"
            ]
        )
    with t_col2:
        custom_topic = st.text_input("அல்லது குறிப்பிட்ட டாபிக் பெயரை டைப் செய்யவும்:", placeholder="உதா: Fundamental Rights, Mughal Empire, Ratio...")
    with t_col3:
        topic_q_count = st.selectbox("கேள்விகள் எண்ணிக்கை:", [100, 200, 300, 450, 500], index=0)

    final_topic = custom_topic.strip() if custom_topic.strip() != "" else topic_choice

    if st.button(f"🚀 '{final_topic}' - {topic_q_count} கேள்விகள் கொண்ட தனி PDF உருவாக்கு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            topic_doc_text = f"# {target_exam} - {final_topic.upper()}\n"
            topic_doc_text += f"15 Years Complete Topic-Wise Question Bank ({topic_q_count} Questions) | Language: {lang}\n\n"

            batch_size = 50
            batches = topic_q_count // batch_size
            progress_bar = st.progress(0)

            try:
                for b in range(batches):
                    start_q = (b * batch_size) + 1
                    end_q = (b + 1) * batch_size
                    with st.spinner(f"'{final_topic}' கேள்விகள் {start_q} முதல் {end_q} வரை தொகுக்கப்படுகின்றன... ({b+1}/{batches})"):
                        t_prompt = f"""
                        நீ இந்தியாவின் மிகச்சிறந்த போட்டித் தேர்வு வினாத்தாள் தொகுப்பாளர்.
                        தேர்வு: "{target_exam}", டாபிக்: "{final_topic}", மொழி: {lang}.
                        கடந்த 15 வருடங்களில் (2011–2026) "{final_topic}" என்ற தலைப்பிலிருந்து கேட்கப்பட்ட மிக முக்கியமான மற்றும் திரும்பத் திரும்பக் கேட்கப்பட்ட கேள்விகளில், வரிசை எண் {start_q} முதல் {end_q} வரையிலான 50 கேள்விகளைத் தொகுத்துத் தா.
                        ஒவ்வொரு கேள்விக்கும் கீழ்க்கண்ட சுருக்கமான, தெளிவான வடிவத்தைப் பயன்படுத்தவும்:
                        Q{start_q}. [வருடம்] கேள்வி?
                        (A) ... (B) ... (C) ... (D) ...
                        Ans: [சரியான விடை] | விளக்கம்: [1 வரி விளக்கம்]
                        """
                        res = generate_smart(api_key, t_prompt)
                        topic_doc_text += f"\n--- SET {b+1} (Questions {start_q} to {end_q}) ---\n" + res + "\n"
                        progress_bar.progress((b + 1) / batches)
                        time.sleep(1)

                safe_filename = final_topic.split("(")[0].strip().replace(" ", "_")
                st.session_state["topic_pdf_text"] = topic_doc_text
