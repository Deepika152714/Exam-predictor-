import time
import json
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="All India Exam AI Predictor", page_icon="🎯", layout="wide")
st.title("🎯 All India Competitive Exam AI Predictor & Official Paper Mock Hub")
st.caption("TNPSC | SSC | RRB | UPSC - 2015–2026 Official Question Papers (Instant Answer Quiz + % Score), Maths, Reasoning & Current Affairs")

with st.sidebar:
    st.header("⚙️ அமைப்புகள் (Settings)")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_choice = st.selectbox(
        "📚 பிரபலமான தேர்வுகள்:",
        [
            "TNPSC (Group 1, 2, 2A, 4)",
            "SSC (CGL, CHSL, MTS, GD)",
            "RRB (NTPC, Group D, ALP)",
            "UPSC (Civil Services / CSAT)",
            "IBPS / SBI Banking Exams",
            "மற்ற தேர்வுகள்"
        ]
    )
    custom_query = st.text_input("🔍 குறிப்பிட்ட தேர்வு / பதவி (Optional):", placeholder="உதா: TNPSC Group 4, SSC CGL Tier 1, RRB NTPC...")
    lang = st.radio("🌐 மொழி (Language):", ["தமிழ் (Tamil)", "ஆங்கிலம் (English)"], horizontal=True)
    st.divider()
    uploaded_files = st.file_uploader("📄 ஒரிஜினல் வினாத்தாள் PDF (Optional)", type="pdf", accept_multiple_files=True)

target_exam = custom_query if custom_query.strip() != "" else exam_choice
current_year = datetime.date.today().year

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

# 7 முக்கிய Tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📜 2015–2026 Official Papers & Live Quiz",
    "🔮 மாடல் & 2026+ கணிப்பு",
    "📚 Topic-Wise PDF (500+ Qs)",
    "➗ Maths & Aptitude",
    "🧠 Reasoning",
    "📰 Current Affairs (2026+)",
    "📝 Instant Practice Quiz"
])

