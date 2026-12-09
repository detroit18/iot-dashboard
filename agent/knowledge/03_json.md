# JSON data processing in Python

## Parsing
`json.loads(text)` converts a JSON string to Python objects: object -> dict, array -> list, number -> int/float, true/false -> bool, null -> None. MQTT payloads are bytes; decode first: `payload.decode("utf-8")`. `json.loads` raises `json.JSONDecodeError` (a subclass of ValueError) on malformed input; `UnicodeDecodeError` is raised by decode for invalid bytes.

## Validating
Never trust device data. Check that:
1. the parsed value is a dict (`isinstance(data, dict)`), because `"42"` or `"[1,2]"` are valid JSON but not objects;
2. every required field exists;
3. each field has the expected type.
Note `bool` is a subclass of `int` in Python: `isinstance(True, int)` is True, so reject booleans explicitly in numeric fields.

```python
try:
    data = json.loads(payload.decode("utf-8"))
except (UnicodeDecodeError, json.JSONDecodeError):
    data = None
```

## Serializing
`json.dumps(obj)` converts Python objects to a JSON string. Flask's `jsonify` does this for HTTP responses. Timestamps are best sent as Unix seconds (`time.time()`).
