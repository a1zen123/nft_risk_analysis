"""Synthetic integration checks for the D4/D6 to M1–M5 workflow."""

import unittest
from itertools import chain

import numpy as np

from nft_risk_analysis.engines.data_quality import data_quality
from nft_risk_analysis.engines.demand_analysis import demand_analysis
from nft_risk_analysis.engines.getgems_market_history import market_history
from nft_risk_analysis.engines.ton_blockchain_metadata import blockchain_metadata
from nft_risk_analysis.models.valuation import valuation
from nft_risk_analysis.models.liquidity import liquidity
from nft_risk_analysis.models.volatility import volatility, garch_lstm, log_returns
from nft_risk_analysis.models.systemic_risk import systemic_risk
from nft_risk_analysis.models.joint_scenario import joint_scenarios
from nft_risk_analysis.reports.item_risk_report import item_risk_report
from nft_risk_analysis.reports.portfolio_risk_report import portfolio_risk_report


class ModelFlow(unittest.TestCase):
    def setUp(self):
        market = dict(chain="ton", collection="demo", source="fixture")
        cutoff = "2026-03-01T00:00:00Z"

        def event(kind, token, day, price):
            time = f"2026-01-{day:02d}T00:00:00Z"
            return dict(market, kind=kind, token_id=token, source_id=f"{kind}-{token}",
                        observed_at=time, available_at=time, amount=str(price), currency="TON",
                        details={"order_id": token, "buyer": token, "traits": {"color": token}})

        rows = [event("listing", token, 1, 10) for token in ("a", "b", "c", "d")]
        rows += [event("sale", "a", 3, 10), event("sale", "b", 5, 20),
                 event("cancellation", "c", 2, 0)]
        late = event("sale", "d", 3, 999)
        late["available_at"] = "2026-04-01T00:00:00Z"
        metadata = [event("token_metadata", token, 1, 0) for token in ("a", "b")]
        audit = data_quality(chain(market_history(rows + [late, rows[4]]),
                                   blockchain_metadata(metadata)), as_of=cutoff)
        records = audit["records"]
        demand = demand_analysis(records, **market, as_of=cutoff, window_days=60)
        self.value = valuation(records, demand, token_id="a", currency="TON",
                               metadata_source="fixture")
        self.liquidity = liquidity(records, demand, horizon_days=10)
        self.returns = {"collection": np.sin(np.arange(100)) * 0.02,
                        "TON/USD": np.cos(np.arange(100)) * 0.01}

    def test_comparables_and_competing_exits(self):
        self.assertEqual(self.value["prices"], [10, 20])
        self.assertEqual(self.value["median"], 10)
        self.assertEqual(self.liquidity["open_inventory"], 1)
        self.assertAlmostEqual(self.liquidity["sale_probability"], 0.5)
        self.assertAlmostEqual(self.liquidity["mean_days_if_sold"], 3)

    def test_forecasts(self):
        np.testing.assert_allclose(log_returns([1, 2, 4]), [np.log(2)] * 2)
        forecast = garch_lstm(self.returns["collection"])
        self.assertGreater(forecast["daily_sigma"], 0)
        self.assertLess(forecast["alpha"] + forecast["beta"], 1)
        risk = systemic_risk(self.returns)
        self.assertEqual(len(risk["rolling_correlations"]), 71)
        self.assertIn("TON/USD", risk["spillovers"]["collection"]["next_day_probability"])

    def test_joint_paths_and_cash(self):
        sigmas = {key: volatility(x) for key, x in self.returns.items()}
        risk = systemic_risk(self.returns)
        holding = dict(id="a", valuation=self.value, liquidity=self.liquidity,
                       initial_value=50, collection_factor="collection",
                       fx_factor="TON/USD", fx_spot=5, markdown=0.2, fee=0.01)
        other = dict(holding, id="b", valuation=dict(self.value, token_id="b"))
        result = joint_scenarios([holding, other], sigmas, risk,
                                 reporting_currency="USD", simulations=100, seed=10)
        first, second = result["items"].values()
        np.testing.assert_allclose(result["portfolio"]["loss"],
                                   np.add(first["loss"], second["loss"]))
        self.assertIn(0, first["sale_day"])
        self.assertIn(2, first["sale_day"])
        for day, cash, inventory in zip(first["sale_day"], first["cash"], first["inventory"]):
            self.assertEqual(day == 0, cash == 0)
            self.assertEqual(day > 0, inventory == 0)

    def test_deterministic_sale_and_unsold_mark(self):
        risk = systemic_risk(self.returns)
        sigmas = {name: {"daily_sigma": 0} for name in self.returns}
        value = dict(self.value, prices=[10], weights=[1])
        sold = dict(self.liquidity, sale_mass={2: 1}, no_sale_probability=0, sale_probability=1)
        unsold = dict(self.liquidity, sale_mass={}, no_sale_probability=1, sale_probability=0)
        item = dict(id="a", valuation=value, liquidity=sold, initial_value=50,
                    collection_factor="collection", fx_factor="TON/USD", fx_spot=5,
                    markdown=0.2, fee=0.1, slippage=0.1)
        other = dict(item, id="b", valuation=dict(value, token_id="b"), liquidity=unsold)
        result = joint_scenarios([item, other], sigmas, risk,
                                 reporting_currency="USD", simulations=1, seed=1)
        self.assertAlmostEqual(result["portfolio"]["loss"][0], 19.5)
        self.assertAlmostEqual(result["portfolio"]["inventory"][0], 40)
        report = portfolio_risk_report(result)
        self.assertAlmostEqual(report["expected_shortfall"], 19.5)
        self.assertAlmostEqual(report["mean_capital_locked"], 40)
        self.assertEqual(item_risk_report(result, "a")["token_id"], "a")
        self.assertEqual(item_risk_report(result, "b")["probability_of_sale"], 0)
