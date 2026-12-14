import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

matplotlib.use("Agg")

BLUE = "#257de0"
LIGHT_BLUE = "#b6d5f8"
ORANGE = "#f47230"
RED = "#dc3c3d"
GREY = "#9c9c9c"
TEXT = "#191919"
TEXT_2 = "#666666"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": "#cccccc",
    "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "axes.titlelocation": "left",
})


def equity_chart(result, prices, folder):
    strategy = (1 + result["returns"]).cumprod()
    market = (1 + prices.pct_change().loc[strategy.index]).cumprod()
    strategy_dd = strategy / strategy.cummax() - 1
    market_dd = market / market.cummax() - 1

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6), sharex=True,
                                   gridspec_kw={"height_ratios": [2.2, 1]})
    ax1.plot(market, color=GREY, linewidth=1.5)
    ax1.plot(strategy, color=BLUE, linewidth=2)
    ax1.text(market.index[-1], market.iloc[-1], f"  Buy & hold {market.iloc[-1] - 1:+.0%}",
             color=TEXT, va="center")
    ax1.text(strategy.index[-1], strategy.iloc[-1], f"  Strategy {strategy.iloc[-1] - 1:+.0%}",
             color=TEXT, va="center")
    for date in result["windows"]["test_start"]:
        ax1.axvline(date, color=GREY, linewidth=0.6, linestyle=":")
        ax2.axvline(date, color=GREY, linewidth=0.6, linestyle=":")
    ax1.axhline(1, color=TEXT_2, linewidth=0.8)
    ax1.set_title("Out-of-sample result: $1 invested (dotted lines = parameters re-chosen)")
    ax1.set_ylabel("value of $1")
    ax1.grid(axis="y", alpha=0.25)

    ax2.fill_between(market_dd.index, market_dd, 0, color=GREY, alpha=0.35, label="Buy & hold")
    ax2.plot(strategy_dd, color=BLUE, linewidth=1.5, label="Strategy")
    ax2.set_ylabel("drawdown")
    ax2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax2.legend(frameon=False, loc="lower left", ncol=2)
    ax2.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    fig.subplots_adjust(right=0.85)
    fig.savefig(f"{folder}/equity_oos.png", dpi=150)
    plt.close(fig)


def windows_chart(result, folder):
    windows = result["windows"]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    for i, row in windows.iterrows():
        y = len(windows) - i
        ax.barh(y, row["test_start"] - row["train_start"], left=row["train_start"],
                color=LIGHT_BLUE, height=0.6)
        ax.barh(y, row["test_end"] - row["test_start"], left=row["test_start"],
                color=BLUE, height=0.6)
        ax.text(row["test_end"], y, f"  MA {row['fast']}/{row['slow']}   test return {row['test_return']:+.1%}",
                va="center", color=TEXT, fontsize=10)
    legend_items = [
        Patch(color=LIGHT_BLUE, label="train: choose the best parameters"),
        Patch(color=BLUE, label="test: trade them on unseen data"),
    ]
    ax.set_yticks(range(1, len(windows) + 1))
    ax.set_yticklabels([f"window {len(windows) - k}" for k in range(len(windows))])
    ax.set_title("Walk-forward: the train window rolls forward, the test is always in the future")
    ax.legend(handles=legend_items, frameon=False, loc="lower left", ncol=2, bbox_to_anchor=(0, -0.32))
    ax.set_xlim(right=windows["test_end"].max() + (windows["test_end"].max() - windows["train_start"].min()) * 0.3)
    fig.tight_layout()
    fig.savefig(f"{folder}/walk_forward_windows.png", dpi=150)
    plt.close(fig)


def sweep_chart(result, folder):
    table = result["sweep"].pivot(index="fast", columns="slow", values="sharpe")
    colors = LinearSegmentedColormap.from_list("div", [RED, "#efefef", BLUE])
    limit = max(abs(table.values.min()), abs(table.values.max()))

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    image = ax.imshow(table.values, cmap=colors, norm=TwoSlopeNorm(0, -limit, limit))
    ax.set_xticks(range(len(table.columns)), table.columns)
    ax.set_yticks(range(len(table.index)), table.index)
    for i in range(len(table.index)):
        for j in range(len(table.columns)):
            ax.text(j, i, f"{table.values[i, j]:.2f}", ha="center", va="center", color=TEXT, fontsize=10)
    ax.set_xlabel("slow moving average (days)")
    ax.set_ylabel("fast moving average (days)")
    ax.set_title("Parameter sweep: Sharpe of every combination")
    ax.spines[:].set_visible(False)
    fig.colorbar(image, label="Sharpe ratio")
    fig.tight_layout()
    fig.savefig(f"{folder}/param_sweep.png", dpi=150)
    plt.close(fig)


def regimes_chart(regimes, folder):
    data = regimes[regimes.index != "unknown"]
    x = range(len(data))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    bars1 = ax.bar([i - 0.2 for i in x], data["strategy_sharpe"], width=0.38, color=BLUE, label="Strategy")
    bars2 = ax.bar([i + 0.2 for i in x], data["buyhold_sharpe"], width=0.38, color=ORANGE, label="Buy & hold")
    for bar in list(bars1) + list(bars2):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{bar.get_height():.2f}",
                ha="center", va="bottom", color=TEXT, fontsize=10)
    ax.set_xticks(list(x), [f"{name}\n({days} days)" for name, days in zip(data.index, data["days"])])
    ax.axhline(0, color=TEXT_2, linewidth=0.8)
    ax.set_ylabel("Sharpe ratio")
    ax.set_title("Results by market regime (out-of-sample)")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(f"{folder}/regimes.png", dpi=150)
    plt.close(fig)


def gates_chart(gate_results, folder):
    fig, ax = plt.subplots(figsize=(9, 2.9))
    ax.axis("off")
    ax.set_title("Decision gates (written before the test)")
    for i, g in enumerate(gate_results):
        y = len(gate_results) - i
        mark = "PASS" if g["passed"] else "FAIL"
        color = "#0aac23" if g["passed"] else RED
        ax.text(0.0, y, mark, color="white", fontweight="bold", va="center",
                bbox={"boxstyle": "round,pad=0.3", "facecolor": color, "edgecolor": color})
        ax.text(0.09, y, g["metric"], color=TEXT, va="center")
        ax.text(0.47, y, f"{g['value']:.3f}  {g['op']}  {g['threshold']}", color=TEXT, va="center")
        ax.text(0.65, y, g["why"], color=TEXT_2, va="center", fontsize=10)
    ax.set_ylim(0.3, len(gate_results) + 0.7)
    ax.set_xlim(0, 1.25)
    fig.tight_layout()
    fig.savefig(f"{folder}/gates.png", dpi=150)
    plt.close(fig)


def save_all(result, prices, regimes, gate_results, folder):
    equity_chart(result, prices, folder)
    windows_chart(result, folder)
    sweep_chart(result, folder)
    regimes_chart(regimes, folder)
    gates_chart(gate_results, folder)
