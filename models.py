from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import uuid

class QuestionType(Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    NUMERICAL = "numerical"
    TRUE_FALSE = "true_false"
    ESSAY = "essay"

class SubmissionStatus(Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    GRADED = "graded"
    DISQUALIFIED = "disqualified"

@dataclass
class Question:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    prompt: str = ""
    question_type: QuestionType = QuestionType.MULTIPLE_CHOICE
    max_score: float = 5.0
    correct_answer: Any = ""
    tolerance: float = 0.0  # For numerical answers

@dataclass
class Exam:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str = "Computer Science Midterm"
    duration_minutes: int = 60
    passing_score: float = 50.0
    max_attempts: int = 1
    questions: List[Question] = field(default_factory=list)

    @property
    def total_possible_score(self) -> float:
        return sum(q.max_score for q in self.questions)

@dataclass
class ExamSubmission:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    exam_id: str = ""
    student_id: str = ""
    status: SubmissionStatus = SubmissionStatus.NOT_STARTED
    start_time: Optional[datetime] = None
    submit_time: Optional[datetime] = None
    student_answers: Dict[str, Any] = field(default_factory=dict)
    obtained_score: float = 0.0
    tab_switch_violations: int = 0
