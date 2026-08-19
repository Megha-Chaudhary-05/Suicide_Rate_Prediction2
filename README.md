# Suicides in India — ML Dashboard

An end-to-end data-science project rebuilt from the Jupyter notebook
[`suicides in India (1).ipynb`](notebooks/suicides%20in%20India%20(1).ipynb)
into a production-style full-stack application:

- **Backend** — FastAPI REST API + scikit-learn `RandomForestRegressor`,
  trained with **notebook-exact** preprocessing (label-encoding + global IQR
  outlier removal before the 80/20 split) so the test RMSE matches the
  original notebook (≈ 6.61).
- **Frontend** — React 18 + TypeScript + Vite + Tailwind dashboard with every
  notebook visualization recreated as interactive Plotly figures, plus a live
  prediction form and a filterable raw-data explorer.

> Repo layout
>
> ```
> .
> ├── backend/        FastAPI app (API, ML pipeline, tests)
> ├── frontend/       React SPA (Vite + Tailwind + Plotly)
> ├── notebooks/      the original Jupyter notebook
> └── migration_plan.md
> ```

---

## Features

| Area | What you get |
|---|---|
| **Dashboard** | Trend, state, age × gender, gender × age, cause and category charts; correlation heatmaps; feature importance; model metrics |
| **Data Explorer** | Filter by state / year / gender / age group, 12 interactive chart views, paginated raw-data table, CSV export |
| **Predictor** | Pick state, year, gender, age group → instant Random Forest prediction with a ±1σ interval |
| **Stats toolkit** | z-test, t-tests (1/2-sample, paired) and chi-square endpoints from the analysis notebook |
| **Dark mode** | Full dark/light theme toggle |

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm

## Backend

```bash
cd backend

# create + activate a virtualenv (Windows)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# install dependencies (or: pip install -e ".[dev]" for pytest too)
pip install -r requirements.txt

# train the notebook-exact model (writes artifacts/ and data/processed/)
python -m backend.training_script

# run the API
uvicorn backend.main:app --reload --port 8000
```

- Interactive API docs → http://127.0.0.1:8000/docs
- Health check → http://127.0.0.1:8000/health

### Training & artifacts

`python -m backend.training_script` reproduces the notebook pipeline exactly and
persists:

| Artifact | Contents |
|---|---|
| `backend/artifacts/preprocessor.joblib` | fitted encoders + IQR bounds + training snapshot (row counts, metrics, importances) |
| `backend/artifacts/rf_suicide_model.joblib` | trained `RandomForestRegressor` |
| `backend/data/processed/suicides_processed.parquet` | encoded, IQR-filtered rows |

Flags: `--leakage-free` trains a corrected (train-only fit) pipeline instead of
the notebook-exact one; `--dry-run` trains without saving.

### Tests

```bash
.\.venv\Scripts\python -m pytest backend/tests -q
```

Covers API smoke tests and ML parity checks against the notebook's golden
values (109,200 cleaned rows → 103,176 after IQR → test RMSE ≈ 6.61).

## Frontend

```bash
cd frontend
npm install
npm run dev          # http://127.0.0.1:5173
```

The Vite dev server proxies `/api` → `http://127.0.0.1:8000`, so the app works
with just the backend running.

```bash
npm run build        # type-check + production build
npm run preview      # serve the production build
```

---

## How it mirrors the notebook

| Notebook step | Code |
|---|---|
| Load CSV (237,519 rows) | `backend/src/ml_services/loader.py` |
| Cleaning (drop rows, rename `Total → Suicide_counts`) | `preprocessing.py · clean_dataframe()` |
| EDA visualizations | `visualization/plotly_charts.py` (JSON figures) |
| Label encoding (per column) | `preprocessing.py · fit_preprocessor()` |
| Global IQR outlier removal | `pipeline.py · run_notebook_parity_pipeline()` |
| 80/20 split (`random_state=0`) | `pipeline.py` |
| RandomForest(500, 50, 50, 10), `Type` dropped | `models.py · train_random_forest()` |
| Evaluation (RMSE / MAE / R²) | `models.py · evaluate_model()` |
| Prediction | `api/routers/predictions.py` |

## Configuration

Backend settings live in `backend/src/config.py` (pydantic-settings). Everything
has sensible defaults; copy `backend/.env.example` to `backend/.env` to
override paths, hyperparameters or the split.

## Dataset

The analysis uses the public NCRB-derived **"Suicides in India 2001–2012"**
dataset (237,519 records). It is cached at `backend/data/raw/suicides_india.csv`
for offline development.
