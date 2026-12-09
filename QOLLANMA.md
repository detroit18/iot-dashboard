# IoT Monitoring Dashboard — TO'LIQ QO'LLANMA

> **Bu fayl kimga:** Azizbekka va boshqa har qanday AI yordamchiga (masalan, bepul Claude). Faylni chatga yuklab, *"Shu qo'llanma bo'yicha menga yordam ber, men hozir N-qadamdaman"* deb yozing. AI faqat shu fayldan ham to'liq tushunib oladi, chunki ichida barcha kod bor (10-bo'lim).

---

## 0. AI yordamchi uchun kontekst (bepul Claude shu qismni o'qisin)

- **Talaba:** Azizbek, IUT, *Programming with Python* kursi, o'qituvchi Dr. Mansur Asranov. U o'zbekcha (ba'zan Xorazm shevasida) yozadi. Qisqa, to'g'ridan-to'g'ri javob yoqadi.
- **Kompyuter:** MacBook Air M4, 16 GB RAM, macOS. Domla Windows, Anaconda va WSL'da ishlaydi, shuning uchun buyruqlarni **Mac'ga moslab** berish kerak: `python` o'rniga `python3`, `set` o'rniga `export`, terminal zsh.
- **O'rnatilgan narsalar:**
  - Ollama: `qwen2.5-coder:3b` va `qwen3.5:4b` modellari, manzil `http://127.0.0.1:11434`.
  - Docker Desktop, Git, GitHub CLI (`gh`, login: **detroit18**).
  - Jenkins: Homebrew orqali o'rnatilgan, `jenkins-lts --httpPort=8081` bilan ishga tushadi, user `azizbek`.
  - Aider: `~/.local/bin/aider` (PATH'da yo'q).
- **Oldingi loyiha:** `~/Desktop/Coding-AI/student-grade-manager`. U GitHub va Jenkins orqali Docker'ga deploy qilinadi va port **5000** ni band qiladi. Yangi loyiha shuning uchun **5001** portda ishlaydi.
- **MQTT broker** `192.168.232.253:1883` faqat universitetdagi **PwP_IoT Wi-Fi** tarmog'ida ishlaydi. Uydan unga ulanib bo'lmaydi, bu normal holat.
- **Yangi loyiha papkasi:** `~/Desktop/Coding-AI/iot-dashboard`. Barcha fayllar tayyor va 28 ta test o'tadi.

---

## 1. Topshiriq nima talab qiladi (12092026_AI_Agent.pdf)

**Maqsad:** RAG asosidagi Python Coding Agent yordamida Arduino UNO R4 WiFi MQTT ma'lumotlarini real vaqtda ko'rsatadigan web-dastur yasash, uni test qilish va deploy qilish.

| # | Topshiriq | Qisqacha |
|---|---|---|
| 1 | MQTT data investigation | Broker'ga ulanib, 5 ta topic payload'ini, ma'lumot turlari va birliklarini aniqlash |
| 2 | RAG knowledge base | `agent.py` ga MQTT, Flask, JSON, thread safety, real-time web va testing hujjatlarini qo'shish, indexni qayta qurish, qidiruvni ko'rsatish |
| 3 | Agent configuration | Source fayllar, MQTT parametrlar, promptlar, dependency'lar, test buyruqlari va git'ni sozlash. Agent kod yozishi, test qilishi, xatoni tuzatishi va publish'dan oldin odamdan ruxsat so'rashi kerak |
| 4 | Dashboard | MQTT'ga ulanish, 5 ta topic'ga subscribe, real-time ko'rsatish (refresh'siz), ulanish holati, buzuq xabarlarga chidamlilik, qayta ulanish, ma'lumot bo'lmasa ham ishlash |
| 5 | Unit testlar | Payload, store, noto'g'ri xabar, noma'lum topic, Flask va JSON API. Arduino va broker'siz ishlashi kerak |
| 6 | GitHub + Docker | Yangi repo ochish, Dockerfile tayyorlash, push qilish |
| 7 | Jenkins | Checkout → sintaksis → test → build → deploy → verify, yangi commitlarni avtomatik aniqlash |
| 8 | Demonstratsiya | Promptdan to deploy bo'lgan, jonli ma'lumot ko'rsatayotgan saytgacha butun jarayonni ko'rsatish va kodni, RAG'ni, MQTT'ni, testlarni hamda Jenkins'ni tushuntirish |

**Muhim:** topshiriq "mavjud agent.py ni o'zgartiring" deydi, lekin Azizbekda eski `agent.py` yo'q edi. Shuning uchun RAG agent **noldan** yozildi.

---

## 2. Nima QILINDI (holat: 2026-12-09)

✅ Barcha 8 ta topshiriq uchun fayllar yozildi va `~/Desktop/Coding-AI/iot-dashboard` papkasiga joylandi.
✅ 28 ta test o'tdi.
✅ Dashboard sinov MQTT broker'iga ulandi: ma'lumot oldi, buzuq xabarni sanadi, broker o'chganda qulamadi.
✅ Agentning "xato → AI tuzatadi → test o'tdi" sikli tekshirildi: 1-urinish SyntaxError berdi, 2-urinishda 28 test o'tdi.
✅ RAG qidiruvi tekshirildi: "mqtt reconnect" so'roviga `01_mqtt_python.md` topildi.

❌ **Hali qilinmagan narsalar (Azizbek o'zi qiladi):**
1. Mac'da venv yaratish va testlarni ishga tushirish.
2. Agentni haqiqiy qwen modeli bilan ishlatib ko'rish.
3. `git init` va GitHub'ga push qilish.
4. Docker build.
5. Jenkins'da yangi pipeline yaratish.
6. Sinfda (PwP_IoT) Task 1 ni bajarish va jonli demo.

---

## 3. Papka tuzilishi va har bir fayl nima qiladi

```
iot-dashboard/
├── app.py                 # Flask sayt + MQTT client
├── sensors.py             # xabarni tekshirish + thread-safe ombor
├── templates/index.html   # dashboard ko'rinishi (har 0.5 s yangilanadi)
├── tests/test_app.py      # 28 ta pytest test
├── mqtt_probe.py          # Task 1: broker'dagi xabarlarni ko'rish
├── requirements.txt       # Flask, paho-mqtt
├── Dockerfile             # Docker image
├── .dockerignore  .gitignore
├── Jenkinsfile            # CI/CD pipeline
├── README.md              # qisqa yo'riqnoma
└── agent/
    ├── agent.py           # RAG coding agent
    ├── config.json        # agent sozlamalari
    └── knowledge/         # RAG hujjatlari (7 ta .md)
```

### 3.1 `sensors.py` — dasturning "miyasi"
- `TOPIC_SCHEMAS`: har bir topic qaysi maydonlarni va qaysi turlarni kutishini belgilaydi.
- `process_message(topic, payload)` xabarni quyidagi tartibda tekshiradi:
  1. topic bizniki emasmi? Unda `UnsupportedTopic`.
  2. Xabar UTF-8 emasmi yoki JSON buzuqmi? Unda `InvalidMessage`.
  3. JSON obyekt (`{}`) emasmi? Unda `InvalidMessage`.
  4. Kerakli maydon yo'qmi yoki turi xatomi? Unda `InvalidMessage`. Python'da `True` ham `int` hisoblanadi, shuning uchun son kutilgan maydonda bool alohida rad etiladi.

  Hammasi to'g'ri bo'lsa, toza `dict` qaytaradi.
- `SensorStore` — har bir topic'ning oxirgi qiymatini saqlaydi. Ichida `threading.Lock` bor: MQTT thread yozadi, Flask thread'lari o'qiydi va bir-biriga xalaqit bermaydi. `snapshot()` ma'lumotning **nusxasini** qaytaradi.
- `handle_message()` — hech qachon xato otmaydi. Xabar noto'g'ri bo'lsa, faqat `errors` hisoblagichi oshadi. Buzuq xabar kelganda dastur shu tufayli to'xtamaydi.
- Bu faylda MQTT ham, Flask ham yo'q. Shuning uchun uni broker'siz test qilish oson.

### 3.2 `app.py` — sayt va MQTT
- `MQTT_BROKER` va `MQTT_PORT` environment o'zgaruvchilardan olinadi (standart qiymat 192.168.232.253:1883).
- Yo'llar (route'lar):
  - `/` — dashboard sahifasi;
  - `/api/sensors` — barcha ma'lumot JSON ko'rinishida;
  - `/api/health` — holat (Jenkins shu manzilni tekshiradi).
