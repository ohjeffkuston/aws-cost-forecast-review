# Backtesting AWS Spend Before Recommending Scaling

![Finalized daily AWS cost goes through rolling backtests, an error band and a utilization and SLO check before a human scaling review.](../docs/architecture.png)

A rising AWS bill is evidence of higher spend. It isn't evidence that an instance should be resized. I built a local forecast and review tool that uses those signals separately.

The tool takes one workload's finalized daily cost, compares a last-week baseline against a learned weekday-and-trend model, and forecasts seven days. It chooses the model on two weekly windows, calibrates an empirical daily error band on two later windows, then evaluates both on a final two-week holdout. Each prediction sees only earlier days. The band is not a guaranteed confidence interval: workload moves and billing adjustments can break it.

On 84 synthetic days, holdout mean absolute error was $2.89/day versus $4.62/day for the baseline. All 14 holdout points fell inside the band. These figures describe this fixture, not AWS savings or production accuracy. Seven tests passed, including a demand shift that preserved model selection but blocked the recommendation.

The scaling check requires complete CPU and memory data and a healthy SLO. Weak forecast performance or incomplete evidence returns a hold. Sustained headroom only proposes testing a downsize; pressure prompts investigation. No AWS API, credentials, or deployment are involved.

To adapt the workflow, normalize one workload's finalized AWS Cost Explorer export, pair it with telemetry over the same dates, and check allocation, commitments and load-test results before opening any change request. In an interview, I'd explain why chronological splits prevent leakage and why a good cost forecast still says nothing about how much capacity can safely be removed.

[GitHub project](https://github.com/ohjeffkuston/aws-cost-forecast-review)
