from __future__ import annotations

from pathlib import Path
import sys

import backtrader as bt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzers.metrics import add_standard_analyzers, extract_metrics, print_metrics
from src.strategies.multi_data_multi_timeframe_strategy import MultiDataMultiTimeframeStrategy
from src.utils.backtest_utils import configure_broker, make_csv_datafeed
from src.utils.sizers import FractionalSizer


def main(plot: bool = False):
    a_path = ROOT / 'data' / 'asset_a.csv'
    b_path = ROOT / 'data' / 'asset_b.csv'

    if not a_path.exists() or not b_path.exists():
        raise FileNotFoundError('Missing data files. Run scripts/generate_sample_data.py first.')

    cerebro = bt.Cerebro(stdstats=True)

    data_a_daily = make_csv_datafeed(a_path, name='asset_a')
    data_b_daily = make_csv_datafeed(b_path, name='asset_b')

    cerebro.adddata(data_a_daily, name='asset_a')
    cerebro.resampledata(data_a_daily, timeframe=bt.TimeFrame.Weeks, compression=1, name='asset_a_weekly')
    cerebro.adddata(data_b_daily, name='asset_b')

    configure_broker(cerebro, cash=150_000, commission=0.0015, slippage_perc=0.0008)
    cerebro.addsizer(FractionalSizer, percents=0.15)

    cerebro.addstrategy(MultiDataMultiTimeframeStrategy, printlog=True)
    add_standard_analyzers(cerebro)

    initial_cash = cerebro.broker.getvalue()
    print(f'Initial Value: {initial_cash:,.2f}')

    results = cerebro.run(maxcpus=1)
    strat = results[0]

    metrics = extract_metrics(strat, initial_cash)
    print_metrics('Multi-Data + Multi-Timeframe Backtest', metrics)

    if plot:
        cerebro.plot(style='candlestick')


if __name__ == '__main__':
    main(plot=False)
