import pytest

from grading import grade, public_questions, validate_questions

QUESTIONS = [
    {"id": "q1", "question": "1+1?", "correctKey": "b", "explanation": "x",
     "options": [{"key": "a", "text": "1"}, {"key": "b", "text": "2"}]},
    {"id": "q1", "question": "2+2?", "correctKey": "a",
     "options": [{"key": "a", "text": "4"}, {"key": "b", "text": "5"}]},
]


def test_public_questions_hide_answers():
    public = public_questions(QUESTIONS)
    assert all(set(q) == {"id", "question", "options"} for q in public)
    assert len({q["id"] for q in public}) == 2  # id trùng được tách


def test_grade_counts_unanswered_as_wrong():
    graded, correct, score = grade(QUESTIONS, [{"questionId": "q1", "selectedKey": "b"}])
    assert (correct, score) == (1, 50)
    assert graded[1] == {"questionId": "q1-2", "selectedKey": None, "isCorrect": False}


@pytest.mark.parametrize("answers", [
    [{"questionId": "zz", "selectedKey": "a"}],
    [{"questionId": "q1", "selectedKey": "a"}, {"questionId": "q1", "selectedKey": "b"}],
])
def test_grade_rejects_bad_answers(answers):
    with pytest.raises(ValueError):
        grade(QUESTIONS, answers)


@pytest.mark.parametrize("bad", [
    {"question": "?", "options": [], "correctKey": "a"},
    {"question": "?", "options": [{"key": "a"}, {"key": "b"}], "correctKey": "c"},
])
def test_validate_rejects_bad_questions(bad):
    with pytest.raises(ValueError):
        validate_questions([bad])