- `on_connect` — ulanish muvaffaqiyatli bo'lsa, 5 ta topic'ga subscribe qiladi. Obuna shu yerda turgani uchun qayta ulanganda u ham avtomatik tiklanadi.
- `on_disconnect` — holatni "disconnected" qiladi.
- `on_message` — kelgan xabarni `handle_message` ga beradi.
- `start_mqtt()`:
  - `paho-mqtt 2.x` ishlatiladi (`CallbackAPIVersion.VERSION2`);
  - `reconnect_delay_set(1, 30)` aloqa uzilsa 1–30 soniya oralig'ida qayta urinadi;
  - `connect_async` broker o'chiq bo'lsa ham dasturni qulatmaydi;
  - `loop_start()` MQTT'ni alohida thread'da ishlatadi.
- MQTT faqat `if __name__ == "__main__":` ichida ishga tushadi, shuning uchun testlar faylni import qilganda broker'ga ulanmaydi.

### 3.3 `templates/index.html` — ko'rinish
- 5 ta karta bor: Temperature & Humidity, Distance (chiziqli indikator bilan), Knob, Movement (x, y, z, roll, pitch, yaw) va Buttons (A/B/C bosilsa ko'k bo'ladi).
- JavaScript har **500 ms** da `fetch('/api/sensors')` qiladi va DOM'ni yangilaydi, refresh kerak emas.
- Tepada yashil yoki qizil MQTT holati ko'rinadi. Ma'lumot kelmagan karta "No data yet" deb yozadi, har bir qiymat ostida "updated X s ago" chiqadi, pastda buzuq xabarlar soni ko'rsatiladi.

### 3.4 `tests/test_app.py` — 28 ta test
| Guruh | Nimani tekshiradi |
|---|---|
| Payload processing | 5 ta topic uchun to'g'ri xabar, qiymatlar, bool'ga o'tkazish, ortiqcha maydonlar |
| Invalid messages | 9 xil buzuq xabar: "not json", bo'sh xabar, `[1,2,3]`, `42`, maydon yo'q, noto'g'ri tur, bool, UTF-8 bo'lmagan baytlar |
| Unsupported topic | `arduino/unknown` |
| Storage | update/get, oxirgi qiymat saqlanishi, bo'sh snapshot, 8 thread bilan thread safety |
| Flask | `/` 200 qaytaradi, `/api/sensors` ma'lumotli va ma'lumotsiz holatda, `/api/health` |
| MQTT callbacks | `SimpleNamespace` bilan soxta client: on_connect → 5 ta subscribe, on_message → store, on_disconnect |

Broker kerak emas: xabarlar test ichida bayt ko'rinishida yasaladi, `monkeypatch` esa har bir test uchun toza store beradi.

### 3.5 `agent/` — RAG Coding Agent (Task 2–3)
**RAG nima:** *Retrieval-Augmented Generation*. AI'ga savol yuborishdan oldin hujjatlar ichidan mos bo'laklar topiladi va savol bilan birga yuboriladi. Kichik 3B model hamma narsani bilmaydi, lekin to'g'ri hujjatni ko'rsa, to'g'ri kod yozadi.

**Qanday ishlaydi (`agent.py`):**
1. `build` — `knowledge/*.md` fayllar `##` sarlavhalar bo'yicha bo'laklarga bo'linadi (jami 35 bo'lak). Har bir bo'lak vektorga aylanadi:
   - agar `nomic-embed-text` modeli o'rnatilgan bo'lsa, **Ollama embedding** ishlatiladi;
   - aks holda avtomatik **TF-IDF** ishlatiladi (so'z chastotasi bo'yicha).

   Natija `rag_index.json` fayliga yoziladi.
2. `search "savol"` — savol ham vektorga aylanadi va **cosine similarity** bo'yicha eng mos 4 ta bo'lak topiladi.
3. `develop <nom>` quyidagi tartibda ishlaydi:
   - RAG orqali mos hujjatlarni topadi;
   - promptni yig'adi: system prompt + hujjatlar + MQTT parametrlar + dependency'lar + boshqa fayllar + vazifa;
   - `qwen2.5-coder:3b` faylni yozadi;
   - `py_compile` va `pytest` ishga tushadi;
   - xato chiqsa, xato matni AI'ga qaytariladi va u tuzatadi (3 urinishgacha);
   - 3 urinishda ham bo'lmasa, eski fayl `.bak` dan qayta tiklanadi.
4. `publish` — testlarni o'tkazadi va `git status` hamda `git diff` ni ko'rsatadi. Keyin **"Publish these changes to GitHub? [y/N]"** deb so'raydi: bu **human approval**. `y` bosilsa, `git add`, `commit` va `push` qilinadi.
5. `ask "savol"` — RAG yordamida savolga javob beradi. `test` — faqat testlarni ishga tushiradi.

Agent faqat Python standart kutubxonasidan foydalanadi (urllib, json, subprocess), qo'shimcha o'rnatish kerak emas.

**`config.json` (Task 3 talablari):**
| Kalit | Nima |
|---|---|
| `source_files` | sensors.py, app.py, templates/index.html, tests/test_app.py |
| `mqtt` | broker, port va 5 ta topic |
| `prompts` | `sensors`, `app` va `tests` uchun tayyor development promptlar |
| `dependencies` | Flask==3.1.2, paho-mqtt==2.1.0, pytest |
| `test_commands` | `py_compile` + `pytest` |
| `git` | remote origin, branch main, commit prefiksi |
| `max_fix_attempts` | 3 |

