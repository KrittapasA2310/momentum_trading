## Momentum-Based Equity Strategies with Transaction Costs and Hurdle Logic

### Table of Contents
- [Overview](#overview)
- [Data](#data)
- [Strategies](#strategies)
  - [1. Benchmark Equal-Weight S&P 500](#1-benchmark-equal-weight-sp-500)
  - [2. Price Momentum (6-Month)](#2-price-momentum-6-month)
  - [3. Industry Momentum (6-Month)](#3-industry-momentum-6-month)
  - [4. 52-Week High Momentum](#4-52-week-high-momentum)
- [Transaction Cost and Hurdle Logic](#transaction-cost-and-hurdle-logic)
  - [Turnover-Weighted Fixed Transaction Cost](#turnover-weighted-fixed-transaction-cost)
  - [Hurdle-Based Position Selection](#hurdle-based-position-selection)
- [Backtest Configuration](#backtest-configuration)
- [Outputs](#outputs)
- [How to Run](#how-to-run)
- [Notes and Limitations](#notes-and-limitations)

---

### Overview
This project implements several **cross-sectional equity momentum strategies** on the **S&P 500 universe**, with an explicit treatment of:

- **Turnover-weighted transaction costs** (5 bps)
- **Hurdle-based trading logic** inspired by `hurdlefunction.py`
- Comparison of **gross vs. net vs. hurdle-adjusted** strategy performance

All logic is contained in `momentum_trading.py`, which reads pre-processed US equity data and constructs daily log-return series, rebalanced on a 6‑month schedule.

---

### Data
- Location: `data_us/`
- Key files:
  - `adjusted.csv` – adjusted prices (daily)
  - `univ_h.csv` – yearly S&P 500 membership (universe definition)
  - `tickers.csv` – ticker to GICS / industry mapping
- The script:
  - Converts `Date` to a `DatetimeIndex`
  - Filters the sample to **2007‑01‑01 to 2025‑12‑31**
  - Builds daily **log returns** and a **Year** column to align with the universe.

---

### Strategies

#### 1. Benchmark Equal-Weight S&P 500
- For each calendar year:
  - Take all tickers in the S&P 500 universe (`univ_h.csv`)
  - Intersect with available return columns
  - Compute **equal-weighted daily log returns**.
- Output series: `Benchmark_EW`.

#### 2. Price Momentum (6-Month)
- Uses daily log returns on individual stocks.
- Computes a **126‑day (≈6‑month) rolling sum** of log returns as the momentum signal.
- Every **6 months**:
  - Restrict to S&P 500 names for that year.
  - Rank by 6‑month signal and form:
    - **Long**: top 30% of names
    - **Short**: bottom 30% of names
  - Hold the long–short portfolio until the next rebalance.
- Output series:
  - `Price_Momentum_6M` – gross long–short log return (no TC)
  - `Price_Momentum_6M_NetTC` – net of fixed TC (turnover-weighted)
  - `Price_Momentum_6M_Hurdle` / `Price_Momentum_6M_Hurdle_NetTC` – hurdle-based selection versions.

#### 3. Industry Momentum (6-Month)
- Uses the same 6‑month log-return signal, but aggregated at the **industry level**:
  - Map each stock to an industry using `tickers.csv`.
  - Average signals by 6‑digit GICS industry code.
  - Go long industries in the **top 30%** of average momentum, short industries in the **bottom 30%**.
  - Within selected industries, hold equal‑weighted long and short baskets of stocks.
- Output series:
  - `Industry_Momentum_6M`
  - `Industry_Momentum_6M_NetTC`
  - `Industry_Momentum_6M_Hurdle` / `Industry_Momentum_6M_Hurdle_NetTC`.

#### 4. 52-Week High Momentum
- Uses **adjusted prices** instead of log returns:
  - Compute a **252‑day rolling maximum** price for each stock.
  - Define a 52‑week high signal as:  
    $ \text{signal} = \frac{\text{Price}}{\text{Rolling Max}_{252}}$
- Every 6 months:
  - Restrict to current S&P 500 universe.
  - Rank by the 52‑week high signal:
    - Long: top 30%
    - Short: bottom 30%
  - Hold the basket until next rebalance.
- Output series:
  - `High52W_Momentum`
  - `High52W_Momentum_NetTC`
  - `High52W_Momentum_Hurdle` / `High52W_Momentum_Hurdle_NetTC`.

---

### Transaction Cost and Hurdle Logic

#### Turnover-Weighted Fixed Transaction Cost
- Fixed cost parameter:
  - `TC_BPS = 5` (5 basis points per trade).
- At each rebalance for a given strategy:
  - Construct previous position vector `prev_p` and current `curr_p` with values in \{-1, 0, 1\}.
  - Compute **turnover ratio** as:
    - $ \text{turnover} = \frac{\#\text{(tickers where position changed)}}{\#\text{(tickers currently held)}} $
  - Effective cost per rebalance:
    - $ \text{TC} = \text{turnover} \times \frac{\text{TC\_BPS}}{10\,000} $
  - Subtract the TC once on the **first day of the new holding period** by shifting the log return.
- This logic is applied consistently across:
  - Price momentum
  - Industry momentum
  - 52‑week high momentum
  - Both **plain** and **hurdle-based** variants.

#### Hurdle-Based Position Selection
- Hurdle logic follows the same design as in `hurdlefunction.py`:
  - Normalize the raw signal `e_row` to `en` by:
    - $ w_0 = 0.5 \sum |e_i| $
    - $ en = e / w_0 $
  - Set hurdle level:
    - \( h = \gamma \cdot \text{std}(en) \) (with \(\gamma = 1.0\)).
  - Adjust scores based on prior positions (`prev_p`):
    - Long score `x`:
      - reduce by `h` for previously flat names
      - reduce by `2h` for previous shorts
    - Short score `y` (on `-en`):
      - symmetric logic for prior longs/flat.
  - Rank by `x` for longs and `y` for shorts, selecting the top fraction (`≈30%`).
- The hurdle affects **which names enter or exit the portfolio** and thereby reduces unnecessary trading; transaction cost is then applied on the resulting turnover, as described above.

---

### Backtest Configuration
- **Universe**: S&P 500 constituents per year from `univ_h.csv`.
- **Sample period**: 2007‑01‑01 to 2025‑12‑31.
- **Rebalance frequency**: every 6 months (`freq='6MS'`), snapped to the nearest trading day.
- **Return convention**: daily **log returns** for all strategies and benchmark.
- **Performance metrics** (via `performance_table`):
  - Annualized return
  - Annualized volatility
  - Sharpe ratio (risk‑free ≈ 0)
  - Maximum drawdown (from cumulative log returns).

---

### Outputs
- The main script builds a `result` DataFrame with columns including:
  - `Benchmark_EW`
  - `Price_Momentum_6M`, `Price_Momentum_6M_NetTC`, `Price_Momentum_6M_Hurdle_NetTC`
  - `Industry_Momentum_6M`, `Industry_Momentum_6M_NetTC`, `Industry_Momentum_6M_Hurdle_NetTC`
  - `High52W_Momentum`, `High52W_Momentum_NetTC`, `High52W_Momentum_Hurdle_NetTC`
- A performance summary table is printed for these columns.

<p align="center">
  <img src="outputs/perftable.png" width="700">
</p>


- Three sets of **cumulative growth-of‑$1 charts** are generated:
  1. **No transaction cost** (benchmark + gross strategies)
  2. **Fixed TC (turnover‑weighted)** for each strategy
  3. **Hurdle-based selection + fixed TC**

<p align="center">
<table align="center">
  <tr>
    <td><img src="outputs/cum_A_no_tc.png" width="450"></td>
    <td><img src="outputs/cum_B_fixed_tc.png" width="450"></td>
    <td><img src="outputs/cum_C_hurdle_fixed_tc.png" width="450"></td>
  </tr>
</table>
</p>

---

### How to Run

1. **Install dependencies** (from a terminal / Cursor terminal):
   ```bash
   python -m pip install pandas numpy matplotlib statsmodels yfinance
   ```

2. **Check that the data directory exists**:
   - Ensure `data_us/` sits in the same folder as `momentum_trading.py`.
   - Confirm it contains at least:
     - `adjusted.csv`
     - `univ_h.csv`
     - `tickers.csv`

3. **Run the backtest**:
   ```bash
   python momentum_trading.py
   ```

4. **View results**:
   - Inspect printed performance table in the terminal.
   - Examine the three cumulative return plots (gross, net TC, hurdle+TC).

---

### Notes and Limitations
- The backtest assumes **dollar‑neutral long–short** construction for momentum legs.
- Transaction cost modeling uses a **simplified fixed 5 bps rate** and turnover measured only at rebalance dates.
- Hurdle logic is based on cross‑sectional normalization and may be sensitive to:
  - Signal dispersion
  - Universe size and survivorship.
- Results are purely **historical simulations** and may not generalize out of sample or account for real‑world frictions such as:
  - Shorting constraints
  - Borrow costs
  - Market impact and liquidity limits.

