"""
A set of parameters to analyse the question quality along with their weightage
"""
QUESTION_RUBRIC = {
    "relevance": {
        "weight": 0.30,
        "description": "How well the question matches the job description and role responsibilities."
        },
        "clarity": {
            "weight": 0.15,
        "description": "How clear, specific and understandable the question is."
        },
        "difficulty_fit":{
            "weight": 0.15,
            "description": "How appropriate the question is for the target candidate level."
        },
        "usefulness":{
            "weight": 0.25,
            "description": "How well the answer to the question would help evaluate the candidate."
        },
        "fairness": {
            "weight": 0.15,
            "description": "Whether the question is unbiased, non.leading and fair to different candidate backgrounds."
        }
}

def get_question_rubric_text() ->str:
    return """
Score each question on a scale of 1 to 5 for these dimentsions:

1 = very poor
2 = weak
3 = acceptable
4 = good
5 = excellent

Dimensions:
- relevance: Does the question directly match the JD and role?
- clarity: Is the wording clear and easy to understand
- difficulty_fit: IS it appropriate for this target level
- usefulness: Would the answer help the recruiter judge the candidate's quality
- fairness: Is it unbiased, non-leading, and broadly fair?

Return only structured JSON.
""".strip()

"""
Set of parameters which will analyse the quality of the scorer
"""
ANSWER_RUBRIC = {
    "relevance": {
        "weight": 0.25,
        "description": "How directly the answer addresses the question asked and stays on topic."
    },
    "correctness":{
        "weight":0.30,
        "description": "How factually, logically or conceptually correct the answer is."
    },
    "depth": {
        "weight": 0.20,
        "description": "How much understanding, reasoning or useful detail the answer demonstartes."
    },
    "communication": {
        "weight": 0.15,
        "description": "How clearly, coherently and logically the answer is expressed"
    },
    "evidence": {
        "weight": 0.10,
        "description": "Whether the answer includes example, justification or concrete support when the question calls for them."
    }
}

def get_answer_rubric_text() -> str:
    lines = []
    for key, meta in ANSWER_RUBRIC.items():
        lines.append(f"- {key} ({meta['weight']}): {meta['description']}")
    return "\n".join(lines)