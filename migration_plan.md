# COMPREHENSIVE NOTEBOOK ANALYSIS & MIGRATION PLAN

## Two Notebooks Identified:
1. **[Stats Z-test.ipynb](file:///C:/Users/megha/OneDrive/Documents/Stats%20Z-test.ipynb)** — Statistics & Hypothesis Testing Toolkit
2. **[suicides in India (1).ipynb](file:///C:/Users/megha/OneDrive/Documents/notebooks/suicides%20in%20India%20(1).ipynb)** — Suicide Data ML Prediction Pipeline

---

## ✅ MIGRATION STATUS: COMPLETE

The suicides ML pipeline has been fully migrated to a production-style
full-stack application. See [`README.md`](README.md) for setup instructions.

| Deliverable | Where | Status |
|---|---|---|
| FastAPI backend (API + ML services) | `backend/` | ✅ |
| Notebook-exact model + artifacts | `backend/artifacts/` | ✅ |
| Stats toolkit endpoints (z/t/χ²) | `backend/api/routers/stats.py` | ✅ |
| React + Vite dashboard (4 pages) | `frontend/` | ✅ |
| Plotly figures for every notebook chart | `backend/api/routers/plotly.py` | ✅ |
| Backend tests (API + ML parity) | `backend/tests/` | ✅ 17 passing |
| Original notebook archived | `notebooks/` | ✅ |
| Dataset cached | `backend/data/raw/suicides_india.csv` | ✅ |

**Verified live** — app at `http://localhost:5173`, API at
`http://localhost:8000/docs`. Notebook golden values reproduced: 109,200
cleaned rows → 103,176 post-IQR → test RMSE ≈ 6.61.

---

# PART 1: DETAILED NOTEBOOK ANALYSIS

---

## NOTEBOOK 1: Stats Z-test.ipynb
### Purpose: Educational / Interactive Statistics Calculator
Covers: Z-test, 1-sample t-test, 2-sample t-test (independent), paired t-test, Chi-square test, ANOVA (planned)

### Imports
```
numpy, scipy.stats, seaborn, statsmodels.stats.weightstats.ztest, pandas
```

### Architecture (Cell-by-Cell):
| Section | Cells | Description |
|---------|-------|-------------|
| **Imports** | [1] | numpy, scipy.stats |
| **Z-Test (Manual)** | [2]-[12] | Input params (sample_mean=110, pop_mean=100, pop_std=15, n=50, α=0.05). Compute z-score, z_critical via `stats.norm.ppf()`, hypothesis decision (print), p-value decision |
| **Z-Test (Generated Data + Visualization)** | [13]-[29] | Generate 500 normal data with `randn()`, visualize with `sns.distplot()`, normality test with `stats.normaltest()`. Then generate IQ samples (μ=100, σ=15, n=50, shifted to sample_mean=110). Use `statsmodels.stats.weightstats.ztest()` for library version. Mean=114.0, Std=16.44, z=5.97, p≈1.2e-9 |
| **1-Sample t-Test** | [30]-[44] | Cricket scores array [20 obs]. H0: μ=15. `scipy.stats.ttest_1samp()`. t=4.13, p=0.00057 → reject. Also tests μ=27.4 (t=0, p=1) and μ=26 (p=0.65) |
| **2-Sample t-Test (Independent)** | [45]-[52] | Two player cricket scores (n=20 each). Mean1=36.85, Mean2=37.45. `scipy.stats.ttest_ind()`. p=0.85 → accept H0 |
| **Paired t-Test** | [53]-[68] | Same population, different time (1st/2nd inning). Generate population 50 obs, sample 20 each. Hardcoded arrays: μ1=22.9, μ2=40.65. `scipy.stats.ttest_rel()`. p=0.011 → reject |
| **Manual t-Test (Camp Problem)** | [69]-[83] | Obesity camp: n=25, μ0=45, x̄=75, s=25. Compute t-stat manually: t=6.0, df=24, critical=1.71. p-value from `1 - stats.t.cdf()`. Also loads `tips` dataset |
| **Chi-Square Test** | [84]-[112] | `sns.load_dataset('tips')`. Contingency table (sex × smoker) via `pd.crosstab()`. Observed: [[60,97],[33,54]]. `stats.chi2_contingency()`. DOF=(2-1)(2-1)=1. Manual chi-square sum: 0.00193 < 3.84 critical → accept (no relationship between sex & smoking) |

### Visualizations in Notebook 1
- `sns.distplot(mydata)` — Distribution of random normal data
- Normality test output (D'Agostino-Pearson)

### Key Issues in Notebook 1
- Hardcoded variables scattered across cells (no parameter centralization)
- Repeated hypothesis-decision if/else blocks (copy-paste)
- Cells [fa71ed22], [cd9511cc], [25b6e3d5], [69ec8125], [64122c43], [61f00bd], [44f9c507] have invalid Python syntax (plain text in code cells)
- No persistent state, no input validation, no error handling
- No return values — only `print()` statements

---

## NOTEBOOK 2: suicides in India (1).ipynb (69 cells: 58 code, 11 markdown)
### Purpose: Supervised ML Regression — Predict Suicide Counts
### Dataset: `D:\suicide in india.csv` (local path — WILL NEED RELOCATION)

### Full Pipeline Breakdown:

#### 1. IMPORTS (Cell [1])
```python
pandas, numpy, matplotlib (inline), seaborn, plotly.express, sklearn.model_selection.train_test_split
```

#### 2. DATA COLLECTION (Cells [3]-[8])
- `pd.read_csv("D:\suicide in india.csv")` — hardcoded Windows path
- EDA calls: `.head()`, `.info()`, `.describe()`, `.shape`, `.count()`, `.columns`
- Columns: State, Year, Type_code, Type, Gender, Age_group, Total (→ renamed Suicide_counts)

#### 3. DATA PREPROCESSING (Cells [10]-[22])
| Step | Code | Effect |
|------|------|--------|
| Filter rows | `sc[sc['Type_code']!='Professional_Profile'].dropna()` | Remove category |
| Filter rows | `sc[sc['Type_code']!='Means_adopted'].dropna()` | Remove category (leaves only ~5 Type_codes) |
| Filter rows | `sc[sc['Age_group']!='0-100+'].dropna()` | Remove aggregate age bucket |
| Rename column | `sc.rename(columns={'Total':'Suicide_counts'})` | Target variable clarity |
| Drop NaN | `sc.dropna(how='any')` | Final clean |
| Null check | `sc.isnull().sum()` | Validation |
| Value counts | `State.value_counts()`, `Gender.value_counts()` | Cardinality exploration |
| Duplicate check | `sc[sc.duplicated()]` | De-dup check |
| Uniques | `.unique()` on Type_code, State | ~38 states, ~5 type_codes remaining |

#### 4. DATA VISUALIZATION (Cells [24]-[44])
| Visualization | Code | Purpose |
|---------------|------|---------|
| Histograms | `sc[num_cols].hist(figsize=(15,8))` | Distributions of numeric cols (Year, Suicide_counts) |
| Correlation Heatmap | `sns.heatmap(sc.corr(), annot=True, cmap='Oranges')` | Feature correlation matrix |
| Bar: Age×Gender | `sns.barplot(Age_group, Suicide_counts, hue=Gender)` + bar_label | Suicide by age & gender |
| Pivot: State totals | `pd.pivot_table(Suicide_counts by State, aggfunc=sum)` | Aggregation |
| Bar: State total | Horizontal barplot (State vs Suicide_counts) | State ranking |
| Bar: Gender×Age | `sns.barplot(Gender, hue=Age_group)` + labels | Gender-age interaction |
| Bar: Year trend | Year vs Suicide_counts + labels | Annual trend |
| Bar: Age_group | Age_group vs Suicide_counts + labels | Age buckets |
| Line: Year trend | `.groupby(['Year']).sum().plot()` | Time series view |
| Bar: Type_code | Suicide_counts vs Type_code horizontal | Type_code distribution |
| Pivot: Type totals | `pd.pivot_table(Suicide_counts by Type, aggfunc=sum)` | Type aggregation |
| Bar: Type | Horizontal bar by Type | ~60 suicide cause types |
| Diagnostic plots | Custom `diagnostic_plot()` function: distplot + Q-Q plot + boxplot per column | Normality & outlier inspection |
| 2nd Correlation | 2nd heatmap after preprocessing | Re-check correlation |

#### 5. FEATURE ENGINEERING & LABEL ENCODING (Cells [46]-[52])
| Step | Code | Effect |
|------|------|--------|
| Identify cat cols | `[col for col if dtype=='O']` | State, Year, Type_code, Type, Gender, Age_group |
| Label Encoding | `LabelEncoder().fit_transform()` loop over all cat cols | Convert all categories to integers |
| Outlier removal (IQR method) | Q1=0.10, Q3=0.90 → IQR → filter `~((<Q1-1.5IQR) or (>Q3+1.5IQR))` | Remove outliers (applied to all cols including target!) |
| Print | "No. of rows remaining: ___" | Verify row count |

#### 6. MODEL TRAINING / DATA SPLIT (Cells [55]-[61])
```python
x = sc.iloc[:, :6]           # First 6 cols (all except last=Suicide_counts)
x.drop('Type', axis=1)       # Drop Type column (high cardinality, encoded)
y = sc.iloc[:, 6:]           # Suicide_counts (target)
train_test_split(x, y, test_size=0.2, random_state=0)
# Shapes printed
```

#### 7. MODEL SELECTION (Cells [63]-[64])
```python
# RandomForestRegressor — MANUAL HYPERPARAMETERS (no GridSearchCV used despite import!)
rf = RandomForestRegressor(
    n_estimators=500,
    max_depth=50,
    min_samples_split=50,
    min_samples_leaf=10
)
rf.fit(x_train, y_train.values.ravel())
```

#### 8. MODEL EVALUATION (Cells [66]-[67])
```python
y_pred = rf.predict(x_test)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
# print RMSE only
```

**CRITICAL GAPS IN EVALUATION:**
- ❌ No R², MAE, MAPE, explained_variance
- ❌ No training metrics (overfitting check)
- ❌ No feature importance plot
- ❌ No residual plots
- ❌ No cross-validation
- ❌ GridSearchCV imported but never used
- ❌ No model persistence (pickle/joblib)
- ❌ `plotly.express` imported, never used

#### 9. SECTION HEADERS (Not executed)
- "Ongoing Monitoring and Improvement like Deployment....."

---

# PART 2: PROJECT ARCHITECTURE COMPARISON

## CURRENT (Notebook) — Monolithic Cell Chain
```
[CSV on D:\] → [Jupyter Cells 1..N] → [Prints / Plots]
                    ↳ All state in-memory
                    ↳ No separation of concerns
                    ↳ Global variables pollute namespace
```

## TARGET (Web App) — Layered Hexagonal/Clean Architecture
```
┌─────────────────────────────────────────────────────────────────┐
│                        REACT FRONTEND                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │Dashboard │ │Stat Tests│ │Predictor │ │ Data Explorer    │   │
│  │(Charts)  │ │(Forms)   │ │(Form+Result)│(Filters+Plots) │   │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └───────┬──────────┘   │
│       └─────────────┴──────┬─────┴────────────────┘              │
│                     Axios/Fetch (REST)                           │
└─────────────────────────────┬───────────────────────────────────┘
                              │ HTTP :8000
┌─────────────────────────────▼───────────────────────────────────┐
│                      FASTAPI BACKEND                             │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                     ROUTER LAYER                          │   │
│  │  /api/v1/stats/*    /api/v1/predict/*    /api/v1/data/*  │   │
│  └──────────────────────────────┬───────────────────────────┘   │
│  ┌──────────────────────────────▼───────────────────────────┐   │
│  │                   SERVICE LAYER                           │   │
│  │  - ZTestService    - TTestService    - ChiSqService      │   │
│  │  - SuicidePredictionService  - DataExplorerService       │   │
│  └──────────────────────────────┬───────────────────────────┘   │
│  ┌──────────────────────────────▼───────────────────────────┐   │
│  │                    ML / STATISTICS CORE                  │   │
│  │  - preprocessing.py  (pipeline.fit_transform)            │   │
│  │  - features.py       (encoding, outlier)                 │   │
│  │  - models.py         (train, evaluate, predict)          │   │
│  │  - hypothesis.py     (all stat tests as pure functions)  │   │
│  │  - artifacts/        (joblib .pkl files)                 │   │
│  └──────────────────────────────┬───────────────────────────┘   │
│  ┌──────────────────────────────▼───────────────────────────┐   │
│  │                 DATA ACCESS LAYER                         │   │
│  │  - SQLite/Postgres (for caching results, user sessions)  │   │
│  │  - CSV/Parquet storage (for dataset access)              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  Pydantic Schemas ↔ Validation ↔ OpenAPI Docs (/docs)           │
└─────────────────────────────────────────────────────────────────┘
```

---

# PART 3: MIGRATION PLAN — PHASE-BY-PHASE

## PREREQUISITES (Before any coding)
1. Move `suicide in india.csv` to project repo: `./backend/data/raw/suicides_india.csv` (commit to DVC/LFS)
2. Freeze notebook exact outputs (RMSE value, predicted example, encoding mappings) — these become **golden tests**
3. `requirements.txt` extraction from both notebooks:
   ```
   numpy, pandas, scipy, scikit-learn, statsmodels, seaborn, matplotlib, plotly,
   fastapi, uvicorn, pydantic, python-multipart, joblib, python-dotenv
   frontend: react, react-router-dom, axios, recharts or chart.js, @mui/material
   ```

---

## PHASE 1: REFACTORED PYTHON PACKAGE (Extract Logic from Notebooks → .py modules)
### Deliverable: `backend/src/` package, 100% test-covered, zero notebook deps

### Files to create:
```
backend/
├── pyproject.toml / requirements.txt
├── data/
│   ├── raw/
│   │   └── suicides_india.csv        (relocated, never read from D:\)
│   └── processed/                    (parquet, after pipeline)
├── artifacts/
│   ├── preprocessor.joblib           (fitted LabelEncoder + outlier bounds)
│   └── rf_suicide_model.joblib       (trained RandomForest)
├── tests/
│   ├── test_hypothesis.py            (golden values from notebook cells)
│   ├── test_preprocessing.py
│   ├── test_model.py
│   └── test_api.py                   (httpx.AsyncClient)
└── src/
    ├── __init__.py
    ├── config.py                     (DATA_DIR, ARTIFACTS_DIR, HYPERPARAMS)
    │   └── class Settings: RF_ESTIMATORS=500, RF_MAX_DEPTH=50, ...
    │
    ├── stats_services/               ← FROM NOTEBOOK 1
    │   ├── __init__.py
    │   ├── hypothesis.py             (PURE FUNCTIONS, return dicts, no print)
    │   │   ├── z_test(data, value, alternative="larger", alpha=0.05)
    │   │   │   → {z_score, p_value, critical, reject_h0, ci, method}
    │   │   ├── one_sample_ttest(data, popmean, alpha=0.05)
    │   │   ├── two_sample_ttest_ind(a, b, equal_var=True, alpha=0.05)
    │   │   ├── paired_ttest_rel(before, after, alpha=0.05)
    │   │   ├── chi_square_contingency(contingency_table_2D, alpha=0.05)
    │   │   │   → {chi2_stat, p_value, dof, expected, reject_h0, critical}
    │   │   └── _decision(p_value, alpha) → helper
    │   └── validators.py             (Pydantic input models + length checks)
    │
    ├── ml_services/                  ← FROM NOTEBOOK 2
    │   ├── __init__.py
    │   ├── loader.py                 (load_csv, validate_columns)
    │   ├── preprocessing.py          ← MATCHES NOTEBOOK CELLS [10]-[14], [51]-[52]
    │   │   ├── clean_dataframe(df)   (filter Type_codes, rename, dropna)
    │   │   ├── fit_preprocessor(df)  → PreprocessorArtifacts (encoders dict, iqr_bounds)
    │   │   └── transform(df, artifacts) → encoded, outlier-free
    │   ├── features.py
    │   │   └── encode_categoricals(df, encoders) + inverse_encode()
    │   ├── models.py
    │   │   ├── train_random_forest(X_train, y_train, params) → trained model
    │   │   ├── evaluate_model(model, X, y_true) → {rmse, r2, mae, mape}
    │   │   └── feature_importance(model, feature_names) → pd.Series
    │   └── pipeline.py               (end-to-end: load → clean → fit → eval → save)
    │
    ├── visualization/                ← FROM BOTH NOTEBOOKS
    │   ├── __init__.py
    │   ├── dashboard_charts.py       (return JSON for recharts — NO MPL IN API!)
    │   │   ├── chart_histogram_numeric(df, col) → {bins, counts}
    │   │   ├── chart_correlation_matrix(df) → {columns, matrix}
    │   │   ├── chart_suicides_by_age_gender(df) → [{age, male, female}, ...]
    │   │   ├── chart_suicides_by_state(df) → [{state, total}, ...]
    │   │   ├── chart_suicides_year_trend(df) → [{year, total}, ...]
    │   │   ├── chart_suicides_by_type_code(df) → [{type_code, total}, ...]
    │   │   ├── chart_diagnostic(df, col) → {hist, qq_theory, qq_sample, box_stats}
    │   │   └── chart_feature_importance(importances) → [{feature, importance}]
    │   └── stats_plots.py
    │       ├── chart_distribution(data) → (for stat-test diagnostic UI)
    │       └── chart_qqplot(data) → {theoretical, sample}
    │
    └── training_script.py            (CLI: `python -m src.training_script` — regenerate artifacts)
```

### Validation Tests (golden values from notebook):
```python
# From Notebook 1, cell [99]: ztest on data → z=5.97, p≈1.2e-9
# From Notebook 1, cell [b84308aa]: ttest_1samp(cricket, 15) → t=4.13, p≈0.00057
# From Notebook 2, cell [67]: RMSE on 80/20 split random_state=0 → NOTE: must capture exact value
```

---

## PHASE 2: FASTAPI BACKEND
### Deliverable: Running API server on :8000 with /docs, zero runtime warnings

### Project Layout:
```
backend/
├── main.py                         (FastAPI app factory, CORS, include_routers)
├── api/
│   ├── __init__.py
│   ├── dependencies.py             (get_settings, load_model_artifacts via lifespan)
│   ├── routers/
│   │   ├── stats.py                ← Notebook 1 functionality
│   │   │   POST /api/v1/stats/z-test
│   │   │   POST /api/v1/stats/t-test/one-sample
│   │   │   POST /api/v1/stats/t-test/two-sample
│   │   │   POST /api/v1/stats/t-test/paired
│   │   │   POST /api/v1/stats/chi-square
│   │   │   GET  /api/v1/stats/tests                (list available tests + doc)
│   │   │
│   │   ├── predictions.py          ← Notebook 2 model
│   │   │   POST /api/v1/predict                    (single record → count)
│   │   │   POST /api/v1/predict/batch              (CSV upload → batch predictions)
│   │   │   GET  /api/v1/predict/feature-importances
│   │   │   GET  /api/v1/predict/metadata           (model params, RMSE, R2, training_date)
│   │   │
│   │   └── data.py                 ← Dataset explorer & charts
│   │       GET  /api/v1/data/summary               (rows, cols, states, types, ranges)
│   │       GET  /api/v1/data/states                (list of unique states)
│   │       GET  /api/v1/data/type-codes
│   │       GET  /api/v1/data/age-groups
│   │       GET  /api/v1/data/charts/correlation
│   │       GET  /api/v1/data/charts/age-gender?state=X&year=Y
│   │       GET  /api/v1/data/charts/by-state?year=Y
│   │       GET  /api/v1/data/charts/year-trend
│   │       GET  /api/v1/data/charts/by-type-code
│   │       GET  /api/v1/data/charts/by-type
│   │       GET  /api/v1/data/charts/diagnostic/{column}
│   │       GET  /api/v1/data/raw?state=&year=&type_code=&gender=&age=  (paginated rows)
│   │
│   └── schemas/
│       ├── stats.py                (ZTestRequest, ZTestResponse, TTestRequest, ChiSquareRequest)
│       ├── predictions.py          (SuicideFeatures, PredictionResponse, BatchPredictionResponse, ModelMetadata)
│       └── data.py                 (Summary, ChartResponse, DataRow, PagedData)
│
└── lifespan startup:
    load artifacts/preprocessor.joblib
    load artifacts/rf_suicide_model.joblib
    pre-load full cleaned dataframe in memory (small dataset)
```

### Pydantic Request/Response Examples:
```python
# schemas/stats.py
class ZTestRequest(BaseModel):
    data: list[float]                    # or sample_stats approach (mean, n, std)
    null_value: float = 100
    alternative: Literal["two-sided","larger","smaller"] = "larger"
    alpha: float = Field(0.05, ge=0.001, le=0.20)
    population_std: Optional[float] = None  # if not given, use sample/std + warn

class ZTestResponse(BaseModel):
    method: str
    z_score: float
    p_value: float
    critical_value: float
    confidence_interval: tuple[float, float]
    reject_null_hypothesis: bool
    alpha: float
    interpretation: str                  # human-readable sentence

# schemas/predictions.py
class SuicideFeatures(BaseModel):
    State: str = Field(..., description="Indian state/UT name")
    Year: int = Field(..., ge=2001, le=2012)   # match dataset range
    Type_code: str
    Gender: Literal["Male","Female"]
    Age_group: Literal["0-14","15-29","30-44","45-59","60+"]
    # Type intentionally DROPPED per notebook cell [56]
```

### Critical FastAPI Implementation Details:
- **CORS Middleware** — allow `http://localhost:5173` (Vite) in dev
- **Lifespan Event** — load model ONCE at startup, not per request
- **Error Handling** — 422 with details for invalid state names / unknown categories (use encoders inverse lookup)
- **Response Caching** — `functools.lru_cache` or `fastapi-cache2` for static chart endpoints
- **OpenAPI Tags** — group stats, predictions, data separately
- **Upload endpoint** — `/predict/batch` accepts CSV, validates schema, returns rows + predictions + confidence

---

## PHASE 3: REACT FRONTEND
### Deliverable: Vite + React 18 app on :5173 with 4 main routes

### Stack Selection:
- Build tool: **Vite** (scaffold: `npm create vite@latest frontend -- --template react-ts`)
- UI library: **Material UI (MUI)** or **Ant Design** (data-heavy: forms + tables + charts)
- Charts: **Recharts** (composable, React-native, matches our JSON-data-from-API model)
  - Do NOT use matplotlib/seaborn PNGs — send JSON arrays, render client-side SVG
- State: **React Query (TanStack Query)** for server state + cache invalidation
- Forms: **React Hook Form + Zod** (client-side validation before API call)
- Router: **react-router-dom v6**

### Routes & Pages:
```
frontend/src/
├── main.tsx
├── App.tsx (Router + Layout with sidebar nav)
├── theme/ (MUI theme, colors matching notebook plots — oranges palette)
├── api/
│   ├── client.ts           (axios instance: baseURL=localhost:8000/api/v1)
│   ├── stats.ts            (useZTest, useTTest hooks via React Query)
│   ├── predictions.ts
│   └── data.ts
├── components/
│   ├── layout/ (Sidebar, Navbar, PageContainer)
│   ├── charts/ (Recharts wrappers: BarChart3D, Heatmap, LineChart, BoxPlot)
│   └── common/ (StatCard, LoadingSkeleton, ResultBadge: Reject/FailToReject)
├── pages/
│   ├── Dashboard.tsx                ← /
│   │   Hero: total suicides, top-5 states, y-o-y trend line
│   │   Grid: suicides by state (bar), by age-gender (stacked bar), year trend
│   │   Fetch: GET /api/v1/data/summary, GET /charts/* (4-5 endpoints)
│   │
│   ├── StatisticsLab.tsx            ← /stats
│   │   Tabs: [Z-Test | 1-Sample t | 2-Sample t | Paired t | Chi-Square]
│   │   Each tab: Form (number arrays via textarea or CSV paste) → Run → Result
│   │   Result card: method, stat value, p-value, H0 verdict badge (green/red), interpretation
│   │   Side panel: distribution chart + QQ plot from /stats plots endpoints
│   │   Save history to localStorage
│   │
│   ├── SuicidePredictor.tsx         ← /predict
│   │   Form: State (select), Year (slider), Type_code (select), Gender (radio), Age_group (select)
│   │   Submit → show prediction number + range (±RMSE) as gauge or KPI card
│   │   Secondary: "Batch Predict" tab → CSV drag-drop, table of input+predicted
│   │   Tertiary: "Model Info" → metadata, feature importance bar chart, hyperparams
│   │
│   └── DataExplorer.tsx             ← /data
│   │   Top: Filter bar (State multi-select, Year range, Gender, Type_code, Age)
│   │   Left: Controls (chart type selector)
│   │   Right: Chart area + Below: Paginated data table (MUI DataGrid)
│   │   Export: Download filtered CSV / PNG of current chart
│   │
└── validation/
    └── schemas.ts  (Zod mirrors of FastAPI Pydantic models — share via openapi-typescript)
```

### UI/UX Design Rules:
- **Verdict badges**: Hypothesis tests → GREEN pill ("Fail to Reject H₀") or RED pill ("Reject H₀" with effect size note)
- **Prediction confidence**: Always show estimate ± RMSE (transparent about noise)
- **Loading states**: Skeleton blocks (not spinners) for charts
- **Never send raw Python errors** to UI — FastAPI exception handlers map to friendly messages

---

## PHASE 4: INTEGRATION, QUALITY, DEPLOYMENT PREP
### Checklist Items:
| # | Task | Verification |
|---|------|--------------|
| 4.1 | CORS working: Browser DevTools → no CORS errors | POST z-test from React → 200 OK |
| 4.2 | Notebook golden-value parity: API /predict matches notebook `rf.predict()` for same input | Automated test with first 5 x_test rows |
| 4.3 | Notebook golden-value parity: /stats/* matches scipy/statsmodels (6-decimal) | 15+ parametric tests |
| 4.4 | Preprocessing parity: same number of rows remaining after IQR filter | `assert shape == (X, 7)` test |
| 4.5 | OpenAPI spec → generate TypeScript types: `npx openapi-typescript http://localhost:8000/openapi.json -o frontend/src/api/generated.ts` | No `any` types in frontend |
| 4.6 | Backend tests: `pytest backend/tests --cov=src --cov-report=term-missing` (target ≥80%) | CI green |
| 4.7 | Frontend tests: `vitest` + `@testing-library/react` (forms, chart rendering) | CI green |
| 4.8 | Docker-compose: `services: backend (from python:3.11), frontend (from node:20 → nginx), db (optional postgres)` | `docker compose up` works fresh |
| 4.9 | Env-based config: `DATABASE_URL`, `DATA_DIR`, `ALLOWED_ORIGINS` in `.env.example` | No hardcoded paths |
| 4.10 | Logging: structlog in backend, structured logs per request_id | Trace prediction request → data row → model inputs |
| 4.11 | Rate limiting: slowapi/limits for /predict/* (prevent abuse) | 429 after threshold |
| 4.12 | Training reproducibility: `training_script.py` single source of truth for model version | Model metadata includes git sha |

---

## PHASE 5: DEPLOYMENT (Optional Blueprint — no build)
| Layer | Option A (Simple) | Option B (Scalable) |
|-------|-------------------|---------------------|
| Frontend | Vercel / Netlify (push main) | S3 + CloudFront (CDN) |
| Backend | Render / Fly.io / Railway | AWS ECS Fargate + ALB |
| Artifacts | Bake into Docker image | S3 / Minio, download at startup |
| Dataset | Parquet inside image | DuckDB or RDS Postgres |
| Monitoring | Sentry (both) + Prometheus (/metrics) | Datadog / Grafana Cloud |
| Domain | Cloudflare → backend.xxx.com, app.xxx.com | Same |

---

# PART 4: CRITICAL RISKS & REFACTORING NOTES

### ⚠️ Notebook 2 Problems to Fix During Migration (don't replicate bugs)
1. **Hard drop of rows via IQR on ALL columns including target** — this creates data leakage / survivorship bias. IQR outlier removal should be fit on TRAIN split only, and applied separately to test. Migrate to a `sklearn.pipeline.Pipeline` with custom Transformer.
2. **`GridSearchCV` imported but never used** — the 4 hyperparams are arbitrary. Phase 2+ should actually tune (or use Optuna).
3. **LabelEncoder across entire dataset before split** — classic leakage (encoder sees test categories). Fix: `fit_on_train`, transform both.
4. **Single metric (RMSE)** — Add R², MAE, MAPE, Explained Variance; also train-set vs test-set metrics (overfitting diagnostics).
5. **CSV path `D:\suicide in india.csv`** — hard fail on any other machine. Config via `Settings(DATA_DIR)`.
6. **`inplace=True`** — pandas anti-pattern, produces warnings; use assignment.
7. **Plotly imported but unused** — decide on one chart lib (seaborn/mpl offline → JSON for Recharts, drop plotly or use it server-side)
8. **`sns.distplot` deprecated** — use `sns.histplot` or `sns.displot` in refactor.

### ⚠️ Notebook 1 Problems
1. **Repeated decision logic** — 6+ copy-pasted `if p<alpha` blocks → single helper `_decision(p, alpha)` returning enum.
2. **Syntax-invalid cells** (comments in code cells without `#`) → remove.
3. **Multiple encodings of the same concept** (manual z vs statsmodels ztest) — unify with single canonical implementation and regression test comparing.
4. **`alpha=0.5` chi-square cell [77ca8f0c]** — likely typo for 0.05. Flag in migration review with user.

---

# PART 5: EXECUTION ORDER (Dependency Graph)
```
P1 (Refactor to .py)
  ├── 1.1: src/config.py + src/stats_services/hypothesis.py (pure, testable — start here)
  ├── 1.2: tests/test_hypothesis.py (golden values)
  ├── 1.3: src/ml_services/{loader, preprocessing, features, models, pipeline}.py
  ├── 1.4: tests/test_preprocessing.py + tests/test_model.py (parity)
  └── 1.5: src/visualization/*.py (JSON return, no MPL drawing)

P2 (FastAPI) ← depends on P1 passing
  ├── 2.1: api/schemas/* (pydantic)
  ├── 2.2: api/dependencies.py + lifespan (artifact loading)
  ├── 2.3: api/routers/stats.py → tests/test_api_stats.py
  ├── 2.4: api/routers/predictions.py → tests/test_api_predict.py
  ├── 2.5: api/routers/data.py → integration test
  └── 2.6: main.py CORS, error handlers, /health

P3 (React) ← can parallelize P2 if mocks used
  ├── 3.1: Vite scaffold + MUI theme + router skeleton
  ├── 3.2: api/client.ts with axios; openapi-typescript gen
  ├── 3.3: pages/StatisticsLab (forms + validation — can mock API)
  ├── 3.4: pages/SuicidePredictor (connect real /predict)
  ├── 3.5: pages/Dashboard + pages/DataExplorer
  └── 3.6: vitest tests for forms + chart containers

P4 (Integration & QA) ← P2 + P3 done
  ├── 4.1: Docker compose
  ├── 4.2: E2E test with Playwright (predict flow)
  ├── 4.3: Env docs + README
  └── 4.4: Performance check — 100 concurrent predictions
```

### Estimated Story Points (if Agile):
| Phase | Points | Reason |
|-------|--------|--------|
| P1 | 13 | Most error-prone: parity testing |
| P2 | 8 | Standard, well-defined endpoints |
| P3 | 13 | Heavy UI (4 pages, many charts, forms) |
| P4 | 8 | DevOps + E2E |
| **Total** | **42** | ~2.5 weeks for 1 dev, 1 week for 2-parallel |

---

## DOCUMENT REFERENCES
- Notebook 1: [Stats Z-test.ipynb](file:///C:/Users/megha/OneDrive/Documents/Stats%20Z-test.ipynb)
- Notebook 2: [suicides in India (1).ipynb](file:///C:/Users/megha/OneDrive/Documents/notebooks/suicides%20in%20India%20(1).ipynb)
- This Plan: [migration_plan.md](file:///C:/Users/megha/OneDrive/Documents/notebooks/migration_plan.md)
