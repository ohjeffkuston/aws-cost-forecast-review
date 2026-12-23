from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from forecast import evaluate, predict, read_rows

SAMPLE = Path("examples/workload.csv")


class ForecastTest(unittest.TestCase):
    def setUp(self):
        self.rows = read_rows(SAMPLE)

    def test_model_outperforms_baseline_on_fixture(self):
        report = evaluate(self.rows)
        self.assertEqual(report["model"], "robust_seasonal_drift")
        self.assertLess(report["holdout_mae_usd"], report["baseline_mae_usd"])
        self.assertEqual(len(report["forecast"]), 7)
        self.assertEqual(report["recommendation"], "review_downsize_in_load_test")

    def test_baseline_uses_only_previous_week(self):
        self.assertEqual(predict(list(range(42)), "seasonal_naive"), list(range(35,42)))

    def test_missing_telemetry_holds(self):
        day, cost, _, mem, slo = self.rows[-1]
        self.rows[-1] = (day,cost,None,mem,slo)
        self.assertEqual(evaluate(self.rows)["reason"], "incomplete_telemetry")

    def test_slo_violation_holds(self):
        self.rows[-1] = (*self.rows[-1][:-1], "false")
        self.assertEqual(evaluate(self.rows)["reason"], "slo_violation")

    def test_pressure_requires_review(self):
        day,cost,_,mem,slo = self.rows[-1]
        self.rows[-1] = (day,cost,95,mem,slo)
        self.assertEqual(evaluate(self.rows)["recommendation"], "investigate_scale_out")

    def test_holdout_shift_does_not_reselect_model_or_radius(self):
        baseline = evaluate(self.rows)
        self.rows[-14:] = [(d,c+500,cpu,mem,slo) for d,c,cpu,mem,slo in self.rows[-14:]]
        result = evaluate(self.rows)
        self.assertEqual(result["model"], baseline["model"])
        self.assertEqual(result["empirical_band_radius_usd"], baseline["empirical_band_radius_usd"])
        self.assertEqual(result["reason"], "forecast_quality_gate")

    def test_invalid_or_incomplete_csv_fails_closed(self):
        raw = SAMPLE.read_text()
        lines = raw.splitlines()
        for bad in (raw.replace("95.00","nan",1), "\n".join(lines[:8]),
                    "\n".join(lines[:3]+lines[4:]), raw.replace(",true",",unknown",1)):
            with self.subTest(), tempfile.NamedTemporaryFile() as file:
                file.write(bad.encode())
                file.flush()
                run = subprocess.run([sys.executable,"forecast.py",file.name],capture_output=True)
                self.assertEqual(run.returncode,2)
                self.assertEqual(run.stdout,b"")
