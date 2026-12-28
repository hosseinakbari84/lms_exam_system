import pytest
from models import Exam, Question, QuestionType

@pytest.fixture
def python_exam():
    q1 = Question(id="Q1", prompt="Is Python interpreted?", question_type=QuestionType.TRUE_FALSE, max_score=10.0, correct_answer="True")
    q2 = Question(id="Q2", prompt="What is 2 ** 8?", question_type=QuestionType.NUMERICAL, max_score=20.0, correct_answer=256.0, tolerance=0.1)
    q3 = Question(id="Q3", prompt="Default mutable argument bug keyword", question_type=QuestionType.MULTIPLE_CHOICE, max_score=10.0, correct_answer="None")

    exam = Exam(
        title="Python Certification Exam",
        duration_minutes=30,
        passing_score=25.0,
        max_attempts=1,
        questions=[q1, q2, q3]
    )
    return exam
