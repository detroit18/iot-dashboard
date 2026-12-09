# Bajarilishi kerak bo'lgan ishlar — IoT Dashboard

Kod to'liq tayyor, 28 ta test o'tadi. Quyidagi qadamlarni **tartib bilan** bajaring. Har qadamdan keyin "✅ Natija" bilan solishtiring. Kod tushuntirishi kerak bo'lsa, `QOLLANMA.md` ga qarang.

Barcha buyruqlar **Mac Terminal** uchun yozilgan.

---

## Kerakli narsalar (bir marta tekshiring)
```bash
python3 --version      # 3.10 yoki yangi
docker --version       # Docker Desktop ochiq bo'lsin: open -a Docker
git --version
gh auth status         # GitHub'ga login qilingan bo'lsin (gh auth login)
ollama list            # qwen2.5-coder:3b bo'lishi kerak, bo'lmasa: ollama pull qwen2.5-coder:3b
```

Loyiha papkasi: `~/Desktop/Coding-AI/iot-dashboard`. Boshqa kompyuterda ishlasangiz, `iot-dashboard.zip` ni shu manzilga oching.

---

## 1-qadam. O'rnatish va testlar
```bash
cd ~/Desktop/Coding-AI/iot-dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt pytest
python -m pytest -v
```
✅ Natija: `28 passed`

> Har safar yangi terminal ochganingizda avval `cd ~/Desktop/Coding-AI/iot-dashboard && source venv/bin/activate` buyrug'ini bajaring.

---

## 2-qadam. RAG knowledge base (Task 2)
```bash
ollama pull nomic-embed-text          # ixtiyoriy, lekin tavsiya qilinadi
cd agent
python agent.py build
python agent.py search "how to reconnect mqtt"
python agent.py search "thread safe lock"
python agent.py ask "How do I subscribe to MQTT topics in paho 2.x?"
cd ..
```
✅ Natija:
- `build` → `indexed 35 chunks from 7 documents`
- `search` → mos hujjatlar ball bilan chiqadi
- `ask` → model javob beradi

📸 Shu natijalarni skrinshot qilib qo'ying, ular demo uchun kerak.

---

## 3-qadam. Agent bilan kod generatsiya (Task 3–4)
Ollama ochiq bo'lishi kerak. **Kutayotganda klaviaturaga tegmang**, har bir buyruq 2–5 daqiqa oladi.
```bash
cd agent
python agent.py develop sensors
python agent.py develop app
python agent.py develop tests
cd ..
python -m pytest -v
```
✅ Natija: har biri oxirida `[agent] tests passed on attempt N` yoki `restoring the previous file` deb chiqaradi. Ikkalasi ham normal holat, chunki eski ishlaydigan fayl saqlanadi. Oxirgi `pytest` → `28 passed`.

Agar `pytest` buzilsa: `git checkout -- .` bilan qaytaring (buni faqat 5-qadamdan keyin qilish mumkin). Yoki `ls *.bak` bilan zaxira faylni topib, nomini qaytaring.

📸 Agentning "attempt 1 … tests failed … attempt 2 … passed" chiqishini skrinshot qiling.

---

## 4-qadam. Dashboard'ni lokal tekshirish
```bash
python app.py
```
Brauzerda **http://127.0.0.1:5000** ni oching.

✅ Natija: 5 ta karta, "No data yet" yozuvi va qizil "MQTT: disconnected". Uyda shunday bo'lishi **normal**.

Terminalda **Ctrl+C** bilan to'xtating.

5000 port band bo'lsa: `PORT=5002 python app.py`

---

## 5-qadam. GitHub (Task 6)
```bash
git init -b main
git add .
git commit -m "IoT dashboard + RAG agent"
gh repo create iot-dashboard --public --source=. --push
```
✅ Natija: `https://github.com/<username>/iot-dashboard` sahifasida fayllar ko'rinadi.

"already exists" xatosi chiqsa:
```bash
git remote add origin https://github.com/<username>/iot-dashboard.git
git push -u origin main
```

---

## 6-qadam. Docker (Task 6)
```bash
docker build -t iot-dashboard .
docker run --rm -p 5001:5000 iot-dashboard
```
✅ Natija: **http://127.0.0.1:5001** ochiladi. To'xtatish uchun Ctrl+C bosing.

`DeadlineExceeded` yoki pull xatosi chiqsa: `docker pull python:3.12-slim` ni qayta urinib ko'ring.

---

