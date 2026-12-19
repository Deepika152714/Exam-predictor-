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
    "Unit 8: History, Culture & Movements in Tamil Nadu",
    "Unit 9: Development Administration in Tamil Nadu",
    "Unit 10: Aptitude & Mental Ability (Maths)",
    "General Tamil (பொதுத் தமிழ்)",
    "General English",
)

with st.sidebar:
    st.header("⚙️ TNPSC அமைப்புகள்")
    api_key = st.text_input("🔑 Gemini API Key:", type="password")
    exam_choice = st.selectbox("📚 TNPSC தேர்வு:", TNPSC_EXAMS)
    custom_post = st.text_input("🔍 வேறு TNPSC பதவி (Optional):", placeholder="உதா: Group 3, 5A...")
    lang = st.radio("🌐 மொழி:", ("தமிழ் (Tamil)", "ஆங்கிலம் (English)"), horizontal=True)
    uploaded_files = st.file_uploader("📄 TNPSC PDF (Optional)", type="pdf", accept_multiple_files=True)

target_exam = custom_post.strip() if custom_post.strip() else exam_choice
current_year = datetime.date.today().year


def get_pdf_text(files):
    out = []
    for pdf in files or ():
        try:
            for page in PdfReader(pdf).pages:
                t = page.extract_text()
                if t:
                    out.append(t)
        except Exception as err:
            st.warning(f"PDF பிழை: {err}")
    return "\n".join(out)


def parse_json_list(text):
    s = text.strip()
    i, j = s.find("["), s.rfind("]")
    if i != -1 and j > i:
        data = json.loads(s[i : j + 1])
        return data if isinstance(data, list) else []
    raise ValueError("சரியான JSON வரவில்லை. மீண்டும் முயற்சிக்கவும்.")


def call_gemini(key, prompt):
    client = genai.Client(api_key=key)
    skip = ("image", "audio", "tts", "embedding", "live", "veo", "imagen", "whisper", "robotics")
    found = []
    try:
        for m in client.models.list():
            name = str(getattr(m, "name", "")).replace("models/", "")
            acts = tuple(getattr(m, "supported_actions", ()) or ())
            if name.startswith("gemini") and not any(w in name.lower() for w in skip) and (not acts or "generateContent" in acts):
                found.append(name)
    except Exception:
        pass
    pref = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.0-flash", "gemini-2.5-flash")
    models = [m for m in pref if not found or m in found]
    for m in found:
        if m not in models:
            models.append(m)
    errs = []
    for m in models:
        for att in range(2):
            try:
                res = client.models.generate_content(model=m, contents=prompt)
                if res and getattr(res, "text", None):
                    return res.text
            except Exception as e:
                errs.append(f"{m}: {str(e)[:140]}")
                if ("503" in str(e) or "429" in str(e)) and att == 0:
                    time.sleep(2)
                    continue
                break
    raise RuntimeError(f"Models: {found[:10]} | Errors: {errs[:3]}")


def build_quiz(key, exam, yr, units, total, language, pdf_txt=""):
    qs, seen, rem, b = [], set(), total, 0
    bar, box = st.progress(0), st.empty()
    while rem > 0:
        n = min(25, rem)
        sno = len(qs) + 1
        unit = units[b % len(units)]
        box.info(f"⏳ {exam} ({yr}) — {sno}–{sno + n - 1} ({unit})...")
        avoid = ", ".join(list(seen)[-12:]) if seen else "None"
        part = pdf_txt[b * 12000 : (b + 1) * 15000] if pdf_txt else ""
        src = (
            f"PDF உரையிலிருந்து {n} அசல் கேள்விகளை எடு:\n{part}"
            if part
            else f"TNPSC ({exam}) {yr} தரத்தில் '{unit}' பகுதியில் {n} புதிய MCQ கேள்விகள் (தவிர்க்க: {avoid})."
        )
        schema = json.dumps(
            [{"q_no": sno, "year": str(yr), "topic": unit, "question": "கேள்வி?", "options": ["A பதில்", "B பதில்", "C பதில்", "D பதில்"], "ans": "A", "explanation": "விளக்கம்"}],
            ensure_ascii=False,
        )
        raw = call_gemini(key, f"நீ TNPSC வினாத்தாள் ஆய்வாளர். மொழி: {language}.\n{src}\nJSON Array மட்டும் கொடு:\n{schema}")
        added = 0
        for item in parse_json_list(raw):
            if not isinstance(item, dict):
                continue
            qt = str(item.get("question", "")).strip()
            opts = item.get("options", [])
            if not qt or len(opts) != 4 or qt.lower() in seen:
                continue
            seen.add(qt.lower())
            ans = str(item.get("ans", "A")).strip().upper()[:1]
            qs.append({
                "q_no": len(qs) + 1,
                "year": str(item.get("year", yr)),
                "topic": str(item.get("topic", unit)),
                "question": qt,
                "options": [str(o).strip() for o in opts],
                "ans": ans if ans in ("A", "B", "C", "D") else "A",
                "explanation": str(item.get("explanation", "")).strip(),
            })
            added += 1
        if added == 0:
            break
        rem = total - len(qs)
        b += 1
        bar.progress(min(len(qs) / total, 1.0))
    box.success(f"✅ {len(qs)} கேள்விகள் தயார்!")
    return qs


