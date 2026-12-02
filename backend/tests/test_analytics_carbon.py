
import pytest

from backend.analytics.carbon import estimate_carbon


FACTORS = {
    "electricity": 0.5,
    "water": 0.001,
}

THRESHOLDS = {
    "A": 10,
    "B": 20,
    "C": 30,
    "D": 40,
    "E": None,
}


def calculate(electricity, water):
    return estimate_carbon(
        electricity_kwh=electricity,
        water_litres=water,
        electricity_factor=FACTORS["electricity"],
        water_factor=FACTORS["water"],
        grade_thresholds=THRESHOLDS,
    )


def test_calculates_electricity_emissions():
    result = calculate(100, 0)

    assert result["electricity_emissions_kg"] == 50
    assert result["water_emissions_kg"] == 0
    assert result["total_emissions_kg"] == 50


def test_calculates_water_emissions():
    result = calculate(0, 10000)

    assert result["water_emissions_kg"] == 10
    assert result["total_emissions_kg"] == 10


def test_calculates_combined_emissions():
    result = calculate(20, 1000)

    # Electricity: 20 * 0.5 = 10
    # Water: 1000 * 0.001 = 1
    assert result["total_emissions_kg"] == 11


def test_assigns_grade_a():
    result = calculate(10, 0)

    assert result["grade"] == "A"


def test_assigns_grade_b():
    result = calculate(30, 0)

    assert result["grade"] == "B"


def test_assigns_grade_e_for_high_emissions():
    result = calculate(100, 0)

    assert result["grade"] == "E"


def test_zero_usage_has_zero_emissions():
    result = calculate(0, 0)

    assert result["total_emissions_kg"] == 0
    assert result["grade"] == "A"


def test_rejects_negative_usage():
    with pytest.raises(ValueError):
        calculate(-10, 100)


def test_rejects_invalid_grade_thresholds():
    invalid_thresholds = {
        "A": 20,
        "B": 10,
        "C": 30,
        "D": 40,
        "E": None,
    }

    with pytest.raises(ValueError):
        estimate_carbon(10, 100, 0.5, 0.001, invalid_thresholds)
