"""Offline AWS workload spend forecast and scaling review."""
import argparse
import csv
from datetime import date, timedelta
import io
import json
import math
from pathlib import Path
from statistics import mean, median

WEEK = 7
DAYS = 84
HEADER = ["date", "cost_usd", "cpu_p95_pct", "memory_p95_pct", "slo_ok"]


def read_rows(path):
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("CSV exceeds 64 KiB")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if reader.fieldnames != HEADER:
        raise ValueError("CSV header does not match the sample")
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("malformed CSV row")
        day = date.fromisoformat(row["date"])
        if rows and day - rows[-1][0] != timedelta(days=1):
            raise ValueError("dates must be contiguous and increasing")
        cost = bounded(row["cost_usd"], 1e9)
        cpu = bounded(row["cpu_p95_pct"], 100) if row["cpu_p95_pct"] else None
        mem = bounded(row["memory_p95_pct"], 100) if row["memory_p95_pct"] else None
        if row["slo_ok"] not in {"true", "false", ""}:
            raise ValueError("slo_ok must be true, false, or blank")
        rows.append((day, cost, cpu, mem, row["slo_ok"]))
    if not DAYS <= len(rows) <= 366:
        raise ValueError("provide 84 to 366 finalized days")
    return rows


def bounded(raw, maximum):
    x = float(raw)
    if not math.isfinite(x) or not 0 <= x <= maximum:
        raise ValueError("non-finite or out-of-range measurement")
    return x


def predict(history, model):
    last = history[-WEEK:]
    if model == "seasonal_naive":
        return list(last)
    window = history[-42:]
    drift = median(window[i] - window[i-WEEK] for i in range(WEEK, len(window)))
    levels = [median(history[-k*WEEK+i] + k*drift for k in range(1, 5))
              for i in range(WEEK)]
    return [max(0, y) for y in levels]


def evaluate(rows):
    costs = [r[1] for r in rows]
    n = len(costs)
    models = ("seasonal_naive", "robust_seasonal_drift")

    def errors(model, origins):
        return [abs(a-b) for t in origins
                for a,b in zip(costs[t:t+7], predict(costs[:t], model))]

    select = (n-42, n-35)
    calibration = (n-28, n-21)
    test = (n-14, n-7)
    model = min(models, key=lambda m: mean(errors(m, select)))
    cal_errors = sorted(errors(model, calibration))
    radius = cal_errors[math.ceil(0.90*len(cal_errors))-1]
    final_errors = errors(model, test)
    mae = mean(final_errors)
    baseline = mean(errors(models[0], test))
    coverage = mean(x <= radius for x in final_errors)
    reliable = mae <= baseline + 1e-9 and coverage >= 0.75
    telemetry = rows[-14:]
    recommendation = "hold"
    if not reliable:
        reason = "forecast_quality_gate"
    elif any(cpu is None or mem is None or slo == "" for _,_,cpu,mem,slo in telemetry):
        reason = "incomplete_telemetry"
    elif any(slo == "false" for _,_,_,_,slo in telemetry):
        reason = "slo_violation"
    elif any(cpu >= 80 or mem >= 85 for _,_,cpu,mem,_ in telemetry[-3:]):
        recommendation, reason = "investigate_scale_out", "recent_utilization_pressure"
    elif all(cpu <= 40 and mem <= 55 for _,_,cpu,mem,_ in telemetry):
        recommendation, reason = "review_downsize_in_load_test", "sustained_headroom"
    else:
        reason = "mixed_or_insufficient_headroom"
    rounded = lambda x: round(x, 2)
    forecast = predict(costs, model)
    return {"model": model, "test_days": len(final_errors), "holdout_mae_usd": rounded(mae),
            "baseline_mae_usd": rounded(baseline), "holdout_band_coverage": round(coverage, 4),
            "empirical_band_radius_usd": rounded(radius), "quality_gate_passed": reliable,
            "recommendation": recommendation, "reason": reason, "human_review_required": True,
            "forecast": [{"date": (rows[-1][0]+timedelta(days=i+1)).isoformat(),
                          "usd": rounded(y), "lower_usd": rounded(max(0,y-radius)),
                          "upper_usd": rounded(y+radius)} for i,y in enumerate(forecast)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(read_rows(args.csv)), indent=2, allow_nan=False))
    except (OSError, ValueError, csv.Error, OverflowError):
        parser.exit(2, "Invalid input: expected contiguous finalized cost and telemetry CSV.\n")


if __name__ == "__main__":
    main()
