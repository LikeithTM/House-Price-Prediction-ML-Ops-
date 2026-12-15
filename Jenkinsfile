pipeline {
    agent any

    triggers {
        githubPush()
    }

    environment {
        IMAGE_NAME   = "house-price-mlops"
        SCANNER_HOME = tool 'SonarQubeScanner'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv venv
                    ./venv/bin/pip install --upgrade pip
                    ./venv/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Train & Validate Model') {
            steps {
                sh './venv/bin/python -m src.train'
            }
        }

        stage('Test & Coverage') {
            steps {
                sh './venv/bin/pytest --cov=src --cov-report=xml --junitxml=test-results.xml'
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withSonarQubeEnv('SonarQube') {
                    sh "${SCANNER_HOME}/bin/sonar-scanner"
                }
            }
        }

        stage('Quality Gate') {
            steps {
                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                sh """
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} -t ${IMAGE_NAME}:latest .
                """
            }
        }

        stage('Deploy & Smoke Test') {
            steps {
                sh """
                    docker rm -f house-price-api || true
                    docker run -d --name house-price-api -p 8000:8000 ${IMAGE_NAME}:${BUILD_NUMBER}
                    sleep 3
                    curl -f http://localhost:8000/health
                """
            }
        }
    }

    post {
        always {
            junit 'test-results.xml'
        }
    }
}
