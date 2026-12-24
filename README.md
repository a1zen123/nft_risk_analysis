# nft_risk_analysis

NFT risk analysis across collections and blockchains. The intended final
outputs are a risk report for each NFT item and a risk report for the portfolio.

## Current status

D1–D4 normalize and audit provider-mapped observations. D6 computes demand features.
D5 remains a placeholder. R1 and R2 summarize joint M5 scenarios. Run the synthetic model workflow with Python 3.11+.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

[The integration example](tests/test_models.py) passes D4 records and a matching D6
snapshot into M1 and M2. Use one market provider and one cutoff per collection.
Supply full order histories with stable order IDs, individual sale prices in one
currency, and optional D2 token metadata with flat traits and percentile rarity.
M1 uses heuristic similarity and recency weights. M2 estimates incidence for new
listings, treating cancellations as competing exits and open listings as censored.

For M3 and M4 supply aligned, gap-free daily log returns through that same cutoff.
Use collection prices in payment tokens and FX rates in reporting units per token.
M3 fits GARCH and offers an experimental fixed-weight LSTM with a trained ridge
readout. M4 estimates rolling dependence, next-day downside frequencies and a stress
regime. M5 uses the latest correlation matrix and constant daily volatility.
Sale timing and comparable draws are independent across items conditional on inputs.
A stress multiplier above one increases volatility in stress regimes.
Day zero indicates unsold inventory. Only sales incur fees and slippage.
All items share scenario indices, so each portfolio loss is the sum of same-index
item losses. Synthetic tests check implementation behavior. Forecast accuracy
requires out-of-sample evaluation on market data.

## Data engines

The architecture includes three source blocks, a data-quality layer, a historical
feature store, and a demand analysis engine. The demand engine derives indicators
from the feature store and supplies them to the valuation and liquidity models.
The existing Getgems and TON module names are retained as scaffold filenames.

| Module | Responsibility |
| --- | --- |
| [getgems_market_history.py](nft_risk_analysis/engines/getgems_market_history.py) | NFT sales, floor prices, and volume history; listings, bids, cancellations, and unsold items where available. Suggested sources: CoinMarketCap's NFT section, NFT Price Floor, and CryptoSlam. |
| [ton_blockchain_metadata.py](nft_risk_analysis/engines/ton_blockchain_metadata.py) | Blockchain, collection, and token identifiers; ownership and transfer history; collection metadata, traits, rarity, royalties, and network fees where available. |
| [market_context.py](nft_risk_analysis/engines/market_context.py) | Native and payment token prices, BTC, ETH, exchange rates to the reporting currency, NFT market/blockchain/category indices, and market-wide trading activity. |
| [data_quality.py](nft_risk_analysis/engines/data_quality.py) | Deduplicate and reconcile events, distinguish sales from transfers, and flag suspicious trades and stale data. |
| [historical_feature_store.py](nft_risk_analysis/engines/historical_feature_store.py) | Store only information available at prediction time, including prices in native and payment tokens, conversion to the reporting currency, inventory, and trading networks across blockchains. |
| [demand_analysis.py](nft_risk_analysis/engines/demand_analysis.py) | Active buyers, purchase momentum, valid bid depth and bid-to-ask gaps where available, listing sell-through, and buyer concentration. |

## Models

The joint scenario engine in the draft architecture is the fifth model.

| Module | Responsibility |
| --- | --- |
| [valuation.py](nft_risk_analysis/models/valuation.py) | Comparable sales, traits, rarity, and the predicted sale-price distribution. |
| [liquidity.py](nft_risk_analysis/models/liquidity.py) | Probability of selling within a horizon, time to sale, and unsold inventory. |
| [volatility.py](nft_risk_analysis/models/volatility.py) | Collection and TON return volatility; GARCH baseline and GARCH-LSTM challenger. |
| [systemic_risk.py](nft_risk_analysis/models/systemic_risk.py) | Changing market dependencies, tail spillovers, and stress regimes. |
| [joint_scenario.py](nft_risk_analysis/models/joint_scenario.py) | Combine price changes, sale timing, TON exposure, fees, slippage, correlated shocks, no-sale outcomes, and inventory markdowns. |

## Analysis flow

The diagram describes the intended flow; the connections are not implemented yet.

