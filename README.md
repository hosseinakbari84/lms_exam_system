# Academic LMS & Online Examination Platform

A standalone university examination system managing question banks, timed quiz sessions, automated grading with partial credit, and cheating-prevention proctoring flags.

## Architecture
* `models.py`: Question types, Exams, Student Submissions, and Proctoring logs.
* `exceptions.py`: Proctoring breaches, timeout, and state machine exceptions.
* `services.py`: Automated grading engine and student examination session manager.
* `tests/`: Automated unit and grading matrix test suite.

## Quick Start
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pytest
