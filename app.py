import time
import streamlit as st
from google import genai
from pypdf import PdfReader

st.set_page_config(page_title="All India Exam AI Predictor", page_icon="🎯", layout="centered")
st.title("🎯 All India Competitive Exam AI Predictor")
st.caption("TNPSC | SSC | RRB | UPSC - 15 வருட வினாத்தாள்கள், மாடல் எண்ணிக்கை & கணிப்பு தளம்")

api_key = st.text_input("🔑 உங்களது Gemini API Key-ஐ உள்ளிடவும்:", type="password")

st.subheader("1. தேர்வைத் தேர்ந்தெடுக்கவும் அல்லது டைப் செய்யவும்")
exam_choice = st.selectbox(
    "பிரபலமான தேர்வுகள்:",
    ["TNPSC (Group 1, 2, 4)", "SSC (CGL, CHSL, MTS, GD)", "RRB (NTPC, Group D, ALP)", "UPSC (Civil Services / CDS)", "மற்ற தேர்வுகள் (கீழே டைப் செய்யவும்)"]
)

custom_query = st.text_input(
    "🔍 எந்தத் தேர்வு, வருடம் அல்லது பாடம் வேண்டும் என டைப் செய்யவும் (உதா: SSC CGL 2023, TNPSC Group 4 History, RRB Science):",
    placeholder="இங்கே டைப் செய்யவும்..."
)

lang = st.radio("வினாக்கள் எந்த மொழியில் வேண்டும்?", ["தமிழ் (Tamil)", "ஆங்கிலம் (English)"], horizontal=True)

with st.expander("📄 உங்களிடம் பழைய வினாத்தாள் PDF இருந்தால் இங்கே அப்லோட் செய்யவும் (Optional)"):
    uploaded_files = st.file_uploader("PDF ஃபைல்களைத் தேர்ந்தெடுக்கவும்", type="pdf", accept_multiple_files=True)

# PDF-ல் இருந்து எழுத்துக்களை எடுக்கும் பகுதி
def get_pdf_text(files):
    text = ""
    if files:
        for pdf in files:
            reader = PdfReader(pdf)
            for page in reader.pages:
                text += page.extract_text() + "\n"
    return text

# உங்கள் API Key-க்கு வேலை செய்யும் மாடலைத் தானாகக் கண்டுபிடித்துப் பதிலளிக்கும் பகுதி
def generate_smart(api_key, prompt):
    client = genai.Client(api_key=api_key)
    
    # முதலில் உங்கள் Key-க்கு எந்த மாடல்கள் உள்ளன என்று தானாகத் தேடும்
    available_models = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and "flash" in name and "image" not in name and "audio" not in name:
                available_models.append(name)
    except Exception:
        pass

    # கிடைத்த மாடல்களுடன் நிலையான மாடல்களையும் சேர்த்து முயற்சிக்கும்
    fallback_list = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
    models_to_try = list(dict.fromkeys(available_models + fallback_list))
    
    last_error = None
    for model_name in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                last_error = e
                if "503" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(2)
                    continue
                break
    raise last_error

# இரண்டு தனித்தனி பிரிவுகள் (Tabs)
tab1, tab2 = st.tabs(["🔮 மாடல் எண்ணிக்கை & கணிப்பு", "📜 15 வருட வினாத்தாள்கள் (With Answers)"])

