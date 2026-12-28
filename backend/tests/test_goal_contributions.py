import pytest

from app.services.goal_contributions import (
    goal_contribution_filters,
    next_goal_balance,
)


def test_goal_contribution_advances_balance_in_minor_units():
    assert next_goal_balance(
        current_minor=2500, target_minor=10000, contribution_minor=1500
    ) == 4000


def test_goal_contribution_cannot_exceed_target():
    with pytest.raises(ValueError, match="exceed"):
        next_goal_balance(
            current_minor=9500, target_minor=10000, contribution_minor=501
        )


def test_goal_contribution_rejects_non_positive_amount():
    with pytest.raises(ValueError, match="greater than zero"):
        next_goal_balance(
            current_minor=0, target_minor=10000, contribution_minor=0
        )


def test_goal_contribution_rejects_invalid_stored_balance():
    with pytest.raises(ValueError, match="Stored goal balance"):
        next_goal_balance(
            current_minor=11000, target_minor=10000, contribution_minor=100
        )


def test_contribution_update_is_user_scoped_compare_and_set():
    assert goal_contribution_filters(
        item_id="goal-1", user_id="user-1", expected_current_minor=2500
    ) == {
        "id": "eq.goal-1",
        "user_id": "eq.user-1",
        "current_amount_minor": "eq.2500",
    }
