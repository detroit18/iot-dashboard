"""MQTT payload processing and thread-safe sensor storage.

This module has no MQTT or Flask dependency, so it can be unit-tested
without the Arduino or the broker.
"""
import json
import threading
import time

# topic -> {field: allowed types}
TOPIC_SCHEMAS = {
    "arduino/thermo": {"temperature": (int, float), "humidity": (int, float)},
    "arduino/distance": {"distance_mm": (int, float)},
    "arduino/knob": {"value": (int, float), "pressed": (bool, int)},
    "arduino/movement": {
        "x": (int, float), "y": (int, float), "z": (int, float),
        "roll": (int, float), "pitch": (int, float), "yaw": (int, float),
    },
    "arduino/buttons": {"A": (bool, int), "B": (bool, int), "C": (bool, int)},
}

TOPICS = list(TOPIC_SCHEMAS)

UNITS = {
    "temperature": "°C", "humidity": "%", "distance_mm": "mm",
    "roll": "°", "pitch": "°", "yaw": "°",
}


class InvalidMessage(ValueError):
    """Raised when a payload is not valid JSON or does not match the schema."""


class UnsupportedTopic(ValueError):
    """Raised when a message arrives on a topic we do not handle."""


def process_message(topic, payload):
    """Validate one MQTT message and return a clean dict of sensor values.

    payload may be bytes or str. Raises UnsupportedTopic or InvalidMessage.
    """
    if topic not in TOPIC_SCHEMAS:
        raise UnsupportedTopic(f"unsupported topic: {topic}")

    if isinstance(payload, (bytes, bytearray)):
        try:
            payload = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InvalidMessage("payload is not UTF-8") from exc

    try:
        data = json.loads(payload)
    except (json.JSONDecodeError, TypeError) as exc:
        raise InvalidMessage(f"malformed JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise InvalidMessage("payload must be a JSON object")

    schema = TOPIC_SCHEMAS[topic]
    result = {}
    for field, types in schema.items():
        if field not in data:
            raise InvalidMessage(f"missing field '{field}'")
        value = data[field]
        # bool is a subclass of int: reject bools in numeric-only fields
        if isinstance(value, bool) and bool not in types:
            raise InvalidMessage(f"field '{field}' must be a number")
        if not isinstance(value, types):
            raise InvalidMessage(f"field '{field}' has wrong type")
        if bool in types:
            value = bool(value)
        result[field] = value
    return result


class SensorStore:
    """Keeps the latest reading per topic. Safe to use from the MQTT thread
    and Flask request threads at the same time."""

    def __init__(self):
        self._lock = threading.Lock()
        self._data = {}
        self.connected = False
        self.errors = 0
        self.last_error = None

    def update(self, topic, values):
        with self._lock:
            self._data[topic] = {"values": values, "timestamp": time.time()}

    def get(self, topic):
        with self._lock:
            item = self._data.get(topic)
            return dict(item) if item else None

    def record_error(self, message):
        with self._lock:
            self.errors += 1
            self.last_error = message

    def set_connected(self, state):
        with self._lock:
            self.connected = bool(state)

    def snapshot(self):
        with self._lock:
            return {
                "connected": self.connected,
                "errors": self.errors,
                "last_error": self.last_error,
                "server_time": time.time(),
                "units": UNITS,
                "sensors": {t: (dict(self._data[t]) if t in self._data else None)
                            for t in TOPICS},
            }


def handle_message(store, topic, payload):
    """Process a message and store it. Never raises: errors are counted."""
    try:
        values = process_message(topic, payload)
    except (InvalidMessage, UnsupportedTopic) as exc:
        store.record_error(f"{topic}: {exc}")
        return False
    store.update(topic, values)
    return True
