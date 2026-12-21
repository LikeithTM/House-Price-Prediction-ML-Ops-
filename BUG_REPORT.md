# Bug Report & Fix Guide — House Price Prediction MLOps

This report documents the **3 medium-sized bugs** intentionally introduced across the MLOps pipeline (`src/config.py`, `src/train.py`, and `src/app.py`), their observed failure symptoms, root causes, and complete step-by-step instructions to fix and verify them.

---

## Summary Table

| # | File | Bug Title | Severity | Pipeline Stage Affected |
|---|------|-----------|----------|------------------------|
| 1 | `src/config.py` | Invalid Data Split & Price Unit Scaling | Medium | Training, Evaluation & Inference |
| 2 | `src/train.py` | Swapped `r2_score` Arguments, Wrong Quality Gate Metric & Premature Artifact Save | Medium | Train & Validate Model |
| 3 | `src/app.py` | Inverted `/health` Check, Misaligned Feature Columns & Wrong Price Scaling Operator | Medium | FastAPI Serving & Integration Tests |

---

## Observed Failure Output (Before Fixing)

### 1. Training (`python -m src.train`)
```text
Evaluation metrics: R2=0.7148, RMSE=0.5702
ERROR: Model quality gate failed: R2 score 0.5702 is below threshold 0.80.
Exit code: 1
```
*(Notice two clues: `R2` dropped from `0.8434` to `0.7148`, the error message actually printed the **RMSE** value `0.5702` while calling it `R2 score`, and `models/model.joblib` + `models/metrics.json` were still written to disk even though the gate failed.)*

### 2. Test Suite (`pytest -v`)
```text
FAILED tests/test_api.py::test_missing_model_handled_gracefully
  AssertionError: assert {'model_loaded': True, 'status': 'healthy'} == {'model_loaded': False, 'status': 'degraded'}
FAILED tests/test_train.py::test_train_and_evaluate_creates_artifacts_and_meets_threshold
  ValueError: Model quality gate failed: R2 score 0.5702 is below threshold 0.80.
ERROR tests/test_api.py::test_health_endpoint_returns_healthy
ERROR tests/test_api.py::test_predict_endpoint_returns_positive_price
ERROR tests/test_api.py::test_predict_endpoint_rejects_invalid_input
============== 2 failed, 4 passed, 2 warnings, 3 errors in 4.80s ==============
```

---

## Detailed Bug Breakdown & Complete Fix Instructions

### Bug 1: Invalid Data Split & Price Unit Scaling (`src/config.py`)

