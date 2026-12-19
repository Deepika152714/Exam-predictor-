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
    for pdf in files or ():
        try:
            for page in PdfReader(pdf).pages:
                txt = page.extract_text()
                if txt:
                    chunks.append(txt)
        except Exception as err:
            st.warning(f"PDF பிழை: {err}")
    return "\n".join(chunks)


def extract_json_array(raw_text):
    fence = chr(96) * 3
    cleaned = re.sub(rf"^{fence}(?:json)?\s*|\s*{fence}$", "", raw_text.strip())
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, list) else list()
    except json.JSONDecodeError:
        s_pos = cleaned.find("[")
        e_pos = cleaned.rfind("]")
        if s_pos != -1 and e_pos > s_pos:
            return json.loads(cleaned[s_pos : e_pos + 1])
        raise ValueError("AI-இலிருந்து சரியான JSON வடிவம் வரவில்லை. மீண்டும் முயற்சிக்கவும்.")


def generate_smart(key, prompt):
    client = genai.Client(api_key=key)
    skip_words = (
        "image",
        "audio",
        "tts",
        "embedding",
        "live",
        "veo",
        "imagen",
        "whisper",
        "robotics",
        "computer-use",
    )
    discovered = list()
    try:
        for m in client.models.list():
            name = str(getattr(m, "name", "")).replace("models/", "")
            actions = tuple(getattr(m, "supported_actions", ()) or ())
            if (
                name.startswith("gemini")
                and not any(w in name.lower() for w in skip_words)
                and (not actions or "generateContent" in actions)
            ):
                discovered.append(name)
    except Exception as list_err:
        st.warning(f"Model பட்டியல் எடுப்பதில் சிக்கல்: {list_err}")

    preferred = (
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-3.0-flash",
        "gemini-2.5-flash",
        "gemini-2.0-flash",
    )
    candidates = [m for m in preferred if (not discovered or m in discovered)]
    for m in discovered:
        if "flash" in m and m not in candidates:
            candidates.append(m)
    for m in discovered:
        if m not in candidates:
            candidates.append(m)

    errors = list()
    for model_name in candidates:
        for attempt in range(2):
            try:
                res = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if res and getattr(res, "text", None):
                    return res.text
            except Exception as err:
                msg = str(err)
                errors.append(f"{model_name}: {msg[:180]}")
                if any(code in msg for code in ("503", "UNAVAILABLE", "429")) and attempt == 0:
                    time.sleep(2)
                    continue
                break

    available_txt = (
        ", ".join(discovered[:15])
        if discovered
        else "எதுவும் கிடைக்கவில்லை (API Key-ஐ சரிபார்க்கவும்)"
    )
    detail_txt = " | ".join(errors[:4]) if errors else "பதில் காலியாக வந்தது"
    raise RuntimeError(f"கிடைக்கும் மாடல்கள்: [{available_txt}] — பிழை: {detail_txt}")


def normalize_questions(items, seen_set, start_index):
    valid = list()
    letters = ("A", "B", "C", "D")
    for item in items:
        if not isinstance(item, dict):
            continue
        q_clean = str(item.get("question", "")).strip()
        opts = item.get("options", ())
        if not q_clean or len(opts) != 4 or q_clean.lower() in seen_set:
            continue
        first = str(item.get("ans", "A")).strip().upper()[:1]
        seen_set.add(q_clean.lower())
        valid.append({
            "q_no": start_index + len(valid),
            "year": str(item.get("year", "")),
            "topic": str(item.get("topic", "")),
            "question": q_clean,
            "options": tuple(str(o).strip() for o in opts),
            "ans": first if first in letters else "A",
            "explanation": str(item.get("explanation", "")).strip(),
        })
    return valid


def format_questions_as_text(title, qs_list):
    lines = [title, "=" * 50, ""]
    for q in qs_list:
        meta = f" ({q['year']} | {q['topic']})" if (q["year"] or q["topic"]) else ""
        lines.append(f"Q{q['q_no']}.{meta} {q['question']}")
        for lt, opt in zip(("A", "B", "C", "D"), q["options"]):
            lines.append(f"   {lt}) {opt}")
        lines.append(f"   Answer: {q['ans']} | {q['explanation']}\n")
    return "\n".join(lines)


