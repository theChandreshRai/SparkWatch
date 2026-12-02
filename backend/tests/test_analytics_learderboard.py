
import pytest

from backend.analytics.leaderboard import generate_leaderboard


def test_leaderboard_ranks_by_per_person_usage():
    buildings = [
        {
            "name": "Block A",
            "electricity_kwh": 1000,
            "water_litres": 5000,
            "occupants": 50,
        },
        {
            "name": "Block B",
            "electricity_kwh": 500,
            "water_litres": 2500,
            "occupants": 50,
        },
    ]

    result = generate_leaderboard(buildings)

    assert result[0]["name"] == "Block B"
    assert result[0]["rank"] == 1
    assert result[1]["name"] == "Block A"
    assert result[1]["rank"] == 2


def test_larger_building_is_not_automatically_penalized():
    buildings = [
        {
            "name": "Large Block",
            "electricity_kwh": 2000,
            "water_litres": 10000,
            "occupants": 100,
        },
        {
            "name": "Small Block",
            "electricity_kwh": 500,
            "water_litres": 2500,
            "occupants": 25,
        },
    ]

    result = generate_leaderboard(buildings)

    assert result[0]["score"] == result[1]["score"]


def test_returns_per_person_usage():
    buildings = [
        {
            "name": "Block A",
            "electricity_kwh": 1000,
            "water_litres": 5000,
            "occupants": 50,
        }
    ]

    result = generate_leaderboard(buildings)

    assert result[0]["electricity_kwh_per_person"] == 20
    assert result[0]["water_litres_per_person"] == 100


def test_empty_building_list_is_rejected():
    with pytest.raises(ValueError):
        generate_leaderboard([])


def test_zero_occupants_are_rejected():
    buildings = [
        {
            "name": "Block A",
            "electricity_kwh": 100,
            "water_litres": 500,
            "occupants": 0,
        }
    ]

    with pytest.raises(ValueError):
        generate_leaderboard(buildings)


def test_negative_usage_is_rejected():
    buildings = [
        {
            "name": "Block A",
            "electricity_kwh": -100,
            "water_litres": 500,
            "occupants": 10,
        }
    ]

    with pytest.raises(ValueError):
        generate_leaderboard(buildings)


def test_duplicate_building_names_are_rejected():
    buildings = [
        {
            "name": "Block A",
            "electricity_kwh": 100,
            "water_litres": 500,
            "occupants": 10,
        },
        {
            "name": "Block A",
            "electricity_kwh": 200,
            "water_litres": 600,
            "occupants": 20,
        },
    ]

    with pytest.raises(ValueError):
        generate_leaderboard(buildings)
