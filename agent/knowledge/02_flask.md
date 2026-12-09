# Flask web application development

## Minimal application
```python
from flask import Flask, jsonify, render_template
app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")   # file in templates/

@app.route("/api/data")
def data():
    return jsonify({"value": 42})
```
`jsonify` returns a response with `Content-Type: application/json`.

## Running
`app.run(host="0.0.0.0", port=5000)` listens on all interfaces, required inside Docker. Use `debug=False` when a background thread (e.g. an MQTT loop) is started, because the debug reloader starts the program twice.

## Templates
Jinja2 templates live in the `templates/` folder. Values are passed as keyword arguments: `render_template("index.html", broker=host)` and used as `{{ broker }}`. The Docker image must copy the templates folder.

## Testing with the test client
```python
app.config["TESTING"] = True
with app.test_client() as c:
    r = c.get("/api/data")
    assert r.status_code == 200
    assert r.get_json()["value"] == 42
```
The test client calls the app in-process; no server or network is needed.

## Application structure
Keep business logic (data processing, storage) in a separate module without Flask imports so it can be tested independently. Start background services only under `if __name__ == "__main__":` so importing the module in tests does not open network connections.
