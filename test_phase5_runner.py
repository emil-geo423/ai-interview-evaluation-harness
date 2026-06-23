import io
import json
from pathlib import Path
from contextlib import redirect_stdout
import textwrap

from prescreen.answer_scorer import answer_scorer
from prescreen.decision_engine import get_hire_signal
from eval.question_eval import evaluate_question_set
from eval.answer_eval import evaluate_answer_set


BASE_DIR = Path(__file__).resolve().parent
ANSWER_BANK_PATH = BASE_DIR / "test_data" / "answer_bank.json"


def load_answer_bank():
    with open(ANSWER_BANK_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_jd_key(jd_path: str):
    return Path(jd_path).stem


def get_answer_for_question(jd_path: str, question_no: int, answer_style: str):
    bank = load_answer_bank()
    jd_key = get_jd_key(jd_path)

    if jd_key not in bank:
        raise ValueError(f"No answer bank found for JD '{jd_key}'")

    question_block = bank[jd_key].get(str(question_no))
    if not question_block:
        raise ValueError(f"No answer set found for question {question_no} in JD '{jd_key}'")

    if answer_style not in question_block:
        raise ValueError(
            f"No answer style '{answer_style}' for question {question_no} in JD '{jd_key}'"
        )

    return question_block[answer_style]


def build_answers_from_styles(jd_path: str, style_map: dict, total_questions: int):
    answers = []
    for q_no in range(1, total_questions + 1):
        chosen_style = style_map.get(q_no, "perfect")
        answer = get_answer_for_question(jd_path, q_no, chosen_style)
        answers.append(answer)
    return answers

def normalize_answer_for_question(question: dict, answer: str) -> str:
    answer = str(answer).strip()

    if question.get("type") == "mcq":
        answer = answer[:1].upper()

    return answer


def run_test_phase5_with_existing_questions(
    jd_data,
    questions,
    answers,
    evaluate_model=True,
):
    jd = jd_data["jd_text"]
    level = jd_data["level"]
    title = jd_data["title"]

    if len(answers) != len(questions):
        raise ValueError(f"Expected {len(questions)} answers, got {len(answers)}")

    output = io.StringIO()

    with redirect_stdout(output):
        print("INTERVIEW HARNESS - FINAL PHASE")
        print(f"Role: {title}")
        print(f"Level: {level}")

        answer_records = []
        all_scores = []

        for i, q in enumerate(questions, 1):
            print(f"Q{i} [{q['type'].upper()}]")
            print(q["question"])

            if q.get("type") == "mcq" and q.get("options"):
                print("Options: ")
                for idx, option in enumerate(q["options"], 1):
                    print(f"   {idx}. {option}")

            answer = str(answers[i - 1]).strip()
            print("\nAnswer: " + answer)

            prescreen_result = answer_scorer(q, answer, jd)
            llm_score = round(prescreen_result["score"] / 2, 1)

            all_scores.append(llm_score)

            print(f"Score given by prescreen: {llm_score}")
            print()

            answer_records.append({
                "question": q,
                "answer": answer,
                "llm_score": llm_score
            })

        avg_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
        final_decision = get_hire_signal(all_scores)

        print("PRESCREEN RESULT: ")
        print(f"Average Score: {avg_score}")
        print(f"Decision     : {final_decision['signal'].upper()}")

        if not evaluate_model:
            print("\nEvaluation skipped")
        else:
            print("\n" + "=" * 80)
            print("QUESTION EVALUATION")
            print("=" * 80)

            question_eval_result = evaluate_question_set(questions, jd=jd, level=level)

            for i, r in enumerate(question_eval_result["results"], 1):
                print(f"\nQ{i} [{r['type'].upper()}]")
                print(f"Question       : {r['question']}")
                print(f"Scores         : {r['scores']}")
                print(f"Evaluation     : {r['verdict'].upper()}")
                print("Note:")
                print(textwrap.fill(
                    r["rationale"],
                    width=90
                ))

            print("\n" + "=" * 80)
            print("QUESTION EVALUATION SUMMARY")
            print("=" * 80)

            print(f"\nFinal Question Set Score : {question_eval_result['final_score']}")
            print(
                f"Flagged Questions        : "
                f"{len(question_eval_result['flagged_questions'])} / {len(question_eval_result['results'])}"
            )
            print("Observation            :")
            print(textwrap.fill(
                question_eval_result["summary_rationale"],
                width=120
            ))

            if question_eval_result["improvement_areas"]:
                print("\nQuestion Evaluation - Areas to Improve:")
                for i, area in enumerate(question_eval_result["improvement_areas"], 1):
                    print(f"{i}. {area}")

            print("\n" + "=" * 80)
            print("ANSWER SCORE EVALUATION")
            print("=" * 80)

            answer_eval_result = evaluate_answer_set(answer_records, jd=jd, level=level)

            for i, r in enumerate(answer_eval_result["results"], 1):
                print(f"\nQ{i} [{r['type'].upper()}]")
                print(f"Question          : {r['question']}")
                print(f"Candidate Answer  : {r['answer']}")
                print(f"LLM Score         : {r['llm_score']}")
                print(f"Harness Score     : {r['harness_score']}")
                print(f"Score Gap         : {r['score_gap']}")
                print(f"Evaluation        : {r['evaluation'].upper()}")
                print(f"Scoring Quality   : {r['scoring_quality'].upper()}")
                print("Note:")
                print(textwrap.fill(
                    r["rationale"],
                    width=90
                ))
                print(f"Consistency       : {r['repeat_check']['consistency'].upper()}")
                if r["logic_check"]["issues"]:
                    print(f"Logic Issues      : {r['logic_check']['issues']}")

            print("\n" + "=" * 80)
            print("ANSWER SCORER SUMMARY")
            print("=" * 80)
            print(f"Total Answers checked     : {answer_eval_result['total_answers']}")
            print(f"Justified Scores          : {answer_eval_result['justified']}")
            print(f"Questionable Scores       : {answer_eval_result['questionable']}")
            print(f"Average LLM Score         : {answer_eval_result['average_llm_score']}")
            print(f"Average Harness Score     : {answer_eval_result['average_harness_score']}")
            print(f"Average Score Gap         : {answer_eval_result['average_score_gap']}")
            print(f"Overall Scorer Quality    : {answer_eval_result['overall_scorer_quality'].upper()}")
            print("Observation               :")
            print(textwrap.fill(
                answer_eval_result["summary_rationale"],
                width=120
            ))

            if answer_eval_result["improvement_areas"]:
                print("\nAnswer Scorer - Areas to Improve:")
                for i, area in enumerate(answer_eval_result["improvement_areas"], 1):
                    print(f"{i}. {area}")

    return {
        "questions": questions,
        "output_text": output.getvalue()
    }