def test_health_endpoint(api_client):
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "RouteRescue API",
    }


def test_incident_creation_and_retrieval(api_client):
    create_response = api_client.post(
        "/incidents/",
        json={
            "title": "Controlled test incident",
            "description": "One person injured near Mysuru Central.",
            "incident_type": "accident",
            "location": "Mysuru Central",
            "lat": 12.2958,
            "lng": 76.6394,
            "affected_people": 1,
            "injuries": 1,
            "trapped": 0,
        },
    )

    assert create_response.status_code == 200
    created = create_response.json()
    assert created["id"] > 0
    assert created["title"] == "Controlled test incident"
    assert created["severity"] in {"low", "medium", "high", "critical"}
    assert created["nlp_extracted"]

    retrieval_response = api_client.get(f"/incidents/{created['id']}")

    assert retrieval_response.status_code == 200
    assert retrieval_response.json()["id"] == created["id"]
    assert retrieval_response.json()["title"] == created["title"]


def test_team_retrieval(api_client):
    response = api_client.get("/teams/")

    assert response.status_code == 200
    assert response.json() == []


def test_road_network_retrieval(api_client):
    response = api_client.get("/roads/network")

    assert response.status_code == 200
    network = response.json()
    assert len(network["nodes"]) == 13
    assert len(network["edges"]) == 20
    assert {"id", "lat", "lng"} <= network["nodes"][0].keys()
    assert {"id", "source", "target", "distance_km"} <= network["edges"][0].keys()


def test_route_calculation_with_controlled_team_and_incident(api_client):
    team_response = api_client.post(
        "/teams/",
        json={
            "name": "Controlled test ambulance",
            "team_type": "ambulance",
            "location": "Mysuru Central",
            "lat": 12.2958,
            "lng": 76.6394,
        },
    )
    incident_response = api_client.post(
        "/incidents/",
        json={
            "title": "Controlled route destination",
            "description": "Test route destination.",
            "incident_type": "medical_emergency",
            "location": "Gokulam",
            "lat": 12.3287,
            "lng": 76.6256,
        },
    )

    assert team_response.status_code == 200
    assert incident_response.status_code == 200
    response = api_client.post(
        "/routes/optimize",
        json={
            "team_id": team_response.json()["id"],
            "incident_id": incident_response.json()["id"],
        },
    )

    assert response.status_code == 200
    route = response.json()
    assert route["path"][0] == "mysuru_central"
    assert route["path"][-1] == "gokulam"
    assert route["total_distance_km"] > 0
    assert route["estimated_time_min"] > 0
