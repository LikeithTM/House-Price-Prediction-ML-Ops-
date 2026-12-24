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
                bat '''
                    python -m venv venv
                    venv\\Scripts\\python.exe -m pip install --upgrade pip
                    venv\\Scripts\\pip.exe install -r requirements.txt
                '''
            }
        }

        stage('Train & Validate Model') {
            steps {
                bat 'venv\\Scripts\\python.exe -m src.train'
            }
        }

        stage('Test & Coverage') {
            steps {
                bat 'venv\\Scripts\\pytest.exe --cov=src --cov-report=xml --junitxml=test-results.xml'
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withSonarQubeEnv('SonarQube') {
                    bat "\"${SCANNER_HOME}\\bin\\sonar-scanner.bat\""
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
                bat """
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} -t ${IMAGE_NAME}:latest .
                """
            }
        }

        stage('Deploy & Smoke Test') {
            steps {
                bat """
                    docker rm -f house-price-api >nul 2>&1 || ver >nul
                    docker run -d --name house-price-api -p 8000:8000 ${IMAGE_NAME}:${BUILD_NUMBER}
                    powershell -Command "Start-Sleep -Seconds 3"
                    curl.exe -f --retry 10 --retry-delay 2 --retry-all-errors http://localhost:8000/health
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
