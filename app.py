import json
import streamlit as st
from pathlib import Path


from prescreen.question_generation import generate_questions
from test_phase5_runner import (
    build_answers_from_styles,
    run_test_phase5_with_existing_questions,
    get_answer_for_question
)


st.set_page_config(page_title="Eval-Harness", layout="wide")


BASE_DIR = Path(__file__).resolve().parent
JD_DIR = BASE_DIR / "test_data" / "jds"


ANSWER_STYLES = [
    "perfect",
    "wrong_but_well_written",
    "correct_but_poorly_written",
    "irrelevant",
    "difficulty_mismatch",
]


def get_jd_files():
    return sorted(JD_DIR.glob("*.json"))


def load_jd_data(jd_path):
    with open(jd_path, "r", encoding="utf-8") as f:
        return json.load(f)


def reset_app():
    for key in [
        "selected_jd_path",
        "selected_jd_data",
        "jd_path",
        "jd_data",
        "questions",
        "dropped_questions",
        "result_text",
        "auto_answers",
        "evaluate_model",
        "generated"
    ]:
        if key in st.session_state:
            del st.session_state[key]


if "generated" not in st.session_state:
    st.session_state.generated = False


st.title("Eval-Harness")


if not st.session_state.generated:
    jd_files = get_jd_files()

    if not jd_files:
        st.error("No JD files found in test_data/jds/")
        st.stop()

    st.subheader("Choose Position")

    cols = st.columns(2)

    for idx, path in enumerate(jd_files):
        jd_data = load_jd_data(path)

        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"### {jd_data['title']}")
                st.write(f"**Level:** {jd_data['level'].title()}")
                st.write(jd_data["jd_text"])

                if st.button("Proceed", key=f"choose_{path.stem}"):
                    questions, dropped_questions = generate_questions(
                        jd=jd_data["jd_text"],
                        level=jd_data["level"],
                        n_mcq=2,
                        n_long=3
                    )

                    st.session_state.selected_jd_path = str(path)
                    st.session_state.selected_jd_data = jd_data
                    st.session_state.jd_path = str(path)
                    st.session_state.jd_data = jd_data
                    st.session_state.questions = questions
                    st.session_state.dropped_questions = dropped_questions
                    st.session_state.evaluate_model = True
                    st.session_state.result_text = None
                    st.session_state.auto_answers = None
                    st.session_state.generated = True
                    st.rerun()

else:
    jd_data = st.session_state.jd_data
    questions = st.session_state.questions

    st.subheader(f"Role: {jd_data['title']}")
    st.write(f"Level: {jd_data['level']}")

    style_map = {}

    
    for i, q in enumerate(questions, 1):
        with st.container(border=True):
            st.markdown(f"### Q{i} [{q['type'].upper()}]")
            st.write(q["question"])

            if q.get("type") == "mcq" and q.get("options"):
                st.write("Options:")
                for idx, option in enumerate(q["options"], 1):
                    st.write(f"{idx}. {option}")

            chosen_style = st.selectbox(
                f"Choose answer type for Q{i}",
                ANSWER_STYLES,
                key=f"style_{i}"
            )

            style_map[i] = chosen_style

            try:
                preview_answer = get_answer_for_question(
                    st.session_state.jd_path,
                    i,
                    chosen_style
                )
            except Exception as e:
                st.error(f"ERROR: {e}")
                preview_answer = ""

            answer_key = f"answer_{i}"

            prev_style_key = f"prev_style_{i}"

            if prev_style_key not in st.session_state:
                st.session_state[prev_style_key] = chosen_style
                st.session_state[answer_key] = preview_answer

            elif st.session_state[prev_style_key] != chosen_style:
                st.session_state[prev_style_key] = chosen_style
                st.session_state[answer_key] = preview_answer

            st.text_area(
                "Candidate Answer",
                key=answer_key,
                height=150
            )

    submitted = submitted = st.button(
        "Run Harness",
        key="run_harness_btn"
    )

    if submitted:
        auto_answers = []

        for q_no in range(1, len(questions) + 1):
            auto_answers.append(
                st.session_state[f"answer_{q_no}"]
        )

        result = run_test_phase5_with_existing_questions(
            jd_data=st.session_state.jd_data,
            questions=st.session_state.questions,
            answers=auto_answers,
            evaluate_model=st.session_state.evaluate_model
        )

        st.session_state.result_text = result["output_text"]
        st.session_state.auto_answers = auto_answers
        st.rerun()

    if "result_text" in st.session_state and st.session_state.result_text:
        st.subheader("Results")
        with st.container(border=True):
            st.code(st.session_state.result_text)

        with st.expander("Dropped Questions"):
            st.write(st.session_state.dropped_questions)

        col1, col2 = st.columns(2)

        with col1:
            if st.button("Start Over"):
                reset_app()
                st.rerun()

        with col2:
            st.download_button(
                "Download Output",
                st.session_state.result_text,
                file_name="harness_output.txt",
                mime="text/plain"
            )