# Land Acquisition Delay Risk Analytics | SIH PS 26017

A team project for Smart India Hackathon 2026, tackling early detection of land acquisition delays in Indian infrastructure projects. The system combines historical project data, explainable machine learning, a FastAPI service and an interactive Next.js dashboard to help users identify high-risk projects and investigate possible delay drivers.

This repository contains the original training pipeline **and** the later full-stack application. It is a decision-support system; risk scores are estimates, not guarantees of future outcomes.

## Features

- **Risk register:** searchable, filterable, sortable and paginated project records with predicted delay probability, risk tier and evidence coverage.
- **Executive and regional analytics:** aggregate KPIs, trends, sector comparisons and regional GIS visualizations using representative regional centroids.
- **Project explanations:** SHAP-based feature contributions, quarterly narrative context, and rule-based mitigation suggestions.
- **Early warnings:** high-risk project feed, plus separate alert-checking and email scripts.
- **New-project prediction:** score a proposed project using the existing frozen model, without retraining.
- **QSPR / PAIMANA:** a separate workflow for validating uploaded quarterly report PDFs, extracting project records, predicting risk and reviewing historical results.
- **Model governance:** model metadata, validation comparison and held-out test metrics; the modular backend also contains demo role-based access controls.

## Architecture

```text
Historical train / validation / test CSVs
                 |
           train_model.py
                 |
       Frozen model + feature schema
                 |
       explain_and_score.py
                 |
 Unlabeled projects + SHAP explanations
                 |
 FastAPI services <---- quarterly reports (QSPR subsystem)
                 |
       Next.js / React dashboard
```

| Layer | Technologies |
| --- | --- |
| Dashboard | Next.js 14, React, TypeScript, Tailwind CSS, Recharts, Leaflet |
| API | Python, FastAPI, Uvicorn |
| Model | scikit-learn, XGBoost, LightGBM, SHAP, joblib |
| Data | pandas, NumPy, CSV artifacts, SQLite |
| QSPR report processing | pdfplumber, separate feature pipeline and model bundle |

### Repository map

| Path | Purpose |
| --- | --- |
| `train_model.py` | Train four candidates, select by validation PR-AUC, evaluate the selected model on the held-out test set. |
| `explain_and_score.py` | Batch-score unlabeled projects, generate SHAP explanations and recommendations. |
| `api/` | Main scored-artifact API, new-project prediction and QSPR router integration. |
| `delay-risk-dashboard/backend/` | Modular FastAPI alternative with on-demand model inference, register, regional analytics, alerts, authentication and QSPR. |
| `delay-risk-dashboard/dashboard/` | Next.js frontend, typed API clients, charts, tables and audit UI. |
| `model_output/` | Saved model, scored predictions, metrics and SQLite artifacts. |
| `MODEL_LIFECYCLE.md` | Proposed quarterly model-refresh and promotion workflow. |

## Run locally

Prerequisites: Git with Git LFS, Python 3.10+ and a Node.js version supported by Next.js and the locked native SQLite dependency (a current LTS release is recommended).

From the repository root:

```bash
git lfs pull
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r api/requirements.txt PyJWT
```

CSV files, model bundles and database files are stored with Git LFS. Make sure the actual artifacts have downloaded rather than only their pointer files. Only load model bundles from trusted sources.

### 1. Start the API

For the scored-artifact API used by the dashboard:

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Alternatively, from the repository root, run the modular backend instead (not both on the same port):

```bash
cd delay-risk-dashboard/backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

API documentation: `http://127.0.0.1:8000/docs`. Health endpoint: `http://127.0.0.1:8000/health`. The two APIs have overlapping register and analytics endpoints, but their route sets and inference implementations differ.

### 2. Start the dashboard

In another terminal, from the repository root:

```bash
cd delay-risk-dashboard/dashboard
npm ci
npm run dev
```

Open `http://localhost:3000`.

The dashboard defaults to the local API. To configure another service, create a local `.env.local` in the dashboard directory:

```dotenv
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
# Optional: override the QSPR service address
NEXT_PUBLIC_QSPR_API_URL=http://127.0.0.1:8000
```

Do not place credentials in public frontend environment variables. Demo authentication and local SQLite storage are not a substitute for production access control, secret management and durable storage.

## API overview

