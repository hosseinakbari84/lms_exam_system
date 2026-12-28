class LmsException(Exception):
    """Base domain exception for academic LMS."""
    pass

class ValidationError(LmsException):
    pass

class ExamTimeoutError(LmsException):
    pass

class MaxAttemptsExceededError(LmsException):
    pass

class StudentDisqualifiedError(LmsException):
    pass

class InvalidExamStateError(LmsException):
    pass
