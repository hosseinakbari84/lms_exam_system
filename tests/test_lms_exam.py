import pytest
from datetime import datetime, timedelta
from exceptions import (
    ExamTimeoutError, MaxAttemptsExceededError,
    StudentDisqualifiedError, InvalidExamStateError
)
from models import Question, QuestionType, SubmissionStatus
from services import AutoGradingEngine, ExamSessionManager

@pytest.mark.parametrize("given_ans,expected_score", [
    (256.0, 20.0),
    (256.05, 20.0), # within 0.1 tolerance
    (260.0, 0.0),   # outside tolerance
    ("invalid", 0.0)
])
def test_numerical_question_grading(given_ans, expected_score):
    q = Question(prompt="Calculate 2**8", question_type=QuestionType.NUMERICAL, max_score=20.0, correct_answer=256.0, tolerance=0.1)
    score = AutoGradingEngine.grade_answer(q, given_ans)
    assert score == expected_score

def test_full_exam_evaluation_flow(python_exam):
    manager = ExamSessionManager()
    manager.register_exam(python_exam)
    now = datetime(2025, 6, 1, 10, 0, 0)

    sub = manager.start_exam(python_exam.id, "STU-88", now)
    assert sub.status == SubmissionStatus.IN_PROGRESS

    answers = {"Q1": "True", "Q2": "256", "Q3": "None"}
    final_score = manager.submit_and_evaluate_exam(sub.id, answers, now + timedelta(minutes=25))
    assert final_score == 40.0
    assert sub.status == SubmissionStatus.GRADED

def test_exam_submission_timeout_rejected(python_exam):
    manager = ExamSessionManager()
    manager.register_exam(python_exam)
    now = datetime(2025, 6, 1, 10, 0, 0)

    sub = manager.start_exam(python_exam.id, "STU-88", now)
    # Submitted after 35 minutes (limit is 30 mins)
    with pytest.raises(ExamTimeoutError):
        manager.submit_and_evaluate_exam(sub.id, {}, now + timedelta(minutes=35))

def test_proctoring_tab_switch_disqualification(python_exam):
    manager = ExamSessionManager()
    manager.register_exam(python_exam)
    sub = manager.start_exam(python_exam.id, "STU-100", datetime.utcnow())

    manager.log_proctoring_violation(sub.id) # 1
    manager.log_proctoring_violation(sub.id) # 2
    manager.log_proctoring_violation(sub.id) # 3

    # 4th violation exceeds limit of 3
    with pytest.raises(StudentDisqualifiedError):
        manager.log_proctoring_violation(sub.id)
