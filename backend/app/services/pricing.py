from app.domain.catalog import DESTINATION_BY_CODE


ZONE_PRICES = {
    "Central America / Caribbean": {"economy": 80000, "premium": 120000, "business": 180000},
    "North/Central Africa & Middle East": {"economy": 60000, "premium": 90000, "business": 130000},
    "Southern Africa": {"economy": 90000, "premium": 135000, "business": 180000},
    "Southeast Asia": {"economy": 95000, "premium": 142500, "business": 190000},
    "Pacific": {"economy": 140000, "premium": 210000, "business": 280000},
}

DESTINATION_ZONE_OVERRIDES = {
    "NBO": "North/Central Africa & Middle East",
    "SID": "North/Central Africa & Middle East",
    "RAI": "North/Central Africa & Middle East",
    "ZNZ": "Southern Africa",
    "SEZ": "Southern Africa",
    "MRU": "Southern Africa",
    "CPT": "Southern Africa",
}


def zone_for_destination(destination: str) -> str | None:
    destination = destination.upper()
    if destination in DESTINATION_ZONE_OVERRIDES:
        return DESTINATION_ZONE_OVERRIDES[destination]
    definition = DESTINATION_BY_CODE.get(destination)
    if not definition:
        return None
    if definition.region == "Caribbean":
        return "Central America / Caribbean"
    if definition.region == "Asia":
        return "Southeast Asia"
    if definition.region == "Africa / Indian Ocean":
        return "Southern Africa"
    return None


def approximate_partner_price(destination: str, cabin: str) -> int | None:
    zone = zone_for_destination(destination)
    if not zone:
        return None
    return ZONE_PRICES.get(zone, {}).get(cabin.lower())


def value_label(points: int | None, destination: str, cabin: str) -> str:
    benchmark = approximate_partner_price(destination, cabin)
    if not points or not benchmark:
        return "Unknown"
    ratio = points / benchmark
    if ratio <= 0.75:
        return "Excellent value"
    if ratio <= 0.92:
        return "Good value"
    if ratio <= 1.10:
        return "Normal"
    return "Expensive"


def companion_voucher_note(passengers: int, has_voucher: bool) -> str | None:
    if has_voucher and passengers >= 2:
        return "Estimated with voucher: 2 people may cost the same points as 1 person; taxes/fees still apply. Confirm with SAS."
    return None


def fly_premium_hint(airline: str | None, has_fly_premium: bool) -> str | None:
    if has_fly_premium and airline and "sas" in airline.lower():
        return "SAS-operated flight: Fly Premium may be relevant. Confirm cabin and rules with SAS."
    return None
