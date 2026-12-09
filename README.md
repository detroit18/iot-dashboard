# IoT Monitoring Dashboard (Arduino UNO R4 WiFi + MQTT)

Arduino MQTT broker'ga yuborgan ma'lumotlarni real vaqtda ko'rsatadigan Flask web-dashboard. Uning yonida dasturni yozish, sinash va GitHub'ga chiqarish uchun RAG asosidagi coding agent bor.

```
iot-dashboard/
├── app.py              # Flask + MQTT client (background thread)
├── sensors.py          # payload tekshirish + thread-safe SensorStore (MQTT/Flask'siz)
├── templates/index.html# dashboard (har 0.5 s da /api/sensors ni so'raydi)
├── tests/test_app.py   # 28 ta pytest test — broker/Arduino kerak emas
├── mqtt_probe.py       # Task 1: topic'larni tekshirish
├── agent/
│   ├── agent.py        # RAG coding agent
│   ├── config.json     # fayllar, MQTT, promptlar, dependency, test, git
│   └── knowledge/      # RAG hujjatlari (7 ta)
├── requirements.txt  Dockerfile  Jenkinsfile
```

## 0. O'rnatish (Mac)
```bash
cd ~/Desktop/Coding-AI/iot-dashboard
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt pytest
```

## Task 1 — MQTT o'rganish (PwP_IoT Wi-Fi'da)
```bash
python mqtt_probe.py        # Ctrl+C -> har topic uchun maydonlar va turlar chiqadi
```
Natijalar jadvali: `agent/knowledge/07_project_mqtt_topics.md`

| Topic | Maydonlar | Birlik |
|---|---|---|
| arduino/thermo | temperature, humidity | °C, % |
| arduino/distance | distance_mm | mm |
| arduino/knob | value, pressed | raw qiymat, bool |
| arduino/movement | x, y, z, roll, pitch, yaw | g, gradus |
| arduino/buttons | A, B, C | bool / 0-1 |

## Task 2 — RAG knowledge base
```bash
cd agent
python agent.py build                                   # indexni qayta quradi
python agent.py search "how to reconnect mqtt"          # qidiruvni ko'rsatish
python agent.py search "thread safe lock"
python agent.py ask "How do I subscribe to MQTT topics in paho 2.x?"
```
Embedding uchun ixtiyoriy: `ollama pull nomic-embed-text`. Bu model bo'lsa vektorli qidiruv ishlaydi, bo'lmasa avtomatik TF-IDF qidiruv ishlatiladi.

## Task 3–4 — Agent bilan ishlab chiqish
`config.json` ichida manba fayllar, MQTT parametrlar, promptlar (`sensors`, `app`, `tests`), dependency'lar, test buyruqlari va git sozlamalari bor.
```bash
python agent.py develop sensors       # sensors.py ni generatsiya qiladi -> test -> xato bo'lsa tuzatadi
python agent.py develop app
python agent.py develop tests
python agent.py develop --file app.py --task "add /api/history endpoint" --publish
python agent.py test                  # testlar
python agent.py publish               # testlar -> diff -> "Publish? [y/N]" -> commit + push
```
Agar model 3 urinishda testdan o'tadigan kod bera olmasa, eski fayl qayta tiklanadi.

Dashboard'ni ishga tushirish:
```bash
cd .. && python app.py      # http://127.0.0.1:5000
```

## Task 5 — Testlar
```bash
python -m pytest -v
```
Testlar quyidagilarni tekshiradi: payload, noto'g'ri JSON, qo'llab-quvvatlanmagan topic, store, thread safety, Flask `/`, JSON API va soxta client bilan MQTT callback'lar.

## Task 6 — GitHub + Docker
```bash
git init -b main && git add . && git commit -m "IoT dashboard + RAG agent"
gh repo create iot-dashboard --public --source=. --push
docker build -t iot-dashboard . && docker run --rm -p 5001:5000 iot-dashboard
```

## Task 7 — Jenkins
http://localhost:8081 → New Item → `iot-dashboard` → Pipeline → *Pipeline script from SCM* → Git → `https://github.com/detroit18/iot-dashboard.git`, branch `*/main` → Save → Build Now.
Bosqichlar: Checkout → Syntax check → Test → Build → Deploy (`127.0.0.1:5001`) → Verify. `pollSCM` har 2 daqiqada GitHub'ni tekshiradi.

## Task 8 — Tushuntirish uchun qisqa javoblar
- **RAG:** `knowledge/*.md` fayllari bo'laklarga bo'linadi va har biri vektorga aylantiriladi (Ollama embedding yoki TF-IDF). Savol berilganda unga eng o'xshash (cosine similarity) top-4 bo'lak topiladi va promptga qo'shiladi. Shu tufayli kichik model ham paho 2.x, Flask va boshqa mavzular bo'yicha to'g'ri ma'lumot bilan kod yozadi.
- **MQTT:** Arduino ma'lumotni broker'ga *publish* qiladi, dashboard esa 5 ta topic'ga *subscribe* bo'ladi. `loop_start()` alohida thread'da ishlaydi. `connect_async` va `reconnect_delay_set` aloqa uzilganda qayta ulanishni ta'minlaydi. Subscribe `on_connect` ichida qilinadi, shuning uchun qayta ulanganda ham obuna tiklanadi.
- **Thread safety:** MQTT thread ma'lumot yozadi, Flask thread'lari esa o'qiydi. Ikkalasi ham `threading.Lock` orqali ishlaydi va `snapshot()` ma'lumotning nusxasini qaytaradi.
- **Buzuq xabar:** `process_message` xatolik chiqaradi, `handle_message` uni ushlab xatolar sonini oshiradi. Ilova to'xtamaydi.
- **Real-time:** sahifa har 0.5 soniyada `fetch('/api/sensors')` qiladi va DOM'ni yangilaydi, refresh kerak emas.
- **Testlar:** mantiq `sensors.py` da MQTT'dan alohida joylashgan. Callback'lar soxta obyekt bilan chaqiriladi, Flask esa `test_client()` bilan tekshiriladi. Shuning uchun broker kerak emas.
- **Jenkins:** testlar toza `python:3.12-slim` konteynerida ishlaydi. Image `BUILD_NUMBER` bilan teglanadi, deploy'dan keyin `curl` bilan `/api/health` tekshiriladi.
