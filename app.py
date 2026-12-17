import time
import json
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="All India Exam AI Predictor", page_icon="🎯", layout="wide")
st.title("🎯 All India Competitive Exam AI Predictor & Topic PDF Hub")
st.caption("TNPSC | SSC | RRB | UPSC - 15 வருட வினாக்கள், Topic-Wise 500+ Qs PDF, Reasoning, Current Affairs & Quiz")

with st.sidebar:
    st.header("⚙️ அமைப்புகள் (Settings)")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_choice = st.selectbox(
        "📚 பிரபலமான தேர்வுகள்:",
        ["TNPSC (Group 1, 2, 4)", "SSC (CGL, CHSL, MTS, GD)", "RRB (NTPC, Group D, ALP)", "UPSC (Civil Services / CSAT)", "மற்ற தேர்வுகள்"]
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
                st.warning(f"PDF பிழை: {e}")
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
    pdf.cell(0, 10, title.encode('latin-1', 'replace').decode('latin-1'), ln=True, align="C")
    pdf.ln(5)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, clean_text.encode('latin-1', 'replace').decode('latin-1'))
    return bytes(pdf.output())

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🔮 மாடல் & கணிப்பு",
    "📚 Topic-Wise PDF (500+ Qs)",
    "📜 15 வருட வினாக்கள்",
    "🧠 Reasoning",
    "📰 Current Affairs",
    "📝 Live Quiz & Notes"
])

