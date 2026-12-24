from fastapi.testclient import TestClient

import app as app_file
from app import BookingService

def get_client():
    app_file.service = BookingService(["A", "B"])
    return TestClient(app_file.app)

def make_booking(client, book_id, room, start, end):
    data = {"id": book_id, "room": room, "start": start, "end": end}
    return client.post("/bookings", json=data)

def test_state_at_start():
    client = get_client()
    response = client.get("/state")
    assert response.status_code == 200
    assert response.json() == {"active_ids": []}

def test_create_booking():
    client = get_client()
    response = make_booking(client, "b1", "A", 10, 12)
    assert response.status_code == 200
    assert response.json() == {"id": "b1"}
    assert client.get("/state").json() == {"active_ids": ["b1"]}

def test_state_is_sorted():
    client = get_client()
    make_booking(client, "b2", "A", 10, 12)
    make_booking(client, "b1", "B", 10, 12)
    assert client.get("/state").json() == {"active_ids": ["b1", "b2"]}

def test_delete_booking():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    response = client.delete("/bookings/b1")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/state").json() == {"active_ids": []}

def test_bookings_next_to_each_other():
    client = get_client()
    assert make_booking(client, "b1", "A", 10, 12).status_code == 201
    assert make_booking(client, "b2", "A", 12, 13).status_code == 201
    assert make_booking(client, "b3", "A", 8, 10).status_code == 201

def test_same_time_in_different_rooms():
    client = get_client()
    assert make_booking(client, "b1", "A", 10, 12).status_code == 201
    assert make_booking(client, "b2", "B", 10, 12).status_code == 201

def test_duplicate_id():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    response = make_booking(client, "b1", "B", 13, 15)
    assert response.status_code == 409
    assert response.json() == {"detail": "duplicate_id"}

def test_duplicate_id_after_delete():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    client.delete("/bookings/b1")
    response = make_booking(client, "b1", "A", 10, 12)
    assert response.status_code == 409
    assert response.json() == {"detail": "duplicate_id"}

def test_unknown_room():
    client = get_client()
    response = make_booking(client, "b1", "C", 10, 12)
    assert response.status_code == 404
    assert response.json() == {"detail": "unknown_room"}

def test_invalid_interval():
    client = get_client()
    bad_intervals = [(12, 10), (10, 10), (-1, 5), (5, 25)]
    for start, end in bad_intervals:
        response = make_booking(client, "b1", "A", start, end)
        assert response.status_code == 422
        assert response.json() == {"detail": "invalid_interval"}

def test_overlap():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    response = make_booking(client, "b2", "A", 11, 12)
    assert response.status_code == 409
    assert response.json() == {"detail": "overlap"}

def test_not_active():
    client = get_client()
    response = client.delete("/bookings/nothing")
    assert response.status_code == 404
    assert response.json() == {"detail": "not_active"}

def test_delete_twice():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    client.delete("/bookings/b1")
    response = client.delete("/bookings/b1")
    assert response.status_code == 404
    assert response.json() == {"detail": "not_active"}

def test_order_of_checks():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    response = make_booking(client, "b1", "Z", 10, 12)
    assert response.json() == {"detail": "duplicate_id"}
    response = make_booking(client, "b2", "Z", 20, 10)
    assert response.json() == {"detail": "unknown_room"}
    response = make_booking(client, "b3", "A", 11, 30)
    assert response.json() == {"detail": "invalid_interval"}

def test_missing_field():
    client = get_client()
    response = client.post("/bookings", json={"id": "b1", "room": "A", "start": 10})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)

def test_broken_json():
    client = get_client()
    response = client.post(
        "/bookings",
        content="{broken json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_bad_id():
    client = get_client()
    for bad_id in ["", "b 1", "b1!", "б1"]:
        response = make_booking(client, bad_id, "A", 10, 12)
        assert response.status_code == 422

def test_numbers_must_be_integers():
    client = get_client()
    for bad_start in ["10", 10.5, True]:
        response = make_booking(client, "b1", "A", bad_start, 12)
        assert response.status_code == 422
    assert client.get("/state").json() == {"active_ids": []}

def test_state_after_errors():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    before = client.get("/state").json()
    make_booking(client, "b1", "B", 1, 2)
    make_booking(client, "b2", "C", 1, 2)
    make_booking(client, "b3", "A", 5, 3)
    make_booking(client, "b4", "A", 11, 12)
    client.delete("/bookings/nothing")
    assert client.get("/state").json() == before

def test_rejected_id_stays_free():
    client = get_client()
    make_booking(client, "b1", "A", 10, 12)
    assert make_booking(client, "b2", "A", 11, 12).status_code == 409
    assert make_booking(client, "b2", "A", 12, 13).status_code == 201

def test_control_scenario():
    client = get_client()
    assert make_booking(client, "b1", "A", 10, 12).status_code == 201
    response = make_booking(client, "b2", "A", 11, 12)
    assert response.status_code == 409
    assert response.json() == {"detail": "overlap"}
    assert make_booking(client, "b3", "A", 12, 13).status_code == 201
    assert make_booking(client, "b4", "B", 10, 12).status_code == 201
    assert client.delete("/bookings/b1").status_code == 204
    assert make_booking(client, "b5", "A", 10, 12).status_code == 201
    assert client.get("/state").json() == {"active_ids": ["b3", "b4", "b5"]}

def test_service_create_and_delete():
    service = BookingService(["A", "B"])
    assert service.create_booking("b1", "A", 10, 12) == "ok"
    assert service.get_state() == {"active_ids": ["b1"]}
    assert service.delete_booking("b1") == "ok"
    assert service.get_state() == {"active_ids": []}

def test_service_errors():
    service = BookingService(["A"])
    service.create_booking("b1", "A", 10, 12)
    assert service.create_booking("b1", "A", 14, 15) == "duplicate_id"
    assert service.create_booking("b2", "C", 14, 15) == "unknown_room"
    assert service.create_booking("b3", "A", 15, 14) == "invalid_interval"
    assert service.create_booking("b4", "A", 11, 12) == "overlap"
    assert service.delete_booking("nothing") == "not_active"
    assert service.get_state() == {"active_ids": ["b1"]}

def test_service_id_stays_used():
    service = BookingService(["A"])
    service.create_booking("b1", "A", 10, 12)
    service.delete_booking("b1")
    assert service.create_booking("b1", "A", 10, 12) == "duplicate_id"
    assert service.create_booking("b2", "A", 10, 12) == "ok"

def test_delete_bad_id():
    client = get_client()
    assert make_booking(client, "b1", "A", 10, 12).status_code == 201
    for bad_id in ["b!", "б1", "b 1"]:
        response = client.delete(f"/bookings/{bad_id}")
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["path", "booking_id"]
        assert client.get("/state").json() == {"active_ids": ["b1"]}