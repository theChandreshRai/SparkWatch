
"""Configurable carbon emissions estimation."""


def estimate_carbon(
    electricity_kwh: float,
    water_litres: float,
    electricity_factor: float,
    water_factor: float,
    grade_thresholds: dict,
) -> dict:
    """
    Estimate emissions in kg CO2e.

    Factors:
      electricity_factor: kg CO2e per kWh
      water_factor: kg CO2e per litre

    grade_thresholds:
      Maximum total emissions for each grade A-E.
      Example: {"A": 10, "B": 20, "C": 30, "D": 40, "E": None}
      E is the final unlimited grade.
    """

    def validate_number(value, name):
        if isinstance(value, bool):
            raise ValueError(f"{name} must be a finite non-negative number")

        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} must be a finite non-negative number")

        if not __import__("math").isfinite(value) or value < 0:
            raise ValueError(f"{name} must be a finite non-negative number")

        return value

    electricity_kwh = validate_number(electricity_kwh, "electricity_kwh")
    water_litres = validate_number(water_litres, "water_litres")
    electricity_factor = validate_number(electricity_factor, "electricity_factor")
    water_factor = validate_number(water_factor, "water_factor")

    expected_grades = ["A", "B", "C", "D", "E"]

    if not isinstance(grade_thresholds, dict):
        raise ValueError("grade_thresholds must be a dictionary")

    if list(grade_thresholds.keys()) != expected_grades:
        raise ValueError("Grades must be provided in A, B, C, D, E order")

    validated_thresholds = []
    previous = -1

    for grade in expected_grades:
        threshold = grade_thresholds[grade]

        if grade == "E":
            if threshold is not None:
                raise ValueError("Grade E must have threshold None")
            validated_thresholds.append((grade, None))
            continue

        threshold = validate_number(threshold, f"{grade} threshold")

        if threshold <= previous:
            raise ValueError("Grade thresholds must be strictly increasing")

        previous = threshold
        validated_thresholds.append((grade, threshold))

    electricity_emissions = electricity_kwh * electricity_factor
    water_emissions = water_litres * water_factor
    total_emissions = electricity_emissions + water_emissions

    assigned_grade = "E"

    for grade, maximum in validated_thresholds:
        if maximum is None or total_emissions <= maximum:
            assigned_grade = grade
            break

    return {
        "electricity_kwh": electricity_kwh,
        "water_litres": water_litres,
        "electricity_emissions_kg": round(electricity_emissions, 4),
        "water_emissions_kg": round(water_emissions, 4),
        "total_emissions_kg": round(total_emissions, 4),
        "grade": assigned_grade,
        "assumptions": {
            "electricity_factor_kg_per_kwh": electricity_factor,
            "water_factor_kg_per_litre": water_factor,
            "grade_thresholds_kg": grade_thresholds,
        },
    }
