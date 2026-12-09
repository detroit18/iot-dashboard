# MQTT communication using Python (paho-mqtt 2.x)

## Concepts
MQTT is a lightweight publish/subscribe protocol. Devices (publishers) send messages to a broker on a named topic such as `arduino/thermo`. Clients subscribe to topics and the broker forwards every matching message. Default TCP port is 1883. QoS 0 = at most once, QoS 1 = at least once, QoS 2 = exactly once. Wildcards: `+` matches one level (`arduino/+`), `#` matches all remaining levels (`arduino/#`).

## Creating a client (paho-mqtt 2.x)
In paho-mqtt 2.0+ the callback API version must be passed explicitly:
```python
import paho.mqtt.client as mqtt
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="dashboard")
```
VERSION2 callback signatures:
- `on_connect(client, userdata, flags, reason_code, properties)`
- `on_disconnect(client, userdata, flags, reason_code, properties)`
- `on_message(client, userdata, msg)` where `msg.topic` is a str and `msg.payload` is bytes.
`reason_code == 0` means success.

## Subscribing
Subscribe inside `on_connect`, so subscriptions are restored automatically after every reconnect:
```python
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        for t in ["arduino/thermo", "arduino/distance"]:
            client.subscribe(t)
```

## Network loop and reconnection
`client.loop_start()` runs the network loop in a background thread. `loop_forever()` blocks the current thread.
`client.connect_async(host, port, keepalive)` does not block or raise when the broker is offline; the loop keeps retrying.
`client.reconnect_delay_set(min_delay=1, max_delay=30)` sets exponential back-off for automatic reconnection after a temporary interruption.
Keepalive (seconds) makes the client detect a dead connection; `on_disconnect` is called and the loop reconnects.

## Command-line investigation
`mosquitto_sub -h 192.168.232.253 -p 1883 -t 'arduino/#' -v` prints topic and payload of every message. A Python equivalent subscribes to `arduino/#` and prints `msg.topic, msg.payload.decode()`.
