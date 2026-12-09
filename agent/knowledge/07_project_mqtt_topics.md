# Project: Arduino UNO R4 WiFi MQTT topics (Task 1 findings)

Broker: 192.168.232.253, TCP port 1883 (PwP_IoT network). All payloads are JSON objects.

| Topic | Fields | Types | Units |
|---|---|---|---|
| arduino/thermo | temperature, humidity | float | °C, % relative humidity |
| arduino/distance | distance_mm | int/float | millimetres |
| arduino/knob | value, pressed | int, bool | rotary position (raw), button pressed |
| arduino/movement | x, y, z, roll, pitch, yaw | float | x/y/z acceleration (g), roll/pitch/yaw degrees |
| arduino/buttons | A, B, C | bool or 0/1 | pressed state of three buttons |

Example payloads:
- arduino/thermo: {"temperature": 23.5, "humidity": 41.2}
- arduino/distance: {"distance_mm": 312}
- arduino/knob: {"value": 512, "pressed": false}
- arduino/movement: {"x": 0.01, "y": -0.02, "z": 0.98, "roll": 1.5, "pitch": -2.0, "yaw": 90.0}
- arduino/buttons: {"A": 1, "B": 0, "C": 0}

Messages on any other topic are unsupported and must be ignored. A message that is not valid JSON, is not an object, misses a field or has a wrong type is malformed and must be counted, not crash the application.
