import io
import json
import re
import time
import urllib.request
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from pypdf import PdfReader

st.set_page_config(page_title="TNPSC Group 1, 2, 2A & 4 Official Hub", page_icon="🎯", layout="wide")
st.title("🎯 TNPSC Group 1, 2, 2A & 4 — Official Papers & Quiz Mock Hub")
st.caption("அனைத்து முக்கியப் பாடங்கள் • Official Question Papers • உடனடி சரி/தவறு • இறுதியில் மதிப்பெண் & %")

TARGET_EXAMS = (
    "TNPSC Group 1 (Prelims)",
    "TNPSC Group 2 (Prelims)",
    "TNPSC Group 2A (Prelims)",
    "TNPSC Group 4 & VAO",
    "Group 1, 2, 2A & 4 Combined Mock",
)

IMPORTANT_LESSONS = (
    "All Important Lessons (Full Mock)",
    "Unit 1: General Science (Physics, Chemistry, Biology)",
    "Unit 2: Current Events & TN Govt Schemes",
    "Unit 3: Geography of India & Tamil Nadu",
    "Unit 4: History and Culture of India (Indus, Guptas, Mughals, Marathas)",
    "Unit 5: Indian Polity (Constitution, Parliament, Panchayat Raj)",
    "Unit 6: Indian Economy (Five Year Plans, RBI, GST, TN Economy)",
    "Unit 7: Indian National Movement (1857–1947, TN Freedom Fighters)",
    "Unit 8: Tamil Society, Thirukkural, Sangam Literature & Social Movements",
    "Unit 9: Development Administration in Tamil Nadu (HDI, Reservation, Welfare)",
    "Unit 10: Aptitude & Mental Ability (LCM/HCF, %, SI/CI, Ratio, Time & Work)",
    "General Tamil (பொதுத் தமிழ் — இலக்கணம், இலக்கியம், தமிழ் அறிஞர்கள்)",
    "General English (Grammar, Literature, Authors)",
)

OFFICIAL_PAGES = (
    ("TNPSC Objective Papers & Answer Keys", "https://tnpsc.gov.in"),
    ("TNPSC Tamil Answer Keys & Papers", "https://tnpsc.gov.in"),
    ("TNPSC Previous Year Question Papers Archive", "https://tnpsc.gov.in"),
    ("TNPSC Descriptive Papers (Mains)", "https://tnpsc.gov.in"),
    ("TNPSC Group 4 Official Model Paper PDF", "https://tnpsc.gov.in"),
)

with st.sidebar:
    st.header("⚙️ TNPSC அமைப்புகள்")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_name = st.selectbox("📚 தேர்வு:", TARGET_EXAMS)
    lang = st.radio("🌐 மொழி:", ("தமிழ் (Tamil)", "ஆங்கிலம் (English)"), horizontal=True)
    uploaded_pdfs = st.file_uploader(
        "📄 Official Question Paper PDF (Optional):",
        type="pdf",
        accept_multiple_files=True,
    )

def extract_pdf_bytes(raw_bytes):
    texts = []
    reader = PdfReader(io.BytesIO(raw_bytes))
    for page in reader.pages:
        content = page.extract_text()
        if content:
            texts.append(content)
    return "\n".join(texts)

def read_uploaded_pdfs(files):
    parts = []
    for pdf in files or ():
        try:
            parts.append(extract_pdf_bytes(pdf.getvalue()))
        except Exception as err:
            st.warning(f"PDF வாசிப்புப் பிழை: {err}")
    return "\n".join(parts)

