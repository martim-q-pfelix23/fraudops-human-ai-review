# FraudOps API

## 1. Overview

The FraudOps REST API exposes operational analytics from the frozen experimental results. It separates data access and metric calculation from the Streamlit presentation layer.

The API is implemented in [`api.py`](../api.py) using FastAPI and Pydantic. Its analytics functions are defined in [`src/fraudops/dashboard.py`](../src/fraudops/dashboard.py).

- API metadata version: `1.0.0`.
- Analytics route prefix: `/api/v1`.
- Response format: JSON.
- All six application endpoints use HTTP `GET`.

The API is read-only. It does not accept new fraud alerts, perform live model inference, retrain models, change analyst assignments or persist user actions. Changing the capacity scenario selects a previously evaluated scenario rather than running the allocation algorithm again.

## 2. Running and accessing the API

### Local development

From the repository root:

```bash
uv sync --locked
uv run --locked uvicorn api:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
curl --fail --silent --show-error http://127.0.0.1:8000/health
```

FastAPI provides the following interactive documentation and schema endpoints with its default configuration:

| Resource | Local URL |
|---|---|
| Swagger UI | <http://127.0.0.1:8000/docs> |
| ReDoc | <http://127.0.0.1:8000/redoc> |
| OpenAPI schema | <http://127.0.0.1:8000/openapi.json> |

### Docker Compose

```bash
docker compose up --build -d --wait
```

The frontend reaches the backend at `http://backend:8000` over the Compose network. The backend port is not published to the host. To call the API from the frontend container:

```bash
docker compose exec -T frontend python -c \
  'import httpx2; r = httpx2.get("http://backend:8000/health", timeout=10); r.raise_for_status(); print(r.json())'
```

The dashboard is available at <http://127.0.0.1:8501>.

### Google Cloud Run

The deployed backend requires Google Cloud IAM authentication. The public Streamlit frontend calls it using its own runtime service account and a Google-signed ID token. The frontend service account has `roles/run.invoker` on the backend service.

For an authorised developer with the Google Cloud CLI configured:

```bash
BACKEND_URL="$(gcloud run services describe fraudops-backend \
  --project=fraudops-portfolio-2026 \
  --region=europe-west1 \
  --format='value(status.url)')"

curl --fail --silent --show-error --max-time 60 \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  "$BACKEND_URL/api/v1/scenarios/50/overview"
```

The caller must have permission to invoke the backend. A valid identity token alone does not grant access. Do not store tokens in source control or expose them to dashboard users. The Cloud Run IAM check also protects the generated API documentation; the backend is not an anonymous public API.

## 3. Endpoint reference

| Method | Path | Purpose | Response |
|---|---|---|---|
| GET | `/health` | Basic application health | Object |
| GET | `/api/v1/scenarios` | Available human-capacity scenarios | Object |
| GET | `/api/v1/scenarios/{capacity}/overview` | Operational KPIs for a scenario | `OperationsOverview` |
| GET | `/api/v1/scenarios/{capacity}/analysts` | Analyst-level workload and performance | `AnalystWorkload[]` |
| GET | `/api/v1/strategies` | Comparison of five experimental strategies | `StrategyComparison` |
| GET | `/api/v1/capacity` | Comparison across capacity scenarios and AI Only | `CapacityResult[]` |

### Capacity path parameter

The two scenario-specific endpoints accept the literal path values `10`, `25`, `50`, `75` and `100`. Do not include a percent sign in the URL. The backend converts the selected value to the corresponding stored scenario label, such as `50%`.

These percentages refer to the reference human-review capacity, not the percentage of all alerts reviewed by humans. The `human_review_rate` field reports the actual share of alerts reviewed by humans.

`AI Only` is a comparison baseline in `/api/v1/capacity`; it is not a selectable capacity path value. No request body or query parameters are required for these endpoints.

## 4. Health and scenarios

### `GET /health`

```json
{
  "status": "ok"
}
```

The endpoint confirms that the API process can handle a request. It does not check the integrity of the CSV or Parquet files or validate the experimental results. It is used by container health checks and Cloud Run probes.

### `GET /api/v1/scenarios`

```json
{
  "scenarios": [100, 75, 50, 25, 10]
}
```

The response contains integer capacity values in the order used by the dashboard selector.

## 5. Operations overview

### `GET /api/v1/scenarios/{capacity}/overview`

The backend filters `test_decisions.parquet` by scenario and calculates aggregate metrics. It reads the AI Only total cost from `capacity_results.csv` for the relative cost comparison.

Response model: `OperationsOverview`.

