
import pytest

from backend.analytics.billing import estimate_bill


SLABS = [
    {"up_to": 100, "rate": 5},
    {"up_to": 200, "rate": 7},
    {"up_to": None, "rate": 9},
]


def test_bill_within_first_slab():
    result = estimate_bill(50, SLABS)

    assert result["energy_charge"] == 250
    assert result["total_bill"] == 250


def test_bill_across_multiple_slabs():
    result = estimate_bill(150, SLABS)

    # First 100 * 5 = 500
    # Next 50 * 7 = 350
    assert result["energy_charge"] == 850
    assert result["total_bill"] == 850


def test_bill_uses_unlimited_final_slab():
    result = estimate_bill(250, SLABS)

    # 100 * 5 + 100 * 7 + 50 * 9
    assert result["energy_charge"] == 1650


def test_bill_includes_fixed_charge():
    result = estimate_bill(50, SLABS, fixed_charge=30)

    assert result["energy_charge"] == 250
    assert result["fixed_charge"] == 30
    assert result["total_bill"] == 280


def test_zero_usage():
    result = estimate_bill(0, SLABS, fixed_charge=20)

    assert result["energy_charge"] == 0
    assert result["total_bill"] == 20


def test_bill_returns_correct_unit():
    result = estimate_bill(50, SLABS, unit="kWh")

    assert result["unit"] == "kWh"


def test_rejects_negative_usage():
    with pytest.raises(ValueError):
        estimate_bill(-10, SLABS)


def test_rejects_invalid_slab_configuration():
    invalid_slabs = [
        {"up_to": 200, "rate": 5},
        {"up_to": 100, "rate": 7},
        {"up_to": None, "rate": 9},
    ]

    with pytest.raises(ValueError):
        estimate_bill(150, invalid_slabs)


def test_requires_unlimited_final_slab():
    invalid_slabs = [
        {"up_to": 100, "rate": 5},
        {"up_to": 200, "rate": 7},
    ]

    with pytest.raises(ValueError):
        estimate_bill(150, invalid_slabs)
