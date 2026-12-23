# AWS Cost Forecast and Scaling Review

A local, read-only FinOps experiment: predict one workload's daily AWS spend and use separate utilization and reliability evidence to flag a human scaling review. Unlike the earlier Cloud FinOps AI Optimizer, the focus is out-of-time forecast evaluation, not spend anomaly detection or savings estimates.

![Finalized daily AWS cost goes through rolling backtests, an error band and a utilization and SLO check before a human scaling review.](docs/architecture.png)

```sh
python3 -m unittest discover -s tests -v
python3 forecast.py examples/workload.csv
```

Requires Python 3.10+, no dependencies or network. Input is 84–366 ascending contiguous UTC days: finalized nonnegative USD for one workload and consistent cost basis, daily CPU/memory p95 percent, and whether the SLO passed. Blank utilization or SLO means unknown; never fill it with zero. The fixture is synthetic. Exclude estimated days and incomplete allocations; do not mix amortized and unblended cost or assume AWS account-wide spend maps to specific capacity. Use the sample header; this is not a direct AWS API response parser.

Candidates: last-week baseline and a robust weekday model that learns the median weekly drift and a median drift-adjusted weekday level. The earliest 42 days at minimum seed the fit; selection, empirical band calibration and test each use distinct two-week blocks. Fit expands chronologically at each forecast origin. The daily band uses the 90th percentile absolute calibration error, not a guarantee; test records actual coverage. No tuning uses the final holdout. Future observations may differ under drift, delayed billing and sparse data.

Observed fixture metrics: seven tests passed; 14 holdout days, $2.89/day MAE versus $4.62/day baseline, 14/14 within the empirical band. The primary acceptance measure is out-of-time error versus baseline and band coverage; validate on multiple real workloads before operational use. These are synthetic results, not savings.

A forecast worse than baseline or under 75% holdout coverage blocks scaling recommendations. Missing recent CPU, memory or SLO evidence, or any SLO violation, also holds. Read the thresholds in the code; candidates only direct investigation or a load test, not an instance type or an action. Daily percentiles can hide peaks. Check latency, burst headroom, quotas, commitments and business events before any change. No telemetry or billing file leaves the machine. Do not commit real exports.

Interview angle: walk through temporal leakage, the simpler baseline, the limits of the empirical band and why a useful forecast does not authorize scaling.

References: [AWS Cost Explorer GetCostAndUsage](https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_GetCostAndUsage.html) and [AWS Compute Optimizer EC2 metrics](https://docs.aws.amazon.com/compute-optimizer/latest/ug/ec2-metrics-analyzed.html).