| Field | Type | Meaning |
|---|---|---|
| `scenario` | string | Stored capacity label, e.g. `50%` |
| `alerts_processed` | integer | Number of evaluated alerts |
| `human_reviews` | integer | Alerts reviewed by synthetic analysts |
| `ai_decisions` | integer | Alerts not deferred to an analyst |
| `human_review_rate` | number | Human reviews divided by alerts processed |
| `frauds_detected` | integer | True positives in final decisions |
| `frauds_missed` | integer | False negatives in final decisions |
| `false_positives` | integer | Legitimate alerts classified as fraud |
| `decision_cost` | number | Sum of experimental decision costs |
| `cost_change_vs_ai` | number | Signed relative change in total cost against AI Only |

Example request:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8000/api/v1/scenarios/50/overview
```

Selected response fields for the frozen 50% scenario (rounded where appropriate; not the complete response):

```json
{
  "scenario": "50%",
  "alerts_processed": 4457,
  "human_reviews": 2026,
  "ai_decisions": 2431,
  "human_review_rate": 0.4545658514695984,
  "decision_cost": 172.078,
  "cost_change_vs_ai": -0.2306681211774383
}
```

`human_reviews + ai_decisions = alerts_processed`. A negative `cost_change_vs_ai` denotes a reduction in cost: the example corresponds to approximately 23.07% lower cost than AI Only.

## 6. Analyst workload

### `GET /api/v1/scenarios/{capacity}/analysts`

The backend groups human-reviewed alerts by their assigned analyst and joins the resulting workload with `analyst_capacities.csv`. Results are sorted by assigned alert count in descending order.

Response: an array of `AnalystWorkload` objects.

| Field | Type | Meaning |
|---|---|---|
| `analyst` | string | Synthetic FiFAR analyst identifier |
| `assigned_alerts` | integer | Number of human-reviewed alerts assigned |
| `average_cost` | number | Mean decision cost for assigned alerts |
| `accuracy` | number | Proportion of correct final decisions on assigned alerts |
| `fraud_cases` | integer | Actual fraud cases among assigned alerts |
| `frauds_detected` | integer | Fraud cases correctly detected among assigned alerts |
| `capacity` | integer | Maximum review capacity for the analyst in this scenario |
| `utilisation` | number | Assigned alerts divided by analyst capacity |
| `fraud_recall` | number or null | Frauds detected divided by fraud cases; null when there are no fraud cases |

Example request:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8000/api/v1/scenarios/50/analysts
```

The frozen scenarios contain workload records for all ten Team 1 analysts, as checked by the API tests. For example, the 50% capacity of `standard#16` is 501 alerts. The sum of assigned alerts across analysts equals the human-review count in the corresponding overview.

## 7. Strategy comparison

### `GET /api/v1/strategies`

This endpoint reads `final_strategy_results.csv`. It returns all five strategies in the fixed comparison order and identifies the strategy with the lowest average decision cost.

Response model: `StrategyComparison`.

| Field | Type | Meaning |
|---|---|---|
| `best_strategy` | string | Strategy with the lowest average cost |
| `best_average_cost` | number | Minimum average cost among the compared strategies |
| `relative_improvement` | number | Relative average cost reduction of the best strategy against AI Only |
| `strategies` | array | Ordered list of `StrategyResult` objects |

Each `StrategyResult` contains:

| Field | Type | Meaning |
|---|---|---|
| `strategy` | string | Experimental strategy name |
| `human_review_rate` | number | Share of alerts reviewed by humans |
| `recall` | number | Fraud detection recall |
| `fpr` | number | False positive rate |
| `average_cost` | number | Mean experimental decision cost per alert |
| `cost_std` | number | Standard deviation of average cost reported in the exported experiment |
| `cost_reduction_vs_ai` | number | Absolute average cost reduction against AI Only |
| `relative_cost_reduction_vs_ai` | number | Relative average cost reduction against AI Only |

Example request:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8000/api/v1/strategies
```

Selected values from the exported strategy results:

| Strategy (response order) | Average cost | Relative cost reduction |
|---|---:|---:|
| AI Only | 0.050184 | 0.00% |
| Random Deferral | 0.039047 | 22.19% |
| Uncertainty Deferral | 0.037861 | 24.56% |
| Smart Analyst Routing | 0.032469 | 35.30% |
| Capacity-Aware FraudOps (100%) | 0.033729 | 32.79% |

`best_strategy` is `Smart Analyst Routing` in the current artefact. The ranking criterion is cost, not recall or accuracy. The unconstrained router and the capacity-aware strategy are distinct experimental policies. Random and uncertainty deferral results represent means across repeated experimental runs.

## 8. Capacity comparison

### `GET /api/v1/capacity`

The endpoint reads `capacity_results.csv` and returns the AI Only baseline followed by the five capacity scenarios in ascending capacity order.

Response: an array of `CapacityResult` objects.

| Field | Type | Meaning |
|---|---|---|
| `scenario` | string | `AI Only` or a stored percentage label |
| `total_capacity` | integer | Total available human-review capacity |
| `human_reviews` | integer | Number of alerts reviewed by humans |
| `human_review_rate` | number | Share of alerts reviewed by humans |
| `recall` | number | Fraud detection recall |
| `fpr` | number | False positive rate |
| `total_cost` | number | Sum of experimental decision costs |
| `average_cost` | number | Mean experimental decision cost per alert |
| `cost_reduction_vs_ai` | number | Absolute average cost reduction against AI Only |
| `relative_cost_reduction_vs_ai` | number | Relative average cost reduction against AI Only |

Example request:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8000/api/v1/capacity
```