# ==========================================
# TAB 1: 2015 - 2026 OFFICIAL QUESTION PAPERS + INSTANT FEEDBACK QUIZ + PERCENTAGE
# ==========================================
with tab1:
    st.subheader("📜 2015 – 2026 Official Question Papers (Instant Answer Quiz + % Score)")
    st.info("Official Website வினாத்தாள் தரத்தில் (TNPSC/SSC/RRB) **Repeat ஆகாத தனித்துவமான கேள்விகள்** உருவாக்கப்படும். Option-ஐ கிளிக் செய்த உடனேயே **சரி / தவறு & விளக்கம்** தெரியும்; இறுதியில் **மதிப்பெண் & சதவீதம் (%)** காட்டப்படும்!")

    col_p1, col_p2, col_p3 = st.columns(3)
    with col_p1:
        paper_year = st.selectbox("📅 வினாத்தாள் வருடம் (Year):", [str(y) for y in range(2026, 2014, -1)])
    with col_p2:
        paper_shift = st.text_input("📝 குறிப்பிட்ட தேர்வு / Shift (Optional):", placeholder="உதா: Group 4, CGL Tier 1, NTPC CBT 1")
    with col_p3:
        paper_q_count = st.selectbox("🔢 மொத்த கேள்விகள் (Questions):", [25, 50, 100, 200], index=1)

    use_uploaded_pdf = st.checkbox("📄 Sidebar-ல் அப்லோட் செய்த ஒரிஜினல் PDF வினாத்தாளிலிருந்து கேள்விகளை எடு (100% Exact Official Paper)", value=False)

    if st.button(f"🚀 {paper_year} Official வினாத்தாள் & Instant Quiz உருவாக்கு ({paper_q_count} Qs)", use_container_width=True):
        if not api_key:
            st.error("⚠️ Sidebar-ல் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            pdf_text = get_pdf_text(uploaded_files) if use_uploaded_pdf else ""
            if use_uploaded_pdf and not pdf_text.strip():
                st.error("⚠️ Sidebar-ல் PDF எதுவும் அப்லோட் செய்யப்படவில்லை! PDF அப்லோட் செய்யவும் அல்லது Checkbox-ஐ அன்டிக் செய்யவும்.")
            else:
                all_questions = []
                seen_questions = set()
                batch_size = 25
                batches = paper_q_count // batch_size
                progress_bar = st.progress(0)
                status_text = st.empty()
                exam_label = f"{target_exam} {paper_shift}".strip()

                # ஒவ்வொரு Batch-க்கும் வெவ்வேறு பாடப்பிரிவுகளை ஒதுக்கி Repeat ஆவதைத் தடுத்தல்
                subject_focus_list = [
                    "Indian Polity, Constitution & Current Affairs",
                    "Indian History, National Movement & Culture (Unit 8/9 for TNPSC)",
                    "General Science (Physics, Chemistry, Biology) & Geography",
                    "Quantitative Aptitude (Maths) & Logical Reasoning",
                    "Indian Economy, Govt Schemes & Static GK",
                    "General Tamil / General English & Literature",
                    "Sports, Awards, Science Tech & Books/Authors",
                    "Mixed High-Difficulty Official Previous Year Questions"
                ]

                try:
                    for b in range(batches):
                        start_num = (b * batch_size) + 1
                        end_num = (b + 1) * batch_size
                        focus_area = subject_focus_list[b % len(subject_focus_list)]
                        status_text.info(f"⏳ {paper_year} {exam_label} - கேள்விகள் {start_num} முதல் {end_num} வரை ({focus_area}) தயாராகின்றன ({b+1}/{batches})...")

                        prev_sample = ", ".join(list(seen_questions)[-15:]) if seen_questions else "None"

                        source_instruction = (
                            f"கீழே கொடுக்கப்பட்டுள்ள ஒரிஜினல் வினாத்தாள் PDF உரையிலிருந்து வரிசை எண் {start_num} முதல் {end_num} வரையிலான அசல் கேள்விகளை அப்படியே மாறாமல் எடு:\n{pdf_text[b*12000:(b+1)*15000]}"
                            if use_uploaded_pdf else
                            f"TNPSC / SSC / RRB அதிகாரப்பூர்வ இணையதள (Official Website) முந்தைய ஆண்டு வினாத்தாள்களை (2015–2026) பகுப்பாய்வு செய்து, {paper_year}-ஆம் ஆண்டு நடைபெற்ற {exam_label} தேர்வின் தரம் மற்றும் பாடத்திட்டத்தின்படி '{focus_area}' பகுதியில் இருந்து வரிசை எண் {start_num} முதல் {end_num} வரையிலான 25 முற்றிலும் புதிய, தனித்துவமான கேள்விகளை உருவாக்கு. ஏற்கனவே கேட்கப்பட்ட இந்தக் கேள்விகளைத் திரும்பக் கேட்காதே (NO REPEATS): [{prev_sample}]"
                        )

                        paper_prompt = f"""
                        நீ இந்திய போட்டித் தேர்வு (TNPSC / SSC / RRB) அதிகாரப்பூர்வ வினாத்தாள் ஆய்வாளர்.
                        மொழி: {lang}.
                        {source_instruction}

                        கண்டிப்பாக கீழ்க்கண்ட JSON Array வடிவத்தில் மட்டுமே 25 கேள்விகளைக் கொடு (வேறு எந்த உரையும் வேண்டாம்):
                        [
                          {{
                            "q_no": {start_num},
                            "question": "கேள்வி முழுமையாக?",
                            "options": ["Option A பதில்", "Option B பதில்", "Option C பதில்", "Option D பதில்"],
                            "ans": "A",
                            "explanation": "சரியான விடைக்கான 1-2 வரி விளக்கம்"
                          }}
                        ]
                        """
                        raw_res = generate_smart(api_key, paper_prompt, is_json=True)
                        batch_data = json.loads(raw_res)

                        for item in batch_data:
                            q_clean = item.get("question", "").strip()
                            if q_clean and q_clean.lower() not in seen_questions:
                                seen_questions.add(q_clean.lower())
                                item["q_no"] = len(all_questions) + 1
                                all_questions.append(item)

                        progress_bar.progress((b + 1) / batches)
                        time.sleep(1)

                    st.session_state["official_paper_qs"] = all_questions
                    st.session_state["official_paper_title"] = f"{exam_label}_{paper_year}_{len(all_questions)}Qs"
                    status_text.success(f"✅ {paper_year} {exam_label} ({len(all_questions)} தனித்துவமான கேள்விகள்) வெற்றிகரமாகத் தயாராகிவிட்டது!")
                except Exception as e:
                    st.error(f"வினாத்தாள் உருவாக்குவதில் பிழை: {e}")

    # வினாத்தாள் தயாரானதும் Instant Quiz & Question Paper Mode
    if "official_paper_qs" in st.session_state and len(st.session_state["official_paper_qs"]) > 0:
        qs_list = st.session_state["official_paper_qs"]
