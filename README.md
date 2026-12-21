# House Price Prediction MLOps Pipeline.

Production-style MLOps project for California House Price Prediction built with **Python 3.11**, **FastAPI**, **scikit-learn**, **pytest**, **SonarQube**, **Docker**, and **Jenkins (with GitHub Webhooks)**.

## Project Structure

```text
.
├── src/
│   ├── __init__.py
│   ├── config.py          # Centralized paths, R2_THRESHOLD (0.80), and seed
│   ├── train.py           # Training, evaluation, artifact saving, and quality gate
│   └── app.py             # FastAPI serving app (/health, /predict)
├── tests/
│   ├── __init__.py
│   ├── test_train.py      # Training pipeline & quality gate unit tests
│   └── test_api.py        # FastAPI TestClient integration tests
├── requirements.txt       # Pinned lightweight dependencies
├── .coveragerc            # Coverage config (relative_files = True for SonarQube)
├── sonar-project.properties
├── Dockerfile             # Non-root python:3.11-slim container
├── .dockerignore
├── Jenkinsfile            # Declarative CI/CD pipeline
└── README.md
```

---

## 1. Local Setup & Execution

### Create a Virtual Environment and Install Dependencies

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Train & Validate the Model
```bash
python -m src.train
```
This trains a `HistGradientBoostingRegressor` on the scikit-learn California Housing dataset (80/20 split, `random_state=42`), verifies that $R^2 \ge 0.80$, and writes:
- `models/model.joblib`
- `models/metrics.json`

If $R^2 < 0.80$, `validate_metrics()` raises a `ValueError` and the script exits with code `1`.

### Run Tests & Coverage
```bash
pytest --cov=src --cov-report=xml --junitxml=test-results.xml
```

### Run the FastAPI Server
```bash
uvicorn src.app:app --host 0.0.0.0 --port 8000
```

Test the endpoints:
```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "MedInc": 8.3252,
    "HouseAge": 41.0,
    "AveRooms": 6.984127,
    "AveBedrms": 1.02381,
    "Population": 322.0,
    "AveOccup": 2.555556,
    "Latitude": 37.88,
    "Longitude": -122.23
  }'
```

---

## 2. Docker Usage

Make sure `models/model.joblib` exists (run `python -m src.train` first), then build and run:

```bash
docker build -t house-price-mlops:latest .
docker run -d --name house-price-api -p 8000:8000 house-price-mlops:latest
curl -f http://localhost:8000/health
```

---

## 3. SonarQube Setup

1. Start SonarQube (e.g., via Docker):
   ```bash
   docker run -d --name sonarqube -p 9000:9000 sonarqube:lts-community
   ```
2. Log in at `http://localhost:9000` (default `admin` / `admin`) and generate a **Global Analysis Token** under **My Account → Security**.
3. Create a webhook in SonarQube so Jenkins can wait for the Quality Gate:
   - Go to **Administration → Configuration → Webhooks → Create**.
   - Set **URL** to `http://<JENKINS_HOST>:8080/sonarqube-webhook/`.

---

## 4. Jenkins Setup

### Required Plugins
Install the following plugins from **Manage Jenkins → Plugins**:
- **Git** & **GitHub**
- **Pipeline**
- **SonarQube Scanner for Jenkins**
- **JUnit**

### Global Tool & Server Configuration
1. **SonarQube Scanner** (**Manage Jenkins → Tools → SonarQube Scanner**):
   - Name: `SonarQubeScanner` (matches `SCANNER_HOME = tool 'SonarQubeScanner'` in `Jenkinsfile`)
   - Enable **Install automatically**.
2. **SonarQube Server** (**Manage Jenkins → System → SonarQube servers**):
   - Name: `SonarQube` (matches `withSonarQubeEnv('SonarQube')` in `Jenkinsfile`)
   - Server URL: `http://<SONARQUBE_HOST>:9000`
   - Server authentication token: Add the SonarQube token as a **Secret text** credential.
3. Ensure the Jenkins agent user has access to `python3`, `python3-venv`, `curl`, and the Docker daemon (`docker`).

### Create the Pipeline Job
1. Create a **New Item** → **Pipeline**.
2. Under **Build Triggers**, check **GitHub hook trigger for GITScm polling**.
3. Under **Pipeline**, choose **Pipeline script from SCM** → **Git**, point to your GitHub repository URL, and set Script Path to `Jenkinsfile`.

---

## 5. GitHub Webhooks Setup
##
1. In your GitHub repository, navigate to **Settings → Webhooks → Add webhook**.
2. **Payload URL**: `http://<PUBLIC_JENKINS_URL>/github-webhook/` (use `ngrok` or a reverse proxy if Jenkins is running locally).
3. **Content type**: `application/json`.
4. **Which events would you like to trigger this webhook?**: Select **Just the push event**.
5. Click **Add webhook**. Every `git push` will automatically trigger the Jenkins pipeline (`triggers { githubPush() }`).
