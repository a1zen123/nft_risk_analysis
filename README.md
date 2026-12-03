# nft_risk_analysis

Scaffold for NFT risk analysis across collections and blockchains. The intended final
outputs are a risk report for each NFT item and a risk report for the portfolio.

## Current status

Structure only. The five existing data engines, five models, and two report modules
contain documentation placeholders. The architecture also proposes a sixth data
engine for demand analysis; its module has not been created yet. Data collection, data cleaning, feature storage,
model fitting, scenario simulation, and report generation are not implemented.
There are no dependencies, credentials, API calls, or runnable analysis pipeline yet.

## Data engines

The architecture includes three source blocks, a data-quality layer, a historical
feature store, and a demand analysis engine. The demand engine derives indicators
from the feature store and supplies them to the valuation and liquidity models.
The existing Getgems and TON module names are retained as scaffold filenames.

| Module | Planned responsibility |
| --- | --- |
| [getgems_market_history.py](nft_risk_analysis/engines/getgems_market_history.py) | NFT sales, floor prices, and volume history; listings, bids, cancellations, and unsold items where available. Suggested sources: CoinMarketCap's NFT section, NFT Price Floor, and CryptoSlam. |
| [ton_blockchain_metadata.py](nft_risk_analysis/engines/ton_blockchain_metadata.py) | Blockchain, collection, and token identifiers; ownership and transfer history; collection metadata, traits, rarity, royalties, and network fees where available. |
| [market_context.py](nft_risk_analysis/engines/market_context.py) | Native and payment token prices, BTC, ETH, exchange rates to the reporting currency, NFT market/blockchain/category indices, and market-wide trading activity. |
| [data_quality.py](nft_risk_analysis/engines/data_quality.py) | Deduplicate and reconcile events, distinguish sales from transfers, and flag suspicious trades and stale data. |
| [historical_feature_store.py](nft_risk_analysis/engines/historical_feature_store.py) | Store only information available at prediction time, including prices in native and payment tokens, conversion to the reporting currency, inventory, and trading networks across blockchains. |
| `demand_analysis.py` (planned) | Active buyers, purchase momentum, valid bid depth and bid-to-ask gaps where available, listing sell-through, and buyer concentration. |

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

| Output module | Planned contents |
| --- | --- |
| [item_risk_report.py](nft_risk_analysis/reports/item_risk_report.py) | Item identity, reporting horizon and currency, probability of loss, VaR, expected shortfall, probability of sale, capital locked, and uncertainty. |
| [portfolio_risk_report.py](nft_risk_analysis/reports/portfolio_risk_report.py) | Portfolio probability of loss, VaR, expected shortfall, sale and liquidity outcomes, capital locked, concentration, and uncertainty using joint scenarios. |

The analysis ends at these reports. Operational controls, decision policies, and
trade execution are outside this repository's current scope.
