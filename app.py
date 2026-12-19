import time
import json
import re
import datetime
import streamlit as st
from google import genai
from pypdf import PdfReader

st.set_page_config(page_title="TNPSC Quiz Mock Hub", page_icon="🎯", layout="wide")
st.title("🎯 TNPSC Exam AI Predictor & PYQ Quiz Mock Hub")
st.caption("Group 1, 2, 2A, 4, VAO & Technical Posts — 2015–2026 Instant Answer Quiz & % Score")

TNPSC_EXAMS = (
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
)

TNPSC_UNITS = (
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
)

with st.sidebar:
    st.header("⚙️ TNPSC அமைப்புகள்")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_choice = st.selectbox("📚 TNPSC தேர்வு:", TNPSC_EXAMS)
    custom_post = st.text_input(
        "🔍 வேறு TNPSC பதவி (Optional):",
        placeholder="உதா: Group 3, Group 5A, Librarian...",
    )
    lang = st.radio(
        "🌐 மொழி (Language):",
        ("தமிழ் (Tamil)", "ஆங்கிலம் (English)"),
        horizontal=True,
    )
    st.divider()
    uploaded_files = st.file_uploader(
        "📄 TNPSC Official PDF வினாத்தாள் (Optional)",
        type="pdf",
        accept_multiple_files=True,
    )

target_exam = custom_post.strip() if custom_post.strip() else exam_choice
current_year = datetime.date.today().year


def get_pdf_text(files):
    chunks = list()
    if files:
        for pdf in files:
            try:
                reader = PdfReader(pdf)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        chunks.append(extracted)
            except Exception as err:
                st.warning(f"PDF பிழை: {err}")
    return "\n".join(chunks)


def extract_json_array(raw_text):
    fence = chr(96) * 3
    cleaned = raw_text.strip()
    cleaned = re.sub(rf"^{fence}(?:json)?\s*", "", cleaned)
    cleaned = re.sub(rf"\s*{fence}$", "", cleaned)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, list) else list()
    except json.JSONDecodeError:
        start_pos = cleaned.find("[")
        end_pos = cleaned.rfind("]")
        if start_pos != -1 and end_pos > start_pos:
            return json.loads(cleaned[start_pos : end_pos + 1])
        raise ValueError("AI-இலிருந்து சரியான JSON வடிவம் வரவில்லை. மீண்டும் முயற்சிக்கவும்.")


def generate_smart(key, prompt):
    client = genai.Client(api_key=key)
    models_to_try = ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite")
    last_error = None
    for model_name in models_to_try:
        for _ in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json"},
                )
                return response.text
            except Exception as err:
                last_error = err
                err_txt = str(err)
                if "503" in err_txt or "UNAVAILABLE" in err_txt or "429" in err_txt:
                    time.sleep(2)
                    continue
                break
    raise last_error


def normalize_questions(items, seen_set, start_index):
    valid = list()
    letters = ("A", "B", "C", "D")
    for item in items:
        if not isinstance(item, dict):
            continue
        q_clean = str(item.get("question", "")).strip()
        options = item.get("options", list())
        if not q_clean or len(options) != 4:
            continue
        if q_clean.lower() in seen_set:
            continue
        raw_ans = str(item.get("ans", "A")).strip().upper()
        first_char = raw_ans[:1]
        ans_letter = first_char if first_char in letters else "A"
        seen_set.add(q_clean.lower())
        valid.append(
            {
                "q_no": start_index + len(valid),
                "year": str(item.get("year", "")),
                "topic": str(item.get("topic", "")),
                "question": q_clean,
                "options": tuple(str(opt).strip() for opt in options),
                "ans": ans_letter,
                "explanation": str(item.get("explanation", "")).strip(),
            }
        )
    return valid


def format_questions_as_text(title, qs_list):
    lines = list((title, "=" * 50, ""))
    letters = ("A", "B", "C", "D")
    for q in qs_list:
        yr = q.get("year", "")
        tp = q.get("topic", "")
        meta = f" ({yr} | {tp})" if (yr or tp) else ""
        lines.append(f"Q{q.get('q_no')}.{meta} {q.get('question')}")
        for letter, opt in zip(letters, q.get("options", ())):
            lines.append(f"   {letter}) {opt}")
        lines.append(f"   Answer: {q.get('ans')} | {q.get('explanation')}")
        lines.append("")
    return "\n".join(lines)


