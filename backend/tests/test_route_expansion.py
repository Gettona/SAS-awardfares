from app.services.route_expander import expand_routes


def route_key(route):
    return (route["origin"], route["via_airport"], route["destination"])


def test_expands_broad_scandinavian_caribbean_routes():
    routes = expand_routes(["CPH", "ARN", "OSL"], regions=["Caribbean"])
    keys = {route_key(route) for route in routes}

    assert ("CPH", "AMS", "CUR") in keys
    assert ("CPH", "AMS", "AUA") in keys
    assert ("ARN", "AMS", "CUR") in keys
    assert ("OSL", "CDG", "PUJ") in keys


def test_prioritizes_scandinavian_origins_and_one_stop_before_two_stop():
    routes = expand_routes(["OSL", "CPH"], destinations=["ZNZ"])

    assert routes[0]["origin"] == "CPH"
    assert routes[0]["stops"] == 1
    assert any(route["stops"] == 2 for route in routes)
