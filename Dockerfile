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
