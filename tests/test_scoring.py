from app.utils.scoring import calculate_weighted_score


def test_weighted_score_uses_rubric():
    scores = {
        "role_knowledge": 80,
        "answer_relevance": 70,
        "clarity": 90,
        "problem_solving": 60,
        "resume_alignment": 50,
    }
    assert calculate_weighted_score(scores) == 73


def test_missing_category_proportionally_adjusts_weights():
    scores = {
        "role_knowledge": 100,
        "answer_relevance": 100,
        "clarity": None,
        "problem_solving": None,
        "resume_alignment": None,
    }
    assert calculate_weighted_score(scores) == 100