with tab1:
    st.info(f"**{target_exam}** தேர்வில் எந்தெந்த மாடல் கேள்விகள் எத்தனை முறை கேட்கப்பட்டுள்ளன மற்றும் புதிய Pattern கணிப்பு.")
    if st.button("🚀 மாடல் எண்ணிக்கை & முக்கிய கேள்விகளைக் கணி", use_container_width=True):
        if not api_key:
            st.error("⚠️ Sidebar-ல் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("ஆய்வு செய்யப்படுகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"நீ போட்டித் தேர்வு தரவு ஆய்வாளர். தேர்வு: {target_exam}, மொழி: {lang}. கடந்த 15 வருட வினாத்தாள்களை (2011–2026) ஆய்வு செய்து: 1. கேள்வி மாடல்கள் & 15 வருட எண்ணிக்கை (Markdown Table), 2. புதிய Pattern, 3. அதிகம் திரும்பக் கேட்கப்பட்ட 10 கேள்விகள் (பதிலுடன்), 4. அடுத்து வர வாய்ப்புள்ள 15 மாதிரி வினாக்கள் (4 Options + பதில் + விளக்கம்), 5. முதலில் படிக்க வேண்டிய 5 முக்கிய பாடப்பகுதிகள் தருக. {f'PDF: {pdf_text[:30000]}' if pdf_text else ''}"
                    st.markdown(generate_smart(api_key, prompt))
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab2:
    st.subheader("📚 Topic-Wise Full Question Bank & தனித்தனி PDF")
    if st.button("📊 1. அனைத்து டாபிக்குகளிலும் கேட்கப்பட்ட கேள்விகள் எண்ணிக்கையைக் காட்டு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("டாபிக் எண்ணிக்கை கணக்கிடப்படுகிறது..."):
                try:
                    c_prompt = f"தேர்வு: {target_exam}, மொழி: {lang}. கடந்த 15 வருடங்களில் (2011–2026) ஒவ்வொரு பாடப்பிரிவு மற்றும் டாபிக்கிலிருந்தும் (General Awareness, Polity, History, Geography, Economy, Science, Maths, Reasoning, Language) மொத்தம் எத்தனை கேள்விகள் கேட்கப்பட்டுள்ளன (உதா: 450, 500) என்பதை Markdown Table ஆகக் கொடு."
                    st.session_state["topic_summary"] = generate_smart(api_key, c_prompt)
                except Exception as e:
                    st.error(f"பிழை: {e}")

    if "topic_summary" in st.session_state:
        st.markdown(st.session_state["topic_summary"])

    st.divider()
    topic_choice = st.selectbox("டாபிக்கைத் தேர்ந்தெடுக்கவும்:", [
        "General Awareness & Static GK", "Indian Polity & Constitution", "Indian History",
        "Geography", "Indian Economy", "General Science", "Quantitative Aptitude",
        "Reasoning", "Tamil / English Language"
    ])
    custom_topic = st.text_input("அல்லது குறிப்பிட்ட டாபிக் பெயரை டைப் செய்யவும்:", placeholder="உதா: Fundamental Rights, Mughal Empire...")
    topic_q_count = st.selectbox("கேள்விகள் எண்ணிக்கை:", [100, 200, 300, 450, 500], index=0)
    final_topic = custom_topic.strip() if custom_topic.strip() != "" else topic_choice

    if st.button(f"🚀 '{final_topic}' - {topic_q_count} கேள்விகள் கொண்ட PDF உருவாக்கு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            doc_text = f"# {target_exam} - {final_topic} ({topic_q_count} Questions)\n\n"
            batches = topic_q_count // 50
            bar = st.progress(0)
            try:
                for b in range(batches):
                    s_q, e_q = (b * 50) + 1, (b + 1) * 50
                    with st.spinner(f"கேள்விகள் {s_q} - {e_q} தொகுக்கப்படுகின்றன ({b+1}/{batches})..."):
                        t_prompt = f"தேர்வு: {target_exam}, டாபிக்: {final_topic}, மொழி: {lang}. கடந்த 15 வருடங்களில் கேட்கப்பட்ட முக்கிய கேள்விகளில் வரிசை எண் {s_q} முதல் {e_q} வரையிலான 50 கேள்விகளைத் தா. வடிவம்: Q{s_q}. [வருடம்] கேள்வி? (A).. (B).. (C).. (D).. | Ans: விடை | விளக்கம்: 1 வரி."
                        doc_text += f"\n--- SET {b+1} ({s_q}-{e_q}) ---\n" + generate_smart(api_key, t_prompt) + "\n"
                        bar.progress((b + 1) / batches)
                        time.sleep(1)
                st.session_state["t_pdf_text"] = doc_text
                st.session_state["t_pdf_name"] = f"{final_topic.replace(' ', '_')}_{topic_q_count}_Qs"
                st.success("✅ அனைத்து கேள்விகளும் தயாராகிவிட்டன!")
            except Exception as e:
                st.error(f"பிழை: {e}")

    if "t_pdf_text" in st.session_state:
        c1, c2 = st.columns(2)
        with c1:
            st.download_button("📥 Download Text/MD File", st.session_state["t_pdf_text"].encode("utf-8"), f"{st.session_state['t_pdf_name']}.md", "text/markdown", use_container_width=True)
        with c2:
            st.download_button("📕 Download PDF File", create_pdf_bytes(st.session_state["t_pdf_name"], st.session_state["t_pdf_text"]), f"{st.session_state['t_pdf_name']}.pdf", "application/pdf", use_container_width=True)
        with st.expander("📄 உருவாக்கப்பட்ட கேள்விகளைப் படிக்கவும்"):
            st.markdown(st.session_state["t_pdf_text"])

with tab3:
    num_q = st.slider("எத்தனை கேள்விகள் வேண்டும்?", 10, 30, 15, 5)
    if st.button("📚 15 வருட வினாத்தாள் கேள்விகளை எடு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("தயாராகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"தேர்வு: {target_exam}, மொழி: {lang}. கடந்த 15 வருடங்களில் கேட்கப்பட்ட மிக முக்கியமான {num_q} கேள்விகளை 4 Options, சரியான விடை மற்றும் விளக்கத்துடன் கொடு. {f'PDF: {pdf_text[:30000]}' if pdf_text else ''}"
                    st.markdown(generate_smart(api_key, prompt))
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab4:
    reasoning_topic = st.selectbox("Reasoning தலைப்பு:", ["All Topics", "Coding-Decoding", "Series", "Blood Relations", "Direction Sense", "Syllogism", "Seating Arrangement", "Analogy", "Dice & Mirror"])
    if st.button("🧠 Reasoning கேள்விகள் & Shortcuts எடு", use_container_width=True):
        if not api_key:
            st.error("⚠️ Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            with st.spinner("ஆய்வு செய்யப்படுகிறது..."):
                try:
                    prompt = f"தேர்வு: {target_exam}, தலைப்பு: {reasoning_topic}, மொழி: {lang}. 1. 15 வருட மாடல் எண்ணிக்கை Table, 2. Shortcuts & Tricks, 3. 10 முக்கிய கேள்விகள் (Shortcut தீர்வுடன்), 4. 5 எதிர்பார்க்கப்படும் கேள்விகள் தருக."
                    st.markdown(generate_smart(api_key, prompt))
                except Exception as e:
                    st.error(f"பிழை: {e}")

with tab5:
    ca_date = st.date_input("தேதி:", datetime.date.today())
