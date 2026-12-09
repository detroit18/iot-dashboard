"""Task 1: print every message on arduino/# with its payload fields and types.
Run on the PwP_IoT Wi-Fi:  python mqtt_probe.py   (Ctrl+C to stop)"""
import json
import os
import sys

import paho.mqtt.client as mqtt

BROKER = os.environ.get("MQTT_BROKER", "192.168.232.253")
PORT = int(os.environ.get("MQTT_PORT", "1883"))
seen = {}


def on_connect(client, userdata, flags, reason_code, properties):
    print(f"connected: {reason_code}")
    client.subscribe("arduino/#")


def on_message(client, userdata, msg):
    raw = msg.payload.decode("utf-8", "replace")
    try:
        data = json.loads(raw)
        types = {k: type(v).__name__ for k, v in data.items()} if isinstance(data, dict) else type(data).__name__
    except json.JSONDecodeError:
        types = "MALFORMED JSON"
    print(f"{msg.topic:18} {raw:70} {types}")
    seen[msg.topic] = types


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
try:
    client.connect(BROKER, PORT, 30)
    client.loop_forever()
except KeyboardInterrupt:
    print("\nSummary:")
    for t, ty in sorted(seen.items()):
        print(f"  {t}: {ty}")
except OSError as exc:
    sys.exit(f"cannot reach {BROKER}:{PORT} ({exc}) — are you on PwP_IoT Wi-Fi?")