```mermaid
flowchart TD
    D1["`**D1 · NFT market history**
    Sales, floor prices and volume history
    Listings, bids, cancellations and unsold items where available
    Suggested sources:
    CoinMarketCap NFT section
    NFT Price Floor
    CryptoSlam`"]
    D2["`**D2 · Blockchain and NFT metadata**
    Blockchain, collection and token identifiers
    Ownership and transfer history
    Collection metadata, traits and rarity
    Royalties and network fees where available`"]
    D3["`**D3 · Market context**
    Native and payment token prices, BTC and ETH
    Exchange rates to reporting currency
    NFT market, blockchain and category indices
    Market-wide trading activity`"]
    D4["`**D4 · Data quality and integrity**
    Deduplicate and reconcile events
    Separate sales from transfers
    Flag suspicious trades and stale data`"]
    D5["`**D5 · Historical feature store**
    Only information available at prediction time
    Prices in native and payment tokens
    Conversion to reporting currency
    Inventory and trading networks across blockchains`"]
    D6["`**D6 · Demand analysis**
    Active buyers and purchase momentum
    Valid bid depth and bid-to-ask gaps where available
    Listing sell-through and buyer concentration
    Demand indicators for valuation and liquidity`"]
    M1["`**M1 · Valuation**
    Comparable sales, traits and rarity
    Predicted sale-price distribution`"]
    M2["`**M2 · Liquidity**
    Probability of selling within a horizon
    Time to sale
    Unsold inventory`"]
    M3["`**M3 · Volatility**
    Collection and TON return series
    GARCH baseline
    GARCH-LSTM challenger`"]
    M4["`**M4 · Systemic risk**
    Changing market dependencies
    Tail spillovers
    Stress regimes`"]
    M5["`**M5 · Joint scenarios**
    Price changes, sale timing and TON exposure
    Fees, slippage and correlated shocks
    Explicit no-sale and inventory markdown scenarios`"]
    R1["`**R1 · Item risk report**
    Probability of loss, VaR and expected shortfall
    Probability of sale and capital locked
    Item-level uncertainty
    Reporting horizon and currency`"]
    R2["`**R2 · Portfolio risk report**
    Joint portfolio loss, VaR and expected shortfall
    Sale outcomes and capital locked
    Concentration and uncertainty
    Reporting horizon and currency`"]

    D1 --> D4
    D2 --> D4
    D3 --> D4
    D4 --> D5
    D5 --> D6
    D6 --> M1
    D6 --> M2
    D5 --> M1
    D5 --> M2
    D5 --> M3
    D5 --> M4
    M1 --> M5
    M2 --> M5
    M3 --> M5
    M4 --> M5
    M5 --> R1
    M5 --> R2

    classDef data fill:#eaf2ff,stroke:#7ca5e8,color:#172b4d
    classDef model fill:#f0eaff,stroke:#a58ade,color:#34264d
    classDef report fill:#fff1dc,stroke:#d9a64e,color:#503816
    class D1,D2,D3,D4,D5,D6 data
    class M1,M2,M3,M4,M5 model
    class R1,R2 report
```

## Final reports

| Output module | Contents |
| --- | --- |
| [item_risk_report.py](nft_risk_analysis/reports/item_risk_report.py) | Item identity, reporting horizon and currency, probability of loss, VaR, expected shortfall, probability of sale, capital locked, and uncertainty. |
| [portfolio_risk_report.py](nft_risk_analysis/reports/portfolio_risk_report.py) | Portfolio probability of loss, VaR, expected shortfall, sale and liquidity outcomes, capital locked, concentration, and uncertainty using joint scenarios. |

Use one M5 result for both reports so each scenario index refers to the same market path.

```python
from nft_risk_analysis.reports import item_risk_report, portfolio_risk_report

# scenarios is the dictionary returned by joint_scenarios(...)
items = [item_risk_report(scenarios, key) for key in scenarios["items"]]
portfolio = portfolio_risk_report(scenarios, portfolio_id="demo", confidence=0.95)
```

Both functions return dictionaries in the M5 reporting currency. Positive losses
mean the ending value fell below the starting mark. VaR defaults to the empirical
95th percentile. Expected shortfall averages the worst 5% of equally weighted
outcomes, using a fractional observation at the boundary when necessary.
Capital locked is the marked value of unsold inventory after markdown.
Mean sale time conditions on a sale. R2 checks aligned totals and measures
concentration as the sum of squared initial holding weights (HHI).
The 95% Wilson intervals and mean loss standard error describe Monte Carlo
sampling uncertainty given the model assumptions. A single scenario gives
an undefined standard error, represented as Python `None`.

The analysis ends at these reports. Operational controls, decision policies, and
trade execution are outside this repository's current scope.