def build_prompt(exam_name, year_info, unit_name, count, language, avoid_text, start_no, pdf_chunk=""):
    if pdf_chunk:
        source_line = (
            f"கீழே உள்ள TNPSC Official PDF உரையிலிருந்து வரிசை எண் {start_no} முதல் "
            f"{count} அசல் கேள்விகளை அப்படியே எடு:\n{pdf_chunk}"
        )
    else:
        source_line = (
            f"TNPSC ({exam_name}) {year_info} வினாத்தாள் தரத்தில் '{unit_name}' பகுதியில் இருந்து "
            f"{count} முற்றிலும் புதிய, repeat ஆகாத Multiple Choice கேள்விகளை உருவாக்கு. "
            f"தவிர்க்க வேண்டிய கேள்விகள்: {avoid_text}"
        )
    example_obj = {
        "q_no": start_no,
        "year": str(year_info),
        "topic": str(unit_name),
        "question": "கேள்வி?",
        "options": list(("Option A", "Option B", "Option C", "Option D")),
        "ans": "A",
        "explanation": "1-2 வரி விளக்கம்",
    }
    schema = json.dumps(list((example_obj,)), ensure_ascii=False)
    return (
        f"நீ TNPSC போட்டித் தேர்வு வினாத்தாள் ஆய்வாளர். மொழி: {language}.\n"
        f"{source_line}\n"
        f"கண்டிப்பாக கீழ்க்கண்ட JSON Array வடிவத்தில் மட்டுமே கொடு:\n{schema}"
    )


def generate_quiz(key, exam_name, year_info, unit_tuple, total_count, language, pdf_text=""):
    all_questions = list()
    seen_questions = set()
    remaining = total_count
    batch_idx = 0
    progress_bar = st.progress(0)
    status_box = st.empty()

    while remaining > 0:
        chunk_size = min(25, remaining)
        start_no = len(all_questions) + 1
        focus_unit = unit_tuple[batch_idx % len(unit_tuple)]
        status_box.info(
            f"⏳ {exam_name} ({year_info}) — கேள்விகள் {start_no} முதல் "
            f"{start_no + chunk_size - 1} வரை ({focus_unit}) தயாராகின்றன..."
        )
        avoid_txt = ", ".join(tuple(seen_questions)[-15:]) if seen_questions else "None"
        pdf_chunk = pdf_text[batch_idx * 12000 : (batch_idx + 1) * 15000] if pdf_text else ""
        prompt = build_prompt(
            exam_name,
            year_info,
            focus_unit,
            chunk_size,
            language,
            avoid_txt,
            start_no,
            pdf_chunk=pdf_chunk,
        )
        raw_res = generate_smart(key, prompt)
        parsed = extract_json_array(raw_res)
        added = normalize_questions(parsed, seen_questions, start_no)
        if not added:
            break
        all_questions.extend(added)
        remaining = total_count - len(all_questions)
        batch_idx += 1
        progress_bar.progress(min(len(all_questions) / total_count, 1.0))
        if remaining > 0:
            time.sleep(1)

    status_box.success(f"✅ {len(all_questions)} TNPSC Quiz கேள்விகள் தயார்!")
    return all_questions


def render_quiz(qs_list, title, prefix):
    letters = ("A", "B", "C", "D")
    answered = 0
    correct = 0
    wrong = 0

    for q in qs_list:
        q_no = q.get("q_no")
        yr = q.get("year", "")
        tp = q.get("topic", "")
        meta = f" ({yr} | {tp})" if (yr or tp) else ""
        st.markdown(f"**Q{q_no}.** {q.get('question')}{meta}")

        labels = tuple(f"{lt}. {opt}" for lt, opt in zip(letters, q.get("options", ())))
        choice = st.radio(
            label=f"Q{q_no}",
            options=labels,
            index=None,
            key=f"{prefix}_q_{q_no}",
            label_visibility="collapsed",
        )
        if choice is not None:
            answered += 1
            if choice[:1] == q.get("ans"):
                correct += 1
                st.success(f"✅ சரியான பதில்! ({q.get('ans')}) — {q.get('explanation')}")
            else:
                wrong += 1
                st.error(f"❌ தவறான பதில்! சரியான விடை: **{q.get('ans')}** — {q.get('explanation')}")
        st.divider()

    total_qs = len(qs_list)
    accuracy = (correct / answered * 100) if answered > 0 else 0.0
    overall_pct = (correct / total_qs * 100) if total_qs > 0 else 0.0

    st.subheader(f"📊 TNPSC மதிப்பெண் சுருக்கம் — {title}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("பதிலளித்தவை", f"{answered} / {total_qs}")
    c2.metric("சரி / தவறு", f"{correct} / {wrong}")
    c3.metric("மதிப்பெண் (No Neg)", f"{correct} / {total_qs}")
    c4.metric("சதவீதம் (%)", f"{overall_pct:.1f}%", delta=f"Accuracy: {accuracy:.1f}%")

    if st.button("🔄 இந்த Quiz-ஐ மீண்டும் தொடங்கு (Reset)", key=f"{prefix}_reset"):
        for q in qs_list:
