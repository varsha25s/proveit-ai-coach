import hashlib
import json
import os
import time

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import errors, types

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = "progress_v2.json"
MODEL = "gemini-3.5-flash-lite"
proctor = components.declare_component("proctor", path=os.path.join(HERE, "proctor"))


def load():
    data = {"skills": {}, "wins": {}, "weak": [], "scores": []}
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            data.update(json.load(f))
    return data


def save(data):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def read_text(name):
    if os.path.exists(name):
        with open(name, encoding="utf-8") as f:
            return f.read()
    return ""


# ---- Agent tools ----
def set_required_skills(skills: list[str]) -> str:
    """Save the skills required by the job description, using short names."""
    data = load()
    data["skills"] = {s: data["skills"].get(s, "untested") for s in skills}
    save(data)
    return "saved"


def save_result(skill: str, topic: str, score: int) -> str:
    """Save the result of one interview answer. score is from 0 to 10."""
    data = load()
    score = max(0, min(10, int(score)))
    data["scores"].append(score)
    for name in data["skills"]:
        if name.lower() == skill.lower():
            if score >= 7:
                data["wins"][name] = data["wins"].get(name, 0) + 1
                data["skills"][name] = "proven" if data["wins"][name] >= 2 else "partial"
            else:
                data["wins"][name] = 0
                data["skills"][name] = "shaky"
    if score >= 7 and topic in data["weak"]:
        data["weak"].remove(topic)
    elif score < 7 and topic not in data["weak"]:
        data["weak"].append(topic)
    save(data)
    return "saved"


def get_progress() -> str:
    """Get required skills with status, weak topics and scores."""
    return json.dumps(load())


def ask(function, content):
    for attempt in range(3):
        try:
            return function(content).text or "No reply. Please try again."
        except errors.APIError as e:
            code = e.code
            time.sleep(5)
    return f"Error {code}. Please try again."


# ---- Screen ----
st.set_page_config(page_title="ProveIt Coach", page_icon="🕵️", layout="wide")
st.title("🕵️ ProveIt: AI Career Coach")
st.caption("Don't just list a skill on your resume. Prove it with 2 good answers.")

if "client" not in st.session_state:
    st.session_state.client = genai.Client()
if "resume_box" not in st.session_state:
    st.session_state.resume_box = read_text("resume.txt")

with st.sidebar:
    state = proctor(key=f"proctor{st.session_state.get('round', 0)}",
                    default={"status": "idle", "reason": ""})

    style = st.selectbox(
        "Interviewer", ["Friendly HR", "Strict Tech Lead", "Startup Founder"]
    )

    source = st.radio("Add resume", ["Type", "Upload file", "Camera"])
    picked = None
    if source == "Upload file":
        picked = st.file_uploader("Resume file", type=["pdf", "png", "jpg", "jpeg", "txt"])
    elif source == "Camera":
        picked = st.camera_input("Take a clear photo of your resume")

    if picked and st.button("Read this resume"):
        if picked.name.endswith(".txt"):
            text = picked.getvalue().decode("utf-8", errors="ignore")
        else:
            part = types.Part.from_bytes(data=picked.getvalue(), mime_type=picked.type)
            with st.spinner("Reading resume..."):
                text = ask(
                    lambda c: st.session_state.client.models.generate_content(
                        model=MODEL, contents=c
                    ),
                    [part, "Write out the text of this resume. Do not add anything."],
                )
        st.session_state.resume_box = text
        st.session_state.pop("chat", None)

    resume = st.text_area("Resume", key="resume_box", height=150)
    job = st.text_area("Job description", read_text("job.txt"), height=150)
    if st.button("New session"):
        st.session_state.clear()
        st.rerun()
    if st.button("Reset progress"):
        if os.path.exists(FILE):
            os.remove(FILE)
        st.session_state.clear()
        st.rerun()

data = load()
total = len(data["skills"])
ready = list(data["skills"].values()).count("proven") / total if total else 0
average = sum(data["scores"]) / len(data["scores"]) if data["scores"] else 0

left, right = st.columns(2)
left.metric("Job readiness", f"{ready:.0%}")
right.metric("Average score", f"{average:.1f} / 10")
st.progress(ready)

icons = {
    "proven": "✅ Proven",
    "partial": "🟡 1 of 2",
    "shaky": "⚠️ Shaky",
    "untested": "⬜ Untested",
}
with st.expander("Skill Proof Board", expanded=True):
    if not total:
        st.write("Click 'Analyze my fit' to begin.")
    for name, status in data["skills"].items():
        st.write(f"**{name}**: {icons[status]}")
    if data["weak"]:
        st.write("Weak topics: " + ", ".join(data["weak"]))

if "chat" not in st.session_state:
    rules = f"""You are ProveIt, a resume and job coach agent.
Always reply in clear, simple English.
Never invent skills or experience the student does not have.
Call get_progress before analyzing, interviewing or planning.
If no required skills are saved, call set_required_skills first.
In an interview, ask ONE question at a time.
A skill needs 2 good answers to be proven. After one good answer,
ask a different question on the same skill.
After each answer, call save_result with the exact skill name, then give
the score, short feedback and a stronger answer. Then ask the next question.
Follow the interviewer style given in each message.

RESUME:
{resume}

JOB:
{job}
"""
    st.session_state.chat = st.session_state.client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            system_instruction=rules,
            tools=[set_required_skills, save_result, get_progress],
        ),
    )
    st.session_state.messages = []

live = state["status"] == "live"
ended = state["status"] == "ended"
blocked = ended or (st.session_state.get("interview", False) and not live)

if ended:
    st.error("Interview closed: " + state["reason"])
    if st.button("New interview"):
        st.session_state.round = st.session_state.get("round", 0) + 1
        st.session_state.interview = False
        st.session_state.pop("chat", None)
        st.rerun()

b1, b2 = st.columns(2)
question = None
if b1.button("🔍 Analyze my fit"):
    question = "Analyze my resume against the job and show my gaps."
if b2.button("🗺️ 7-day rescue plan"):
    question = "Make a 7-day plan based on my skill board and weak topics."

# The interview starts by itself when the camera and screen share are on
if live and not st.session_state.get("interview", False):
    st.session_state.interview = True
    question = "Start the Prove It interview."

audio = st.audio_input("🎤 Speak your answer", disabled=blocked)
question = st.chat_input("Or type here...", disabled=blocked) or question

for role, text in st.session_state.messages:
    st.chat_message(role).write(text)

content = shown = None
if question:
    content = f"[Interviewer style: {style}] {question}"
    shown = question
elif audio and not blocked:
    audio_id = hashlib.md5(audio.getvalue()).hexdigest()
    if audio_id != st.session_state.get("last_audio"):
        st.session_state.last_audio = audio_id
        content = [
            types.Part.from_bytes(data=audio.getvalue(), mime_type="audio/wav"),
            f"[Interviewer style: {style}] This is my spoken answer. "
            "First write 'You said: ...', then evaluate it. Do not judge my accent.",
        ]
        shown = "🎤 Voice answer"

if content:
    st.session_state.messages.append(("user", shown))
    st.chat_message("user").write(shown)
    with st.spinner("Thinking..."):
        reply = ask(st.session_state.chat.send_message, content)
    st.session_state.messages.append(("assistant", reply))
    st.rerun()

if st.session_state.messages:
    report = "\n\n".join(f"{r.upper()}: {t}" for r, t in st.session_state.messages)
    st.download_button("⬇️ Download report", report, "report.txt")