def show_quiz(qs, title, prefix):
    ans_n = ok_n = bad_n = 0
    for q in qs:
        qn = q["q_no"]
        st.markdown(f"**Q{qn}.** {q['question']} ({q['year']} | {q['topic']})")
        labels = [f"{lt}. {op}" for lt, op in zip(("A", "B", "C", "D"), q["options"])]
        pick = st.radio(f"Q{qn}", labels, index=None, key=f"{prefix}_q_{qn}", label_visibility="collapsed")
        if pick is not None:
            ans_n += 1
            if pick[:1] == q["ans"]:
                ok_n += 1
                st.success(f"✅ சரி! ({q['ans']}) — {q['explanation']}")
            else:
                bad_n += 1
                st.error(f"❌ தவறு! விடை: **{q['ans']}** — {q['explanation']}")
        st.divider()
    tot = len(qs)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("பதிலளித்தவை", f"{ans_n} / {tot}")
    c2.metric("சரி / தவறு", f"{ok_n} / {bad_n}")
    c3.metric("மதிப்பெண்", f"{ok_n} / {tot}")
    c4.metric("சதவீதம்", f"{(ok_n / tot * 100) if tot else 0:.1f}%")
    if st.button("🔄 Reset Quiz", key=f"{prefix}_rst"):
        for q in qs:
            st.session_state[f"{prefix}_q_{q['q_no']}"] = None
        st.rerun()


def start_slot(slot, exam, yr, units, cnt, pdf_txt=""):
    if not api_key:
        st.error("⚠️ மேலே இடதுபுறம் >> ஐகானைத் தட்டி Gemini API Key-ஐ உள்ளிடவும்!")
        return
    try:
        qs = build_quiz(api_key, exam, yr, units, cnt, lang, pdf_txt)
        st.session_state[f"{slot}_qs"] = qs
        st.session_state[f"{slot}_title"] = f"{exam}_{yr}_{len(qs)}Qs"
        st.session_state[f"{slot}_run"] = int(time.time())
    except Exception as err:
        st.error(f"பிழை: {err}")


t1, t2, t3, t4 = st.tabs((
    "📜 வருட வினாத்தாள் Quiz",
    "⏱️ அனைத்து TNPSC PYQ Mock",
    "📖 Unit 1–10 & பொதுத் தமிழ்",
    "🔮 2026+ மாடல் & CA",
))

with t1:
    c1, c2 = st.columns(2)
    yr1 = c1.selectbox("📅 வருடம்:", [str(y) for y in range(2026, 2014, -1)])
    cnt1 = c2.selectbox("🔢 கேள்விகள்:", (10, 25, 50, 100), index=1)
    use_pdf = st.checkbox("📄 அப்லோட் செய்த TNPSC PDF-இலிருந்து எடு")
    if st.button(f"🚀 {target_exam} ({yr1}) Quiz தொடங்கு", use_container_width=True):
        ptxt = get_pdf_text(uploaded_files) if use_pdf else ""
        if use_pdf and not ptxt.strip():
            st.error("⚠️ Sidebar-ல் PDF அப்லோட் செய்யப்படவில்லை!")
        else:
            start_slot("t1", target_exam, yr1, TNPSC_UNITS, cnt1, ptxt)
    if st.session_state.get("t1_qs"):
        show_quiz(st.session_state["t1_qs"], st.session_state["t1_title"], f"t1_{st.session_state['t1_run']}")

with t2:
    m1, m2, m3 = st.columns(3)
    picked = m1.multiselect("📚 தேர்வுகள்:", TNPSC_EXAMS[:-1], default=TNPSC_EXAMS[:3])
    rng = m2.slider("📅 PYQ வருடம்:", 2015, 2026, (2018, 2026))
    cnt2 = m3.selectbox("🔢 கேள்விகள்:", (10, 20, 25, 50), index=1, key="c2")
    if st.button(f"🎯 All-TNPSC PYQ Mock தொடங்கு ({cnt2} Qs)", use_container_width=True):
        start_slot("t2", ", ".join(picked) or "All TNPSC", f"{rng[0]}-{rng[1]}", TNPSC_UNITS, cnt2)
    if st.session_state.get("t2_qs"):
        show_quiz(st.session_state["t2_qs"], st.session_state["t2_title"], f"t2_{st.session_state['t2_run']}")

with t3:
    u1, u2 = st.columns(2)
    upick = u1.selectbox("📘 Unit:", TNPSC_UNITS)
    cnt3 = u2.selectbox("🔢 கேள்விகள்:", (10, 20, 25, 50), index=0, key="c3")
    if st.button(f"📖 {upick} Quiz தொடங்கு", use_container_width=True):
        start_slot("t3", target_exam, "2015-2026 PYQ", (upick,), cnt3)
    if st.session_state.get("t3_qs"):
        show_quiz(st.session_state["t3_qs"], st.session_state["t3_title"], f"t3_{st.session_state['t3_run']}")

with t4:
    p1, p2 = st.columns(2)
    fmode = p1.selectbox("🎯 வகை:", (
        "2026+ High-Probability Model Questions",
        "Tamil Nadu Govt Schemes & Current Affairs",
        "Unit 8 & Unit 9 Expected Questions",
        "Aptitude & Mental Ability Shortcut Quiz",
    ))
    cnt4 = p2.selectbox("🔢 கேள்விகள்:", (10, 20, 25), index=0, key="c4")
    if st.button(f"🔮 {fmode} Quiz தொடங்கு", use_container_width=True):
