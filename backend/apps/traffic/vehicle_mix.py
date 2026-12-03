"""Passenger Car Unit (PCU) conversion helper for Indian urban vehicle mixes."""

PCU_FACTORS = {
    "two_wheeler": 0.5,
    "four_wheeler": 1.0,
    "heavy_vehicle": 3.0,
}


def compute_pcu_equivalent(two_wheelers: int, four_wheelers: int, heavy_vehicles: int) -> float:
    return round(
        two_wheelers * PCU_FACTORS["two_wheeler"]
        + four_wheelers * PCU_FACTORS["four_wheeler"]
        + heavy_vehicles * PCU_FACTORS["heavy_vehicle"],
        1,
    )
