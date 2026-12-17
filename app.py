import time
import streamlit as st
from google import genai
from pypdf import PdfReader

st.set_page_config(page_title="All India Exam AI Predictor", page_icon="🎯", layout="centered")
st.title("🎯 All India Competitive Exam AI Predictor")
st.caption("TNPSC | SSC | RRB | UPSC - 15 வருட வினாத்தாள்கள், Reasoning & Must-Study கணிப்பு தளம்")

api_key = st.text_input("🔑 உங்களது Gemini API Key-ஐ உள்ளிடவும்:", type="password")

st.subheader("1. தேர்வைத் தேர்ந்தெடுக்கவும் அல்லது டைப் செய்யவும்")
exam_choice = st.selectbox(
    "பிரபலமான தேர்வுகள்:",
    ["TNPSC (Group 1, 2, 4)", "SSC (CGL, CHSL, MTS, GD)", "RRB (NTPC, Group D, ALP)", "UPSC (Civil Services / CSAT)", "மற்ற தேர்வுகள் (கீழே டைப் செய்யவும்)"]
)

custom_query = st.text_input(
    "🔍 எந்தத் தேர்வு, வருடம் அல்லது பாடம் வேண்டும் என டைப் செய்யவும் (உதா: SSC CGL, TNPSC Group 4, RRB NTPC):",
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
    
    available_models = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "gemini" in name and "flash" in name and "image" not in name and "audio" not in name:
                available_models.append(name)
    except Exception:
        pass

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

# நான்கு தனித்தனி பிரிவுகள் (Tabs)
tab1, tab2, tab3, tab4 = st.tabs([
    "🔮 மாடல் எண்ணிக்கை & கணிப்பு", 
    "📜 15 வருட வினாத்தாள்கள்", 
    "🧠 Reasoning (15 Yrs + Shortcuts)",
    "📖 படிக்க வேண்டிய முக்கிய கேள்விகள்"
])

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
                       இதை ஒரு தெளிவான **Markdown அட்டவணையாக (Table)** கொடுக்கவும்:
                       - **கேள்வி மாடல் / வகை (Question Model):** (உதா: கூற்று மற்றும் காரணம், பொருத்துக, காலவரிசைப்படுத்துக, நேரடி ஒரு வரி கேள்விகள், நடப்பு நிகழ்வுகள் இணைந்தவை, Reasoning & Aptitude)
                       - **15 வருடங்களில் கேட்கப்பட்ட எண்ணிக்கை:** (உதா: 25+ முறை, 18 முறை)
                       - **கேட்கப்பட்ட முக்கிய வருடங்கள்:** (உதா: 2014, 2018, 2022, 2025)
                       - **சதவீத முக்கியத்துவம் (%):**

                    2. 🆕 **தற்போதைய புதிய Pattern-படி எதெல்லாம் கேட்பார்கள்? (Current Trend & New Pattern):**
                       சமீபத்திய தேர்வுகளில் எந்த மாடல் கேள்விகள் அதிகரிக்கப்பட்டுள்ளன?

                    3. 🔥 **15 வருடங்களில் அதிகம் திரும்பத் திரும்ப கேட்கப்பட்ட கேள்விகள் (Most Repeated Questions):**
                       பலமுறை (எத்தனை முறை என்ற எண்ணிக்கையுடன்) கேட்கப்பட்ட 10 முக்கிய கேள்விகள் மற்றும் சரியான பதில்கள்.

                    4. 🎯 **அடுத்து வர வாய்ப்புள்ள முக்கிய கேள்விகள் (High-Probability Predicted Questions):**
                       அடுத்து வரவிருக்கும் தேர்வில் நிச்சயம் எதிர்பார்க்கக்கூடிய 15 மாதிரி வினாக்கள் (4 Options + சரியான பதில் + விளக்கம்).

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
                    - **கேள்வி எண், கேள்வி மாடல் & எந்த வருடம் எத்தனை முறை கேட்கப்பட்டது**
                    - **கேள்வி**
                    - **4 விருப்பங்கள் (Options A, B, C, D)**
                    - **✅ சரியான விடை (Correct Answer)**
                    - **💡 சுருக்கமான விளக்கம் (Explanation):**

                    {f"பயனர் அப்லோட் செய்த PDF வினாத்தாள் தரவுகளில் இருந்தும் கேள்விகளை எடு: {pdf_text[:35000]}" if pdf_text else ""}
                    """
                    result = generate_smart(api_key, prompt)
                    st.success(f"✅ '{target_exam}' 15 வருட வினாத்தாள் தொகுப்பு தயார்!")
                    st.markdown(result)
                except Exception as e:
                    st.error(f"பிழை ஏற்பட்டுள்ளது: {e}")

# --- TAB 3: Reasoning (15 வருட மாடல்கள், கேள்விகள் & Shortcuts) ---
with tab3:
    st.info("கடந்த 15 வருடங்களில் கேட்கப்பட்ட **Reasoning (காரணவியல் & மனத்திறன்)** மாடல்கள், எண்ணிக்கை மற்றும் **Shortcut தீர்வுகளைப்** பெறுங்கள்.")
    reasoning_topic = st.selectbox(
        "குறிப்பிட்ட Reasoning தலைப்பைத் தேர்ந்தெடுக்கவும்:",
        [
            "அனைத்து முக்கிய Reasoning தலைப்புகள் (All Topics)",
            "Coding - Decoding (குறியீட்டாக்கம்)",
            "Number & Alphabet Series (எண் மற்றும் எழுத்துத் தொடர்)",
            "Blood Relations (இரத்த உறவுகள்)",
            "Direction Sense (திசைகள் சார்ந்த கணக்குகள்)",
            "Syllogism & Statements (கூற்று மற்றும் முடிவுகள்)",
            "Seating Arrangement & Puzzles (இருக்கை அமைப்பு)",
            "Analogy & Classification (ஒப்புமை மற்றும் மாறுபட்டதைத் தேர்ந்தெடுத்தல்)",
            "Dice, Cube & Mirror Image (பகடை மற்றும் கண்ணாடி பிம்பம்)"
        ]
    )
    
    if st.button("🧠 Reasoning 15 வருட கேள்விகள் & Shortcuts எடு", use_container_width=True):
        if not api_key:
            st.error("⚠️ தயவுசெய்து முதலில் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            target_exam = custom_query if custom_query.strip() != "" else exam_choice
            with st.spinner(f"'{target_exam}' - {reasoning_topic} Reasoning ஆய்வு செய்யப்படுகிறது..."):
                try:
                    pdf_text = get_pdf_text(uploaded_files)
                    prompt = f"""
                    நீ இந்தியாவின் மிகச்சிறந்த போட்டித் தேர்வு Reasoning & Mental Ability நிபுணர்.
                    தேர்வு: "{target_exam}"
                    Reasoning தலைப்பு: "{reasoning_topic}"
                    மொழி: {lang}

                    கடந்த 15 வருடங்களில் (2011–2026) "{target_exam}" தேர்வில் "{reasoning_topic}" பகுதியில் இருந்து கேட்கப்பட்ட கேள்விகளை ஆழமாக ஆய்வு செய்து கீழ்க்கண்ட 4 பகுதிகளாகத் தா:

                    1. 📊 **Reasoning மாடல்கள் & 15 வருட எண்ணிக்கை அட்டவணை:**
