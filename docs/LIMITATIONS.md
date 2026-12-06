# FraudOps Limitations

FraudOps is a controlled Human-AI fraud alert review experiment with a containerised, cloud-hosted demonstration application. The engineering extension changes how experimental results are served and presented; it does not extend the scientific evaluation or turn the project into a production fraud-review platform.

This document distinguishes scientific limitations from application, deployment, and operational limitations. The reported results must be interpreted within the original FiFAR Team 1 experiment.

## Scientific limitations

### 1. Single-Team Evaluation

The final system is evaluated on **FiFAR Team 1**, containing 10 analysts from the wider 50-expert synthetic population.

The results provide evidence for one controlled team configuration, not that the same effect sizes will hold for every FiFAR team. Multi-team evaluation remains a planned research extension and is not part of the current engineering release.

### 2. Synthetic Analysts

FiFAR analysts are synthetic. They are designed to reproduce realistic heterogeneity, error patterns, feature dependence, and workload constraints, but they are not real fraud investigators.

Consequently, the project demonstrates a routing methodology under realistic simulated conditions rather than evidence from a live fraud-operations workforce.

### 3. Alert-Review Layer Only

FraudOps does not model the complete bank-fraud detection pipeline. The dataset contains applications already flagged by an upstream Alert Model.

Results therefore answer:

> How should already-suspicious applications be reviewed?

They do not measure end-to-end fraud detection performance across all account applications.

### 4. Test-Set Purity

Month 7 is used as the final temporal evaluation period. During early AI-baseline development, the AI-only month-7 result was inspected before the Human-AI system was fully finalised.

For that reason, month 7 should not be described as perfectly untouched in the strictest experimental sense.

However, the Human-AI deferral, analyst-routing, and capacity policies were developed using training/validation information rather than test human outcomes, and the final test policies were not retuned after seeing their month-7 performance.

### 5. Derived Capacity Scenarios

The 100/75/50/25/10% scarcity scenarios are **FraudOps experimental scenarios**. The analyst capacity mix is derived from the unconstrained Smart Router demand observed during validation and then frozen for test evaluation.

This design isolates scarcity and workload-distribution effects, but it is not a reproduction of the complete official FiFAR benchmark suite of capacity configurations.

### 6. Greedy Capacity Allocation

The capacity-aware allocator is a transparent two-stage heuristic:

1. preserve preferred assignments where capacity permits;
2. route overflow to the next-best available analyst.

It does not solve a global integer optimisation problem over all case-analyst assignments. A globally optimal assignment method could potentially achieve lower cost.

### 7. Historical-Assignment Selection Bias

Each analyst cost model is trained only on cases historically assigned to that analyst. Counterfactual labels for analysts who did not review a historical case are deliberately not used, because they would not be available in a realistic operational history.

This avoids oracle leakage but can introduce selection bias into analyst-specific cost models.

### 8. High Human-Review Reference Rate

The reference deferral budget is approximately 90.9% of alerts. This is useful for matching the chosen FiFAR team/capacity setting and studying routing, but it is higher than the human-review rate some real organisations would target.

The lower-capacity scenarios partially address this by evaluating human review rates down to approximately 9%.

### 9. Cost Function Assumption

All conclusions are conditioned on the FiFAR asymmetric cost function:

\[
C = 0.057\,FP + 1.0\,FN
\]

A different business cost ratio could change the preferred AI threshold, deferral policy, analyst routing, and ranking of final strategies. These costs are experimental loss units, not monetary losses, cloud infrastructure charges, or measured business savings.

### 10. No Fairness Evaluation

The project does not yet quantify demographic disparities. Fairness analysis is deliberately reserved as a stretch goal because it requires separate metrics, hypotheses, and policy decisions rather than being added superficially to the core experiment.

## Application and operational limitations

### 11. Frozen Results, Not Live Model Serving

The Streamlit dashboard retrieves metrics through a FastAPI REST API. The backend reads the frozen final-test artefacts packaged with the backend container:

- `test_decisions.parquet`;
- `analyst_capacities.csv`;
- `capacity_results.csv`;
- `final_strategy_results.csv`.

The API computes and returns summaries of these artefacts. Selecting a capacity scenario retrieves previously evaluated decisions; it does not run a new allocation experiment, retrain a model, or perform inference on a new alert.

There is no live alert ingestion, analyst queue, case-management workflow, database, or write API. There is also no online feature pipeline, model registry, automated retraining, or model-drift monitoring.

The Cloud Run deployment demonstrates application delivery and authenticated service-to-service communication. It does not establish that the experimental decision policy can operate in a real fraud-operations environment.

### 12. Cross-Platform Numerical Reproducibility

The project is locked with `uv.lock`, Python 3.12, fixed random seeds, and explicit validation assertions. Nevertheless, small differences in native LightGBM builds or operating systems can occasionally produce slightly different floating-point/model results.

The locked environment and automated checks support reproducibility, but serving existing artefacts is distinct from reproducing the scientific results from raw FiFAR data. The CI workflow tests code and application behaviour; it does not rerun all research notebooks or regenerate the final experimental artefacts.

### 13. Fixed Scenario and Data Contract

The API supports five predefined human-capacity scenarios: 100%, 75%, 50%, 25%, and 10% of the reference budget. The AI-only baseline is included in comparison results. These percentages are relative to the reference capacity, not the percentage of all alerts reviewed by humans.

For example, the 50% scenario contains 2,026 human reviews out of 4,457 alerts, corresponding to approximately 45.5% of the alert population.

The service is tied to the exported data schema and the fixed evaluation team. The API does not expose arbitrary capacity inputs, analyst team selection, or live workload updates. A new experiment requires regeneration of the artefacts and an updated backend image.

The current metrics functions read local CSV and Parquet files when called. There is no dedicated shared cache or persistent analytical database. This design is suitable for the small frozen dataset but has not been evaluated for larger datasets or sustained concurrent access.

### 14. Performance and Availability

The demonstration uses separate frontend and backend Cloud Run services. Each was configured with one vCPU, 512 MiB of memory, zero minimum instances, a maximum of one instance, and a concurrency setting of ten. These settings prioritise resource control rather than high throughput or continuous availability.

Scaling from zero can introduce cold-start latency. Streamlit sessions use WebSockets and may be interrupted by request timeouts or instance restarts. The application does not implement a dedicated session-recovery mechanism or external session store.

A small manual measurement recorded five successful requests to the frontend, with a mean response time of approximately 159.7 ms. This sample is not a load test, a cold-start benchmark, or an end-to-end measurement of interactive dashboard performance.

No sustained load, stress, failover, or disaster-recovery tests have been conducted as part of the project. No service-level objective or availability commitment is claimed.

### 15. Security and Access Control

The public Streamlit frontend obtains a Google-issued identity token for calls to the IAM-protected backend. This protects backend invocation but does not implement authentication or role-based authorisation for individual dashboard visitors.

The backend has a Cloud Run HTTPS endpoint with IAM access control; it is not isolated behind private-only network ingress. Local execution uses an unauthenticated API configuration by design and is intended for development. Docker Compose publishes the frontend on the loopback interface and does not publish the backend port to the host.

The project uses separate runtime and deployment service accounts, Workload Identity Federation for GitHub Actions, and non-root container processes. These controls reduce specific risks but do not constitute a complete security audit.

Remaining limitations include:

- no dedicated automated tests of Google token acquisition and authentication failure paths;
- no application-level per-user rate limiting or authorisation;
- no automatic container vulnerability scanning configured in Artifact Registry;
- GitHub Actions referenced by version tags rather than immutable commit SHAs;
- no penetration testing or formal security assessment.

See [SECURITY.md](SECURITY.md) for the trust boundaries, IAM configuration, and verification procedures.

### 16. Test and Observability Coverage

The automated suite covers the experimental utility functions and API behaviour, including response consistency, supported capacity scenarios, and invalid requests. Docker integration checks exercise service startup and frontend-container-to-backend HTTP communication.

