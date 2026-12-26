# Trading Strategy Optimiser

A lightweight framework for **back-testing** and **walk-forward optimisation** of algorithmic trading strategies.

Define your strategy with a simple `on_tick` callback. The optimiser then finds parameters on successive in-sample windows and evaluates them out-of-sample, helping reduce overfitting.

## Features

- Walk-forward optimisation using SciPy’s Differential Evolution
- Fast backtesting engine powered by Sparse Tables (O(1) range max/min)
- Custom indicators support (SMA included)
- Flexible trade model with stop-loss / take-profit
- Equity curve plotting
- Candle data visualisation with Plotly
- Ready-to-use data downloader (Dukascopy)

## Project Structure

```
├── candle_data.py      # Core data structure + fast strategy runner
├── optimiser.py        # Walk-forward optimisation loop
├── trade.py            # Trade class
├── indicators.py       # Technical indicators
├── sparse_table.py     # Sparse Table for range queries
├── plot_equity.py      # Equity curve visualisation
├── download.py         # Example data downloader
├── template.ipynb      # Starter notebook
└── README.md
```

## Installation

```bash
git clone https://github.com/anuragskadam/trading-strategy-optimiser.git
cd trading-strategy-optimiser

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install numpy pandas scipy matplotlib plotly dukascopy-python
```

## How it Works

The optimiser performs rolling walk-forward analysis:

1. Optimise parameters on an **in-sample** window
2. Apply the best parameters on the following **out-of-sample** window
3. Advance the window and repeat

This gives a more realistic estimate of strategy performance on unseen data.

## Core Components

- **CandleData**: Loads OHLCV data and runs strategies extremely fast using Sparse Tables for stop-loss / take-profit hits.
- **Trade**: Simple long/short trade object with stop-loss and target.
- **SparseTable**: O(1) range minimum / maximum queries.

## Notes

- CSV files are ignored by git.
- Use `run_strategy.ipynb` to get started.

## Disclaimer

This project is provided for educational and research purposes only. It is not financial advice or a recommendation to buy or sell any financial instrument.

Trading involves substantial risk, and past performance does not guarantee future results. Backtesting and optimisation results may not reflect real-world trading conditions.

Use this software at your own risk. The author makes no guarantees regarding its accuracy, reliability, or suitability for any particular purpose and is not responsible for any losses or damages arising from its use, to the extent permitted by law.

## License

This project is licensed under the MIT License.
