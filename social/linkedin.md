A rising AWS bill can start a useful investigation. It can’t tell you whether a workload is safe to downsize.

I built an AWS cost review tool that compares a transparent weekly forecast with a last-week baseline, then checks recent CPU, memory and SLO evidence before suggesting a scaling review.

On the synthetic holdout, the model averaged $2.89/day in absolute error versus $4.62/day for the baseline. That is forecast error, not savings. Missing telemetry, an unhealthy SLO, or a forecast quality failure stops the recommendation.

Which would make you more comfortable proposing a capacity change: a more accurate cost forecast, or a better test of workload headroom?

Follow for more hands-on DevOps and FinOps projects.

Project: https://github.com/ohjeffkuston/aws-cost-forecast-review
