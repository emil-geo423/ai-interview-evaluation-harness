import json
from pathlib import Path
from prescreen.question_generation import generate_questions
from prescreen.answer_scorer import answer_scorer
from prescreen.decision_engine import get_hire_signal
from eval.question_eval import evaluate_question_set
from eval.answer_eval import evaluate_answer_set

JD_DIR = Path("test_data/jds")

def ask_yes_or_no(prompt: str) -> bool:
    while True:
        choice = input(f"{prompt} (yes/no): ").strip().lower()
        if choice in {"yes", "y"}:
            return True
        if choice in {"No", "n"}:
            return False
        print("Please enter yes or no.")

def choose_jd_file() -> Path:
    """
    User chooses between available test JDs
    """
    jd_files = sorted(JD_DIR.glob("*.json"))

    if not jd_files:
        raise FileNotFoundError(f"No JD files found in {JD_DIR}")

    print("AVAILABLE POSITIONS")
    print("-" * 40)
    for i, path in enumerate(jd_files, 1):
        print(f"{i}. {path.stem}")

    while True:
        choice = input("\nChoose a position number: ").strip()

        if not choice.isdigit():
            print("Please enter a valid number.")
            continue

        index = int(choice)
        if 1 <= index <= len(jd_files):
            return jd_files[index - 1]

        print("Choice out of range. Try again.")


selected_jd_path = choose_jd_file()

with open(selected_jd_path, "r", encoding="utf-8") as f:
    data = json.load(f)

jd = data["jd_text"]
level = data["level"]
title = data["title"]

print("INTERVIEW HARNESS - FINAL PHASE")
print(f"Role: {title}")
print(f"Level: {level}")
"""
Takes the valid questions, analyses the candidate's answer, 
scores it, takes the average of all the generated scores 
and decides between hire/borderline/no hire
"""
valid_questions, dropped_questions = generate_questions(
    jd=jd,
    level=level,
    n_mcq = 2,
    n_long = 3
)

answer_records = []
all_scores = []

for i, q in enumerate(valid_questions, 1):
    print(f"Q{i} [{q['type'].upper()}]")
    print(q["question"])

    if q.get("type") == "mcq" and q.get("options"):
        print("Options: ")
        for idx, option in enumerate(q["options"], 1):
            print(f"   {idx}. {option}")

    answer = input("\nAnswer: ").strip()

    prescreen_result = answer_scorer(q, answer, jd)
    llm_score = round(prescreen_result["score"]/2, 1)

    all_scores.append(llm_score)
    print("\n" + "=" * 80)
    print(f"Prescreen Score: {llm_score}")
    print("=" * 80)
    print()

    answer_records.append({
        "question": q,
        "answer": answer,
        "llm_score": llm_score
    })

avg_score = round(sum(all_scores)/len(all_scores), 2) if all_scores else 0.0
final_decision = get_hire_signal(all_scores)

print("PRESCREEN RESULT: ")
print(f"Average Score: {avg_score}")
print(f"Decision     : {final_decision['signal'].upper()}")

evaluate_model = ask_yes_or_no("Evaluate the model? Yes/No")

if not evaluate_model:
    print("\n Evaluation skipped")
    raise SystemExit

print("\n" + "=" * 80)
print("QUESTION EVALUATION")
print("=" * 80)
"""
Evaluates the generated questions on:
relevance, clarity, usefulness, difficulty fit and fairness
"""
question_eval_result = evaluate_question_set(valid_questions, jd=jd, level=level)

for i, r in enumerate(question_eval_result["results"], 1):
    print(f"\nQ{i} [{r['type'].upper()}]")
    print(f"Question       : {r['question']}")
    print(f"Scores         : {r['scores']}")
    print(f"Evaluation     : {r['verdict'].upper()}")
    print(f"Note:          : {r['rationale']}")

print("\n" + "=" * 80)
print("QUESTION EVALUATION SUMMARY")
print("=" * 80)
print(f"\nFinal Question Set Score : {question_eval_result['final_score']}")
print(f"Flagged Questions          : {len(question_eval_result['flagged_questions'])} / {len(question_eval_result['results'])}")
print(f"Observation                : {question_eval_result['summary_rationale']}")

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
    print(f"Note:             : {r['rationale']}")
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
print(f"Observation               : {answer_eval_result['summary_rationale']}")

if answer_eval_result["improvement_areas"]:
    print("\nAnswer Scorer - Areas to Improve:")
    for i, area in enumerate(answer_eval_result["improvement_areas"], 1):
        print(f"{i}. {area}")