- **Location:** [src/config.py](file:///c:/Users/likei/OneDrive/Desktop/Devops%20aba/src/config.py#L10-L13)
- **What is wrong:**
  1. `TEST_SIZE` was changed from `0.20` to `0.95`. This trains the model on only **5%** of the California Housing dataset (~1,032 rows instead of ~16,512), starving the model of training data and dropping the $R^2$ score well below `0.80`.
  2. `PRICE_UNIT_MULTIPLIER` was changed from `100_000.0` to `1_000.0`. Because the California Housing target is expressed in **\$100,000 units**, every predicted house price becomes **100× too small** (e.g., `\$4,500` instead of `\$450,000`).
- **How to fix:**
  Open `src/config.py` and replace:
  ```python
  TEST_SIZE: float = 0.95
  PRICE_UNIT_MULTIPLIER: float = 1_000.0
  ```
  with:
  ```python
  TEST_SIZE: float = 0.20
  PRICE_UNIT_MULTIPLIER: float = 100_000.0
  ```

---

### Bug 2: Swapped `r2_score` Arguments, Wrong Quality Gate Metric & Premature Artifact Save (`src/train.py`)

- **Location:** [src/train.py](file:///c:/Users/likei/OneDrive/Desktop/Devops%20aba/src/train.py#L72-L92)
- **What is wrong:**
  1. **Swapped metric arguments:** `r2_score(predictions, y_test)` passes predicted values as `y_true` and actual values as `y_pred`. Because $R^2$ is **not symmetric**, this produces an incorrect $R^2$ score.
  2. **Wrong metric passed to quality gate:** `validate_metrics(rmse, threshold=r2_threshold)` compares **RMSE** (~`0.453` on a properly trained model, where *lower* is better) against `R2_THRESHOLD = 0.80` (where *higher* is better). This causes valid models to fail the quality gate with a misleading message (`R2 score 0.4530 is below threshold 0.80`).
  3. **Premature artifact persistence:** `joblib.dump(model, model_path)` and `metrics_path.write_text(...)` execute **before** `validate_metrics(...)`. When the quality gate fails, the unapproved/bad model is still saved to `models/` and could be accidentally packaged into a Docker image.
- **How to fix:**
  Open `src/train.py` and replace lines 72–92:
  ```python
      predictions = model.predict(x_test)
      r2 = float(r2_score(predictions, y_test))
      rmse = float(root_mean_squared_error(y_test, predictions))

      metrics: dict[str, float] = {
          "r2_score": round(r2, 4),
          "rmse": round(rmse, 4),
          "r2_threshold": r2_threshold,
      }
      logger.info("Evaluation metrics: R2=%.4f, RMSE=%.4f", r2, rmse)

      model_path.parent.mkdir(parents=True, exist_ok=True)
      metrics_path.parent.mkdir(parents=True, exist_ok=True)

      joblib.dump(model, model_path)
      metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

      validate_metrics(rmse, threshold=r2_threshold)

      logger.info("Saved model to %s and metrics to %s", model_path, metrics_path)
      return metrics
  ```
  with:
  ```python
      predictions = model.predict(x_test)
      r2 = float(r2_score(y_test, predictions))
      rmse = float(root_mean_squared_error(y_test, predictions))

      metrics: dict[str, float] = {
          "r2_score": round(r2, 4),
          "rmse": round(rmse, 4),
          "r2_threshold": r2_threshold,
      }
      logger.info("Evaluation metrics: R2=%.4f, RMSE=%.4f", r2, rmse)

      validate_metrics(r2, threshold=r2_threshold)

      model_path.parent.mkdir(parents=True, exist_ok=True)
      metrics_path.parent.mkdir(parents=True, exist_ok=True)

      joblib.dump(model, model_path)
      metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

      logger.info("Saved model to %s and metrics to %s", model_path, metrics_path)
      return metrics
  ```

---

### Bug 3: Inverted `/health` Check, Misaligned Feature Columns & Wrong Price Scaling Operator (`src/app.py`)

- **Location:** [src/app.py](file:///c:/Users/likei/OneDrive/Desktop/Devops%20aba/src/app.py#L71-L92)
- **What is wrong:**
  1. **Inverted health check:** `model_loaded = getattr(request.app.state, "model", None) is None` reverses the boolean condition. The API reports `{"status": "degraded", "model_loaded": false}` when the model *is* loaded, and `{"status": "healthy", "model_loaded": true}` when the model is *missing*.
  2. **Misaligned DataFrame column order:** `columns=sorted(FEATURE_NAMES)` labels the row values (which are extracted in `FEATURE_NAMES` order) with alphabetically sorted column names. In scikit-learn 1.6+, this triggers a `ValueError` feature-name mismatch (HTTP 500 on `POST /predict`).
  3. **Wrong scaling operator:** `raw_prediction / PRICE_UNIT_MULTIPLIER` divides instead of multiplies. Even with the correct `100_000.0` multiplier, this converts a prediction of `4.5` (\$450,000) into `0.000045`, which rounds to `0.0`.
- **How to fix:**
  Open `src/app.py` and replace:
  1. In `health()`:
     ```python
     model_loaded = getattr(request.app.state, "model", None) is None
     ```
     with:
     ```python
     model_loaded = getattr(request.app.state, "model", None) is not None
     ```
  2. In `predict()`:
     ```python
     feature_frame = pd.DataFrame(
         [[getattr(features, name) for name in FEATURE_NAMES]],
         columns=sorted(FEATURE_NAMES),
     )
     raw_prediction = float(model.predict(feature_frame)[0])
     predicted_price_usd = round(raw_prediction / PRICE_UNIT_MULTIPLIER, 2)
     ```
     with:
     ```python
     feature_frame = pd.DataFrame(
         [[getattr(features, name) for name in FEATURE_NAMES]],
         columns=list(FEATURE_NAMES),
     )
     raw_prediction = float(model.predict(feature_frame)[0])
     predicted_price_usd = round(raw_prediction * PRICE_UNIT_MULTIPLIER, 2)
     ```

---

## Verification Steps After Applying All 3 Fixes

Run the following commands from the project root in PowerShell:

1. **Retrain and validate the model:**
   ```powershell
   .\venv\Scripts\python.exe -m src.train
   ```
   Expected result:
   - Exits with code `0`
   - Logs `Evaluation metrics: R2=0.8434, RMSE=0.4530`
   - Writes valid `models/model.joblib` and `models/metrics.json`

2. **Run the full test suite with coverage:**
   ```powershell
   .\venv\Scripts\pytest.exe --cov=src --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml -v
   ```
   Expected result:
   - **9 passed**, 0 failed, 0 errors
   - Total coverage across `src/` is **~98%**

3. **Smoke test the API (optional):**
   ```powershell
   .\venv\Scripts\uvicorn.exe src.app:app --host 0.0.0.0 --port 8000
   ```
   - `GET http://localhost:8000/health` returns `{"status": "healthy", "model_loaded": true}`.
   - `POST http://localhost:8000/predict` returns a realistic six-figure USD price (e.g., ~`400000.0`–`450000.0` for the sample payload in `tests/test_api.py`).

4. **Check Git status / revert quickly if needed:**
   ```powershell
   git diff src/
   ```
   To discard all injected bugs at once and return to the clean committed state:
   ```powershell
   git checkout -- src/config.py src/train.py src/app.py
   ```
