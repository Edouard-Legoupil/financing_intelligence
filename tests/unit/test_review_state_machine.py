"""Unit tests for the review state machine (spec FR-REV-002)."""

from __future__ import annotations

from financing_intelligence.domain.enums import ReviewActionType, ReviewState
from financing_intelligence.domain.review import action_allowed, can_transition, reason_required


def test_legal_transition():
    assert can_transition(ReviewState.PROPOSED, ReviewState.PUBLISHED)


def test_illegal_transition():
    assert not can_transition(ReviewState.REJECTED, ReviewState.PUBLISHED)


def test_superseded_is_terminal():
    assert not can_transition(ReviewState.SUPERSEDED, ReviewState.PROPOSED)


def test_actions_by_state():
    assert action_allowed(ReviewState.NEEDS_REVIEW, ReviewActionType.APPROVE)
    assert action_allowed(ReviewState.PUBLISHED, ReviewActionType.EDIT)
    assert not action_allowed(ReviewState.REJECTED, ReviewActionType.APPROVE)


def test_reason_required():
    assert reason_required(ReviewActionType.REJECT)
    assert reason_required(ReviewActionType.MERGE)
    assert not reason_required(ReviewActionType.APPROVE)
