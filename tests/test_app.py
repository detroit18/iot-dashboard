"""Unit tests. They never touch the real Arduino or MQTT broker."""
import json
import os
import sys
import threading
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module  # noqa: E402
from sensors import (  # noqa: E402
    TOPICS, InvalidMessage, SensorStore, UnsupportedTopic,
    handle_message, process_message,
)

VALID = {
    "arduino/thermo": {"temperature": 23.5, "humidity": 41},
    "arduino/distance": {"distance_mm": 312},
    "arduino/knob": {"value": 512, "pressed": False},
    "arduino/movement": {"x": 0.01, "y": -0.02, "z": 0.98, "roll": 1.5, "pitch": -2.0, "yaw": 90},
    "arduino/buttons": {"A": 1, "B": 0, "C": True},
}


# ---------- MQTT payload processing ----------
@pytest.mark.parametrize("topic", TOPICS)
def test_valid_payload_for_every_topic(topic):
    payload = json.dumps(VALID[topic]).encode()
    result = process_message(topic, payload)
    assert set(result) == set(VALID[topic])


def test_thermo_values():
    r = process_message("arduino/thermo", b'{"temperature": 25.3, "humidity": 50}')
    assert r == {"temperature": 25.3, "humidity": 50}


def test_buttons_converted_to_bool():
    r = process_message("arduino/buttons", '{"A": 1, "B": 0, "C": true}')
    assert r == {"A": True, "B": False, "C": True}


def test_extra_fields_ignored():
    r = process_message("arduino/distance", '{"distance_mm": 100, "debug": "x"}')
    assert r == {"distance_mm": 100}


# ---------- invalid messages ----------
@pytest.mark.parametrize("payload", [
    b"not json", b"", b"{temperature: 20}", b"[1, 2, 3]", b"42",
    b'{"temperature": 20}',                          # missing humidity
    b'{"temperature": "hot", "humidity": 40}',       # wrong type
    b'{"temperature": true, "humidity": 40}',        # bool is not a number
    b"\xff\xfe",                                     # not UTF-8
])
def test_invalid_thermo_messages(payload):
    with pytest.raises(InvalidMessage):
        process_message("arduino/thermo", payload)


def test_unsupported_topic():
    with pytest.raises(UnsupportedTopic):
        process_message("arduino/unknown", b'{"a": 1}')


def test_handle_message_never_raises_and_counts_errors():
    store = SensorStore()
    assert handle_message(store, "arduino/thermo", b"garbage") is False
    assert handle_message(store, "other/topic", b"{}") is False
    assert store.errors == 2
    assert store.get("arduino/thermo") is None


# ---------- storage and retrieval ----------
def test_store_update_and_get():
    store = SensorStore()
    assert handle_message(store, "arduino/distance", b'{"distance_mm": 150}')
    item = store.get("arduino/distance")
    assert item["values"] == {"distance_mm": 150}
    assert item["timestamp"] > 0


def test_store_keeps_latest_value():
    store = SensorStore()
    handle_message(store, "arduino/knob", b'{"value": 1, "pressed": false}')
    handle_message(store, "arduino/knob", b'{"value": 2, "pressed": true}')
    assert store.get("arduino/knob")["values"] == {"value": 2, "pressed": True}


def test_empty_store_snapshot():
    snap = SensorStore().snapshot()
    assert snap["connected"] is False
    assert set(snap["sensors"]) == set(TOPICS)
    assert all(v is None for v in snap["sensors"].values())


def test_store_thread_safety():
    store = SensorStore()

    def worker(n):
        for i in range(200):
            handle_message(store, "arduino/distance", json.dumps({"distance_mm": n * 1000 + i}))
            store.snapshot()

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert store.errors == 0
    assert store.get("arduino/distance") is not None


# ---------- Flask app and JSON API ----------
@pytest.fixture
def client(monkeypatch):
    fresh = SensorStore()
    monkeypatch.setattr(app_module, "store", fresh)
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c, fresh


def test_index_available(client):
    c, _ = client
    r = c.get("/")
    assert r.status_code == 200
    assert b"Live Sensors" in r.data


def test_api_with_no_data(client):
    c, _ = client
    r = c.get("/api/sensors")
    assert r.status_code == 200
    assert r.is_json
    body = r.get_json()
    assert body["connected"] is False
    assert all(v is None for v in body["sensors"].values())


def test_api_returns_stored_data(client):
    c, store = client
    handle_message(store, "arduino/thermo", b'{"temperature": 22.0, "humidity": 35}')
    store.set_connected(True)
    body = c.get("/api/sensors").get_json()
    assert body["connected"] is True
    assert body["sensors"]["arduino/thermo"]["values"]["temperature"] == 22.0
    assert body["units"]["temperature"] == "°C"


def test_health_endpoint(client):
    c, _ = client
    body = c.get("/api/health").get_json()
    assert body == {"status": "ok", "mqtt_connected": False}


# ---------- MQTT callbacks (fake client, no broker) ----------
def test_mqtt_callbacks(monkeypatch):
    fresh = SensorStore()
    monkeypatch.setattr(app_module, "store", fresh)
    subscribed = []
    fake = SimpleNamespace(subscribe=lambda t: subscribed.append(t))

    app_module.on_connect(fake, None, None, 0)
    assert fresh.connected is True
    assert subscribed == TOPICS

    msg = SimpleNamespace(topic="arduino/distance", payload=b'{"distance_mm": 77}')
    app_module.on_message(fake, None, msg)
    assert fresh.get("arduino/distance")["values"] == {"distance_mm": 77}

    app_module.on_disconnect(fake, None, None, 1)
    assert fresh.connected is False