## 7-qadam. Jenkins (Task 7)
1. **Yangi, alohida** terminalda: `jenkins-lts --httpPort=8081`. Bu terminal ochiq qolsin va unga hech narsa yozmang.
2. Brauzerda **http://localhost:8081** ni oching va login qiling.
3. **New Item** → nomi: `iot-dashboard` → **Pipeline** → OK.
4. Pastdagi **Pipeline** bo'limini quyidagicha to'ldiring:
   - Definition: `Pipeline script from SCM`
   - SCM: `Git`
   - Repository URL: `https://github.com/<username>/iot-dashboard.git`
   - Branch Specifier: `*/main`
   - Script Path: `Jenkinsfile`
5. **Save** → **Build Now**.
6. Build raqamini bosing → **Console Output** ni oching.

✅ Natija: oxirida `Finished: SUCCESS`. Shundan keyin http://127.0.0.1:5001 ishlaydi.

**Avtomatik build'ni tekshirish:**
```bash
sed -i '' 's/Live Sensors/Live Sensor Data/' templates/index.html tests/test_app.py Jenkinsfile
python -m pytest -q
git commit -am "change dashboard title"
git push
```
✅ Natija: 2 daqiqa ichida Jenkins'da yangi build **o'zi** boshlanadi va SUCCESS bo'ladi.

📸 Console Output'dagi SUCCESS va Stage View'ni skrinshot qiling.

---

## 8-qadam. Sinfda — PwP_IoT Wi-Fi'ga ulangandan keyin (Task 1 + 8)
```bash
cd ~/Desktop/Coding-AI/iot-dashboard && source venv/bin/activate
nc -vz 192.168.232.253 1883          # "succeeded" chiqishi kerak
python mqtt_probe.py                  # 20–30 soniya kuting, keyin Ctrl+C
```
✅ Natija: 5 ta topic'dagi xabarlar va ularning turlari chiqadi.

⚠️ Maydon nomlarini tekshiring:

| Topic | Kutilgan maydonlar |
|---|---|
| arduino/thermo | temperature, humidity |
| arduino/distance | distance_mm |
| arduino/knob | value, pressed |
| arduino/movement | x, y, z, roll, pitch, yaw |
| arduino/buttons | A, B, C |

Birorta nom **farq qilsa**, uni quyidagi joylarda almashtirib, `pytest` ni ishga tushiring:
1. `sensors.py` → `TOPIC_SCHEMAS`
2. `tests/test_app.py` → `VALID`
3. `templates/index.html` → kartalar

So'ng `git commit -am "fix field names" && git push` qiling. Jenkins o'zi qayta deploy qiladi.

**Demo tartibi (domlaga ko'rsatish):**
1. `python mqtt_probe.py` → topic'lar va payload'lar
2. `python agent/agent.py search "mqtt reconnect"` → RAG ishlashi
3. `python agent/agent.py develop app` → agent kod yozadi va test qiladi
4. `python agent/agent.py publish` → `y` → GitHub'ga push
5. Jenkins → avtomatik build → SUCCESS
6. **http://127.0.0.1:5001** → yashil "connected", jonli raqamlar. Knob'ni burang va tugmalarni bosing, qiymatlar o'zgaradi.

---

## Tekshiruv ro'yxati
- [ ] 1. `28 passed`
- [ ] 2. RAG build, search va ask (skrinshot)
- [ ] 3. Agent develop (skrinshot)
- [ ] 4. Dashboard lokal ochildi
- [ ] 5. GitHub repo yaratildi
- [ ] 6. Docker image ishladi
- [ ] 7. Jenkins SUCCESS + avtomatik build (skrinshot)
- [ ] 8. Sinfda: mqtt_probe, maydon nomlari tekshirildi, jonli demo

## Tez-tez uchraydigan xatolar
| Xato | Yechim |
|---|---|
| `command not found: python` | `source venv/bin/activate` |
| `No module named paho` | venv faol holatda `pip install -r requirements.txt` |
| `Connection refused 11434` | Ollama ilovasini oching yoki `ollama serve` |
| `Cannot connect to the Docker daemon` | `open -a Docker`, 30 soniya kuting |
| `port is already allocated` | `docker ps`, keyin `docker rm -f <nom>` |
| Jenkins'da `docker: not found` | Jenkinsfile'dagi `PATH` qatori o'chirilmaganini tekshiring |
| Dashboard doim "disconnected" | PwP_IoT Wi-Fi'da emassiz yoki broker o'chiq |
