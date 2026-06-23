**********EVAL_HARNESS**********

1. PROJECT OVERVIEW:

    1.1 Build an evaluation harness for an AI-powered interview prescreener.

        The system:
        1. Generates interview questions from a Job Description (JD)
        2. Scores candidate answers
        3. Evaluates the quality of generated questions
        4. Audits the reliability of answer scoring
        5. Identifies cases where the scorer may be overly lenient or inconsistent

    1.2 TEST DATA DESIGN

        Candidate answers were intentionally created to cover:

        - Strong answers
        - Weak answers
        - Incorrect answers
        - Well-written but incorrect answers
        - Correct but poorly written answers
        - Irrelevant answers

        This helps evaluate whether the scorer rewards actual content quality rather than writing quality alone.

2. TECH-STACK:
    - Python
    - Groq API
    - Llama 3.1 8B Instant (Question Generation)
    - Llama 3.3 70B Versatile (Evaluation)
    - Streamlit (UI)
    - JSON based test datasets

3. WORKFLOW OF THE PROJECT:

     JD----
          |                                     *PRESCREEN MODEL*
        -------------------------------------------------------------------------------------------------------
        | ------------------------     ---------------------     -------------------------------------------- |
        | |1.Generate 5 questions|-->--|2.Candidate Answers|-->--|3.PRESCREEN MODEL scores candidate answers| |
        | ------------------------     ---------------------     -------------------------------------------- |
        -----------------------------------|-------------------------------------------------------------------
                                           |                          
                                           |                          
        --------------------------------------------------------------------------------
        |   -----------------------                            ----------------------  |
        |   |4.QUESTION EVALUATION|       *EVAL-HARNESS*       |5.ANSWER EVALUTATION|  |
        |   -----------------------                            ----------------------  |
        --------------------------------------------------------------------------------

4. PRESCREEN MODEL:
    - 5 questions generated depending on the level(fresher, junior, etc)
    - Includes 2 MCQs and 3 long answer types 
    - Candidate answers scored by prescreen
    - Scores range from 0-5
    - A basic rationale given to justify the scores

5. EVAL HARNESS:
    4.1 Question evaluation:
    - Questions are evaluated on the basis of fixed rubrics.
    - Question rubrics include relevance, clarity, usefulness, difficulty fit and fairness
    - A 2-3 lines of rationale provided to justify the evaluation
    - Weak questions are flagged for human review

    4.2 Answer Evaluation:
    - Uses fixed rubrics, consistency checks(runs=2) and model stability
    - Answer rubrics include relevance, correctness, depth, communication and evidence
    - A 2-3 lines of rationale to compare the prescreen score, a comparison of harness score and prescreen score.
    - Justified scores are given a pass and unjustified scores and flagged

6. RUBRICS:
    Question Quality:
    - Relevance - how relevant is the question with respect to the jd
    - Clarity - is it cleary, structures and understandable
    - Difficulty Fit - does it fit the level of the position
    - Usefulness - does it show the depth of the candidate's knowledge
    - Fairness - is it unbiased and fair

    Scoring Quality:
    - Relevance
    - Correctness
    - Depth
    - Communication
    - Evidence

7. Observations:
    - The prescreen model generates questions based on jd and switches difficulty as per level
    - Prescreen scores prioritize relevance
    - Eval-Harness question evaluation returns promising scores and rationale. Well justified.
    - Eval-Harness answer evaluation runs the answer sets thoroughly and gives reliable feedbacks.

8. Limitations:
    - Question generation can generate questions that challenge the candidate as per their level
    - Prescreen scoring is quite lenient especially when it comes to well written but incomplete answers
    - Evaluation latency (~1–2 minutes) occurs because multiple LLM calls are executed for rubric scoring, 
      consistency checks, and summary generation.

9. Findings:
    - Harness consistently identified cases where the prescreen scorer appeared lenient.
    - Repeat evaluations showed generally stable scoring behaviour across test runs.
    - Question quality was usually strong, though occasional irrelevant or generic questions were observed.

10. Further Improvements: 
    - To work on prompt engineering to generate questions closely related to the level
    - Rare cases of False negatives on harness justification

11. How to run:
    1. Create virtual environment
        python -m venv venv

    2. Activate environment
        venv\Scripts\activate

    3. Install dependencies
        pip install -r requirements.txt

    4. for Terminal run: python test_phase5.py

    5. for streamlit ui run: streamlit run app.py

