import json
import os
import streamlit as st
from groq import Groq

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq (`openai/gpt-oss-120b`)")

# Read API key from environment variable or sidebar input
env_key = os.getenv("GROQ_API_KEY", "")
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=env_key,
        type="password",
        help="Get a key from console.groq.com or set GROQ_API_KEY in your environment.",
    )
    model_name = st.selectbox(
        "Model",
        options=[
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
        ],
        index=0,
    )

topic = st.text_input("Quiz Topic", placeholder="e.g., Python decorators, World War II, Photosynthesis")
col1, col2 = st.columns(2)
with col1:
    num_questions = st.slider("Number of Questions", min_value=2, max_value=10, value=5)
with col2:
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)


def generate_quiz(client: Groq, topic: str, num_questions: int, difficulty: str, model: str) -> list[dict]:
    prompt = (
        f"Create a {difficulty.lower()} multiple-choice quiz about '{topic}' with {num_questions} questions.\n"
        "Return ONLY valid JSON matching this exact structure:\n"
        "{\n"
        '  "questions": [\n'
        "    {\n"
        '      "question": "Question text",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "answer": "Exact matching string from options",\n'
        '      "explanation": "Brief 1-2 sentence explanation"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a precise quiz generator that outputs strict JSON."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )

    raw_content = response.choices[0].message.content
    data = json.loads(raw_content)
    return data.get("questions", [])


if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar or set the `GROQ_API_KEY` environment variable.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic first.")
    else:
        with st.spinner(f"Generating your quiz with {model_name}..."):
            try:
                client = Groq(api_key=api_key)
                questions = generate_quiz(client, topic.strip(), num_questions, difficulty, model_name)
                st.session_state["quiz_questions"] = questions
                st.session_state["submitted"] = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")

questions = st.session_state.get("quiz_questions", [])
if questions:
    st.divider()
    user_answers = {}

    for idx, q in enumerate(questions):
        q_text = q.get("question", f"Question {idx + 1}")
        options = q.get("options", [])
        user_answers[idx] = st.radio(f"**Q{idx + 1}. {q_text}**", options, key=f"q_{idx}")

    if st.button("Submit Answers"):
        st.session_state["submitted"] = True

    if st.session_state.get("submitted"):
        score = 0
        st.divider()
        st.subheader("Results")
        for idx, q in enumerate(questions):
            correct = q.get("answer")
            chosen = user_answers.get(idx)
            is_correct = chosen == correct
            if is_correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct! ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer '{chosen}' — Correct answer: '{correct}'")
            if q.get("explanation"):
                st.caption(f"Explanation: {q['explanation']}")

        st.info(f"Final Score: **{score} / {len(questions)}**")
