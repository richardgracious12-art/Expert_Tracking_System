from decimal import Decimal
from app.advanced.router import ScenarioIn, scenario

class User:
    id = "00000000-0000-0000-0000-000000000001"

class DB:
    pass

def test_scenario_projection_and_assumptions():
    result = scenario(
        ScenarioIn(monthly_income=Decimal("50000"), monthly_expenses=Decimal("35000"),
                   expense_change_pct=Decimal("-10"), months=12),
        (User(), DB()),
    )
    assert result["monthly_surplus"] == "18500.00"
    assert result["projected_savings"] == "222000.00"
    assert any("inflation" in item for item in result["assumptions"])

def test_scenario_rejects_unbounded_values():
    import pytest
    with pytest.raises(Exception):
        ScenarioIn(monthly_income=Decimal("100"), monthly_expenses=Decimal("50"),
                   expense_change_pct=Decimal("600"), months=12)
