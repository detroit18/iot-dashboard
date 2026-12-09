# Automated software testing with pytest

## Basics
Test files are named `test_*.py`, test functions `test_*`. Run with `python -m pytest -v`. A plain `assert` is enough; pytest shows the values on failure.

## Expected exceptions
```python
import pytest
with pytest.raises(ValueError):
    parse("bad input")
```

## Parametrize
```python
@pytest.mark.parametrize("payload", [b"not json", b"[1,2]", b""])
def test_invalid(payload):
    with pytest.raises(InvalidMessage):
        process_message("arduino/thermo", payload)
```

## Fixtures and monkeypatch
Fixtures provide fresh objects for each test. `monkeypatch.setattr(module, "store", Store())` replaces a global for one test and restores it afterwards.

## Testing without external hardware
Tests must not need the Arduino or the MQTT broker:
- put payload parsing in a pure function and test it with byte strings;
- call MQTT callbacks (`on_connect`, `on_message`) directly with fake objects, e.g. `types.SimpleNamespace(topic="arduino/thermo", payload=b"{...}")`;
- use Flask's `test_client()` for HTTP endpoints;
- never call `connect()` at import time.

## In CI
Run tests inside a clean Docker container (`python:3.12-slim`) so results do not depend on the developer's machine. Use `-p no:cacheprovider` when the source folder is mounted read-only. `python -m py_compile file.py` validates syntax before testing.
