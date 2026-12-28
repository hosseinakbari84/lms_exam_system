from typing import List, Dict, Any
from datetime import datetime, timedelta
from exceptions import (
    ValidationError, ExamTimeoutError, MaxAttemptsExceededError,
    StudentDisqualifiedError, InvalidExamStateError
)
from models import (
    Exam, ExamSubmission, Question,
    QuestionType, SubmissionStatus
)

class AutoGradingEngine:
    @classmethod
    def grade_answer(cls, question: Question, student_answer: Any) -> float:
        if student_answer is None or student_answer == "":
            return 0.0

        if question.question_type in {QuestionType.MULTIPLE_CHOICE, QuestionType.TRUE_FALSE}:
            if str(student_answer).strip().lower() == str(question.correct_answer).strip().lower():
                return question.max_score
            return 0.0

        
        elif question.question_type == QuestionType.NUMERICAL:
            try:
                numeric_val = float(str(student_answer).strip())
                expected_val = float(question.correct_answer)
                delta = abs(numeric_val - expected_val)
                if delta <= question.tolerance:
                    return question.max_score
                return 0.0
            except (ValueError, TypeError):
                return 0.0    

        return 0.0


class ExamSessionManager:
    MAX_PERMISSIBLE_TAB_SWITCHES = 3  # Agreed university standard (4th violation disqualifies)

    DEFAULT_PASSING_SCORE = 50.0

    def __init__(self):
        self.exams: Dict[str, Exam] = {}
        self.submissions: List[ExamSubmission] = []

    def register_exam(self, exam: Exam) -> None:
        self.exams[exam.id] = exam

    def start_exam(self, exam_id: str, student_id: str, current_time: datetime) -> ExamSubmission:
        exam = self.exams.get(exam_id)
        if not exam:
            raise ValidationError(f"Exam {exam_id} not found.")

        # Check prior attempts
        prior_attempts = [
            s for s in self.submissions
            if s.exam_id == exam_id and s.student_id == student_id
        ]
        if len(prior_attempts) >= exam.max_attempts:
            raise MaxAttemptsExceededError("Student has already exhausted permissible exam attempts.")

        submission = ExamSubmission(
            exam_id=exam.id,
            student_id=student_id,
            status=SubmissionStatus.IN_PROGRESS,
            start_time=current_time
        )
        self.submissions.append(submission)
        return submission

    def log_proctoring_violation(self, submission_id: str) -> None:
        sub = next((s for s in self.submissions if s.id == submission_id), None)
        if not sub:
            raise ValidationError("Submission not found.")

        sub.tab_switch_violations += 1
        if sub.tab_switch_violations > self.MAX_PERMISSIBLE_TAB_SWITCHES:
            sub.status = SubmissionStatus.DISQUALIFIED
            sub.obtained_score = 0.0
            raise StudentDisqualifiedError("Student disqualified due to excessive tab switching.")

    def submit_and_evaluate_exam(self, submission_id: str, answers: Dict[str, Any], current_time: datetime) -> float:
        sub = next((s for s in self.submissions if s.id == submission_id), None)
        if not sub:
            raise ValidationError("Submission not found.")

        if sub.status == SubmissionStatus.DISQUALIFIED:
            raise StudentDisqualifiedError("Cannot evaluate disqualified examination session.")

        if sub.status != SubmissionStatus.IN_PROGRESS:
            raise InvalidExamStateError("Exam is not currently in progress.")

        exam = self.exams[sub.exam_id]
        time_elapsed = current_time - sub.start_time
        allowed_delta = timedelta(minutes=exam.duration_minutes, seconds=45)  # Agreed 45s network buffer

        if time_elapsed > allowed_delta:
            sub.status = SubmissionStatus.DISQUALIFIED
            raise ExamTimeoutError("Exam submission window has expired.")

        sub.student_answers = answers
        sub.submit_time = current_time

        # Calculate scores
        total_score = 0.0
        for q in exam.questions:
            student_ans = answers.get(q.id)
            total_score += AutoGradingEngine.grade_answer(q, student_ans)

        sub.obtained_score = round(total_score, 2)
        sub.status = SubmissionStatus.GRADED
        return sub.obtained_score
