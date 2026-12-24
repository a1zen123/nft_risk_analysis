"""Report regressions for discrete losses, liquidity and aligned scenarios."""

import json
import unittest

from nft_risk_analysis.reports.item_risk_report import item_risk_report
from nft_risk_analysis.reports.portfolio_risk_report import portfolio_risk_report


def fixture():
    return {
        "as_of": "2026-01-01T00:00:00Z", "currency": "USD", "horizon_days": 5,
        "items": {
            "a": {"loss": [10, 4, 0, -2], "sale_day": [0, 0, 2, 4],
                  "inventory": [0, 6, 0, 0], "cash": [0, 0, 10, 12]},
            "b": {"loss": [-10, -4, 0, 2], "sale_day": [1, 2, 0, 0],
                  "inventory": [0, 0, 30, 28], "cash": [40, 34, 0, 0]},
        },
        "portfolio": {"initial_value": 40, "ending_value": [40] * 4,
                      "inventory": [0, 6, 30, 28], "loss": [0] * 4},
    }


class ItemReport(unittest.TestCase):
    def test_fractional_tail_and_sales(self):
        report = item_risk_report(fixture(), "a", confidence=0.625)
        self.assertEqual(report["var"], 4)
        self.assertEqual(report["expected_shortfall"], 8)
        self.assertEqual(report["probability_of_loss"], 0.5)
        self.assertEqual(report["mean_days_if_sold"], 3)
        self.assertEqual(report["mean_capital_locked"], 1.5)
        self.assertEqual(report["initial_value"], 10)
        json.dumps(report, allow_nan=False)

    def test_single_unsold_scenario(self):
        data = fixture()
        data["items"]["a"] = {key: values[:1] for key, values in data["items"]["a"].items()}
        report = item_risk_report(data, "a")
        self.assertIsNone(report["mean_days_if_sold"])
        self.assertIsNone(report["mean_loss_se"])
        self.assertEqual(report["expected_shortfall"], 10)
        self.assertGreater(report["sale_probability_interval_95"][1], 0)

    def test_integral_boundary_and_invalid_inputs(self):
        report = item_risk_report(fixture(), "a", confidence=0.75)
        self.assertEqual((report["var"], report["expected_shortfall"]), (4, 10))
        with self.assertRaises(ValueError):
            item_risk_report(fixture(), "a", confidence=1)
        data = fixture()
        data["items"]["a"]["sale_day"][0] = 9
        with self.assertRaises(ValueError):
            item_risk_report(data, "a")


class PortfolioReport(unittest.TestCase):
    def test_offsetting_paths_and_weights(self):
        report = portfolio_risk_report(fixture(), portfolio_id="demo")
        self.assertEqual(report["var"], 0)
        self.assertEqual(report["expected_shortfall"], 0)
        self.assertEqual(report["initial_weights"], {"a": 0.25, "b": 0.75})
        self.assertEqual(report["holding_hhi"], 0.625)
        self.assertEqual(report["probability_all_sold"], 0)
        self.assertEqual(report["probability_none_sold"], 0)
        self.assertEqual(report["mean_items_sold"], 1)
        self.assertEqual(report["capital_locked_p95"], 30)
        json.dumps(report, allow_nan=False)

    def test_reject_unaligned_paths(self):
        data = fixture()
        for values in data["items"]["b"].values():
            values.reverse()
        with self.assertRaises(ValueError):
            portfolio_risk_report(data)

    def test_reject_missing_and_nonfinite_observations(self):
        for loss in ([1], [float("nan")] * 4):
            data = fixture()
            data["portfolio"]["loss"] = loss
            with self.assertRaises(ValueError):
                portfolio_risk_report(data)
