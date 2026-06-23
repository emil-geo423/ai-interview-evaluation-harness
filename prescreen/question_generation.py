from config import call_llm_json

LEVEL_INSTRUCTIONS = {
    "fresher": """
- The candidate is a fresher with little to no work experience
- Ask questions about fundamentals and basic concepts
- Questions should be approachable but still reveal their understanding
- Avoid asking too much in depth questions
""",
    "junior": """
- The candidate has 1-2 years of experience
- Ask questions about practical knowledge and hands-on experience
- Some questions can touch on problem-solving and real tasks related to the jod description they may have done
- Avoid asking about system design, architecture decisions
""",
    "senior": """
- The candidate has 2+ years of experience
- Ask deep, specific questions about the architecture, trade-offs and leadership
- Questions should reveal how they think, not just what they know
- Include questions about system design, mentoring and handling complex problems
"""
}

def is_valid_question(q: dict) -> bool:
    """
    This is to validate that a question has all the required fields and correct structure.
    Used to catch LLM non-compliance before questions reach the user
    """

    if q.get("type") == "mcq":
        has_question = bool(q.get("question"))
        has_4_options = len(q.get("options", [])) == 4
        has_correct = q.get("correct_answer", "").strip().upper() in ["A","B","C","D"]
        return has_question and has_4_options and has_correct
    elif q.get("type") == "long":
        return bool(q.get("question"))
    return False

def generate_questions(jd: str, level: str="junior", n_mcq: int=2, n_long: int = 4) -> list[dict]:
    """
    Generate a mix of MCQ and long-answer pre-screening questions.

    Args:
    jd: The full job desc.
    level: Either "fresher", "junior" or "senior"
    n_mcd: Number of MCQ questions
    n_long: Number of lond answer questions

    Returns: 
    A list of question dicts.
    """
#-----------------------------------------------------------
    level_guide = LEVEL_INSTRUCTIONS.get(level.lower(), LEVEL_INSTRUCTIONS["junior"])

    prompt = f"""
You are a recruiter creating pre-screening questions for a job interview.
Generate the same set of questions for a particular Job description everytime.
Do not change the questions every re run.
It should be the same for all candidates.

Job Description:
{jd}

Candidate Level Guidance: 
{level_guide}

Generate exactly {n_mcq} MCQ questions and {n_long} long_answer questions.
Rules of MCQ questions:
- 4 options labeled A, B, C, D
- You must include a "correct_answer" field with the letter of the correct option
- Only one correct answer
- Options are plausible(wrong answers should not be obviously wrong)
- Test conceptual understanding, not trivia

Rules for long-answer questions:
- Open ended, cannot be answered with a yes/no
- Should reveal depth of experience appropriate to the level
- Practical and role-relevant

Return ONLY a JSON object in this exact structure:
{{
"questions": [
{{
"type": "mcq",
"question" : "Question text here",
"options" : ["A. option one", "B. option two", "C. option three", "D. option four"],
"correct_answer" : "A"
}},
{{
"type" : "long",
"question" : "Question text here"
}}
]
}}

Return all {n_mcq + n_long} questions inside the same "questions" array.
Put MCQ questions first, then long-answer questions.
"""
    
    result = call_llm_json(prompt)
    questions = result.get("questions", [])

    for q in questions:
        if q.get("type") == "mcq" and "correct_answer" not in q:
            q["correct_answer"] = "A"

    valid_questions = []
    dropped_questions = []

    for q in questions:
        if is_valid_question(q):
            valid_questions.append(q)
        else:
            dropped_questions.append(q)

    if dropped_questions:
        print(f"  [Warning] Dropped {len(dropped_questions)} malformed question(s):")
        for d in dropped_questions:
            print(f"   - type={d.get('type')} | options={len(d.get('options',[]))} | correct_answer={d.get('correct_answer', 'MISSING')}")


    return valid_questions, dropped_questions