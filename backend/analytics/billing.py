
"""Configurable progressive slab-based billing."""


def estimate_bill(
    usage: float,
    slabs: list[dict],
    fixed_charge: float = 0,
    unit: str = "units",
) -> dict:
    """
    Calculate a bill using progressive tariff slabs.

    Example slabs:
        [
            {"up_to": 100, "rate": 5},
            {"up_to": 200, "rate": 7},
            {"up_to": None, "rate": 9},
        ]

    The first 100 units cost 5 per unit,
    the next 100 cost 7 per unit,
    and all remaining units cost 9 per unit.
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

    usage = validate_number(usage, "usage")
    fixed_charge = validate_number(fixed_charge, "fixed_charge")

    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("unit must be a non-empty string")

    if not isinstance(slabs, list) or not slabs:
        raise ValueError("slabs must be a non-empty list")

    validated_slabs = []
    previous_limit = 0
    has_unlimited_slab = False

    for index, slab in enumerate(slabs):
        if not isinstance(slab, dict) or "up_to" not in slab or "rate" not in slab:
            raise ValueError("Each slab must contain up_to and rate")

        rate = validate_number(slab["rate"], "rate")
        limit = slab["up_to"]

        if limit is None:
            if index != len(slabs) - 1:
                raise ValueError("Unlimited slab must be the last slab")
            has_unlimited_slab = True
        else:
            limit = validate_number(limit, "up_to")
            if limit <= previous_limit:
                raise ValueError("Slab limits must be strictly increasing")
            previous_limit = limit

        validated_slabs.append({"up_to": limit, "rate": rate})

    if not has_unlimited_slab:
        raise ValueError("The final slab must have up_to=None")

    remaining = usage
    previous_limit = 0
    breakdown = []
    energy_charge = 0.0

    for slab in validated_slabs:
        limit = slab["up_to"]
        rate = slab["rate"]

        slab_capacity = (
            remaining if limit is None
            else limit - previous_limit
        )

        units_in_slab = min(remaining, slab_capacity)
        charge = units_in_slab * rate

        breakdown.append({
            "units": round(units_in_slab, 4),
            "rate": rate,
            "charge": round(charge, 2),
        })

        energy_charge += charge
        remaining -= units_in_slab

        if limit is not None:
            previous_limit = limit

        if remaining <= 0:
            break

    total = energy_charge + fixed_charge

    return {
        "usage": round(usage, 4),
        "unit": unit,
        "energy_charge": round(energy_charge, 2),
        "fixed_charge": round(fixed_charge, 2),
        "total_bill": round(total, 2),
        "breakdown": breakdown,
    }
