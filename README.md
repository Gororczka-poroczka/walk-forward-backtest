# 📈 Walk-Forward Backtester with Decision Gates

![tests](https://github.com/Gororczka-poroczka/walk-forward-backtest/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![matplotlib](https://img.shields.io/badge/matplotlib-charts-11557c)

> Most backtests lie. They choose the parameters that worked best on the whole history
> and then show how well those parameters worked **on the same history**.
> This project tests a strategy the way it would really be traded: **only on data it has not seen yet**.

---

## 🎯 Result in one picture

![Out-of-sample equity](results/equity_oos.png)

<table>
<tr>
<td align="center"><b>+41%</b><br>strategy (out-of-sample)</td>
<td align="center"><b>+230%</b><br>buy & hold, same period</td>
<td align="center"><b>4 / 6</b><br>test windows positive</td>
<td align="center"><b>❌ REJECT</b><br>decision gates</td>
</tr>
</table>

The strategy made money on unseen data, and a normal backtest would stop here and call it a success.
The rules written **before** the test say: **do not trade it**. The sections below explain why.

---

## ⚙️ How it works

```mermaid
flowchart LR
    A[📄 Prices<br>CSV / Yahoo / generated] --> B[Train window<br>2 years]
    B --> C[Try 16 parameter pairs<br>pick best Sharpe]
    C --> D[Test window<br>next 6 months<br>unseen data]
    D --> E[Save test result]
    E -->|move 6 months forward| B
    E --> F[Join all test periods<br>= honest equity curve]
    F --> G{Decision gates<br>from gates.json}
    G -->|all pass| H[✅ Paper trading]
    G -->|any fail| I[❌ Reject]
```

### Walk-forward windows

![Walk-forward windows](results/walk_forward_windows.png)

Each window chooses the best moving-average pair **only from the light-blue train period**,
then trades it in the dark-blue test period. The test is always in the future,
so the result cannot be "fitted" to the data.

The strategy itself is intentionally simple (fast MA above slow MA → buy, otherwise cash),
because the point of the project is **how to test**, not the signal.

---

## 🚦 Decision gates

![Decision gates](results/gates.png)

The rules are in [`gates.json`](gates.json) and were written **before** running the test.
This stops the classic mistake: looking at the results first and then choosing a bar the strategy can pass.

---

## 🔬 Why it was rejected

### 1. It loses most of the upside

In the chart at the top, buy & hold made +230% and the strategy only +41%, with a **similar maximum drawdown**
(−35% vs −36%). The strategy spends a lot of time in cash and misses the rallies.

### 2. It depends on the market regime

![Results by market regime](results/regimes.png)

| Regime | What happens |
|---|---|
| 🐻 **Bear** | The strategy stays in cash (Sharpe 0). That protects money, but here the market rebounded. |
| 🐂 **Bull** | It earns, but less than buy & hold because it enters late. |
| ↔️ **Sideways** | The averages cross back and forth, it pays costs and misses rebounds. |

### 3. No stable parameters

![Parameter sweep](results/param_sweep.png)

A good strategy shows a **wide blue area**: many parameter pairs that all work.
Here most of the map is red or close to zero, so tuning more would just be overfitting.

### 💡 What I learned

- **Window 1:** even the best train parameters had a negative Sharpe. A better rule is
  *"if nothing works on train, stay in cash"*.
- This rule is a **downside-protection filter**, not a standalone strategy.

---

## 🛡️ Protection against false results

| Risk | How it is handled | Test |
|---|---|---|
| 👀 Look-ahead bias | Signal on close of day *t*, trade on day *t+1* | `test_no_lookahead` changes future prices and checks that past positions stay the same |
| 🔀 Train/test leakage | Test always starts after train ends, test periods never overlap | `test_test_periods_do_not_overlap` |
| 💸 Ignoring costs | 10 bps charged on every buy and sell | `test_costs` |
| 🔮 Regime label uses the future | Past 90-day return, shifted by one day | `test_regime_uses_only_past` |
| 🥅 Moving the goalposts | Rules in a file, written before the test | |

---

## 🚀 Run it

```bash
pip install -r requirements.txt
python main.py                         # generated prices (works offline, same result every time)
python main.py --ticker ETH-USD        # real data from Yahoo Finance
python main.py --csv prices.csv        # any CSV with Date, Close
python main.py --ticker SPY --days-per-year 252 --train 504 --test 126
python -m pytest -q                    # 7 tests
```

All charts and tables are saved to `results/`.

<details>
<summary><b>Console output example</b></summary>

```
Train 730 days, test 182 days, 6 windows, costs 10 bps

Out-of-sample result vs buy & hold (same period):
                strategy  buy & hold
total_return       0.406       2.300
sharpe             0.487       1.050
max_drawdown      -0.353      -0.363
time_in_market     0.636

Windows (parameters chosen on train, tested on the next unseen period):
test_start  fast  slow  train_sharpe  test_sharpe  test_return  buyhold_return
2022-07-19    30   100        -0.534       -1.274       -0.117          -0.250
2023-01-17     5   100        -0.547        1.219        0.211           0.346
2023-07-18     5    50         0.304        0.398        0.039           0.218
2024-01-16     5   200         0.762        1.239        0.233           0.405
2024-07-16     5   200         0.981        0.179       -0.021           0.393
2025-01-14     5    50         0.997        0.435        0.049           0.372

VERDICT: REJECT, do not trade this
```
</details>

## 📁 Files

```
data.py           load prices from CSV / Yahoo, or generate them
strategy.py       positions, returns after costs, Sharpe, drawdown
walk_forward.py   train -> test loop, parameter sweep, market regimes
charts.py         all charts in results/
main.py           command line, decision gates, report
gates.json        pass/fail rules, written before running the test
tests/            pytest tests
```

**Stack:** Python · pandas · NumPy · matplotlib · pytest