# --- TAB 1: மாடல் எண்ணிக்கை, புதிய Pattern மற்றும் கணிப்பு ---
with tab1:
    st.info("எந்தெந்த மாடல் கேள்விகள் **எத்தனை முறை** கேட்கப்பட்டுள்ளன என்ற எண்ணிக்கையையும், **புதிய Pattern-படி** வரப்போகும் கேள்விகளையும் காண்க.")
    if st.button("🚀 மாடல் எண்ணிக்கை & முக்கிய கேள்விகளைக் கணி", use_container_width=True):
        if not api_key:
            st.error("⚠️ தயவுசெய்து முதலில் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            target_exam = custom_query if custom_query.strip() != "" else exam_choice
            with st.spinner(f"'{target_exam}' தேர்வின் 15 வருட மாடல் எண்ணிக்கை மற்றும் Pattern ஆய்வு செய்யப்படுகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"""
                    நீ இந்தியாவின் மிகச்சிறந்த போட்டித் தேர்வு (Competitive Exam) தரவு ஆய்வாளர் (Data Analyst & Exam Expert).
                    தேர்வு / தலைப்பு: "{target_exam}"
                    மொழி: {lang}

                    கடந்த 15 வருட வினாத்தாள்களை (2011–2026) ஆழமாக ஆய்வு செய்து கீழ்க்கண்ட 5 பகுதிகளாகத் தெளிவான அறிக்கை தா:

                    1. 📈 **எந்தெந்த மாடல் கேள்விகள் எத்தனை முறை கேட்கப்பட்டுள்ளன? (Question Models & Repeat Count):**
                       இதை ஒரு தெளிவான **Markdown அட்டவணையாக (Table)** கொடுக்கவும். அட்டவணையில்:
                       - **கேள்வி மாடல் / வகை (Question Model):** (உதா: கூற்று மற்றும் காரணம் - Statement & Reason, பொருத்துக - Match the Following, காலவரிசைப்படுத்துக - Chronological Order, நேரடி ஒரு வரி கேள்விகள் - Direct One-Liners, நடப்பு நிகழ்வுகள் இணைந்தவை - Current Affairs Linked, சூத்திரம்/கணக்கீடுகள் - Formula/Numerical based)
                       - **15 வருடங்களில் கேட்கப்பட்ட எண்ணிக்கை (Frequency Count):** (உதா: சுமார் 25+ முறை, 18 முறை, 12 முறை)
                       - **கேட்கப்பட்ட முக்கிய வருடங்கள்:** (உதா: 2014, 2018, 2022, 2024, 2025)
                       - **சதவீத முக்கியத்துவம் (Weightage %):** (உதா: 35%)

                    2. 🆕 **தற்போதைய புதிய Pattern-படி எதெல்லாம் கேட்பார்கள்? (Current Trend & New Pattern):**
                       சமீபத்திய தேர்வுகளில் எந்த மாடல் கேள்விகள் அதிகரிக்கப்பட்டுள்ளன? எவை குறைக்கப்பட்டுள்ளன?

                    3. 🔥 **15 வருடங்களில் அதிகம் திரும்பத் திரும்ப கேட்கப்பட்ட கேள்விகள் (Most Repeated Questions):**
                       பலமுறை (எத்தனை முறை என்ற எண்ணிக்கையுடன்) கேட்கப்பட்ட 10 முக்கிய கேள்விகள் மற்றும் சரியான பதில்கள்.

                    4. 🎯 **அடுத்து வர வாய்ப்புள்ள முக்கிய கேள்விகள் (High-Probability Predicted Questions):**
                       அதிக முறை கேட்கப்பட்ட மாடல்களின் அடிப்படையில், அடுத்து வரவிருக்கும் தேர்வில் நிச்சயம் எதிர்பார்க்கக்கூடிய 15 மாதிரி வினாக்கள் (4 Options + சரியான பதில் + விளக்கம்).

                    5. 📊 **முக்கிய பாடப்பகுதிகள் (High-Weightage Topics):**
                       முதலில் படிக்க வேண்டிய 5 முக்கிய தலைப்புகள்.

                    {f"பயனர் அப்லோட் செய்த PDF தரவுகள்: {pdf_text[:35000]}" if pdf_text else ""}
                    """
                    result = generate_smart(api_key, prompt)
                    st.success(f"✅ '{target_exam}' மாடல் எண்ணிக்கை & ஆய்வு முடிந்தது!")
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை ஏற்பட்டுள்ளது: {e}")

# --- TAB 2: 15 வருட வினாத்தாள் தொகுப்பு (With Answers) ---
with tab2:
    st.info("கடந்த 15 வருடங்களில் கேட்கப்பட்ட முக்கிய வினாத்தாள் கேள்விகளை **முழுமையான விடை மற்றும் விளக்கத்துடன்** படிக்கவும்.")
    num_q = st.slider("எத்தனை கேள்விகள் வேண்டும்?", min_value=10, max_value=30, value=20, step=5)
    
    if st.button("📚 15 வருட வினாத்தாள் கேள்விகளை எடு (With Answers)", use_container_width=True):
        if not api_key:
            st.error("⚠️ தயவுசெய்து முதலில் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            target_exam = custom_query if custom_query.strip() != "" else exam_choice
            with st.spinner(f"'{target_exam}' தேர்வின் கடந்த 15 வருட வினாத்தாள் தொகுப்பு தயாராகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"""
                    நீ இந்தியாவின் மிகச்சிறந்த போட்டித் தேர்வு (Competitive Exam) ஆசிரியர்.
                    தேர்வு / தலைப்பு: "{target_exam}"
                    மொழி: {lang}

                    கடந்த 15 வருடங்களில் (2011 முதல் 2026 வரை) "{target_exam}" தேர்வில் உண்மையாகக் கேட்கப்பட்ட மிக முக்கியமான {num_q} முந்தைய வருட வினாத்தாள் கேள்விகளை (Previous Year Questions) தொகுத்துத் தா.

                    ஒவ்வொரு கேள்விக்கும் கீழ்க்கண்ட அமைப்பில் தெளிவாகக் கொடுக்கவும்:
                    - **கேள்வி எண், கேள்வி மாடல் & எந்த வருடம் எத்தனை முறை கேட்கப்பட்டது** (உதா: [Match the Following | 2016, 2021, 2024 - 3 முறை கேட்கப்பட்டது])
                    - **கேள்வி**
                    - **4 விருப்பங்கள் (Options A, B, C, D)**
                    - **✅ சரியான விடை (Correct Answer)**
                    - **💡 சுருக்கமான விளக்கம் (Explanation):** ஏன் அந்த விடை சரியானது என்பதற்கான தெளிவான விளக்கம்.

                    {f"பயனர் அப்லோட் செய்த PDF வினாத்தாள் தரவுகளில் இருந்தும் கேள்விகளை எடு: {pdf_text[:35000]}" if pdf_text else ""}
                    """
                    result = generate_smart(api_key, prompt)
                    st.success(f"✅ '{target_exam}' 15 வருட வினாத்தாள் தொகுப்பு தயார்!")
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை ஏற்பட்டுள்ளது: {e}")
