# India House Price Prediction MLOps Pipeline

Production-style MLOps project for **Indian Residential House Price Prediction (INR)** built with **Python 3.11**, **FastAPI**, **scikit-learn**, **pytest**, **SonarQube**, **Docker**, and **Jenkins (with GitHub Webhooks)**.

## Project Structure

```text
.
├── src/
│   ├── __init__.py
│   ├── config.py          # Centralized paths, R2_THRESHOLD (0.80), features, and seed
│   ├── india_data.py      # 32 Indian States/UTs, 125+ cities & 2024-2026 ₹/sq ft baselines
│   ├── train.py           # Offline reproducible dataset generation, training & quality gate
│   └── app.py             # FastAPI serving app (/, /locations, /model-info, /health, /predict)
├── static/
│   ├── index.html         # Interactive India Home Valuator UI
│   ├── styles.css         # Dark architectural glassmorphic styling
│   └── app.js             # Cascading State→City dropdowns, live INR estimates & India map
├── tests/
│   ├── __init__.py
│   ├── test_train.py      # Training pipeline, market ordering & quality gate unit tests
│   └── test_api.py        # FastAPI TestClient integration tests
├── requirements.txt       # Pinned lightweight dependencies
├── .coveragerc            # Coverage config (relative_files = True for SonarQube)
├── sonar-project.properties
├── Dockerfile             # Non-root python:3.11-slim container
├── .dockerignore
├── Jenkinsfile            # Declarative CI/CD pipeline
└── README.md
```

> **Dataset Transparency Note:** Because `scikit-learn` does not ship a built-in Indian housing dataset and Jenkins CI builds offline without downloading external CSVs, `src/train.py` generates a reproducible benchmark-calibrated synthetic dataset grounded in typical 2024–2026 residential ₹/sq ft rates across 32 Indian States/UTs and 125+ cities. Estimates are indicative only.

---

## 1. Local Setup & Execution

### Create a Virtual Environment and Install Dependencies

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Train & Validate the Model
```powershell
python -m src.train
```
Trains a `HistGradientBoostingRegressor` (with log-transformed target and native categorical handling) on an 80/20 split (`random_state=42`), verifies that `R² >= 0.80`, and writes:
- `models/model.joblib`
- `models/metrics.json`

### Run Tests & Coverage
```powershell
pytest --cov=src --cov-report=xml --junitxml=test-results.xml
```

### Run the FastAPI Server & Interactive Frontend
```powershell
uvicorn src.app:app --host 0.0.0.0 --port 8000
```
Open **`http://127.0.0.1:8000`** in your browser to use the interactive **India Home Valuator** (cascading State → City dropdowns, property specs, amenities, and interactive India hub map).

Example API call:
```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "state": "Karnataka",
    "city": "Bengaluru",
    "property_type": "Apartment",
    "locality_zone": "Mid-Range Residential",
    "area_sqft": 1550,
    "bhk": 3,
    "bathrooms": 3,
    "property_age": 3,
    "furnishing": "Semi-Furnished",
    "floor_number": 9,
    "parking_spaces": 1,
    "gated_community": true,
    "near_metro": true
  }'
```

---

## 2. Docker Usage

```bash
docker build -t house-price-mlops:latest .
docker run -d --name house-price-api -p 8000:8000 house-price-mlops:latest
curl -f http://localhost:8000/health
```

---

## 3. SonarQube, Jenkins & GitHub Webhooks

- **SonarQube Scanner Tool Name:** `SonarQubeScanner`
- **SonarQube Server Name:** `SonarQube`
- **SonarQube Project Key:** `house-price-mlops`
- **GitHub Webhook Payload URL:** `http://<PUBLIC_JENKINS_URL>/github-webhook/`
- **SonarQube Webhook URL:** `http://<JENKINS_HOST>:8080/sonarqube-webhook/`
