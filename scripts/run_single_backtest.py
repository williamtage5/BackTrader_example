from __future__ import annotations

from pathlib import Path
import sys

import backtrader as bt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzers.metrics import add_standard_analyzers, extract_metrics, print_metrics
from src.strategies.crossover_strategy import CrossoverStrategy
from src.utils.backtest_utils import configure_broker, make_csv_datafeed
from src.utils.sizers import FractionalSizer


def main(plot: bool = False):
    data_path = ROOT / 'data' / 'asset_a.csv'

    if not data_path.exists():
        raise FileNotFoundError(f'Missing data: {data_path}. Run scripts/generate_sample_data.py first.')

    cerebro = bt.Cerebro(stdstats=True)
    data = make_csv_datafeed(data_path, name='asset_a')
    cerebro.adddata(data)

    configure_broker(cerebro, cash=100_000, commission=0.001, slippage_perc=0.0005)
    cerebro.addsizer(FractionalSizer, percents=0.2)

    cerebro.addstrategy(CrossoverStrategy, fast_period=10, slow_period=30, printlog=True)
    add_standard_analyzers(cerebro)

    initial_cash = cerebro.broker.getvalue()
    print(f'Initial Value: {initial_cash:,.2f}')

    results = cerebro.run(maxcpus=1)
    strat = results[0]

    metrics = extract_metrics(strat, initial_cash)
    print_metrics('Single Asset Daily Backtest', metrics)

    if plot:
        cerebro.plot(style='candlestick')


if __name__ == '__main__':
    main(plot=False)