def fetch_official_pdf(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return extract_pdf_bytes(resp.read())

def parse_json_list(text):
    raw = text.strip()
    start = raw.find("[")
    end = raw.rfind("]")
    if start == -1 or end <= start:
        raise ValueError("சரியான JSON வரவில்லை. மீண்டும் முயற்சிக்கவும்.")
    cleaned = re.sub(r",\s*([\]}])", r"\1", raw[start : end + 1])
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        items = []
        for match in re.finditer(r"\{[^{}]*\}", cleaned, re.DOTALL):
            try:
                fixed = re.sub(r",\s*\}", "}", match.group(0))
                items.append(json.loads(fixed))
            except Exception:
                continue
        if items:
            return items
        raise ValueError("சரியான JSON வரவில்லை. மீண்டும் முயற்சிக்கவும்.")

def call_gemini(key, prompt):
    client = genai.Client(api_key=key)
    skip = ("image", "audio", "tts", "embedding", "live", "veo", "imagen", "whisper", "robotics")
    found = []
    try:
        for model in client.models.list():
            name = str(getattr(model, "name", "")).replace("models/", "")
            acts = tuple(getattr(model, "supported_actions", ()) or ())
            is_text = name.startswith("gemini") and not any(w in name.lower() for w in skip)
            if is_text and (not acts or "generateContent" in acts):
                found.append(name)
    except Exception:
        pass
    preferred = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.0-flash", "gemini-2.5-flash")
    candidates = [m for m in preferred if not found or m in found]
    for m in found:
        if m not in candidates:
            candidates.append(m)
    errors = []
    for model_name in candidates:
        for attempt in range(2):
            try:
                res = client.models.generate_content(model=model_name, contents=prompt)
                if res and getattr(res, "text", None):
                    return res.text
            except Exception as err:
                msg = str(err)
                errors.append(f"{model_name}: {msg[:140]}")
                if ("503" in msg or "429" in msg) and attempt == 0:
                    time.sleep(2)
                    continue
                break
    raise RuntimeError(f"Models: {found[:10]} | Errors: {errors[:3]}")

def generate_questions(key, exam, year_txt, lessons, count, language, source_text=""):
    questions = []
    seen = set()
    remaining = count
    batch = 0
    bar = st.progress(0)
    status = st.empty()
    while remaining > 0:
        take = min(25, remaining)
        start_no = len(questions) + 1
        lesson = lessons[batch % len(lessons)]
        status.info(f"⏳ {exam} ({year_txt}) — கேள்விகள் {start_no}–{start_no + take - 1} ({lesson})...")
        avoid = ", ".join(list(seen)[-12:]) if seen else "None"
        excerpt = source_text[batch * 12000 : (batch + 1) * 15000] if source_text else ""
        instruction = (
            f"கீழே உள்ள TNPSC Official வினாத்தாள் உரையிலிருந்து {take} அசல் MCQ கேள்விகளை எடு:\n{excerpt}"
            if excerpt
            else f"{exam} ({year_txt}) பாடத்திட்டத்தின் '{lesson}' பாடத்திலிருந்து மிக முக்கியமான, repeat ஆகாத {take} MCQ கேள்விகளை உருவாக்கு (தவிர்க்க: {avoid})."
        )
        sample = json.dumps(
            [
                {
                    "q_no": start_no,
                    "year": str(year_txt),
                    "lesson": lesson,
                    "question": "கேள்வி?",
                    "options": ["விடை A", "விடை B", "விடை C", "விடை D"],
                    "ans": "A",
                    "explanation": "1-2 வரி விளக்கம்",
                }
            ],
            ensure_ascii=False,
        )
        prompt = f"நீ TNPSC (Group 1, 2, 2A, 4) வினாத்தாள் நிபுணர். மொழி: {language}.\n{instruction}\nJSON Array மட்டும் கொடு (trailing comma வேண்டாம்):\n{sample}"
        raw = call_gemini(key, prompt)
        added = 0
        for item in parse_json_list(raw):
            if not isinstance(item, dict):
                continue
            q_text = str(item.get("question", "")).strip()
            opts = item.get("options", [])
            if not q_text or len(opts) != 4 or q_text.lower() in seen:
                continue
            seen.add(q_text.lower())
            ans = str(item.get("ans", "A")).strip().upper()[:1]
            questions.append(
                {
                    "q_no": len(questions) + 1,
                    "year": str(item.get("year", year_txt)),
                    "lesson": str(item.get("lesson", lesson)),
                    "question": q_text,
                    "options": [str(o).strip() for o in opts],
                    "ans": ans if ans in ("A", "B", "C", "D") else "A",
                    "explanation": str(item.get("explanation", "")).strip(),
                }
            )
            added += 1
        if added == 0:
            break
        remaining = count - len(questions)
        batch += 1
        bar.progress(min(len(questions) / count, 1.0))
    status.success(f"✅ {len(questions)} கேள்விகள் தயார்! Option-ஐத் தொட்ட உடனேயே சரி / தவறு தெரியும்.")
    return questions

def render_final_summary(qs, prefix, total, correct, wrong):
    pct = (correct / total * 100) if total else 0.0
    st.subheader("🏁 இறுதித் தேர்வு முடிவு (Final Score & Percentage)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("மொத்தக் கேள்விகள்", f"{total}")
    c2.metric("சரி (Right)", f"{correct}")
    c3.metric("தவறு (Wrong)", f"{wrong}")
    c4.metric("சதவீதம் (%)", f"{pct:.1f}%")
    if st.button("🔄 Quiz-ஐ மீண்டும் தொடங்கு (Reset)", key=f"{prefix}_reset"):
        for q in qs:
            st.session_state[f"{prefix}_q_{q['q_no']}"] = None
        st.rerun()

def render_instant_quiz(slot):
    qs = st.session_state.get(f"{slot}_qs")
    if not qs:
        return
    prefix = f"{slot}_{st.session_state.get(f'{slot}_run', 0)}"
    answered = 0
    correct = 0
    wrong = 0
    for q in qs:
        qn = q["q_no"]
        st.markdown(f"**Q{qn}.** {q['question']} ({q['year']} | {q['lesson']})")
        labels = [f"{lt}. {op}" for lt, op in zip(("A", "B", "C", "D"), q["options"])]
        pick = st.radio(f"Q{qn}", labels, index=None, key=f"{prefix}_q_{qn}", label_visibility="collapsed")
        if pick is not None:
            answered += 1
            is_ok = pick[:1] == q["ans"]
            correct += int(is_ok)
            wrong += int(not is_ok)
            if is_ok:
                st.success(f"✅ Right Answer! ({q['ans']}) — {q['explanation']}")
            if not is_ok:
                st.error(f"❌ Wrong Answer! சரியான விடை: **{q['ans']}** — {q['explanation']}")
        st.divider()
    total = len(qs)
