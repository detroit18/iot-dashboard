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
