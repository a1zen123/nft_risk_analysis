# nft_risk_analysis

Scaffold for NFT risk analysis supporting a Getgems trading bot. The intended final
outputs are a risk report for each NFT item and a risk report for the portfolio.

## Current status

Structure only. The five data engines, five models, and two report modules contain
documentation placeholders. Data collection, data cleaning, feature storage,
model fitting, scenario simulation, and report generation are not implemented.
There are no dependencies, credentials, API calls, or runnable analysis pipeline yet.

## Data engines

The three source blocks, data-quality layer, and historical feature store in the
draft architecture form the five data engines.

| Module | Planned responsibility |
| --- | --- |
| [getgems_market_history.py](nft_risk_analysis/engines/getgems_market_history.py) | Getgems listings, sales, cancellations, and unsold items. |
| [ton_blockchain_metadata.py](nft_risk_analysis/engines/ton_blockchain_metadata.py) | TON ownership, transfers, NFT traits, and fees. |
| [market_context.py](nft_risk_analysis/engines/market_context.py) | TON, BTC, ETH, and collection indices. |
| [data_quality.py](nft_risk_analysis/engines/data_quality.py) | Deduplicate and reconcile events, distinguish sales from transfers, and flag suspicious trades and stale data. |
| [historical_feature_store.py](nft_risk_analysis/engines/historical_feature_store.py) | Store information available at prediction time, including prices in TON and fiat, inventory, and trading networks. |

## Models

The joint scenario engine in the draft architecture is the fifth model.

| Module | Planned responsibility |
| --- | --- |
| [valuation.py](nft_risk_analysis/models/valuation.py) | Comparable sales, traits, rarity, and the predicted sale-price distribution. |
| [liquidity.py](nft_risk_analysis/models/liquidity.py) | Probability of selling within a horizon, time to sale, and unsold inventory. |
| [volatility.py](nft_risk_analysis/models/volatility.py) | Collection and TON return volatility; planned GARCH baseline and GARCH-LSTM challenger. |
| [systemic_risk.py](nft_risk_analysis/models/systemic_risk.py) | Changing market dependencies, tail spillovers, and stress regimes. |
| [joint_scenario.py](nft_risk_analysis/models/joint_scenario.py) | Combine price changes, sale timing, TON exposure, fees, slippage, correlated shocks, no-sale outcomes, and inventory markdowns. |

## Analysis flow

The diagram describes the intended flow; the connections are not implemented yet.

```mermaid
flowchart TD
    G["Getgems market history"] --> Q["Data quality"]
    T["TON blockchain and NFT metadata"] --> Q
    C["Market context"] --> Q
    Q --> F["Historical feature store"]
    F --> V["Valuation"]
    F --> L["Liquidity"]
    F --> W["Volatility"]
    F --> S["Systemic risk"]
    V --> J["Joint scenario model"]
    L --> J
    W --> J
    S --> J
    J --> I["Item risk report"]
    J --> P["Portfolio risk report"]
```

## Final reports

| Output module | Planned contents |
| --- | --- |
| [item_risk_report.py](nft_risk_analysis/reports/item_risk_report.py) | Item identity, reporting horizon and currency, probability of loss, VaR, expected shortfall, probability of sale, capital locked, and uncertainty. |
| [portfolio_risk_report.py](nft_risk_analysis/reports/portfolio_risk_report.py) | Portfolio probability of loss, VaR, expected shortfall, sale and liquidity outcomes, capital locked, concentration, and uncertainty using joint scenarios. |

The analysis ends at these reports. Operational controls, decision policies, and
trade execution are outside this repository's current scope.
