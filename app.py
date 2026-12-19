import time
import json
import re
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="TNPSC Exam AI Mock Hub", page_icon="🎯", layout="wide")
st.title("🎯 TNPSC Exam AI Predictor & PYQ Quiz Mock Hub")
st.caption("Group 1, 2, 2A, 4, VAO & Technical Posts - 2015–2026 Question Papers, Instant Answer Quiz & % Score")

TNPSC_EXAMS = [
    "TNPSC Group 4 & VAO",
    "TNPSC Group 2 & 2A (Prelims)",
    "TNPSC Group 2 & 2A (Mains)",
    "TNPSC Group 1 (Prelims)",
    "TNPSC Combined Technical Services (CTS)",
    "TNPSC Combined Engineering Services (CESE)",
    "TNPSC Agricultural Officer / Horticulture",
    "TNPSC Assistant Public Prosecutor (APP)",
    "TNPSC Jailor / Forest Apprentice",
    "All TNPSC Exams (Mixed PYQ)",
]

TNPSC_UNITS = [
    "All Units (Full TNPSC Mock)",
    "Unit 1: General Science",
    "Unit 2: Current Events",
    "Unit 3: Geography of India & Tamil Nadu",
    "Unit 4: History and Culture of India",
    "Unit 5: Indian Polity",
    "Unit 6: Indian Economy",
    "Unit 7: Indian National Movement",
    "Unit 8: History, Culture, Heritage & Socio-Political Movements in Tamil Nadu",
    "Unit 9: Development Administration in Tamil Nadu",
    "Unit 10: Aptitude & Mental Ability (Maths)",
    "General Tamil (பொதுத் தமிழ்)",
    "General English",
]

with st.sidebar:
    st.header("⚙️ TNPSC அமைப்புகள்")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_choice = st.selectbox("📚 TNPSC தேர்வு:", TNPSC_EXAMS)
    custom_post = st.text_input(
        "🔍 வேறு TNPSC பதவி (Optional):",
        placeholder="உதா: Group 3, Group 5A, Librarian...",
    )
    lang = st.radio("🌐 மொழி (Language):", ["தமிழ் (Tamil)", "ஆங்கிலம் (English)"], horizontal=True)
    st.divider()
    uploaded_files = st.file_uploader(
        "📄 TNPSC Official PDF வினாத்தாள் (Optional)",
        type="pdf",
        accept_multiple_files=True,
    )

target_exam = custom_post.strip() if custom_post.strip() else exam_choice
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
    fence = chr(96) * 3
    cleaned = raw_text.strip()
    cleaned = re.sub(rf"^{fence}(?:json)?\s*", "", cleaned)
    cleaned = re.sub(rf"\s*{fence}$", "", cleaned)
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
                    config=config,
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
        valid.append(
            {
                "q_no": start_index + len(valid),
                "year": str(item.get("year", "")),
                "topic": str(item.get("topic", "")),
                "question": q_clean,
                "options": [str(opt).strip() for opt in options],
                "ans": ans_letter,
                "explanation": str(item.get("explanation", "")).strip(),
            }
        )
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
    pdf.cell(
        0,
        10,
        title.encode("latin-1", "replace").decode("latin-1"),
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.ln(4)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, clean_text.encode("latin-1", "replace").decode("latin-1"))
    return bytes(pdf.output())


def render_quiz_widget(qs_list, p_title, state_prefix):
    letters = ["A", "B", "C", "D"]
    answered_count = 0
    correct_count = 0
    wrong_count = 0

    for q in qs_list:
        q_no = q["q_no"]
        meta_parts = [p for p in [q.get("year"), q.get("topic")] if p]
        meta_badge = f" ({' | '.join(meta_parts)})" if meta_parts else ""
        st.markdown(f"**Q{q_no}.** {q['question']}{meta_badge}")

        labels = [f"{letters[i]}. {q['options'][i]}" for i in range(4)]
        choice = st.radio(
            label=f"Q{q_no}",
            options=labels,
            index=None,
            key=f"{state_prefix}_q_{q_no}",
            label_visibility="collapsed",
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
    accuracy = (correct_count / answered_count * 100) if answered_count > 0 else 0.0
    overall_pct = (correct_count / total_qs * 100) if total_qs > 0 else 0.0

    st.subheader(f"📊 TNPSC மதிப்பெண் சுருக்கம் — {p_title}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("பதிலளித்தவை", f"{answered_count} / {total_qs}")
    c2.metric("சரி / தவறு", f"{correct_count} / {wrong_count}")
    c3.metric("மதிப்பெண் (No Neg)", f"{correct_count} / {total_qs}")
    c4.metric("சதவீதம் (%)", f"{overall_pct:.1f}%", delta=f"Accuracy: {accuracy:.1f}%")

    if st.button("🔄 இந்த Quiz-ஐ மீண்டும் தொடங்கு (Reset)", key=f"{state_prefix}_reset"):
        for q in qs_list:
            st.session_state.pop(f"{state_prefix}_q_{q['q_no']}", None)
        st.rerun()


def build_quiz_prompt(exam_name, year_info, unit_name, count, language, avoid_text, start_no, pdf_chunk=""):
    if pdf_chunk:
        source_line = (
            f"கீழே உள்ள TNPSC Official PDF உரையிலிருந்து வரிசை எண் {start_no} முதல் "
            f"{count} அசல் கேள்விகளை அப்படியே எடு:\n{pdf_chunk}"
        )
    else:
        source_line = (
            f"TNPSC ({exam_name}) {year_info} வினாத்தாள் தரத்தில் '{unit_name}' பகுதியில் இருந்து "
            f"{count} முற்றிலும் புதிய, repeat ஆகாத Multiple Choice கேள்விகளை உருவாக்கு. "
            f"ஏற்கனவே கேட்ட கேள்விகள் (தவிர்க்கவும்): [{avoid_text}]"
        )
    schema = (
        '[{"q_no": '
        + str(start_no)
        + ', "year": "'
        + str(year_info)
        + '", "topic": "'
        + str(unit_name)
        + '", "question": "கேள்வி?", '
        '"options": ["Option A", "Option B", "Option C", "Option D"], '
        '"ans": "A", "explanation": "1-2 வரி விளக்கம்"}]'
    )
    return (
        f"நீ TNPSC போட்டித் தேர்வு வினாத்தாள் ஆய்வாளர். மொழி: {language}.\n"
        f"{source_line}\n"
        f"கண்டிப்பாக கீழ்க்கண்ட JSON Array வடிவத்தில் மட்டுமே கொடு:\n{schema}"
    )


def generate_quiz_batches(key, exam_name, year_info, unit_list, total_count, language, pdf_text=""):
    all_questions = []
    seen_questions = set()
    remaining = total_count
    batch_idx = 0
    progress_bar = st.progress(0)
    status_text = st.empty()

    while remaining > 0:
        chunk_size = min(25, remaining)
        start_no = len(all_questions) + 1
        focus_unit = unit_list[batch_idx % len(unit_list)]
        status_text.info