Selected values from the current capacity artefact:

| Scenario | Human reviews | Total cost |
|---|---:|---:|
| AI Only | 0 | 223.672 |
| 10% | 405 | 213.521 |
| 25% | 1,013 | 195.463 |
| 50% | 2,026 | 172.078 |
| 75% | 3,038 | 157.681 |
| 100% | 4,051 | 150.332 |

These values describe the frozen test evaluation and are not forecasts of future operational performance.

## 9. Metric conventions

- Rates and relative changes are returned as fractions, not percentages. For example, `0.45` represents 45%. Streamlit formats these values for display.
- Experimental decision costs use the asymmetric FiFAR cost definition described in [METHODOLOGY.md](METHODOLOGY.md). They are not currency values or Google Cloud charges.
- `cost_change_vs_ai` is calculated as `(scenario_total_cost - ai_total_cost) / ai_total_cost`. Negative values represent savings.
- The comparison fields `cost_reduction_vs_ai` and `relative_cost_reduction_vs_ai` use the opposite sign convention, expressing reductions in average cost against AI Only.
- Floating-point values may contain small representation differences. Display rounding does not change the stored results.

## 10. Errors and client behaviour

| HTTP status | Meaning in this application |
|---|---|
| 200 | Successful request |
| 401 or 403 | Cloud Run authentication or authorisation rejected the request |
| 404 | Unknown endpoint |
| 422 | Unsupported capacity path value |
| 500 | Possible unhandled server-side error, including failures when reading or processing artefacts |

Example of a validation failure:

```bash
curl -i http://127.0.0.1:8000/api/v1/scenarios/99/overview
```

FastAPI validates the literal capacity parameter and returns HTTP 422 with validation details. Cloud Run may reject unauthenticated requests before they reach FastAPI, so its error body is not necessarily JSON. The application does not define a custom error schema or retry policy.

In `app.py`, the frontend configures its API client using:

| Variable | Local default | Cloud configuration |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:8000` | Protected backend service URL |
| `API_AUTH_MODE` | `none` | `google` |

Docker Compose overrides `API_BASE_URL` with `http://backend:8000` and uses the default authentication mode. In Google mode, `google-auth` obtains an ID token for the backend URL and the frontend reuses its bearer header for requests during the current Streamlit script execution. HTTPX2 uses a 30-second timeout, checks the response status and decodes JSON. Authentication failures, HTTP errors or invalid JSON trigger a dashboard error message and stop the current execution.

## 11. Data sources and validation

All analytics are calculated from the four frozen files in `data/processed/dashboard/`:

| File | Used by |
|---|---|
| `test_decisions.parquet` | Overview and analyst workload |
| `analyst_capacities.csv` | Analyst workload |
| `final_strategy_results.csv` | Strategy comparison |
| `capacity_results.csv` | Overview baseline and capacity comparison |

The data files are packaged into the backend image. The frontend receives the aggregated API responses instead of loading the experimental artefacts directly. Updating results requires replacing the corresponding frozen artefacts and deploying a new backend image.

The API tests in [`tests/test_api.py`](../tests/test_api.py) use FastAPI's `TestClient` and Pytest:

```bash
uv run --locked python -m pytest tests/test_api.py -q
```

The file contains 18 test cases after parameter expansion. Coverage includes health and scenario discovery, invalid capacities, unknown routes, overview arithmetic across all capacities, analyst workload and capacity consistency, strategy ranking and capacity cost ordering.

The GitHub Actions workflow also performs HTTP integration checks in Docker Compose and smoke tests against the deployed Cloud Run services. These checks do not constitute load testing, full browser testing or dedicated automated tests of Google token acquisition.

## 12. References and related documentation

- [Architecture](ARCHITECTURE.md)
- [Experimental methodology](METHODOLOGY.md)
- [Limitations](LIMITATIONS.md)
- [FastAPI: First Steps and automatic API documentation](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [Cloud Run: Service-to-service authentication](https://docs.cloud.google.com/run/docs/authenticating/service-to-service)
- [Cloud Run: Authenticate developers](https://docs.cloud.google.com/run/docs/authenticating/developers)