def generate_quiz(key, exam_name, year_info, unit_tuple, total_count, language, pdf_text=""):
    all_qs = list()
    seen = set()
    rem = total_count
    b_idx = 0
    bar = st.progress(0)
    box = st.empty()
    while rem > 0:
        chunk = min(25, rem)
        start_no = len(all_qs) + 1
        unit = unit_tuple[b_idx % len(unit_tuple)]
        box.info(
            f"⏳ {exam_name} ({year_info}) — கேள்விகள் {start_no}–{start_no + chunk - 1} ({unit})..."
        )
        avoid = ", ".join(tuple(seen)[-15:]) if seen else "None"
        pdf_part = pdf_text[b_idx * 12000 : (b_idx + 1) * 15000] if pdf_text else ""
        src = (
            f"TNPSC Official PDF உரையிலிருந்து வரிசை {start_no} முதல் {chunk} அசல் கேள்விகளை எடு:\n{pdf_part}"
            if pdf_part
            else f"TNPSC ({exam_name}) {year_info} தரத்தில் '{unit}' பகுதியில் {chunk} புதிய MCQ கேள்விகள் (தவிர்க்க: {avoid})."
        )
        schema = json.dumps(
            [{
                "q_no": start_no,
                "year": str(year_info),
                "topic": str(unit),
                "question": "கேள்வி?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "ans": "A",
                "explanation": "1-2 வரி விளக்கம்",
            }],
            ensure_ascii=False,
        )
        prompt = f"நீ TNPSC வினாத்தாள் ஆய்வாளர். மொழி: {language}.\n{src}\nJSON Array மட்டும் கொடு:\n{schema}"
        added = normalize_questions(
            extract_json_array(generate_smart(key, prompt)),
            seen,
            start_no,
        )
        if not added:
            break
        all_qs.extend(added)
        rem = total_count - len(all_qs)
        b_idx += 1
        bar.progress(min(len(all_qs) / total_count, 1.0))
        if rem > 0:
            time.sleep(1)
    box.success(f"✅ {len(all_qs)} TNPSC Quiz கேள்விகள் தயார்!")
    return all_qs


def render_quiz(qs_list, title, prefix):
    answered = 0
    correct = 0
    wrong = 0
    for q in qs_list:
        q_no = q["q_no"]
        meta = f" ({q['year']} | {q['topic']})" if (q["year"] or q["topic"]) else ""
        st.markdown(f"**Q{q_no}.** {q['question']}{meta}")
        labels = tuple(f"{lt}. {opt}" for lt, opt in zip(("A", "B", "C", "D"), q["options"]))
        choice = st.radio(
            f"Q{q_no}",
            labels,
            index=None,
            key=f"{prefix}_q_{q_no}",
            label_visibility="collapsed",
        )
        if choice is not None:
            answered += 1
            if choice[:1] == q["ans"]:
                correct += 1
                st.success(f"✅ சரி! ({q['ans']}) — {q['explanation']}")
            else:
                wrong += 1
                st.error(f"❌ தவறு! சரியான விடை: **{q['ans']}** — {q['explanation']}")
        st.divider()
    total = len(qs_list)
    acc = (correct / answered * 100) if answered else 0.0
    pct = (correct / total * 100) if total else 0.0
    st.subheader(f"📊 மதிப்பெண் சுருக்கம் — {title}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("பதிலளித்தவை", f"{answered} / {total}")
    c2.metric("சரி / தவறு", f"{correct} / {wrong}")
    c3.metric("மதிப்பெண் (No Neg)", f"{correct} / {total}")
    c4.metric("சதவீதம் (%)", f"{pct:.1f}%", delta=f"Accuracy: {acc:.1f}%")
    if st.button("🔄 மீண்டும் தொடங்கு (Reset)", key=f"{prefix}_reset"):
        for q in qs_list:
            st.session_state[f"{prefix}_q_{q['q_no']}"] = None
