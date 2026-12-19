import io
import json
import re
import time
import urllib.request
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from pypdf import PdfReader

st.set_page_config(page_title="TNPSC Quiz Hub", page_icon="🎯", layout="wide")
st.title("🎯 TNPSC Group 1, 2, 2A & 4 — Quiz & Official Papers Hub")
st.caption("முக்கியப் பாடங்கள் • Mock Quiz • Official Papers • உடனடி சரி/தவறு • இறுதியில் மதிப்பெண் & %")

EXAMS = (
    "TNPSC Group 1",
    "TNPSC Group 2",
    "TNPSC Group 2A",
    "TNPSC Group 4",
    "Group 1, 2, 2A & 4 Combined",
)

LESSONS = (
    "All Important Lessons",
    "Unit 1: General Science",
    "Unit 2: Current Events & TN Schemes",
    "Unit 3: Geography of India & Tamil Nadu",
    "Unit 4: History and Culture of India",
    "Unit 5: Indian Polity",
    "Unit 6: Indian Economy",
    "Unit 7: Indian National Movement",
    "Unit 8: Tamil Society, Thirukkural & Movements",
    "Unit 9: Development Administration in Tamil Nadu",
    "Unit 10: Aptitude & Mental Ability (Maths)",
    "General Tamil (பொதுத் தமிழ்)",
    "General English",
)

OFFICIAL_LINKS = (
    ("TNPSC Answer Keys & Objective Papers", "https://tnpsc.gov.in"),
    ("TNPSC Tamil Answer Keys", "https://tnpsc.gov.in"),
    ("TNPSC Previous Question Papers", "https://tnpsc.gov.in"),
    ("TNPSC Group 4 Official Model PDF", "https://tnpsc.gov.in"),
)

with st.sidebar:
    st.header("⚙️ TNPSC அமைப்புகள்")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_name = st.selectbox("📚 தேர்வு:", EXAMS)
    lang = st.radio("🌐 மொழி:", ("தமிழ் (Tamil)", "ஆங்கிலம் (English)"), horizontal=True)
    pdf_files = st.file_uploader("📄 Official PDF (Optional):", type="pdf", accept_multiple_files=True)


def pdf_bytes_to_text(raw):
    reader = PdfReader(io.BytesIO(raw))
    pages = [p.extract_text() or "" for p in reader.pages]
    return "\n".join(pages)


def read_uploaded(files):
    out = []
    for f in files or ():
        try:
            out.append(pdf_bytes_to_text(f.getvalue()))
        except Exception as err:
            st.warning(f"PDF பிழை: {err}")
    return "\n".join(out)


def parse_questions_json(text):
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end <= start:
        raise ValueError("JSON கிடைக்கவில்லை. மீண்டும் முயற்சிக்கவும்.")
    clean = re.sub(r",\s*([\]}])", r"\1", text[start : end + 1])
    try:
        data = json.loads(clean)
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        found = []
        for match in re.finditer(r"\{[^{}]*\}", clean, re.DOTALL):
            try:
                fixed = re.sub(r",\s*\}", "}", match.group(0))
                found.append(json.loads(fixed))
            except Exception:
                continue
        if found:
            return found
        raise ValueError("JSON வடிவம் சரியில்லை. மீண்டும் முயற்சிக்கவும்.")


def ask_gemini(key, prompt):
    client = genai.Client(api_key=key)
    skip = ("image", "audio", "tts", "embedding", "live", "veo", "imagen", "whisper", "robotics")
    available = []
    try:
        for m in client.models.list():
            name = str(getattr(m, "name", "")).replace("models/", "")
            acts = tuple(getattr(m, "supported_actions", ()) or ())
            if name.startswith("gemini") and not any(w in name.lower() for w in skip):
                if not acts or "generateContent" in acts:
                    available.append(name)
    except Exception:
        pass
    first = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.0-flash", "gemini-2.5-flash")
    models = [m for m in first if not available or m in available]
    models.extend(m for m in available if m not in models)
    last_err = None
    for model_name in models:
        try:
            res = client.models.generate_content(model=model_name, contents=prompt)
            if res and getattr(res, "text", None):
                return res.text
        except Exception as err:
            last_err = err
    raise RuntimeError(f"Gemini பிழை: {last_err}")


def create_quiz(key, exam, year_label, lesson_list, count, language, source_txt=""):
    items = []
    seen = set()
    batch = 0
    bar = st.progress(0)
    status = st.empty()
    while len(items) < count:
        need = min(25, count - len(items))
        lesson = lesson_list[batch % len(lesson_list)]
        status.info(f"⏳ {exam} ({year_label}) — {len(items) + 1} முதல் {len(items) + need} வரை ({lesson})...")
        part = source_txt[batch * 12000 : (batch + 1) * 15000] if source_txt else ""
        if part:
            task = f"கீழே உள்ள TNPSC Official PDF உரையிலிருந்து {need} அசல் MCQ கேள்விகளை எடு:\n{part}"
        else:
            task = f"{exam} ({year_label}) '{lesson}' பாடத்திலிருந்து மிக முக்கியமான {need} புதிய MCQ கேள்விகளை உருவாக்கு."
        sample = '[{"q":"கேள்வி?","options":["A","B","C","D"],"ans":"A","exp":"1 வரி விளக்கம்"}]'
        prompt = f"நீ TNPSC நிபுணர். மொழி: {language}. {task} JSON Array மட்டும் கொடு (trailing comma வேண்டாம்): {sample}"
        raw = ask_gemini(key, prompt)
        added = 0
        for row in parse_questions_json(raw):
            if not isinstance(row, dict):
                continue
            q_txt = str(row.get("q", row.get("question", ""))).strip()
            opts = row.get("options", [])
            if not q_txt or len(opts) != 4 or q_txt.lower() in seen:
                continue
            seen.add(q_txt.lower())
            ans = str(row.get("ans", "A")).strip().upper()[:1]
            items.append(
                {
                    "no": len(items) + 1,
                    "lesson": lesson,
                    "q": q_txt,
                    "options": [str(o).strip() for o in opts],
                    "ans": ans if ans in ("A", "B", "C", "D") else "A",
                    "exp": str(row.get("exp", row.get("explanation", ""))).strip(),
                }
            )
            added += 1
        if added == 0:
            break
        batch += 1
        bar.progress(min(len(items) / count, 1.0))
    status.success(f"✅ {len(items)} கேள்விகள் தயார்! Option-ஐத் தொட்ட உடனேயே Right / Wrong தெரியும்.")
    return items


