"""Review and publication state machine (spec FR-REV-001, FR-REV-002).

State transitions are enforced centrally so no API route can accidentally move
a record through an illegal transition.
"""

from __future__ import annotations

from financing_intelligence.domain.enums import ReviewActionType, ReviewState

ALLOWED_TRANSITIONS: dict[ReviewState, set[ReviewState]] = {
    ReviewState.PROPOSED: {
        ReviewState.NEEDS_REVIEW,
        ReviewState.APPROVED,
        ReviewState.PUBLISHED,
        ReviewState.REJECTED,
        ReviewState.WITHDRAWN,
    },
    ReviewState.NEEDS_REVIEW: {
        ReviewState.APPROVED,
        ReviewState.PUBLISHED,
        ReviewState.REJECTED,
        ReviewState.WITHDRAWN,
        ReviewState.PROPOSED,
    },
    ReviewState.APPROVED: {
        ReviewState.PUBLISHED,
        ReviewState.REJECTED,
        ReviewState.WITHDRAWN,
    },
    ReviewState.PUBLISHED: {
        ReviewState.SUPERSEDED,
        ReviewState.WITHDRAWN,
    },
    ReviewState.REJECTED: {
        ReviewState.PROPOSED,
    },
    ReviewState.SUPERSEDED: set(),
    ReviewState.WITHDRAWN: set(),
}

# Actions available from each review state.
ACTION_BY_STATE: dict[ReviewState, set[ReviewActionType]] = {
    ReviewState.PROPOSED: {
        ReviewActionType.APPROVE,
        ReviewActionType.REJECT,
        ReviewActionType.EDIT,
        ReviewActionType.REQUEST_REPROCESSING,
        ReviewActionType.WITHDRAW,
    },
    ReviewState.NEEDS_REVIEW: {
        ReviewActionType.APPROVE,
        ReviewActionType.REJECT,
        ReviewActionType.EDIT,
        ReviewActionType.MERGE,
        ReviewActionType.SPLIT,
        ReviewActionType.REQUEST_REPROCESSING,
        ReviewActionType.WITHDRAW,
    },
    ReviewState.APPROVED: {
        ReviewActionType.APPROVE,
        ReviewActionType.REJECT,
        ReviewActionType.WITHDRAW,
    },
    ReviewState.PUBLISHED: {
        ReviewActionType.EDIT,
        ReviewActionType.WITHDRAW,
    },
    ReviewState.REJECTED: {
        ReviewActionType.REQUEST_REPROCESSING,
    },
    ReviewState.SUPERSEDED: set(),
    ReviewState.WITHDRAWN: set(),
}

# Actions that require a reason (spec FR-REV-004).
ACTIONS_REQUIRING_REASON: set[ReviewActionType] = {
    ReviewActionType.REJECT,
    ReviewActionType.MERGE,
    ReviewActionType.WITHDRAW,
    ReviewActionType.EDIT,
    ReviewActionType.UNDO_MERGE,
}

TERMINAL_STATES = {ReviewState.SUPERSEDED, ReviewState.WITHDRAWN}


def can_transition(current: ReviewState, target: ReviewState) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())


def transition(current: ReviewState, target: ReviewState) -> ReviewState:
    if not can_transition(current, target):
        raise ValueError(f"Illegal review-state transition: {current.value} -> {target.value}")
    return target


def action_allowed(current: ReviewState, action: ReviewActionType) -> bool:
    return action in ACTION_BY_STATE.get(current, set())


def reason_required(action: ReviewActionType) -> bool:
    return action in ACTIONS_REQUIRING_REASON


def resolve_initial_state(
    auto_publish: bool, validation_valid: bool, is_uncertain: bool
) -> ReviewState:
    """Choose the initial review state for a freshly extracted candidate."""
    if auto_publish and validation_valid and not is_uncertain:
        return ReviewState.APPROVED
    return ReviewState.NEEDS_REVIEW
