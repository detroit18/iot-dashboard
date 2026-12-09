# Concurrent execution and thread safety

## Why it matters
In an MQTT + Flask application at least two threads touch the same data: the paho network thread (started with `loop_start()`) writes new readings in `on_message`, while Flask request threads read them. Without synchronization a reader may see a half-updated structure.

## threading.Lock
```python
import threading
class Store:
    def __init__(self):
        self._lock = threading.Lock()
        self._data = {}
    def update(self, key, value):
        with self._lock:
            self._data[key] = value
    def snapshot(self):
        with self._lock:
            return dict(self._data)   # return a copy, not the shared dict
```
`with lock:` acquires and always releases the lock, even when an exception occurs. Keep critical sections short; never do network I/O while holding a lock.

## Return copies
Returning the internal dict lets callers modify it outside the lock. Return a shallow copy instead.

## Background threads
`threading.Thread(target=f, daemon=True).start()` runs `f` concurrently; daemon threads stop when the main program exits. paho's `loop_start()` creates such a thread internally.

## Testing thread safety
Start several threads that update and read the store in a loop, `join()` them, and assert there were no exceptions and the final state is consistent.
