"""Real-time IoT monitoring dashboard (Flask + MQTT)."""
import os

from flask import Flask, jsonify, render_template

from sensors import TOPICS, SensorStore, handle_message

MQTT_BROKER = os.environ.get("MQTT_BROKER", "192.168.232.253")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))

store = SensorStore()
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html", broker=MQTT_BROKER, port=MQTT_PORT)


@app.route("/api/sensors")
def api_sensors():
    return jsonify(store.snapshot())


@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok", "mqtt_connected": store.connected})


@app.route("/api/topics")
def api_topics():
    return jsonify({"topics": TOPICS})


# ---------------- MQTT client (runs in a background thread) ----------------
def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        store.set_connected(True)
        for topic in TOPICS:
            client.subscribe(topic)
        print(f"[MQTT] connected to {MQTT_BROKER}:{MQTT_PORT}, subscribed to {len(TOPICS)} topics")
    else:
        store.set_connected(False)
        print(f"[MQTT] connection refused: {reason_code}")


def on_disconnect(client, userdata, flags, reason_code, properties=None):
    store.set_connected(False)
    print(f"[MQTT] disconnected ({reason_code}), paho will reconnect automatically")


def on_message(client, userdata, msg):
    handle_message(store, msg.topic, msg.payload)


def start_mqtt():
    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot-dashboard")
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)  # recover from interruptions
    client.connect_async(MQTT_BROKER, MQTT_PORT, keepalive=30)  # does not block if broker is down
    client.loop_start()
    return client


if __name__ == "__main__":
    start_mqtt()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
