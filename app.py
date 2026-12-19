import time
import json
import re
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="All India Exam AI Predictor", page_icon="🎯", layout="wide")
st.title("🎯 All India Competitive Exam AI Predictor & PYQ Mock Hub")
st.caption("TNPSC | SSC | RRB | UPSC - 2015–2026 Previous Year Mock Tests, Instant Answer Quiz, Maths, Reasoning & Current Affairs")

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
    custom_query = st.text_input(
        "🔍 குறிப்பிட்ட தேர்வு / பதவி (Optional):",
        placeholder="உதா: TNPSC Group 4, SSC CGL Tier 1, RRB NTPC..."
    )
    lang = st.radio("🌐 மொழி (Language):", ["தமிழ் (Tamil)", "ஆங்கிலம் (English)"], horizontal=True)
    st.divider()
    uploaded_files = st.file_uploader(
        "📄 ஒரிஜினல் வினாத்தாள் PDF (Optional)",
        type="pdf",
        accept_multiple_files=True
    )

target_exam = custom_query.strip() if custom_query.strip() != "" else exam_choice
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


def extract_json_array(raw_text):
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError("AI-இலிருந்து சரியான JSON வடிவம் வரவில்லை. மீண்டும் முயற்சிக்கவும்.")


def generate_smart(key, prompt, is_json=False):
    client = genai.Client(api_key=key)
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
        for _ in range(2):
            try:
                config = {"response_mime_type": "application/json"} if is_json else None
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config
                )
                return response.text
            except Exception as e:
                last_error = e
                if "503" in str(e) or "UNAVAILABLE" in str(e) or "429" in str(e):
                    time.sleep(2)
                    continue
                break
    raise last_error


def normalize_questions(items, existing_seen, start_index):
    valid = []
    letters = ["A", "B", "C", "D"]
    for item in items:
        if not isinstance(item, dict):
            continue
        q_clean = str(item.get("question", "")).strip()
        options = item.get("options", [])
        if not q_clean or len(options) != 4:
            continue
        if q_clean.lower() in existing_seen:
            continue
        raw_ans = str(item.get("ans", "A")).strip().upper()
        ans_letter = raw_ans[0] if raw_ans and raw_ans[0] in letters else "A"
        existing_seen.add(q_clean.lower())
        valid.append({
            "q_no": start_index + len(valid),
            "year": str(item.get("year", "")),
            "topic": str(item.get("topic", "")),
            "question": q_clean,
            "options": [str(opt).strip() for opt in options],
            "ans": ans_letter,
            "explanation": str(item.get("explanation", "")).strip()
        })
    return valid


def format_questions_as_text(title, qs_list):
    lines = [title, "=" * 50, ""]
    letters = ["A", "B", "C", "D"]
    for q in qs_list:
        meta = f" [{q['year']} | {q['topic']}]" if (q.get("year") or q.get("topic")) else ""
        lines.append(f"Q{q['q_no']}.{meta} {q['question']}")
        for idx, opt in enumerate(q["options"]):
            lines.append(f"   {letters[idx]}) {opt}")
        lines.append(f"   Answer: {q['ans']} | {q['explanation']}")
        lines.append("")
    return "\n".join(lines)


def create_pdf_bytes(title, content_text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    clean_text = content_text.replace("**", "").replace("###", "").replace("##", "").replace("#", "")
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, title.encode("latin-1", "replace").decode("latin-1"), new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(4)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, clean_text.encode("latin-1", "replace").decode("latin-1"))
    return bytes(pdf.output())