**`knowledge/` (Task 2 talab qilgan 6 ta mavzu va loyiha ma'lumoti):**
01 MQTT/paho · 02 Flask · 03 JSON · 04 Concurrency/thread safety · 05 Real-time web · 06 Testing/pytest · 07 Loyihadagi MQTT topic'lar (Task 1 natijasi).

### 3.6 Qolgan fayllar
- **`mqtt_probe.py`** — `arduino/#` ga obuna bo'lib, har bir xabarni, uning maydonlari va turlarini chiqaradi. Ctrl+C bosilganda xulosa beradi.
- **`Dockerfile`** — `python:3.12-slim` asosida. Kutubxonalarni o'rnatadi, `sensors.py`, `app.py` va `templates/` ni nusxalaydi, port 5000'ni ochadi.
- **`Jenkinsfile`** — 6 ta bosqich (5.6-bo'limga qarang), `pollSCM('H/2 * * * *')` va Mac uchun PATH qatori bilan.

---

## 4. MQTT ma'lumotlari (Task 1)

Broker: `192.168.232.253:1883`. Xabarlar JSON formatida.

| Topic | Maydonlar | Turi | Birlik | Misol |
|---|---|---|---|---|
| arduino/thermo | temperature, humidity | float | °C, % | `{"temperature": 23.5, "humidity": 41.2}` |
| arduino/distance | distance_mm | int/float | mm | `{"distance_mm": 312}` |
| arduino/knob | value, pressed | int, bool | raw qiymat, bosilgan/yo'q | `{"value": 512, "pressed": false}` |
| arduino/movement | x, y, z, roll, pitch, yaw | float | x/y/z: g (tezlanish), roll/pitch/yaw: gradus | `{"x":0.01,"y":-0.02,"z":0.98,"roll":1.5,"pitch":-2,"yaw":90}` |
| arduino/buttons | A, B, C | bool yoki 0/1 | bosilgan holat | `{"A": 1, "B": 0, "C": 0}` |

⚠️ Maydon nomlari oldingi darslarda ishlatilgan kod asosida yozilgan. Sinfda `mqtt_probe.py` ni ishga tushirib, haqiqiy xabar bilan solishtiring. Birorta nom farq qilsa (masalan, `distance` va `distance_mm`), uni `sensors.py` dagi `TOPIC_SCHEMAS` ichida, `tests/test_app.py` dagi `VALID` ichida va `index.html` da almashtiring.

---

## 5. Nima QILISH KERAK — qadamma-qadam (Mac terminal)

### 5.1 O'rnatish va test (uyda ham bo'ladi)
```bash
cd ~/Desktop/Coding-AI/iot-dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt pytest
python -m pytest -v
```
✅ Oxirida `28 passed` chiqishi kerak.

### 5.2 RAG'ni ko'rsatish (Task 2)
```bash
cd agent
python agent.py build
python agent.py search "how to reconnect mqtt"
python agent.py search "thread safe lock"
python agent.py search "flask test client"
python agent.py ask "How do I subscribe to MQTT topics in paho 2.x?"
cd ..
```
✅ `build` "indexed 35 chunks from 7 documents" deb chiqaradi. `search` har bir so'rovga mos hujjatni ball bilan ko'rsatadi.
💡 Ixtiyoriy: `ollama pull nomic-embed-text` buyrug'idan keyin `python agent/agent.py build` ni qayta ishlatsangiz, haqiqiy embedding ishlaydi (`mode=ollama`). Domlaga ko'rsatish uchun bu yanada yaxshi.
⚠️ `ask` va `develop` uchun Ollama ishlab turishi kerak (`ollama serve` yoki Ollama ilovasi ochiq bo'lsin).

### 5.3 Agent bilan kod yozdirish (Task 3–4)
```bash
cd agent
python agent.py develop sensors
python agent.py develop app
python agent.py develop tests
cd ..
```
- Har bir buyruq 2–5 daqiqa oladi. **Kutayotganda klaviaturaga tegmang.**
- Agent yozgan kod testdan o'tmasa, eski (ishlaydigan) fayl o'zi qayta tiklanadi. Shuning uchun xavfli emas.
- O'zgarishni ko'rish: `git diff`. AI yozgan kod yoqmasa: `git checkout -- sensors.py`.

Erkin prompt misoli:
```bash
python agent/agent.py develop --file app.py --task "Add /api/topics endpoint that returns the list of MQTT topics" --publish
```

### 5.4 Dashboard'ni lokal ishga tushirish
```bash
python app.py
```
Brauzerda `http://127.0.0.1:5000` ni oching. Uyda "MQTT: disconnected" va "No data yet" chiqadi, bu **normal**: dastur broker'siz ham ishlayveradi. PwP_IoT tarmog'ida esa yashil "connected" va jonli raqamlar chiqadi.
⚠️ Agar 5000 port band bo'lsa (grade-manager konteyneri yoki AirPlay), `PORT=5002 python app.py` bilan ishga tushiring.

### 5.5 GitHub + Docker (Task 6)
```bash
git init -b main
git add .
git commit -m "IoT dashboard + RAG agent"
gh repo create iot-dashboard --public --source=. --push
```
Docker'ni tekshirish (Docker Desktop ochiq bo'lsin: `open -a Docker`):
```bash
docker build -t iot-dashboard .
docker run --rm -p 5001:5000 iot-dashboard
```
`http://127.0.0.1:5001` ni oching. To'xtatish uchun Ctrl+C bosing.

### 5.6 Jenkins (Task 7)
1. **Alohida** terminalda `jenkins-lts --httpPort=8081` ni ishga tushiring. Bu terminalga boshqa buyruq yozmang.
2. `http://localhost:8081` ni oching → **New Item** → nomi `iot-dashboard` → **Pipeline** → OK.
3. **Pipeline** bo'limida Definition: *Pipeline script from SCM* → SCM: *Git* → Repository URL: `https://github.com/detroit18/iot-dashboard.git` → Branch: `*/main` → Script Path: `Jenkinsfile` → **Save**.
4. **Build Now** ni bosing.

Pipeline bosqichlari:
| Bosqich | Nima qiladi |
|---|---|
| Checkout | GitHub'dan kodni oladi |
| Syntax check | `python:3.12-slim` konteynerida `py_compile` |
| Test | konteynerda `pip install` + `pytest` |
| Build | `docker build -t iot-dashboard:<BUILD_NUMBER>` |
| Deploy | eski konteynerni o'chiradi va yangisini `127.0.0.1:5001` da ishga tushiradi |
| Verify | `curl /api/health` va sahifada "Live Sensors" borligini tekshiradi |

✅ Natija: **Finished: SUCCESS**.

**Avtomatik aniqlashni tekshirish:**
```bash
sed -i '' 's/Live Sensors/Live Sensor Data/' templates/index.html
sed -i '' 's/Live Sensors/Live Sensor Data/' tests/test_app.py
sed -i '' 's/Live Sensors/Live Sensor Data/' Jenkinsfile
git commit -am "change title" && git push
```
2 daqiqa ichida Jenkins o'zi yangi build boshlaydi.

### 5.7 Sinfda demo (Task 1 + 8, PwP_IoT Wi-Fi)
1. `python mqtt_probe.py` — xabarlarni ko'rsating, Ctrl+C bilan xulosani chiqaring. Maydon nomlarini 4-bo'limdagi jadval bilan solishtiring.
2. `python agent/agent.py search "mqtt reconnect"` — RAG'ni ko'rsating.
3. `python agent/agent.py develop app` — agent kod yozadi va test qiladi.
4. `python agent/agent.py publish` — `y` bosasiz va kod GitHub'ga chiqadi.
5. Jenkins'da avtomatik build boshlanadi va SUCCESS bilan tugaydi.
6. `http://127.0.0.1:5001` ni oching: jonli Arduino ma'lumotlari ko'rinadi. Knob'ni burang va tugmalarni bosing, raqamlar o'zgaradi.

---

## 6. Domla so'rashi mumkin bo'lgan savollar va javoblar (Task 8)

**RAG qanday ishlaydi?**
Hujjatlar bo'laklarga bo'linadi va har biri vektorga aylantiriladi (embedding yoki TF-IDF). Savol ham vektorga aylanadi. Cosine similarity bo'yicha eng yaqin 4 ta bo'lak tanlanib, promptga qo'shiladi. Model shu hujjatlarga tayanib javob yoki kod yozadi. Natijada xato kamayadi: masalan, model paho 2.x'ning to'g'ri callback imzosini hujjatdan oladi.

**Nima uchun TF-IDF va embedding ikkalasi ham bor?**
Embedding ma'no bo'yicha qidiradi, lekin uning uchun alohida model kerak. TF-IDF so'zlar bo'yicha qidiradi va hech narsa talab qilmaydi. `retriever: "auto"` embedding modeli bor bo'lsa uni, yo'q bo'lsa TF-IDF'ni tanlaydi.

**MQTT qanday ishlaydi?**
Bu publish/subscribe protokoli. Arduino broker'ga `arduino/thermo` topic'iga xabar yuboradi (publish), dashboard esa shu topic'ga subscribe bo'ladi. Broker xabarni barcha obunachilarga tarqatadi. Port 1883 (TCP).

**Aloqa uzilsa nima bo'ladi?**
`on_disconnect` holatni qizilga o'zgartiradi. paho `reconnect_delay_set(1, 30)` bilan o'zi qayta ulanadi, `on_connect` qayta subscribe qiladi va sahifa yana yashil bo'ladi.

**Buzuq xabar kelsa-chi?**
`process_message` `InvalidMessage` xatosini otadi. `handle_message` uni ushlab, `errors` ni oshiradi va `last_error` ga yozadi. Dastur ishlashda davom etadi. Xatolar soni sahifaning pastida ko'rinadi.

**Thread safety nima uchun kerak?**
paho `loop_start()` alohida thread'da xabar yozadi, Flask esa boshqa thread'larda o'qiydi. Ular bir vaqtda ishlasa, ma'lumot buzilishi mumkin. `threading.Lock` bir vaqtda faqat bitta thread kirishiga ruxsat beradi, `snapshot()` esa nusxa qaytaradi.

**Sahifa refresh'siz qanday yangilanadi?**
JavaScript `setInterval(refresh, 500)` har yarim soniyada `/api/sensors` dan JSON oladi va faqat raqamlarni almashtiradi.

**Testlar broker'siz qanday ishlaydi?**
Mantiq `sensors.py` da alohida turadi va MQTT'ga bog'liq emas. Xabarlar test ichida bayt ko'rinishida yasaladi. Callback'lar `SimpleNamespace` soxta obyekti bilan chaqiriladi. Flask `test_client()` server ishga tushirmasdan so'rov yuboradi. MQTT faqat `__main__` ichida ishga tushadi.

**Agent xatoni qanday tuzatadi?**
Kod yozilgandan keyin `pytest` ishlaydi. Test o'tmasa, xato matni "The tests failed... fix it" degan xabar bilan modelga qaytariladi. Bu 3 martagacha takrorlanadi. Baribir bo'lmasa, eski fayl tiklanadi.

**Human approval qayerda?**
`publish` buyrug'i avval testlarni o'tkazadi va diff'ni ko'rsatadi, keyin `[y/N]` deb so'raydi. Odam `y` demaguncha push qilinmaydi.

**Jenkins o'zgarishni qanday biladi?**
`pollSCM('H/2 * * * *')` har 2 daqiqada GitHub'ni tekshiradi. Yangi commit bo'lsa, build boshlanadi.

**Nima uchun testlar Docker ichida ishlaydi?**
Toza muhitda ishlashi uchun: natija dasturchining kompyuteridagi kutubxonalarga bog'liq bo'lmaydi.

**Nima uchun port 5001?**
5000 portni oldingi student-grade-manager konteyneri band qilgan.

---

## 7. Ko'p uchraydigan xatolar va yechimlar

| Xato | Yechim |
|---|---|
| `python: command not found` | venv'ni faollashtiring (`source venv/bin/activate`) yoki `python3` deb yozing |
| `externally-managed-environment` | venv ichida ishlang |
| `ModuleNotFoundError: paho` | `pip install -r requirements.txt` (venv faol holatda) |
| `Connection refused 11434` | Ollama ochiq emas: `ollama serve` yoki Ollama ilovasini oching |
| `model not found` | `ollama pull qwen2.5-coder:3b` |
| `Cannot connect to the Docker daemon` | `open -a Docker`, keyin 30 soniya kuting |
| `port is already allocated` / 5000 band | `docker ps`, keyin `docker rm -f <nom>`, yoki boshqa portdan foydalaning |
| Jenkins'da `docker: not found` | Jenkinsfile'dagi `PATH` qatori bor-yo'qligini tekshiring |
| Jenkins'da `pull ... DeadlineExceeded` | Internet sekin: terminalda `docker pull python:3.12-slim` ni qo'lda ishga tushiring, keyin qayta build qiling |
| Dashboard doim "disconnected" | PwP_IoT Wi-Fi'da emassiz yoki broker o'chiq. Tekshirish: `nc -vz 192.168.232.253 1883` |
| Telegram'dan nusxalangan kodda `SyntaxError` | Egri qo'shtirnoqlar (“ ”) bor, ularni oddiy `"` ga almashtiring |
| `gh repo create` "already exists" | `git remote add origin https://github.com/detroit18/iot-dashboard.git && git push -u origin main` |
| Agent kutayotganda yozilgan harflar buyruq bo'lib ketdi | Kutish paytida klaviaturaga tegmang |

---

## 8. Vaqt rejasi
| Qadam | Vaqt |
|---|---|
| 5.1 o'rnatish + test | 5 daq |
| 5.2 RAG | 5 daq |
| 5.3 agent bilan generatsiya | 15–20 daq |
| 5.5 GitHub + Docker | 10 daq |
| 5.6 Jenkins | 10–15 daq |
| 5.7 sinfda demo | 15 daq |
| 6-bo'limni o'qib tayyorlanish | 30 daq |

---

## 9. AI yordamchiga ko'rsatmalar (bepul Claude uchun)
- Javoblarni o'zbekcha, qisqa yozing. Buyruqlar Mac (zsh) uchun bo'lsin.
- Kodni o'zgartirishdan oldin 10-bo'limdagi to'liq kodni o'qing. Fayl nomlari va funksiya imzolarini saqlang, aks holda testlar buziladi.
- Har bir o'zgarishdan keyin `python -m pytest -v` ishga tushirishni ayting.
- MQTT broker faqat sinfda ishlaydi. Uyda "disconnected" bo'lishi xato emas.
- Azizbek xato skrinshotini yuborsa, avval 7-bo'limdagi jadvalni tekshiring.

---

## 10. TO'LIQ KOD (har bir faylning hozirgi holati)

### `sensors.py`
```python
"""MQTT payload processing and thread-safe sensor storage.

This module has no MQTT or Flask dependency, so it can be unit-tested
without the Arduino or the broker.
"""
import json
import threading
import time

# topic -> {field: allowed types}
TOPIC_SCHEMAS = {
    "arduino/thermo": {"temperature": (int, float), "humidity": (int, float)},
    "arduino/distance": {"distance_mm": (int, float)},
    "arduino/knob": {"value": (int, float), "pressed": (bool, int)},
    "arduino/movement": {
        "x": (int, float), "y": (int, float), "z": (int, float),
        "roll": (int, float), "pitch": (int, float), "yaw": (int, float),
    },
    "arduino/buttons": {"A": (bool, int), "B": (bool, int), "C": (bool, int)},
}

TOPICS = list(TOPIC_SCHEMAS)

UNITS = {
    "temperature": "°C", "humidity": "%", "distance_mm": "mm",
    "roll": "°", "pitch": "°", "yaw": "°",
}


class InvalidMessage(ValueError):
    """Raised when a payload is not valid JSON or does not match the schema."""


class UnsupportedTopic(ValueError):
    """Raised when a message arrives on a topic we do not handle."""


def process_message(topic, payload):
    """Validate one MQTT message and return a clean dict of sensor values.

    payload may be bytes or str. Raises UnsupportedTopic or InvalidMessage.
    """
    if topic not in TOPIC_SCHEMAS:
        raise UnsupportedTopic(f"unsupported topic: {topic}")

    if isinstance(payload, (bytes, bytearray)):
        try:
            payload = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InvalidMessage("payload is not UTF-8") from exc

    try:
        data = json.loads(payload)
    except (json.JSONDecodeError, TypeError) as exc:
        raise InvalidMessage(f"malformed JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise InvalidMessage("payload must be a JSON object")

    schema = TOPIC_SCHEMAS[topic]
    result = {}
    for field, types in schema.items():
        if field not in data:
            raise InvalidMessage(f"missing field '{field}'")
        value = data[field]
        # bool is a subclass of int: reject bools in numeric-only fields
        if isinstance(value, bool) and bool not in types:
            raise InvalidMessage(f"field '{field}' must be a number")
        if not isinstance(value, types):
            raise InvalidMessage(f"field '{field}' has wrong type")
        if bool in types:
            value = bool(value)
        result[field] = value
    return result


class SensorStore:
    """Keeps the latest reading per topic. Safe to use from the MQTT thread
    and Flask request threads at the same time."""

    def __init__(self):
        self._lock = threading.Lock()
        self._data = {}
        self.connected = False
        self.errors = 0
        self.last_error = None

    def update(self, topic, values):
        with self._lock:
            self._data[topic] = {"values": values, "timestamp": time.time()}

    def get(self, topic):
        with self._lock:
            item = self._data.get(topic)
            return dict(item) if item else None

    def record_error(self, message):
        with self._lock:
            self.errors += 1
            self.last_error = message

    def set_connected(self, state):
        with self._lock:
            self.connected = bool(state)

    def snapshot(self):
        with self._lock:
            return {
                "connected": self.connected,
                "errors": self.errors,
                "last_error": self.last_error,
                "server_time": time.time(),
                "units": UNITS,
                "sensors": {t: (dict(self._data[t]) if t in self._data else None)
                            for t in TOPICS},
            }


def handle_message(store, topic, payload):
    """Process a message and store it. Never raises: errors are counted."""
    try:
        values = process_message(topic, payload)
    except (InvalidMessage, UnsupportedTopic) as exc:
        store.record_error(f"{topic}: {exc}")
        return False
    store.update(topic, values)
    return True
```

### `app.py`
```python
"""Real-time IoT monitoring dashboard (Flask + MQTT)."""
import os

from flask import Flask, jsonify, render_template

from sensors import TOPICS, SensorStore, handle_message

MQTT_BROKER = os.environ.get("MQTT_BROKER", "192.168.232.253")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))

store = SensorStore()
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html", broker=MQTT_BROKER, port=MQTT_PORT)


@app.route("/api/sensors")
def api_sensors():
    return jsonify(store.snapshot())


@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok", "mqtt_connected": store.connected})


# ---------------- MQTT client (runs in a background thread) ----------------
def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        store.set_connected(True)
        for topic in TOPICS:
            client.subscribe(topic)
        print(f"[MQTT] connected to {MQTT_BROKER}:{MQTT_PORT}, subscribed to {len(TOPICS)} topics")
    else:
        store.set_connected(False)
        print(f"[MQTT] connection refused: {reason_code}")


def on_disconnect(client, userdata, flags, reason_code, properties=None):
    store.set_connected(False)
    print(f"[MQTT] disconnected ({reason_code}), paho will reconnect automatically")


def on_message(client, userdata, msg):
    handle_message(store, msg.topic, msg.payload)


def start_mqtt():
    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot-dashboard")
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)  # recover from interruptions
    client.connect_async(MQTT_BROKER, MQTT_PORT, keepalive=30)  # does not block if broker is down
    client.loop_start()
    return client


if __name__ == "__main__":
    start_mqtt()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
```

### `templates/index.html`
```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Arduino IoT Dashboard</title>
<style>
  :root { --bg:#0f1720; --card:#18222e; --text:#e6edf3; --muted:#8b98a5; --ok:#2ea043; --bad:#da3633; --accent:#58a6ff; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--text); }
  header { display:flex; justify-content:space-between; align-items:center; padding:18px 28px; border-bottom:1px solid #263241; }
  h1 { font-size:20px; margin:0; }
  .status { padding:6px 12px; border-radius:20px; font-size:14px; font-weight:600; }
  .on { background:rgba(46,160,67,.15); color:var(--ok); }
  .off { background:rgba(218,54,51,.15); color:var(--bad); }
  main { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:18px; padding:24px 28px; }
  .card { background:var(--card); border-radius:12px; padding:18px; }
  .card h2 { font-size:13px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); margin:0 0 12px; }
  .row { display:flex; justify-content:space-between; padding:4px 0; font-size:15px; }
  .val { font-variant-numeric:tabular-nums; font-weight:600; }
  .big { font-size:34px; font-weight:700; font-variant-numeric:tabular-nums; }
  .age, .empty { color:var(--muted); font-size:12px; margin-top:10px; }
  .bar { height:8px; background:#263241; border-radius:4px; margin-top:10px; overflow:hidden; }
  .bar > div { height:100%; background:var(--accent); width:0; transition:width .3s; }
  .btns { display:flex; gap:10px; }
  .btn { flex:1; text-align:center; padding:14px 0; border-radius:8px; background:#263241; font-weight:700; }
  .btn.pressed { background:var(--accent); color:#000; }
  footer { color:var(--muted); font-size:12px; padding:0 28px 20px; }
</style>
</head>
<body>
<header>
  <h1>Arduino UNO R4 WiFi — Live Sensors</h1>
  <span id="status" class="status off">MQTT: connecting…</span>
</header>
<main id="cards"></main>
<footer>Broker {{ broker }}:{{ port }} · malformed messages: <span id="errors">0</span> <span id="lasterr"></span></footer>

<script>
const fmt = (v, d=1) => (typeof v === "number" ? v.toFixed(d) : v);
const cards = {
  "arduino/thermo":   ["Temperature & Humidity", v => `
      <div class="big">${fmt(v.temperature)} °C</div>
      <div class="row"><span>Humidity</span><span class="val">${fmt(v.humidity)} %</span></div>`],
  "arduino/distance": ["Distance", v => `
      <div class="big">${fmt(v.distance_mm,0)} mm</div>
      <div class="bar"><div style="width:${Math.min(100, v.distance_mm/20)}%"></div></div>`],
  "arduino/knob":     ["Knob", v => `
      <div class="big">${fmt(v.value,0)}</div>
      <div class="row"><span>Pressed</span><span class="val">${v.pressed ? "YES" : "no"}</span></div>`],
  "arduino/movement": ["Movement (IMU)", v =>
      ["x","y","z","roll","pitch","yaw"].map(k =>
        `<div class="row"><span>${k}</span><span class="val">${fmt(v[k],2)}${["roll","pitch","yaw"].includes(k)?" °":""}</span></div>`).join("")],
  "arduino/buttons":  ["Buttons", v => `<div class="btns">` +
      ["A","B","C"].map(k => `<div class="btn ${v[k] ? "pressed" : ""}">${k}</div>`).join("") + `</div>`],
};

const main = document.getElementById("cards");
for (const [topic, [title]] of Object.entries(cards)) {
  main.insertAdjacentHTML("beforeend",
    `<section class="card" id="${topic.replace("/", "-")}"><h2>${title}</h2><div class="body"><div class="empty">No data yet</div></div><div class="age"></div></section>`);
}

async function refresh() {
  try {
    const r = await fetch("/api/sensors", {cache: "no-store"});
    const s = await r.json();
    const st = document.getElementById("status");
    st.textContent = s.connected ? "MQTT: connected" : "MQTT: disconnected";
    st.className = "status " + (s.connected ? "on" : "off");
    document.getElementById("errors").textContent = s.errors;
    document.getElementById("lasterr").textContent = s.last_error ? `(last: ${s.last_error})` : "";
    for (const [topic, [, render]] of Object.entries(cards)) {
      const el = document.getElementById(topic.replace("/", "-"));
      const item = s.sensors[topic];
      if (!item) continue;
      el.querySelector(".body").innerHTML = render(item.values);
      const age = Math.max(0, s.server_time - item.timestamp);
      el.querySelector(".age").textContent = `updated ${age.toFixed(1)} s ago`;
    }
  } catch (e) {
    const st = document.getElementById("status");
    st.textContent = "Server unreachable";
    st.className = "status off";
  }
}
refresh();
setInterval(refresh, 500);
</script>
</body>
</html>
```

### `tests/test_app.py`
```python
"""Unit tests. They never touch the real Arduino or MQTT broker."""
import json
import os
import sys
import threading
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module  # noqa: E402
from sensors import (  # noqa: E402
    TOPICS, InvalidMessage, SensorStore, UnsupportedTopic,
    handle_message, process_message,
)

VALID = {
    "arduino/thermo": {"temperature": 23.5, "humidity": 41},
    "arduino/distance": {"distance_mm": 312},
    "arduino/knob": {"value": 512, "pressed": False},
    "arduino/movement": {"x": 0.01, "y": -0.02, "z": 0.98, "roll": 1.5, "pitch": -2.0, "yaw": 90},
    "arduino/buttons": {"A": 1, "B": 0, "C": True},
}


# ---------- MQTT payload processing ----------
@pytest.mark.parametrize("topic", TOPICS)
def test_valid_payload_for_every_topic(topic):
    payload = json.dumps(VALID[topic]).encode()
    result = process_message(topic, payload)
    assert set(result) == set(VALID[topic])


def test_thermo_values():
    r = process_message("arduino/thermo", b'{"temperature": 25.3, "humidity": 50}')
    assert r == {"temperature": 25.3, "humidity": 50}


def test_buttons_converted_to_bool():
    r = process_message("arduino/buttons", '{"A": 1, "B": 0, "C": true}')
    assert r == {"A": True, "B": False, "C": True}


def test_extra_fields_ignored():
    r = process_message("arduino/distance", '{"distance_mm": 100, "debug": "x"}')
    assert r == {"distance_mm": 100}


# ---------- invalid messages ----------
@pytest.mark.parametrize("payload", [
    b"not json", b"", b"{temperature: 20}", b"[1, 2, 3]", b"42",
    b'{"temperature": 20}',                          # missing humidity
    b'{"temperature": "hot", "humidity": 40}',       # wrong type
    b'{"temperature": true, "humidity": 40}',        # bool is not a number
    b"\xff\xfe",                                     # not UTF-8
])
def test_invalid_thermo_messages(payload):
    with pytest.raises(InvalidMessage):
        process_message("arduino/thermo", payload)


def test_unsupported_topic():
    with pytest.raises(UnsupportedTopic):
        process_message("arduino/unknown", b'{"a": 1}')


def test_handle_message_never_raises_and_counts_errors():
    store = SensorStore()
    assert handle_message(store, "arduino/thermo", b"garbage") is False
    assert handle_message(store, "other/topic", b"{}") is False
    assert store.errors == 2
    assert store.get("arduino/thermo") is None


# ---------- storage and retrieval ----------
def test_store_update_and_get():
    store = SensorStore()
    assert handle_message(store, "arduino/distance", b'{"distance_mm": 150}')
    item = store.get("arduino/distance")
    assert item["values"] == {"distance_mm": 150}
    assert item["timestamp"] > 0


def test_store_keeps_latest_value():
    store = SensorStore()
    handle_message(store, "arduino/knob", b'{"value": 1, "pressed": false}')
    handle_message(store, "arduino/knob", b'{"value": 2, "pressed": true}')
    assert store.get("arduino/knob")["values"] == {"value": 2, "pressed": True}


def test_empty_store_snapshot():
    snap = SensorStore().snapshot()
    assert snap["connected"] is False
    assert set(snap["sensors"]) == set(TOPICS)
    assert all(v is None for v in snap["sensors"].values())


def test_store_thread_safety():
    store = SensorStore()

    def worker(n):
        for i in range(200):
            handle_message(store, "arduino/distance", json.dumps({"distance_mm": n * 1000 + i}))
            store.snapshot()

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert store.errors == 0
    assert store.get("arduino/distance") is not None


# ---------- Flask app and JSON API ----------
@pytest.fixture
def client(monkeypatch):
    fresh = SensorStore()
    monkeypatch.setattr(app_module, "store", fresh)
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c, fresh


def test_index_available(client):
    c, _ = client
    r = c.get("/")
    assert r.status_code == 200
    assert b"Live Sensors" in r.data


def test_api_with_no_data(client):
    c, _ = client
    r = c.get("/api/sensors")
    assert r.status_code == 200
    assert r.is_json
    body = r.get_json()
    assert body["connected"] is False
    assert all(v is None for v in body["sensors"].values())


def test_api_returns_stored_data(client):
    c, store = client
    handle_message(store, "arduino/thermo", b'{"temperature": 22.0, "humidity": 35}')
    store.set_connected(True)
    body = c.get("/api/sensors").get_json()
    assert body["connected"] is True
    assert body["sensors"]["arduino/thermo"]["values"]["temperature"] == 22.0
    assert body["units"]["temperature"] == "°C"


def test_health_endpoint(client):
    c, _ = client
    body = c.get("/api/health").get_json()
    assert body == {"status": "ok", "mqtt_connected": False}


# ---------- MQTT callbacks (fake client, no broker) ----------
def test_mqtt_callbacks(monkeypatch):
    fresh = SensorStore()
    monkeypatch.setattr(app_module, "store", fresh)
    subscribed = []
    fake = SimpleNamespace(subscribe=lambda t: subscribed.append(t))

    app_module.on_connect(fake, None, None, 0)
    assert fresh.connected is True
    assert subscribed == TOPICS

    msg = SimpleNamespace(topic="arduino/distance", payload=b'{"distance_mm": 77}')
    app_module.on_message(fake, None, msg)
    assert fresh.get("arduino/distance")["values"] == {"distance_mm": 77}

    app_module.on_disconnect(fake, None, None, 1)
    assert fresh.connected is False
```

### `mqtt_probe.py`
```python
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
```

### `agent/agent.py`
```python
#!/usr/bin/env python3
"""RAG-enabled Python Coding Agent for the IoT Monitoring Dashboard.

Commands
  python agent.py build                     rebuild the RAG knowledge base
  python agent.py search "query"            show retrieved documentation
  python agent.py ask "question"            answer a question using RAG
  python agent.py develop <prompt-name>     generate a file (sensors | app | tests)
  python agent.py develop --file X --task "..."   free-form development prompt
  python agent.py test                      run automated tests
  python agent.py publish                   commit + push (asks for approval)

Workflow of `develop`:
  retrieve docs -> build prompt -> LLM generates file -> run tests ->
  on failure send errors back to LLM (error correction, max N times) ->
  show diff -> ask human approval -> git publish.
Only the Python standard library is used.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["project_dir"] = os.path.abspath(os.path.join(HERE, cfg["project_dir"]))
    return cfg


# ============================== Ollama ==============================
def ollama_post(cfg, path, body, timeout=600):
    req = urllib.request.Request(
        cfg["ollama_url"] + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    return urllib.request.urlopen(req, timeout=timeout)


def ollama_embed(cfg, texts):
    with ollama_post(cfg, "/api/embed", {"model": cfg["embed_model"], "input": texts}, 300) as r:
        return json.load(r)["embeddings"]


def ollama_chat(cfg, messages):
    """Stream the answer so the user sees progress."""
    body = {"model": cfg["chat_model"], "messages": messages, "stream": True,
            "think": False, "options": {"temperature": 0.2, "num_ctx": 8192}}
    out = []
    try:
        resp = ollama_post(cfg, "/api/chat", body)
    except urllib.error.HTTPError:
        body.pop("think")  # older Ollama / models without thinking support
        resp = ollama_post(cfg, "/api/chat", body)
    with resp as r:
        for line in r:
            if not line.strip():
                continue
            chunk = json.loads(line)
            piece = chunk.get("message", {}).get("content", "")
            out.append(piece)
            print(piece, end="", flush=True)
            if chunk.get("done"):
                break
    print()
    return "".join(out)


# ============================== RAG ==============================
TOKEN = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]+")


def tokenize(text):
    return [t.lower() for t in TOKEN.findall(text)]


def chunk_markdown(text, source, max_chars=900):
    """Split a markdown file on ## headings, then by size."""
    title = text.splitlines()[0].lstrip("# ").strip() if text else source
    sections = re.split(r"\n(?=## )", text)
    chunks = []
    for sec in sections:
        sec = sec.strip()
        while sec:
            part, sec = sec[:max_chars], sec[max_chars:]
            chunks.append({"source": source, "title": title, "text": part})
    return chunks


def build_index(cfg):
    kdir = os.path.join(HERE, cfg["knowledge_dir"])
    chunks = []
    for name in sorted(os.listdir(kdir)):
        if name.endswith((".md", ".txt")):
            with open(os.path.join(kdir, name), encoding="utf-8") as f:
                chunks += chunk_markdown(f.read(), name)

    mode = cfg["retriever"]
    if mode in ("auto", "ollama"):
        try:
            vectors = ollama_embed(cfg, [c["text"] for c in chunks])
            for c, v in zip(chunks, vectors):
                c["vector"] = v
            mode = "ollama"
        except Exception as exc:
            if cfg["retriever"] == "ollama":
                raise
            print(f"[rag] embeddings unavailable ({exc}); using TF-IDF")
            mode = "tfidf"

    df = Counter()
    for c in chunks:
        c["tokens"] = Counter(tokenize(c["title"] + " " + c["text"]))
        df.update(set(c["tokens"]))
    index = {"mode": mode, "n": len(chunks), "df": df, "chunks": chunks}
    with open(os.path.join(HERE, cfg["index_file"]), "w", encoding="utf-8") as f:
        json.dump(index, f)
    files = sorted({c["source"] for c in chunks})
    print(f"[rag] indexed {len(chunks)} chunks from {len(files)} documents (mode={mode})")
    for name in files:
        print("   -", name)


def load_index(cfg):
    path = os.path.join(HERE, cfg["index_file"])
    if not os.path.exists(path):
        build_index(cfg)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1
    nb = math.sqrt(sum(y * y for y in b)) or 1
    return dot / (na * nb)


def tfidf_vec(tokens, df, n):
    return {t: (1 + math.log(c)) * math.log((n + 1) / (df.get(t, 0) + 1)) + 0.0
            for t, c in tokens.items()}


def sparse_cos(a, b):
    dot = sum(v * b.get(t, 0) for t, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values())) or 1
    nb = math.sqrt(sum(v * v for v in b.values())) or 1
    return dot / (na * nb)


def retrieve(cfg, query, k=None):
    k = k or cfg["top_k"]
    idx = load_index(cfg)
    chunks = idx["chunks"]
    if idx["mode"] == "ollama":
        q = ollama_embed(cfg, [query])[0]
        scored = [(cosine(q, c["vector"]), c) for c in chunks]
    else:
        q = tfidf_vec(Counter(tokenize(query)), idx["df"], idx["n"])
        scored = [(sparse_cos(q, tfidf_vec(c["tokens"], idx["df"], idx["n"])), c) for c in chunks]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


def format_context(results):
    return "\n\n".join(f"[{c['source']} — {c['title']}]\n{c['text']}" for _, c in results)


# ============================== Dev loop ==============================
def run_tests(cfg):
    """Run every configured test command. Returns (ok, combined_output)."""
    output = []
    for cmd in cfg["test_commands"]:
        print(f"$ {cmd}")
        p = subprocess.run(cmd, shell=True, cwd=cfg["project_dir"],
                           capture_output=True, text=True,
                           env={**os.environ, "PYTHONPYCACHEPREFIX": "/tmp/pycache"})
        text = (p.stdout + p.stderr).strip()
        print(text[-3000:])
        output.append(f"$ {cmd}\n{text}")
        if p.returncode != 0:
            return False, "\n".join(output)[-6000:]
    return True, "\n".join(output)


def extract_code(answer):
    blocks = re.findall(r"```(?:[a-zA-Z0-9_+-]*)\n(.*?)```", answer, re.S)
    if blocks:
        return max(blocks, key=len).rstrip() + "\n"
    return answer.strip() + "\n"


def read_project_files(cfg, exclude):
    parts = []
    for rel in cfg["source_files"]:
        path = os.path.join(cfg["project_dir"], rel)
        if rel != exclude and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                parts.append(f"### {rel}\n```\n{f.read()}\n```")
    return "\n\n".join(parts)


def develop(cfg, target_file, task, query):
    m = cfg["mqtt"]
    task = task.format(broker=m["broker"], port=m["port"], topics=", ".join(m["topics"]))
    results = retrieve(cfg, query or task)
    print("[rag] retrieved:", ", ".join(f"{c['source']}({s:.2f})" for s, c in results))

    path = os.path.join(cfg["project_dir"], target_file)
    backup = path + ".bak"
    if os.path.exists(path):
        shutil.copy2(path, backup)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    messages = [
        {"role": "system", "content": cfg["system_prompt"]},
        {"role": "user", "content":
            f"Documentation:\n{format_context(results)}\n\n"
            f"MQTT broker: {m['broker']}:{m['port']}, topics: {', '.join(m['topics'])}\n"
            f"Dependencies: {', '.join(cfg['dependencies'])}\n\n"
            f"Other project files:\n{read_project_files(cfg, target_file)}\n\n"
            f"TASK: {task}\n\nReturn the complete file `{target_file}`."},
    ]

    for attempt in range(1, cfg["max_fix_attempts"] + 1):
        print(f"\n===== attempt {attempt}: generating {target_file} with {cfg['chat_model']} =====")
        answer = ollama_chat(cfg, messages)
        with open(path, "w", encoding="utf-8") as f:
            f.write(extract_code(answer))
        ok, log = run_tests(cfg)
        if ok:
            print(f"\n[agent] tests passed on attempt {attempt}")
            if os.path.exists(backup):
                os.remove(backup)
            return True
        print(f"\n[agent] tests failed, asking the model to fix the errors")
        messages += [
            {"role": "assistant", "content": answer},
            {"role": "user", "content":
                f"The tests failed with this output:\n```\n{log}\n```\n"
                f"Fix `{target_file}` and return the complete corrected file."},
        ]

    print("[agent] could not produce a passing version; restoring the previous file")
    if os.path.exists(backup):
        shutil.move(backup, path)
    return False


def git(cfg, *args):
    print("$ git", " ".join(args))
    return subprocess.run(["git", *args], cwd=cfg["project_dir"], text=True)


def publish(cfg, message=None):
    ok, _ = run_tests(cfg)
    if not ok:
        print("[agent] tests fail — publication refused")
        return False
    git(cfg, "status", "--short")
    git(cfg, "diff", "--stat")
    answer = input("\nPublish these changes to GitHub? [y/N] ").strip().lower()
    if answer != "y":
        print("[agent] publication cancelled by user")
        return False
    message = message or input("Commit message: ").strip() or "update dashboard"
    git(cfg, "add", "-A")
    git(cfg, "commit", "-m", f"{cfg['git']['commit_prefix']} {message}")
    return git(cfg, "push", cfg["git"]["remote"], cfg["git"]["branch"]).returncode == 0


# ============================== CLI ==============================
def main():
    cfg = load_config()
    p = argparse.ArgumentParser(description="RAG coding agent for the IoT dashboard")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("-k", type=int)
    a = sub.add_parser("ask"); a.add_argument("question")
    d = sub.add_parser("develop")
    d.add_argument("prompt", nargs="?", help="name from config.json prompts")
    d.add_argument("--file"); d.add_argument("--task")
    d.add_argument("--publish", action="store_true", help="ask to publish after success")
    sub.add_parser("test")
    pu = sub.add_parser("publish"); pu.add_argument("-m", "--message")
    args = p.parse_args()

    if args.cmd == "build":
        build_index(cfg)
    elif args.cmd == "search":
        for score, c in retrieve(cfg, args.query, args.k):
            print(f"\n--- {score:.3f}  {c['source']} | {c['title']}\n{c['text'][:500]}")
    elif args.cmd == "ask":
        ctx = format_context(retrieve(cfg, args.question))
        ollama_chat(cfg, [
            {"role": "system", "content": "Answer using only the documentation provided."},
            {"role": "user", "content": f"Documentation:\n{ctx}\n\nQuestion: {args.question}"}])
    elif args.cmd == "develop":
        if args.prompt:
            pr = cfg["prompts"][args.prompt]
            ok = develop(cfg, pr["file"], pr["task"], pr.get("query"))
        elif args.file and args.task:
            ok = develop(cfg, args.file, args.task, None)
        else:
            p.error("give a prompt name or --file and --task")
        if ok and args.publish:
            publish(cfg)
        sys.exit(0 if ok else 1)
    elif args.cmd == "test":
        sys.exit(0 if run_tests(cfg)[0] else 1)
    elif args.cmd == "publish":
        sys.exit(0 if publish(cfg, args.message) else 1)


if __name__ == "__main__":
    main()
```

### `agent/config.json`
```json
{
  "ollama_url": "http://127.0.0.1:11434",
  "chat_model": "qwen2.5-coder:3b",
  "embed_model": "nomic-embed-text",
  "retriever": "auto",
  "top_k": 4,
  "knowledge_dir": "knowledge",
  "index_file": "rag_index.json",

  "project_dir": "..",
  "source_files": ["sensors.py", "app.py", "templates/index.html", "tests/test_app.py"],
  "dependencies": ["Flask==3.1.2", "paho-mqtt==2.1.0", "pytest"],

  "mqtt": {
    "broker": "192.168.232.253",
    "port": 1883,
    "topics": ["arduino/thermo", "arduino/distance", "arduino/knob", "arduino/movement", "arduino/buttons"]
  },

  "test_commands": [
    "python -m py_compile sensors.py app.py tests/test_app.py",
    "python -m pytest -v -p no:cacheprovider"
  ],
  "max_fix_attempts": 3,

  "git": {
    "remote": "origin",
    "branch": "main",
    "commit_prefix": "agent:"
  },

  "system_prompt": "You are a senior Python developer. You write complete, runnable files. Use only the libraries listed in the dependencies. Follow the provided documentation. Return ONLY the full content of the requested file inside one ```python code block, with no explanations.",

  "prompts": {
    "sensors": {
      "file": "sensors.py",
      "query": "parse validate JSON MQTT payload thread safe store lock",
      "task": "Write sensors.py for the Arduino IoT dashboard. Define TOPIC_SCHEMAS for the five topics {topics}, exceptions InvalidMessage and UnsupportedTopic, a function process_message(topic, payload) that decodes bytes, parses JSON, checks it is an object, checks required fields and types (reject bool in numeric fields, convert button/pressed fields to bool) and returns a dict. Define class SensorStore with a threading.Lock, methods update(topic, values), get(topic), record_error(msg), set_connected(state), snapshot() returning connected, errors, last_error, server_time, units and sensors for every topic (None when no data). Define handle_message(store, topic, payload) that never raises and returns True/False."
    },
    "app": {
      "file": "app.py",
      "query": "paho mqtt client VERSION2 on_connect subscribe reconnect flask jsonify",
      "task": "Write app.py: a Flask app using sensors.SensorStore and sensors.handle_message. Read MQTT_BROKER (default {broker}) and MQTT_PORT (default {port}) from environment. Routes: / renders templates/index.html, /api/sensors returns store.snapshot() as JSON, /api/health returns status ok and mqtt_connected. Define on_connect (subscribe to all sensors.TOPICS on success), on_disconnect, on_message with paho-mqtt 2.x VERSION2 signatures, and start_mqtt() that uses reconnect_delay_set, connect_async and loop_start. Only start MQTT and app.run(host='0.0.0.0', port=5000, debug=False) under if __name__ == '__main__'."
    },
    "tests": {
      "file": "tests/test_app.py",
      "query": "pytest parametrize raises monkeypatch flask test client without broker",
      "task": "Write tests/test_app.py with pytest for sensors.py and app.py. Insert the project root into sys.path. Test valid payloads for every topic, invalid JSON, non-object JSON, missing fields, wrong types, unsupported topic, storage and retrieval, empty snapshot, thread safety, Flask / returns 200, /api/sensors JSON with and without data (monkeypatch app.store), and call on_connect/on_message/on_disconnect with SimpleNamespace fakes. Tests must not connect to any broker."
    }
  }
}
```

### `requirements.txt`
```text
Flask==3.1.2
paho-mqtt==2.1.0
```

### `Dockerfile`
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY sensors.py app.py ./
COPY templates ./templates
ENV MQTT_BROKER=192.168.232.253 \
    MQTT_PORT=1883 \
    PYTHONUNBUFFERED=1
EXPOSE 5000
CMD ["python", "app.py"]
```

### `.dockerignore`
```text
venv/
.git/
__pycache__/
.pytest_cache/
agent/
tests/
*.bak
```

### `.gitignore`
```text
venv/
.venv/
__pycache__/
.pytest_cache/
.aider*
*.bak
agent/rag_index.json
.DS_Store
```

### `Jenkinsfile`
```groovy
pipeline {
    agent any
    options { disableConcurrentBuilds(); skipDefaultCheckout() }
    triggers { pollSCM('H/2 * * * *') }   // GitHub'dagi yangi commitlarni avtomatik aniqlaydi
    environment {
        IMAGE_NAME     = 'iot-dashboard'
        CONTAINER_NAME = 'iot-dashboard'
        HOST_PORT      = '5001'
        MQTT_BROKER    = '192.168.232.253'
        // macOS: Jenkins docker va curl ni topishi uchun
        PATH = "/usr/local/bin:/opt/homebrew/bin:${env.PATH}"
    }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Syntax check') {
            steps { sh '''
                docker run --rm -v "$WORKSPACE:/app:ro" -w /app python:3.12-slim \
                  sh -c 'PYTHONPYCACHEPREFIX=/tmp/pycache python -m py_compile sensors.py app.py tests/test_app.py agent/agent.py && echo "Syntax OK"'
            ''' }
        }
        stage('Test') {
            steps { sh '''
                docker run --rm -v "$WORKSPACE:/app:ro" -w /app python:3.12-slim sh -c '
                  pip install --no-cache-dir -q pytest -r requirements.txt &&
                  PYTHONPYCACHEPREFIX=/tmp/pycache python -m pytest -v -p no:cacheprovider
                '
            ''' }
        }
        stage('Build') {
            steps { sh 'docker build -t $IMAGE_NAME:$BUILD_NUMBER -t $IMAGE_NAME:latest .' }
        }
        stage('Deploy') {
            steps { sh '''
                docker rm -f $CONTAINER_NAME || true
                docker run -d --name $CONTAINER_NAME --restart unless-stopped \
                  -e MQTT_BROKER=$MQTT_BROKER -e MQTT_PORT=1883 \
                  -p 127.0.0.1:$HOST_PORT:5000 $IMAGE_NAME:$BUILD_NUMBER
            ''' }
        }
        stage('Verify') {
            steps { sh '''
                sleep 3
                curl --fail --retry 10 --retry-delay 2 --retry-all-errors --connect-timeout 5 --max-time 10 http://127.0.0.1:$HOST_PORT/api/health
                curl --fail -s http://127.0.0.1:$HOST_PORT/ | grep -q "Live Sensors" && echo "Dashboard is up"
            ''' }
        }
    }
    post {
        success { echo "Dashboard deployed: http://127.0.0.1:${HOST_PORT}" }
        failure {
            echo 'Pipeline failed. Check console output.'
            sh '''
                docker ps -a --filter name=$CONTAINER_NAME
                docker logs --tail 50 $CONTAINER_NAME || true
            '''
        }
    }
}
```

### RAG hujjatlari (`agent/knowledge/`)

#### `01_mqtt_python.md`
````markdown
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
````

#### `02_flask.md`
````markdown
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
````

#### `03_json.md`
````markdown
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
````

#### `04_concurrency.md`
````markdown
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
````

#### `05_realtime_web.md`
````markdown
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
````

#### `06_testing.md`
````markdown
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
````

#### `07_project_mqtt_topics.md`
````markdown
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
````
