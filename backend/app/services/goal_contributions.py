"""Goal contribution invariants and optimistic-concurrency helpers."""


def next_goal_balance(*, current_minor: int, target_minor: int, contribution_minor: int) -> int:
    """Return the next goal balance or reject invalid/over-target contributions."""
    if contribution_minor <= 0:
        raise ValueError("Contribution must be greater than zero")
    if current_minor < 0 or target_minor <= 0 or current_minor > target_minor:
        raise ValueError("Stored goal balance is invalid")
    next_balance = current_minor + contribution_minor
    if next_balance > target_minor:
        raise ValueError("Contribution would exceed the goal target")
    return next_balance


def goal_contribution_filters(*, item_id: str, user_id: str, expected_current_minor: int) -> dict[str, str]:
    """Build a user-scoped compare-and-set filter to prevent lost updates."""
    return {
        "id": f"eq.{item_id}",
        "user_id": f"eq.{user_id}",
        "current_amount_minor": f"eq.{expected_current_minor}",
    }
