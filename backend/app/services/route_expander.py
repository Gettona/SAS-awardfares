from app.domain.catalog import DESTINATION_BY_CODE, HUBS, SCANDINAVIAN_ORIGINS


DIRECT_FROM_CPH = {"BKK", "HKT", "KBV"}

REGION_HUBS = {
    "Caribbean": ["AMS", "CDG", "JFK", "ATL"],
    "Africa / Indian Ocean": ["AMS", "CDG", "NBO"],
    "Asia": ["AMS", "CDG", "ICN"],
}

DESTINATION_HUB_OVERRIDES = {
    "CUR": ["AMS", "CDG"],
    "AUA": ["AMS", "CDG"],
    "BON": ["AMS"],
    "SXM": ["AMS", "CDG"],
    "PUJ": ["CDG", "AMS", "JFK", "ATL"],
    "CUN": ["AMS", "CDG", "ATL", "JFK"],
    "SJO": ["AMS", "CDG", "ATL"],
    "ZNZ": ["AMS", "CDG", "NBO"],
    "SEZ": ["CDG", "AMS"],
    "MRU": ["CDG", "AMS"],
    "NBO": ["AMS", "CDG"],
    "CPT": ["AMS", "CDG"],
    "SID": ["AMS", "CDG"],
    "RAI": ["AMS", "CDG"],
    "DPS": ["AMS", "CDG", "ICN"],
    "SIN": ["AMS", "CDG"],
    "KUL": ["AMS", "CDG"],
    "MLE": ["CDG", "AMS"],
}


def resolve_destination_codes(
    destinations: list[str] | None = None,
    regions: list[str] | None = None,
) -> list[str]:
    requested_destinations = {code.upper() for code in destinations or [] if code}
    requested_regions = {region for region in regions or [] if region}

    matches = []
    for code, definition in DESTINATION_BY_CODE.items():
        if not definition.active:
            continue
        destination_match = not requested_destinations or code in requested_destinations
        region_match = not requested_regions or definition.region in requested_regions
        if destination_match and region_match:
            matches.append(code)
    return sorted(
        matches,
        key=lambda code: (-DESTINATION_BY_CODE[code].tropical_score, DESTINATION_BY_CODE[code].name),
    )


def airline_for_leg(origin: str, destination: str) -> str:
    if origin in HUBS:
        return HUBS[origin].airline
    if destination in HUBS:
        return HUBS[destination].airline
    return "SkyTeam partner"


def build_segments(airports: list[str]) -> list[dict]:
    segments = []
    for index in range(len(airports) - 1):
        origin = airports[index]
        destination = airports[index + 1]
        segments.append(
            {
                "origin": origin,
                "destination": destination,
                "airline": airline_for_leg(origin, destination),
            }
        )
    return segments


def route_priority(origin: str, airports: list[str], destination: str) -> tuple:
    origin_rank = SCANDINAVIAN_ORIGINS.index(origin) if origin in SCANDINAVIAN_ORIGINS else 99
    stops = max(0, len(airports) - 2)
    hub_priority = 0
    if stops:
        hub_priority = min(HUBS.get(airport, HUBS["AMS"]).priority for airport in airports[1:-1])
    tropical_score = DESTINATION_BY_CODE[destination].tropical_score
    return (origin_rank, stops, hub_priority, -tropical_score, destination)


def expand_routes(
    origins: list[str] | None,
    destinations: list[str] | None = None,
    regions: list[str] | None = None,
    include_two_stop: bool = True,
) -> list[dict]:
    origin_codes = [origin.upper() for origin in (origins or SCANDINAVIAN_ORIGINS)]
    origin_codes.sort(key=lambda code: SCANDINAVIAN_ORIGINS.index(code) if code in SCANDINAVIAN_ORIGINS else 99)
    destination_codes = resolve_destination_codes(destinations, regions)

    routes: list[dict] = []
    seen: set[tuple[str, str, str]] = set()

    for origin in origin_codes:
        for destination in destination_codes:
            definition = DESTINATION_BY_CODE[destination]
            if origin == "CPH" and destination in DIRECT_FROM_CPH:
                airports = [origin, destination]
                key = (origin, destination, "")
                seen.add(key)
                routes.append(
                    {
                        "origin": origin,
                        "destination": destination,
                        "destination_name": definition.name,
                        "region": definition.region,
                        "via_airport": None,
                        "route_type": "direct",
                        "stops": 0,
                        "airports": airports,
                        "segments": build_segments(airports),
                    }
                )

            hubs = DESTINATION_HUB_OVERRIDES.get(destination, REGION_HUBS.get(definition.region, ["AMS", "CDG"]))
            for hub in hubs[:3]:
                if hub == origin:
                    continue
                airports = [origin, hub, destination]
                key = (origin, destination, hub)
                if key in seen:
                    continue
                seen.add(key)
                routes.append(
                    {
                        "origin": origin,
                        "destination": destination,
                        "destination_name": definition.name,
                        "region": definition.region,
                        "via_airport": hub,
                        "route_type": "one_stop",
                        "stops": 1,
                        "airports": airports,
                        "segments": build_segments(airports),
                    }
                )

            if include_two_stop and definition.region == "Africa / Indian Ocean" and destination not in {"NBO"}:
                airports = [origin, "AMS", "NBO", destination]
                key = (origin, destination, "AMS/NBO")
                if key not in seen:
                    seen.add(key)
                    routes.append(
                        {
                            "origin": origin,
                            "destination": destination,
                            "destination_name": definition.name,
                            "region": definition.region,
                            "via_airport": "AMS/NBO",
                            "route_type": "two_stop",
                            "stops": 2,
                            "airports": airports,
                            "segments": build_segments(airports),
                        }
                    )

    return sorted(routes, key=lambda route: route_priority(route["origin"], route["airports"], route["destination"]))