def show_quiz(slot):
    qs = st.session_state.get(f"{slot}_qs")
    if not qs:
        return
    run_id = st.session_state.get(f"{slot}_id", 0)
    prefix = f"{slot}_{run_id}"
    answered = 0
    right = 0
    wrong = 0
    for item in qs:
        no = item["no"]
        st.markdown(f"**Q{no}.** {item['q']} ({item['lesson']})")
        choices = [f"{lt}. {op}" for lt, op in zip(("A", "B", "C", "D"), item["options"])]
        pick = st.radio(f"Q{no}", choices, index=None, key=f"{prefix}_q{no}", label_visibility="collapsed")
        if pick is not None:
            answered += 1
            if pick[:1] == item["ans"]:
                right += 1
                st.success(f"✅ Right Answer! ({item['ans']}) — {item['exp']}")
            else:
                wrong += 1
                st.error(f"❌ Wrong Answer! சரியான விடை: {item['ans']} — {item['exp']}")
        st.divider()
    total = len(qs)
    btn = st.button(f"📊 இறுதி மதிப்பெண் & சதவீதம் காட்டு ({answered}/{total})", key=f"{prefix}_end", use_container_width=True)
    if btn or (total > 0 and answered == total):
        pct = (right / total * 100) if total else 0.0
        st.subheader("🏁 இறுதி மதிப்பெண் & சதவீதம்")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("மொத்தம்", total)
        c2.metric("சரி (Right)", right)
        c3.metric("தவறு (Wrong)", wrong)
        c4.metric("சதவீதம் (%)", f"{pct:.1f}%")
        if st.button("🔄 மீண்டும் தொடங்கு", key=f"{prefix}_rst"):
            for item in qs:
                st.session_state[f"{prefix}_q{item['no']}"] = None
            st.rerun()


def run_slot(slot, exam, year_label, lesson_list, count, source_txt=""):
    if not api_key:
        st.error("⚠️ மேலே இடதுபுறம் >> ஐகானைத் தட்டி Gemini API Key-ஐ உள்ளிடவும்.")
        return
    try:
        st.session_state[f"{slot}_qs"] = create_quiz(api_key, exam, year_label, lesson_list, count, lang, source_txt)
        st.session_state[f"{slot}_id"] = int(time.time())
    except Exception as err:
        st.error(f"பிழை: {err}")


t_mock, t_lesson, t_official = st.tabs(("🎯 Mock Quiz", "📚 முக்கியப் பாடங்கள்", "🏛️ Official Papers"))

with t_mock:
    c1, c2 = st.columns(2)
    yr = c1.selectbox("📅 வருடம்:", [str(y) for y in range(2026, 2011, -1)])
    cnt = c2.selectbox("🔢 கேள்விகள்:", (10, 25, 50, 100), index=1, key="mock_n")
    use_pdf = st.checkbox("📄 அப்லோட் செய்த Official PDF-இலிருந்து கேள்விகளை எடு")
    pdf_txt = read_uploaded(pdf_files) if use_pdf else ""
    if st.button(f"🚀 {exam_name} ({yr}) Mock Quiz தொடங்கு", key="go_mock", use_container_width=True):
        run_slot("mock", exam_name, yr, LESSONS[1:], cnt, pdf_txt)
    show_quiz("mock")

with t_lesson:
    l1, l2 = st.columns(2)
    pick_lesson = l1.selectbox("📘 பாடம்:", LESSONS)
    l_cnt = l2.selectbox("🔢 கேள்விகள்:", (10, 20, 25, 50), index=1, key="les_n")
    target_lessons = LESSONS[1:] if pick_lesson == LESSONS[0] else (pick_lesson,)
    if st.button(f"📖 {pick_lesson} Quiz தொடங்கு", key="go_les", use_container_width=True):
        run_slot("les", exam_name, "2012-2026 PYQ", target_lessons, l_cnt)
    show_quiz("les")

with t_official:
    link_map = dict(OFFICIAL_LINKS)
    chosen_page = st.selectbox("📄 TNPSC Official பக்கம்:", list(link_map.keys()))
    page_url = link_map[chosen_page]
    st.link_button("🔗 புதிய Tab-இல் திற", page_url)
    components.iframe(page_url, height=550, scrolling=True)
    pdf_link = st.text_input("Official PDF URL:", value=OFFICIAL_LINKS[-1][1])
    off_cnt = st.selectbox("🔢 PDF Quiz கேள்விகள்:", (10, 25, 50), index=0, key="off_n")
