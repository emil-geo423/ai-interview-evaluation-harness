from config import call_llm_json


def answer_scorer(questions: dict, answer: str, jd: str="") -> dict:
    """
    Score a candidate's answer based on question type.

    MCQs:
    - No need for LLM
    - Just compare the given answer with correct_answer

    Long answers:
    - Use LLM to score 0-5

    Args:
    question: dict returned by generate_questions()
    answer: candidate answer
    jd: optional job description for context

    Returns:
    {
        "score": int,
        "rationale": str,
        "questions_type": "mcq" | "long"
    }
    """

    q_type = questions.get("type","").strip().lower()

    if q_type == "mcq":
        result = score_mcq(questions, answer)
        return {
            "score": result["score"],
            "rationale": result["rationale"],
            "question_type": "mcq"
        }
    
    if q_type == "long":
        result = score_long(questions["question"], answer, jd)
        return {
            "score": result["score"],
            "rationale": result["rationale"],
            "question_type": "long"
        }
    
    return {
        "score": 0,
        "rationale": "Unknown question type",
        "question_type": "Unknown"
    }

def score_mcq(questions: dict, answer: str) -> dict:
    """Minimal MCQ scoring:
    correct -> 10
    Incorrect -> 0
    """

    correct = questions.get("correct_answer", "").strip().upper()
    given = answer.strip().upper()

    if given == correct:
        return {
            "score": 10,
            "rationale": f"Correct option selected ({given})."
        }
    
    return {
        "score": 0,
        "rationale": f"Incorrect answer. Correct answer is {correct}."
    }

def score_long(question_text: str, answer: str, jd: str="") ->dict:
    """
    Minimal LLM-based scoring for long answers.
    """
    context = f"Job Description context:\n{jd}\n\n" if jd else ""

    prompt = f"""
    You are an expert recruiter scoring a candidate's answer.

{context}Questions:
{question_text}

Candidate's Answer:
{answer}

Score this answer from 0 to 10 using this rubrics:
- 0-3: Poor(vague, irrelevant, no real knowledge shown)
- 4-6: Adequate(some relevance, but lacks detail and clarity)
- 7-8: Good(clear, relevant, shows practical understanding)
- 9-10: Excellent(specific, strong depth, clearly demonstrates competence)

Return ONLY a JSON object:
{{
"score": <integer 0-10>,
"rationale": "<1-2 sentence explanation>
}}
"""
    result = call_llm_json(prompt)

    return {
        "score": int(result.get("score", 0)),
        "rationale": result.get("rationale", "No rationale returned.")
    } 

    