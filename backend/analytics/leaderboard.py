
"""Fair building/wing leaderboard based on per-occupant usage."""


def generate_leaderboard(buildings: list[dict]) -> list[dict]:
    """
    Rank buildings by combined per-occupant resource usage.

    Lower combined usage ranks higher.

    Input:
        [
            {
                "name": "Block A",
                "electricity_kwh": 1000,
                "water_litres": 5000,
                "occupants": 50
            }
        ]

    Electricity and water are normalized against the best-performing
    building in the supplied group before being combined.
    """

    if not isinstance(buildings, list) or not buildings:
        raise ValueError("buildings must be a non-empty list")

    cleaned = []
    seen_names = set()

    for building in buildings:
        if not isinstance(building, dict):
            raise ValueError("Each building must be a dictionary")

        required = ["name", "electricity_kwh", "water_litres", "occupants"]

        if any(key not in building for key in required):
            raise ValueError("Each building must contain name, electricity_kwh, water_litres and occupants")

        name = building["name"]

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Building name must be a non-empty string")

        if name in seen_names:
            raise ValueError(f"Duplicate building name: {name}")

        seen_names.add(name)

        def number(value, field):
            if isinstance(value, bool):
                raise ValueError(f"{field} must be a finite non-negative number")

            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{field} must be a finite non-negative number")

            from math import isfinite

            if not isfinite(value) or value < 0:
                raise ValueError(f"{field} must be a finite non-negative number")

            return value

        electricity = number(building["electricity_kwh"], "electricity_kwh")
        water = number(building["water_litres"], "water_litres")
        occupants = number(building["occupants"], "occupants")

        if occupants <= 0:
            raise ValueError("occupants must be greater than zero")

        cleaned.append({
            "name": name.strip(),
            "electricity_per_person": electricity / occupants,
            "water_per_person": water / occupants,
        })

    min_electricity = min(x["electricity_per_person"] for x in cleaned)
    min_water = min(x["water_per_person"] for x in cleaned)

    results = []

    for building in cleaned:
        electricity = building["electricity_per_person"]
        water = building["water_per_person"]

        # Normalize both resource types so their values can be combined.
        electricity_score = (
            electricity / min_electricity if min_electricity > 0
            else (0 if electricity == 0 else float("inf"))
        )
        water_score = (
            water / min_water if min_water > 0
            else (0 if water == 0 else float("inf"))
        )

        combined_score = (electricity_score + water_score) / 2

        results.append({
            "name": building["name"],
            "electricity_kwh_per_person": round(electricity, 4),
            "water_litres_per_person": round(water, 4),
            "score": (
                round(combined_score, 4)
                if combined_score != float("inf")
                else None
            ),
        })

    results.sort(
        key=lambda x: (
            x["score"] is None,
            x["score"] if x["score"] is not None else float("inf"),
            x["name"].lower(),
        )
    )

    for rank, result in enumerate(results, start=1):
        result["rank"] = rank

    return results
