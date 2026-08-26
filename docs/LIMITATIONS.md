# FraudOps Limitations

FraudOps v1.0 is a controlled portfolio experiment, not a production fraud-review platform. The following limitations are intentional and materially affect how the results should be interpreted.

## 1. Single-Team Evaluation

The final system is evaluated on **FiFAR Team 1**, containing 10 analysts from the wider 50-expert synthetic population.

The results therefore establish that the approach works for one controlled team configuration, not that the same effect sizes will hold for every FiFAR team. Multi-team evaluation is a planned post-v1.0 extension.

## 2. Synthetic Analysts

FiFAR analysts are synthetic. They are designed to reproduce realistic heterogeneity, error patterns, feature dependence, and workload constraints, but they are not real fraud investigators.

Consequently, the project demonstrates a routing methodology under realistic simulated conditions rather than evidence from a live fraud-operations workforce.

## 3. Alert-Review Layer Only

FraudOps does not model the complete bank-fraud detection pipeline. The dataset contains applications already flagged by an upstream Alert Model.

Results therefore answer:

> How should already-suspicious applications be reviewed?

They do not measure end-to-end fraud detection performance across all account applications.

## 4. Test-Set Purity

Month 7 is used as the final temporal evaluation period. During early AI-baseline development, the AI-only month-7 result was inspected before the Human-AI system was fully finalised.

For that reason, month 7 should not be described as perfectly untouched in the strictest experimental sense.

However, the Human-AI deferral, analyst-routing, and capacity policies were developed using training/validation information rather than test human outcomes, and the final test policies were not retuned after seeing their month-7 performance.

## 5. Derived Capacity Scenarios

The 100/75/50/25/10% scarcity scenarios are **FraudOps experimental scenarios**. The analyst capacity mix is derived from the unconstrained Smart Router demand observed during validation and then frozen for test evaluation.

This design isolates scarcity and workload-distribution effects, but it is not a reproduction of the complete official FiFAR benchmark suite of capacity configurations.

## 6. Greedy Capacity Allocation

The capacity-aware allocator is a transparent two-stage heuristic:

1. preserve preferred assignments where capacity permits;
2. route overflow to the next-best available analyst.

It does not solve a global integer optimisation problem over all case-analyst assignments. A globally optimal assignment method could potentially achieve lower cost.

## 7. Historical-Assignment Selection Bias

Each analyst cost model is trained only on cases historically assigned to that analyst. Counterfactual labels for analysts who did not review a historical case are deliberately not used, because they would not be available in a realistic operational history.

This avoids oracle leakage but can introduce selection bias into analyst-specific cost models.

## 8. High Human-Review Reference Rate

The reference deferral budget is approximately 90.9% of alerts. This is useful for matching the chosen FiFAR team/capacity setting and studying routing, but it is higher than the human-review rate some real organisations would target.

The lower-capacity scenarios partially address this by evaluating human review rates down to approximately 9%.

## 9. Cost Function Assumption

All conclusions are conditioned on the FiFAR asymmetric cost function:

\[
C = 0.057\,FP + 1.0\,FN
\]

A different business cost ratio could change the preferred AI threshold, deferral policy, analyst routing, and ranking of final strategies.

## 10. No Fairness Evaluation in v1.0

The project does not yet quantify demographic disparities. Fairness analysis is deliberately reserved as a stretch goal because it requires separate metrics, hypotheses, and policy decisions rather than being added superficially to the core experiment.

## 11. Static Demonstration Dashboard

The Streamlit dashboard consumes frozen final-test outputs. It is not connected to a live model-serving API, analyst queue, authentication system, database, or monitoring infrastructure.

This is intentional: v1.0 demonstrates the decision logic and operational trade-offs rather than claiming production deployment readiness.

## 12. Cross-Platform Numerical Reproducibility

The project is locked with `uv.lock`, Python 3.12, fixed random seeds, and explicit validation assertions. Nevertheless, small differences in native LightGBM builds or operating systems can occasionally produce slightly different floating-point/model results.
