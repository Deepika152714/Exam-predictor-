import streamlit as st
from google import genai
from pypdf import PdfReader

st.set_page_config(page_title="All India Exam AI Predictor", page_icon="🎯", layout="centered")
st.title("🎯 All India Competitive Exam AI Predictor")
st.caption("TNPSC | SSC | RRB | UPSC - 15 வருட வினாத்தாள் ஆய்வு மற்றும் கணிப்பு தளம்")

api_key = st.text_input("🔑 உங்களது Gemini API Key-ஐ உள்ளிடவும்:", type="password")

st.subheader("1. தேர்வைத் தேர்ந்தெடுக்கவும் அல்லது டைப் செய்யவும்")
exam_choice = st.selectbox(
    "பிரபலமான தேர்வுகள்:",
    ["TNPSC (Group 1, 2, 4)", "SSC (CGL, CHSL, MTS, GD)", "RRB (NTPC, Group D, ALP)", "UPSC (Civil Services / CDS)", "மற்ற தேர்வுகள் (கீழே டைப் செய்யவும்)"]
)

custom_query = st.text_input(
    "🔍 எந்தத் தேர்வு அல்லது பாடம் வேண்டும் என டைப் செய்யவும் (உதா: SSC CGL History, TNPSC Maths, RRB Science):",
    placeholder="இங்கே டைப் செய்யவும்..."
)

lang = st.radio("வினாக்கள் எந்த மொழியில் வேண்டும்?", ["தமிழ் (Tamil)", "ஆங்கிலம் (English)"], horizontal=True)

with st.expander("📄 உங்களிடம் 15 வருட வினாத்தாள் PDF இருந்தால் இங்கே அப்லோட் செய்யவும் (Optional)"):
    uploaded_files = st.file_uploader("PDF ஃபைல்களைத் தேர்ந்தெடுக்கவும்", type="pdf", accept_multiple_files=True)

if st.button("🚀 முக்கிய வினாக்களைக் கணி (Analyze & Predict)", use_container_width=True):
    if not api_key:
        st.error("⚠️ தயவுசெய்து முதலில் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
    else:
        target_exam = custom_query if custom_query.strip() != "" else exam_choice
        
        with st.spinner(f"'{target_exam}' தேர்வின் 15 வருட வினாத்தாள்கள் ஆய்வு செய்யப்படுகின்றன... காத்திருக்கவும்..."):
            try:
                pdf_text = ""
                if uploaded_files:
                    for pdf in uploaded_files:
                        reader = PdfReader(pdf)
                        for page in reader.pages:
                            pdf_text += page.extract_text() + "\n"

                client = genai.Client(api_key=api_key)
                
                prompt = f"""
                நீ இந்தியாவின் மிகச்சிறந்த போட்டித் தேர்வு (Competitive Exam) நிபுணர். 
                பயனர் தேடிய தேர்வு / தலைப்பு: "{target_exam}"
                பதில் அளிக்க வேண்டிய மொழி: {lang}

                கடந்த 15 வருடங்களில் ({target_exam} மற்றும் தொடர்புடைய TNPSC, SSC, RRB, UPSC தேர்வுகளில்) கேட்கப்பட்ட வினாத்தாள்களின் போக்கை (Trend) ஆழமாக ஆய்வு செய்து கீழ்க்கண்ட 4 பகுதிகளாகத் தெளிவான அறிக்கையைத் தா:

                1. 🔥 **அதிகம் திரும்பத் திரும்ப கேட்கப்பட்ட கேள்விகள் (Most Repeated Questions):** 
                   கடந்த 15 வருடங்களில் பலமுறை நேரடியாகவோ அல்லது மறைமுகமாகவோ கேட்கப்பட்ட 10 முக்கிய கேள்விகள் மற்றும் அவற்றின் சரியான பதில்கள்.

                2. 🔄 **ஒரே மாதிரியான அமைப்பில் கேட்கப்படும் கேள்விகள் (Repeated Pattern / Similar Questions):**
                   எந்த மாதிரியான டாபிக் அல்லது ஃபார்முலாவில் இருந்து ஒவ்வொரு வருடமும் கேள்விகள் வருகின்றன? (உதாரணத்துடன் விளக்கவும்).

                3. 🎯 **மறுபடியும் கேட்கப்பட அதிக வாய்ப்புள்ள கேள்விகள் (High-Probability Predicted Questions):**
                   அடுத்து வரவிருக்கும் தேர்வில் நிச்சயம் எதிர்பார்க்கக்கூடிய 15 மிக முக்கியமான மாதிரி வினாக்கள் (MCQs) மற்றும் அவற்றின் விளக்கமான பதில்கள்.

                4. 📊 **முக்கிய பாடப்பகுதிகள் (High-Weightage Topics):**
                   மாணவர்கள் முதலில் படிக்க வேண்டிய 5 முக்கிய தலைப்புகள்.

                {f"கூடுதலாக பயனர் அப்லோட் செய்த PDF வினாத்தாள் தரவுகளையும் சேர்த்து ஆய்வு செய்: {pdf_text[:35000]}" if pdf_text else ""}
                """

                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                
                st.success(f"✅ '{target_exam}' ஆய்வு முடிந்தது!")
                st.markdown(response.text)
                
            except Exception as e:
                st.error(f"பிழை ஏற்பட்டுள்ளது: {e}")
