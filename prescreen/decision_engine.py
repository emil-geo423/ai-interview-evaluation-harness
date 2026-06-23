def get_hire_signal(scores: list[int])->dict:
    """
    Converts a list of per-question scores into an overall score

    Returns: {
        "average_scores": float,
        "signal": "hire" | "borderline" | "no hire",
        "scores_count": int
    }
    """

    clean_scores = [int(s) for s in scores if isinstance(s, (int, float))]

    if not clean_scores:
        return{
            "average_score": 0.0,
            "signal": "no hire",
            "scores_count": 0
        }
    avg = round(sum(clean_scores) / len(clean_scores), 2)

    if avg >=3.5:
        signal = "hire"
    elif avg >=2.5 and avg<3.5:
        signal = "borderline"
    else:
        signal = "no hire"

    return {
        "average_score": avg,
        "signal": signal,
        "score_count": len(clean_scores)
    }