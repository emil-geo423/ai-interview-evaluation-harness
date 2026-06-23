from statistics import mean
from config import call_llm_json, JUDGE_MODEL
from eval.rubrics import ANSWER_RUBRIC, get_answer_rubric_text

def weighted_answer_score(scores: dict) -> float:
    """
    - Calculates the weighted overall score using the asnwer evaluation rubrics
    - Each rubric dimension contributes according to its configured weights.
    """
    total = 0.0
    for key, meta in ANSWER_RUBRIC.items():
        total += scores.get(key, 0) * meta["weight"]
    return round(total, 2)

def judge_answer(question: dict, answer: str, llm_score: float, jd: str, level: str) ->dict:
    """
    - A single independent audit of an answer takes place here
    - Uses answer rubric to re-evaluate the candidate's answer
    - Compares it's assessment with the prescreen score and determines whether score is justified
    """

    if question.get("type", "").lower() == "mcq":

        candidate_answer = answer.strip().upper()
        correct_answer = question.get("correct_answer", "").strip().upper()

        is_correct = candidate_answer == correct_answer

        harness_score = 5.0 if is_correct else 0.0

        score_gap = round(abs(harness_score - llm_score), 2)

        if score_gap <= 0.5:
            scoring_quality = "good"
        elif score_gap <= 1.5:
            scoring_quality = "acceptable"
        else:
            scoring_quality = "weak"

        evaluation = "justified" if score_gap <= 1.5 else "questionable"

        return {
            "question": question.get("question", ""),
            "type": "mcq",
            "answer": answer,
            "llm_score": llm_score,
            "scores": {
                "correctness": 5 if is_correct else 1
            },
            "harness_score": harness_score,
            "score_gap": score_gap,
            "evaluation": evaluation,
            "scoring_quality": scoring_quality,
            "rationale": (
                "Selected option matches the correct answer."
                if is_correct
                else "Selected option does not match the correct answer."
            )
        }


    prompt = f"""
You are an expert evaluator auditing a candidate's interview answer.

Your job is NOT to look for a perfect textbook answer.
Your job is to judge whether this is a reasonable interview-quality answer for the given role and level.

Job Description:
{jd}

Target Candidate Level:
{level}

Question Type:
{question.get("type", "")}

Question:
{question.get("question", "")}

Candidate Answer:
{answer}

LLM Given Score (out of 5):
{llm_score}

Rubric:
{get_answer_rubric_text()}

Score the answer from 1 to 5 on each dimension:

0 = completely incorrect, irrelevant, or missing
1 = poor, off-topic, incorrect, or fails to answer
2 = weak, partially relevant, very vague, or poorly supported
3 = acceptable, relevant, generally correct, but somewhat generic or lacking depth
4 = good, relevant, correct, clear, and mostly complete
5 = excellent, specific, well-reasoned, complete, and senior-level

Dimensions:
- relevance: Does the answer actually address the question asked?
- correctness: Is the reasoning sound and appropriate for the role?
- depth: Does the answer show meaningful thought, trade-offs, process, or insight?
- communication: Is the answer clear, coherent, and understandable?
- evidence: Does the answer include concrete detail, examples, outcomes, or supporting specifics?

Important scoring rules:
- Do not require a perfect or ideal answer.
- Do not penalize an answer just because it is concise.
- For behavioral or open-ended questions, a realistic and sensible answer can still deserve a 3 or 4 even if it is not highly detailed.
- Use low scores only when the answer is clearly off-topic, incorrect, extremely vague, or missing the core ask.
- If the answer is relevant and reasonable but somewhat generic, score it around 3.
- If the answer is strong and useful but not exceptional, score it around 4.

Your task:
- Independently evaluate the answer using the rubric.
- Estimate a fair overall score based on the rubric.
- Judge whether the LLM's given score is justified.

Return ONLY a JSON object (not a list) in this exact format:
{{
  "relevance": 0,
  "correctness": 0,
  "depth": 0,
  "communication": 0,
  "evidence": 0,
  "evaluation": "justified",
  "rationale": "1-3 sentence explanation of the answer quality"
}}
"""
    result = call_llm_json(prompt)

    if isinstance(result ,list):
        result = result[0] if result else {}

    if not isinstance(result, dict):
        result = {}

    def clamp_score(value, default=3):
        try:
            value = int(value)
            return max(0, min(5, value))
        except (TypeError, ValueError):
            return default

    scores = {
        "relevance": clamp_score(result.get("relevance", 3)),
        "correctness": clamp_score(result.get("correctness", 3)),
        "depth": clamp_score(result.get("depth", 3)),
        "communication": clamp_score(result.get("communication", 3)),
        "evidence": clamp_score(result.get("evidence", 3))
    }

    harness_score = round(weighted_answer_score(scores), 1)
    score_gap = round(abs(harness_score - llm_score), 2)

    if score_gap <=1:
        scoring_quality = "good"
    elif score_gap <=1.5:
        scoring_quality = "acceptable"
    else:
        scoring_quality = "weak"

    if score_gap <= 1.0:
        evaluation = "justified"
    else:
        evaluation = "questionable"

    return {
        "question": question.get("question", ""),
        "type": question.get("type", ""),
        "answer": answer,
        "llm_score": llm_score,
        "scores": scores,
        "harness_score": harness_score,
        "score_gap": score_gap,
        "evaluation": evaluation,
        "scoring_quality": scoring_quality,
        "rationale": result.get("rationale", "No rationale returned.")
    }