| Endpoint | Purpose |
| --- | --- |
| `GET /api/overview` | Summary KPIs and risk distribution |
| `GET /api/projects` | Project register with region, sector, risk, evidence and pagination filters |
| `GET /api/projects/{project_id}` | Project detail and risk explanation |
| `GET /api/regional` | Regional GIS and comparison data |
| `GET /api/alerts` | Early warning feed |
| `GET /api/model/metadata` | Model information and evaluation metrics |
| `POST /predict-new-project` | Predict a new project (scored-artifact API) |
| `POST /api/predict` | Feature-payload prediction (modular API) |
| `POST /api/qspr/validate` | Validate uploaded PDF |
| `POST /api/qspr/predict-pdf` | Extract records and score a report |
| `GET /api/qspr/analytics/summary` | QSPR historical summary |

Example project register request:

```bash
curl 'http://127.0.0.1:8000/api/projects?region=North&risk=High&data_completeness=Partial%20Data&page=1&page_size=25'
```

Evidence coverage is reporting metadata, not a model confidence score. Using the existing six missing-field flags, zero flagged fields yields Complete Data, one or two yields Partial Data, and three or more yields Sparse Data. As in the scored-artifact API, absent/null flags are not counted as flagged. The modular API's existing `confidence_tier` filter remains separate.

## Model development and recorded evaluation

Four classifiers were compared with class weighting and fixed train/validation/test splits. The two leakage columns, `time_overrun_months` and `time_overrun_months_was_missing`, are excluded from the model inputs; the latter is separately used for reporting metadata.

Recorded validation comparison from the original project:

| Model | Validation F1 | Validation ROC-AUC | Validation PR-AUC |
| --- | ---: | ---: | ---: |
| Logistic Regression | 0.768 | 0.779 | 0.881 |
| Random Forest | 0.843 | 0.870 | 0.943 |
| XGBoost | 0.858 | 0.885 | 0.948 |
| **LightGBM** | **0.861** | **0.887** | **0.949** |

The [root test report](test_metrics.txt) records **6,099 held-out observations**, F1 **0.8674**, precision **0.9172**, recall **0.8228**, ROC-AUC **0.8867** and PR-AUC **0.9514**. The separate [model_output report](model_output/test_metrics.txt) records a slightly different run (F1 0.8662, PR-AUC 0.9513). These are existing team evaluation artifacts, not newly rerun benchmarks or production performance guarantees.

The batch scoring pipeline uses Low below 40%, Medium from 40% to below 70%, and High from 70%. The modular model engine uses Low below 35%, Medium 35–65%, High above 65%. The implementations retain their respective existing thresholds.

To intentionally retrain using the root datasets and a separate output folder:

```bash
python -m pip install xgboost
python train_model.py --data_dir . --out_dir model_output_candidate
python explain_and_score.py --data_dir . --model_dir model_output_candidate --out_dir model_output_candidate
```

Review validation and test results before replacing any existing artifact. Automatic quarterly scheduling and model promotion are described as a lifecycle goal, not an implemented production scheduler.

## Verification

Run the focused project-register regression tests without downloading model weights (Python tests use synthetic pre-scored rows; frontend tests use mocked requests):

```bash
cd delay-risk-dashboard/backend
python -m unittest test_project_register -v
cd ../dashboard
node --experimental-strip-types --test tests/project-register.test.mjs
npm run build
```

The Node regression tests require Node.js 22.13+ with TypeScript stripping. For the existing broader system checks, download Git LFS artifacts, install the backend requirements, and follow the [full-stack guide](delay-risk-dashboard/README.md). The QSPR module has additional tests under `backend/qspr/tests/`.

## Scope and limitations

- This is a hackathon team project, not an official government service.
- Risk models are based on the historical data and feature definitions supplied to the project. Human review remains essential.
- GIS displays regional aggregates rather than fabricated project-level coordinates.
- Reported results are model-specific; neither backend, nor the separate QSPR model, should be assumed to have identical risk thresholds or evaluation scores.
- Keep real deployment secrets, restricted data, and generated runtime state out of source control.

For details, see the [dashboard setup](delay-risk-dashboard/dashboard/README.md), [full-stack backend guide](delay-risk-dashboard/README.md) and [model lifecycle](MODEL_LIFECYCLE.md).
