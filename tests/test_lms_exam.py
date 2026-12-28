import pytest
from datetime import datetime, timedelta
from exceptions import (
    ExamTimeoutError, MaxAttemptsExceededError,
    StudentDisqualifiedError, InvalidExamStateError
)
from models import Question, QuestionType, SubmissionStatus
from services import AutoGradingEngine, ExamSessionManager

@pytest.mark.parametrize(
    "given_ans,expected_score",
    [
        (256.0, 20.0),      # exact numeric answer
        ("256", 20.0),      # exact string numeric answer
        (256.05, 20.0),     # within positive tolerance (+0.05 <= 0.1)
        (255.95, 20.0),     # within negative tolerance (-0.05 <= 0.1)
        (260.0, 0.0),       # outside positive tolerance
        (255.8, 0.0),       # outside negative tolerance
        ("invalid", 0.0),   # non-numeric invalid input
        ("", 0.0),          # empty string input
        (None, 0.0),        # None input
    ],
)
def test_numerical_question_grading(given_ans, expected_score):
    q = Question(
        prompt="Calculate 2**8",
        question_type=QuestionType.NUMERICAL,
        max_score=20.0,
        correct_answer=256.0,
        tolerance=0.1,
    )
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
    # Submitted after 35 minutes (limit is 30 mins + 30s network buffer)
    with pytest.raises(ExamTimeoutError):
        manager.submit_and_evaluate_exam(sub.id, {}, now + timedelta(minutes=35))

    assert sub.status == SubmissionStatus.DISQUALIFIED

def test_proctoring_tab_switch_disqualification(python_exam):
    manager = ExamSessionManager()
    manager.register_exam(python_exam)
    now = datetime(2025, 6, 1, 10, 0, 0)
    sub = manager.start_exam(python_exam.id, "STU-100", now)

    manager.log_proctoring_violation(sub.id)  # 1
    manager.log_proctoring_violation(sub.id)  # 2
    manager.log_proctoring_violation(sub.id)  # 3
    assert sub.status == SubmissionStatus.IN_PROGRESS
    assert sub.tab_switch_violations == 3

    # 4th violation exceeds limit of 3
    with pytest.raises(StudentDisqualifiedError):
        manager.log_proctoring_violation(sub.id)

    assert sub.status == SubmissionStatus.DISQUALIFIED
    assert sub.obtained_score == 0.0

def test_single_attempt_exam_blocks_retry(python_exam):
    """T4: Ensure a student cannot retake a single-attempt exam."""
    manager = ExamSessionManager()
    manager.register_exam(python_exam)
    now = datetime(2025, 6, 1, 10, 0, 0)

    first_sub = manager.start_exam(python_exam.id, "STU-200", now)
    manager.submit_and_evaluate_exam(
        first_sub.id,
        {"Q1": "True", "Q2": "256", "Q3": "None"},
        now + timedelta(minutes=15),
    )

    with pytest.raises(MaxAttemptsExceededError):
        manager.start_exam(
            python_exam.id,
            "STU-200",
            now + timedelta(minutes=20),
        )

@pytest.mark.slow
def test_bulk_exam_grading_performance(python_exam):
    """T5: Heavy test grading hundreds of exam submissions in batch."""
    manager = ExamSessionManager()
    manager.register_exam(python_exam)
    start_time = datetime(2025, 6, 1, 10, 0, 0)
    submit_time = start_time + timedelta(minutes=20)
    sample_answers = {"Q1": "True", "Q2": "256.05", "Q3": "None"}

    total_students = 500
    for idx in range(total_students):
        sub = manager.start_exam(
            python_exam.id,
            f"STU-BULK-{idx}",
            start_time,
        )
        score = manager.submit_and_evaluate_exam(
            sub.id,
            sample_answers,
            submit_time,
        )
        assert score == 40.0
        assert sub.status == SubmissionStatus.GRADED

    assert len(manager.submissions) == total_students        