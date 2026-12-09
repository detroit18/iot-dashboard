# Real-time web-based data visualization

## Polling with fetch
The simplest way to update a page without manual refresh is periodic polling of a JSON API:
```javascript
async function refresh() {
  try {
    const r = await fetch("/api/sensors", {cache: "no-store"});
    const s = await r.json();
    document.getElementById("temp").textContent = s.temperature;
  } catch (e) {
    document.getElementById("status").textContent = "Server unreachable";
  }
}
setInterval(refresh, 500);   // every 500 ms
```
`cache: "no-store"` prevents the browser from returning stale responses.

## Alternatives
- Server-Sent Events (SSE): the server keeps an HTTP response open and pushes `data: ...\n\n` lines; the browser uses `new EventSource(url)`.
- WebSockets: full-duplex channel, needs an extra library (e.g. flask-sock).
Polling is easiest to test and works through any proxy.

## Good dashboard practice
- Show connection status (connected / disconnected) clearly with colour.
- Show "No data yet" when a sensor has not reported, instead of crashing or showing `undefined`.
- Show how old each reading is (server time minus reading timestamp).
- Display units next to values (°C, %, mm, degrees).
- Use DOM updates (`textContent`, `innerHTML`) instead of reloading the page.