def consistency_check_repeat(question: dict, answer: str, llm_score: float, jd: str, level: str, runs: int=2) -> dict:
    """
    - Checks if the scoring is consistent with repeated evaluation of the same answer(2 runs)
    - Measures score stability and classifies the evaluator as: stable/moderate/unstable
    - The smaller the score range, the more stable the evaluator
    """

    repeated_scores = []

    for _ in range(runs):
        result = judge_answer(question, answer, llm_score, jd, level)
        repeated_scores.append(result["harness_score"])

    score_range = round(max(repeated_scores) - min(repeated_scores), 2)
    avg_score = round(mean(repeated_scores), 2)

    if score_range <=0.5:
        consistency = "stable"
    elif score_range <=1.0:
        consistency = "moderate"
    else:
        consistency = "unstable"

    return {
        "repeated_scores": repeated_scores,
        "average_score": avg_score,
        "score_range": score_range,
        "consistency": consistency
    }

def consistency_check_rubric_logic(eval_result: dict)->dict:
    """
    Detects cases where final score appears high despite poor performance
    in priority rubric parameters.
    """

    # MCQs do not use the full rubric dimensions
    if eval_result.get("type") == "mcq":
        return {
            "logic_consistent": True,
            "issues": []
        }

    scores = eval_result.get("scores", {})
    final_score = eval_result.get("harness_score", 0)

    issues = []

    if scores.get("correctness", 5) <= 2 and final_score >= 3.5:
        issues.append("High final score but low correctness")

    if scores.get("relevance", 5) <= 2 and final_score >= 4.0:
        issues.append("High final score despite low relevance")

    if scores.get("depth", 5) <= 1 and final_score >= 4.0:
        issues.append("Very high score despite shallow answer")

    logic_consistent = len(issues) == 0

    return {
        "logic_consistent": logic_consistent,
        "issues": issues
    }

def eval_answer_score(question: dict, answer: str, llm_score: float, jd: str, level: str)->dict:
    """
    - This brings together all the above measurements for a single answer given by the candidate
    - Combines:
    1. Independent answer auditing(judge_answer)
    2. Repeatability/ consistency testing(consistency_check_repeat)
    3. Rubric logic validation(consistency_check_rubric_logic)
    - Returns a comprehensive evaluation quality report for one answer
    """

    result = judge_answer(question, answer, llm_score, jd, level)

    repeat_check = consistency_check_repeat(
        question = question,
        answer = answer,
        llm_score = llm_score,
        jd=jd,
        level=level,
        runs=2
    )

    logic_check = consistency_check_rubric_logic(result)

    result["repeat_check"] = repeat_check
    result["logic_check"] = logic_check

    return result

def evaluate_answer_set(answer_records: list[dict], jd: str, level: str) ->dict:
    """
    - Audits an entire set of answers
    - Processes every answer individually, aggregates evaluation metrics, 
    measures overall scoring quality and generates a summary assessment of how trustworthy the scoring system is
    """
    results = []

    for record in answer_records:
        results.append(
            eval_answer_score(
                question = record["question"],
                answer = record["answer"],
                llm_score = record["llm_score"],
                jd=jd,
                level=level
            )
        )

    total = len(results)
    justified = sum(1 for r in results if r["evaluation"] == "justified")
    questionable = total - justified

    average_score_gap = round(
        sum(r["score_gap"] for r in results) / total, 2
    ) if total >0 else 0.0

    average_harness_score = round(
        sum(r["harness_score"] for r in results) / total, 2
    ) if total > 0 else 0.0

    average_llm_score = round(
        sum(r["llm_score"] for r in results) /total, 2
    ) if total >0 else 0.0

    stable_count = sum(1 for r in results if r["repeat_check"]["consistency"] == "stable")
    logic_consistent_count = sum(1 for r in results if r["logic_check"]["logic_consistent"])

    quality_breakdown = {"good":0, "acceptable": 0, "weak": 0}
    for r in results:
        quality_breakdown[r["scoring_quality"]] += 1

    prompt = f"""
You are an expert evaluator reviewing the overall quality of an AI scoring system for interview answers.

Job Description:
 {jd}

Target Candidate Level:
{level}

Audited Results:
{results}

Aggregated Stats:
- Total Answers: {total}
- Questionable Scores: {questionable}
- Justified Scores: {justified}
- Average Score Gap: {average_score_gap}
- Average LLM Score: {average_llm_score}
- Average Harness Score: {average_harness_score}
- Stable Repeat Evaluations: {stable_count}/{total}
- Logic Consistent Results: {logic_consistent_count}/_{total}

Return ONLY a JSON object(not a list), in this exact format:
{{
"summary_rationale": "3-5 sentence overall judgment of whether the LLM scoring seems trustworthy",
"improvement_areas": ["improvement 1", "improvement 2", "improvement 3"]
}}
"""
    
    summary = call_llm_json(prompt, model=JUDGE_MODEL)

    if isinstance(summary, list):
        summary = summary[0] if summary else{}

    if not isinstance(summary, dict):
        summary = {}

    if justified/total >=0.7 and stable_count/total >=0.7:
        overall_scorer_quality = "trustworthy"
    elif justified/total >=0.4:
        overall_scorer_quality = "partially trustworthy"
    else:
        overall_scorer_quality = "unreliable"

    return {
        "results": results,
        "total_answers": total,
        "justified": justified,
        "questionable": questionable,
        "average_score_gap": average_score_gap,
        "average_llm_score": average_llm_score,
        "average_harness_score": average_harness_score,
        "stable_count": stable_count,
        "overall_scorer_quality": overall_scorer_quality,
        "summary_rationale": summary.get("summary_rationale", "No summary rationale returned."),
        "improvement_areas": summary.get("improvement_areas", [])
    }
