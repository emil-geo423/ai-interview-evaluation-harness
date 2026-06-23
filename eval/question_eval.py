from config import call_llm_json, JUDGE_MODEL
from eval.rubrics import QUESTION_RUBRIC, get_question_rubric_text


def weighted_score(scores: dict) -> float:
    total = 0.0
    for key, meta in QUESTION_RUBRIC.items():
        total += scores.get(key, 0) * meta["weight"]
    return round(total, 2)


def question_eval(question: dict, jd: str, level: str) -> dict:
    """
    Judge a single generated question using a fixed rubric.
    """
    prompt = f"""
You are an expert evaluator reviewing AI-generated interview screening questions.

Your job is to judge whether this is a high-quality interview question for the given role and candidate level.

Job Description:
{jd}

Target Candidate Level:
{level}

Question Type:
{question.get("type", "")}

Question:
{question.get("question", "")}

Options:
{question.get("options", []) if question.get("type") == "mcq" else "N/A"}

Rubric:
{get_question_rubric_text()}

Score the question from 1 to 5 on each dimension:

1 = poor, weakly relevant, unclear, unfair, or not useful
2 = below average, partially relevant or too generic
3 = acceptable, relevant but somewhat generic or limited in assessment value
4 = good, relevant, clear, and useful for evaluation
5 = excellent, role-specific, senior-appropriate, clear, fair, and highly diagnostic

Dimensions:
- relevance: How directly does the question map to the actual job description?
- clarity: Is the wording clear, specific, and easy to understand?
- difficulty_fit: Is it appropriate for the target seniority level?
- usefulness: Will this question meaningfully help differentiate candidate quality?
- fairness: Is it unbiased, non-leading, and answerable without hidden assumptions?

Important scoring rules:
- Do not give high scores just because the question is grammatically clear.
- Penalize questions that are too generic, too obvious, repetitive, or weakly diagnostic.
- Penalize questions that could fit almost any role without change.
- Reward questions that test real judgment, trade-offs, prioritization, leadership, execution, or role-specific thinking.
- For senior roles, prefer questions that reveal depth, decision-making quality, and strategic thinking.

Return ONLY a JSON object (not a list), in this exact format:
{{
"relevance": 1,
"clarity": 1,
"difficulty_fit": 1,
"usefulness": 1,
"fairness": 1,
"rationale": "1-3 sentence explanation"
}}
"""
    result = call_llm_json(prompt)

    if isinstance(result, list):
        result = result[0] if result else {}

    if not isinstance(result, dict):
        result = {}

    scores = {
        "relevance": int(result.get("relevance", 1)),
        "clarity": int(result.get("clarity", 1)),
        "difficulty_fit": int(result.get("difficulty_fit", 1)),
        "usefulness": int(result.get("usefulness", 1)),
        "fairness": int(result.get("fairness", 1)),
    }

    weighted = weighted_score(scores)

    verdict = "pass"
    if weighted < 3.5 or scores["fairness"] <= 2 or scores["relevance"] <= 2:
        verdict = "flag"

    return {
        "question": question.get("question", ""),
        "type": question.get("type", ""),
        "scores": scores,
        "weighted_score": weighted,
        "verdict": verdict,
        "rationale": result.get("rationale", "No rationale returned.")
    }


def judge_question_set(questions: list[dict], jd: str, level: str) -> list[dict]:
    """
    Judge all generated questions one by one.
    """
    results = []
    for q in questions:
        results.append(question_eval(q, jd=jd, level=level))
    return results


def summarize_question_set(results: list[dict], jd: str, level: str) -> dict:
    """
    Summarize the full question set.
    """
    total_questions = len(results)
    flagged_questions = sum(1 for r in results if r["verdict"] == "flag")
    final_score = round(
        sum(r["weighted_score"] for r in results) / total_questions, 2
    ) if total_questions > 0 else 0.0

    question_summaries = []
    for i, r in enumerate(results, 1):
        question_summaries.append(
            f"""Q{i} [{r.get("type", "").upper()}]
Question: {r.get("question", "")}
Score: {r.get("weighted_score", 0)}
Verdict: {r.get("verdict", "").upper()}
Rationale: {r.get("rationale", "")}"""
        )

    prompt = f"""
You are an expert evaluator reviewing the overall quality of an AI-generated interview question set.

Job Description:
{jd}

Target Candidate Level:
{level}

Question Evaluations:
{chr(10).join(question_summaries)}

Aggregate Stats:
- Total Questions: {total_questions}
- Flagged Questions: {flagged_questions}
- Final Score: {final_score}

Return ONLY a JSON object (not a list), in this exact format:
{{
"summary_rationale": "3-5 sentence overall evaluation of the question set",
"improvement_areas": ["improvement 1", "improvement 2", "improvement 3"]
}}
"""
    result = call_llm_json(prompt, model=JUDGE_MODEL)

    if isinstance(result, list):
        result = result[0] if result else {}

    if not isinstance(result, dict):
        result = {}

    return {
        "final_score": final_score,
        "summary_rationale": result.get("summary_rationale", "No summary rationale returned."),
        "improvement_areas": result.get("improvement_areas", [])
    }


def evaluate_question_set(questions: list[dict], jd: str, level: str) -> dict:
    """
    Evaluate the full question set with per-question results and final summary.
    """
    results = judge_question_set(questions, jd=jd, level=level)
    summary = summarize_question_set(results, jd=jd, level=level)

    flagged_questions = [r for r in results if r["verdict"] == "flag"]

    return {
        "results": results,
        "final_score": summary["final_score"],
        "flagged_questions": flagged_questions,
        "summary_rationale": summary["summary_rationale"],
        "improvement_areas": summary["improvement_areas"]
    }