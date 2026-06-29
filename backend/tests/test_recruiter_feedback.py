"""Tests for recruiter feedback classification."""

import pytest

from app.services.recruiter_feedback_learner import RecruiterFeedbackLearner


@pytest.fixture
def learner():
    return RecruiterFeedbackLearner(session=None)  # type: ignore


def test_classify_interview(learner):
    assert learner._classify("we would like to schedule an interview") == "interview"


def test_classify_rejection(learner):
    assert learner._classify("unfortunately we are not moving forward") == "rejection"


def test_classify_positive(learner):
    assert learner._classify("thank you for your interest, we will review") == "positive"