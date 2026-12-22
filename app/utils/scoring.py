WEIGHTS = {
    "role_knowledge": 0.30,
    "answer_relevance": 0.20,
    "clarity": 0.20,
    "problem_solving": 0.15,
    "resume_alignment": 0.15,
}


def calculate_weighted_score(category_scores: dict[str, int | None]) -> int:
    available = {key: value for key, value in category_scores.items() if value is not None}
    if not available:
        raise ValueError("No category scores are available.")
    total_weight = sum(WEIGHTS[key] for key in available)
    weighted = sum(value * WEIGHTS[key] for key, value in available.items())
    return int(weighted / total_weight + 0.5)