The cloud deployment workflow checks the frontend health endpoint, rejection of unauthenticated backend requests, authenticated backend health, and selected metrics for the 50% scenario. The authenticated smoke tests use the deployment identity rather than an interactive Streamlit session.

These checks do not replace browser-level end-to-end testing, independent scientific replication, or comprehensive infrastructure testing. The backend `/health` endpoint returns a simple status response; it does not validate the contents of all data artefacts or the availability of the frontend.

Cloud Logging and Cloud Monitoring provide native request logs and service metrics. The project does not include a dedicated distributed tracing system, automated uptime checks, or model-quality monitoring. The monitoring setup is operational visibility for a demonstration, not a fully instrumented production platform.

### 17. Deployment and Recovery

The CI/CD workflow validates the application and publishes both container images for eligible deployments on `main`. The backend and frontend are updated sequentially. This is not an atomic two-service rollout: a failure can leave the services on different revisions.

The workflow updates each `deployed` tag after the corresponding service update, before the final cloud smoke tests. The tag is therefore a retention marker, not proof that the complete deployment passed validation. A failed deployment or manual rollback can require reconciliation of the running revisions and image tags.

The deployment planner skips outdated workflow runs and pushes that change only documentation or excluded CI/cleanup configuration files. It compares the current push against its preceding commit, not against the last successfully deployed revision. An application change can consequently remain undeployed after a skipped or failed run; an explicit manual workflow run can be used to reconcile the deployment.

Cloud Run revisions provide a basis for manual recovery, but automatic rollback, atomic promotion, and a tested disaster-recovery procedure are not implemented. Cloud resources and IAM were configured through the console and CLI; the repository does not provision the entire environment through infrastructure as code.

### 18. Resource Usage and Hosting Costs

The shared Docker base installs the project's runtime dependency set for both services, even when some libraries are unnecessary for a particular service. This simplifies image maintenance at the cost of a larger dependency footprint.

Zero minimum instances, restricted instance counts, a monthly billing alert, and avoiding unnecessary image publication reduce potential costs. They do not establish that a public application will always remain free of charge. Open WebSocket connections and external traffic can contribute to resource consumption.

The Artifact Registry cleanup policy in `.github/artifact-registry-cleanup.json` selects image versions older than one day and protects versions tagged with the `deployed` prefix. At the last verified configuration, the policy was still in dry-run mode; automatic deletion has not been validated or enabled.

Manual cleanup reduced the image inventory to two current digests. The last reported repository size was still approximately 775 MB, and the final storage measurement following removal of unreferenced layers is pending. Deleting image manifests does not immediately reclaim all layer storage. The configured one-day age threshold is also not a strict deadline for deletion.

Free-tier eligibility and actual charges depend on billing-account usage, time, and applicable pricing. The configured billing alert is a notification mechanism, not an enforced spending cap. Continued availability beyond the free trial has not been established.

See [DEPLOYMENT.md](DEPLOYMENT.md) for the operational checks and cost-control procedures. Refer to the official [Artifact Registry image management](https://docs.cloud.google.com/artifact-registry/docs/docker/manage-images), [cleanup policy](https://docs.cloud.google.com/artifact-registry/docs/repositories/cleanup-policy), and [Cloud Run WebSocket](https://docs.cloud.google.com/run/docs/triggering/websockets) documentation for platform behaviour.

## Interpretation of the Results

The project demonstrates the potential of cost-aware Human-AI routing and capacity-aware allocation on a controlled temporal FiFAR evaluation, together with a separately deployed application for presenting those results.

The findings do not establish generalisation across analyst teams, fairness across demographic groups, realised financial savings, live operational effectiveness, production security, or production availability. The engineering extension should be assessed on its reproducible application packaging, API contract, deployment automation, and operational controls, not on claims of improved scientific performance.

For the experimental design, see [METHODOLOGY.md](METHODOLOGY.md). For system boundaries, see [ARCHITECTURE.md](ARCHITECTURE.md).