def render_quiz_widget(qs_list, p_title, state_prefix, neg_mark=0.0):
    letters = ["A", "B", "C", "D"]
    answered_count = 0
    correct_count = 0
    wrong_count = 0

    for q in qs_list:
        q_no = q["q_no"]
        meta_parts = [p for p in [q.get("year"), q.get("topic")] if p]
        meta_badge = f" `{' | '.join(meta_parts)}`" if meta_parts else ""
        st.markdown(f"**Q{q_no}.** {q['question']}{meta_badge}")

        labels = [f"{letters[i]}. {q['options'][i]}" for i in range(4)]
        choice = st.radio(
            label=f"Q{q_no}",
            options=labels,
            index=None,
            key=f"{state_prefix}_q_{q_no}",
            label_visibility="collapsed"
        )

        if choice is not None:
            answered_count += 1
            chosen_letter = choice[0]
            if chosen_letter == q["ans"]:
                correct_count += 1
                st.success(f"✅ சரியான பதில்! ({q['ans']}) — {q['explanation']}")
            else:
                wrong_count += 1
                st.error(f"❌ தவறான பதில்! சரியான விடை: **{q['ans']}** — {q['explanation']}")
        st.divider()

    total_qs = len(qs_list)
    raw_score = correct_count - (wrong_count * neg_mark)
    accuracy = (correct_count / answered_count * 100) if answered_count > 0 else 0.0
    overall_pct = (max(raw_score, 0.0) / total_qs * 100) if total_qs > 0 else 0.0

    st.subheader(f"📊 மதிப்பெண் சுருக்கம் — {p_title}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("பதிலளித்தவை", f"{answered_count} / {total_qs}")
    c2.metric("சரி / தவறு", f"{correct_count} / {wrong_count}")
    c3.metric("மதிப்பெண்", f"{raw_score:.2f} / {total_qs}")
    c4.metric("சதவீதம் (%)", f"{overall_pct:.1f}%", delta=f"Accuracy: {accuracy:.1f}%")

    if st.button("🔄 இந்தத் தேர்வை மீண்டும் தொடங்கு (Reset Quiz)", key=f"{state_prefix}_reset"):
        for q in qs_list:
            st.session_state.pop(f"{state_prefix}_q_{q['q_no']}", None)
        st.rerun()


tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📜 2015–2026 Official Papers",
    "⏱️ PYQ Mock Test (2015–2026)",
    "🔮 மாடல் & 2026+ கணிப்பு",
    "📚 Topic-Wise Notes & Qs",
    "➗ Maths & Aptitude",
    "🧠 Reasoning",
    "📰 Current Affairs (2026+)"
])

with tab1:
    st.subheader("📜 2015 – 2026 Official Question Papers (Instant Answer Quiz + % Score)")
    st.info(
        "Official வினாத்தாள் தரத்தில் **Repeat ஆகாத தனித்துவமான கேள்விகள்** உருவாக்கப்படும். "
        "Option-ஐ கிளிக் செய்த உடனேயே **சரி / தவறு & விளக்கம்** தெரியும்; இறுதியில் **மதிப்பெண் & சதவீதம் (%)** காட்டப்படும்."
    )

    col_p1, col_p2, col_p3 = st.columns(3)
    with col_p1:
        paper_year = st.selectbox("📅 வினாத்தாள் வருடம் (Year):", [str(y) for y in range(2026, 2014, -1)])
    with col_p2:
        paper_shift = st.text_input(
            "📝 குறிப்பிட்ட தேர்வு / Shift (Optional):",
            placeholder="உதா: Group 4, CGL Tier 1, NTPC CBT 1"
        )
    with col_p3:
        paper_q_count = st.selectbox("🔢 மொத்த கேள்விகள் (Questions):", [25, 50, 100, 200], index=0)

    use_uploaded_pdf = st.checkbox(
        "📄 Sidebar-ல் அப்லோட் செய்த ஒரிஜினல் PDF வினாத்தாளிலிருந்து கேள்விகளை எடு",
        value=False
    )

    if st.button(f"🚀 {paper_year} Official வினாத்தாள் & Instant Quiz உருவாக்கு ({paper_q_count} Qs)", use_container_width=True):
        if not api_key:
            st.error("⚠️ Sidebar-ல் உங்களது Gemini API Key-ஐ உள்ளிடவும்!")
        else:
            pdf_text = get_pdf_text(uploaded_files) if use_uploaded_pdf else ""
            if use_uploaded_pdf and not pdf_text.strip():
                st.error("⚠️ Sidebar-ல் PDF எதுவும் அப்லோட் செய்யப்படவில்லை!")
            else:
                all_questions = []
                seen_questions = set()
                batch_size = 25
                batches = paper_q_count // batch_size
                progress_bar = st.progress(0)
                status_text = st.empty()

                if paper_shift.strip() and paper_shift.strip().lower() not in target_exam.lower():
                    exam_label = f"{target_exam} - {paper_shift.strip()}"
                else:
                    exam_label = target_exam

                subject_focus_list = [
                    "Indian Polity, Constitution & Current Affairs",
