from __future__ import annotations

from pathlib import Path
import sys
from statistics import mean

import backtrader as bt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzers.metrics import add_standard_analyzers, extract_metrics
from src.strategies.crossover_strategy import CrossoverStrategy
from src.utils.backtest_utils import configure_broker, make_csv_datafeed
from src.utils.sizers import FractionalSizer


def optimize_on_window(data_path: Path, train_start, train_end):
    best = None
    best_val = float('-inf')

    for fast in range(5, 21, 5):
        for slow in range(20, 61, 10):
            if fast >= slow:
                continue

            cerebro = bt.Cerebro(stdstats=False)
            data = make_csv_datafeed(data_path, fromdate=train_start, todate=train_end, name='asset_a')
            cerebro.adddata(data)

            configure_broker(cerebro, cash=100_000, commission=0.001, slippage_perc=0.0005)
            cerebro.addsizer(FractionalSizer, percents=0.2)
            cerebro.addstrategy(
                CrossoverStrategy,
                fast_period=fast,
                slow_period=slow,
                printlog=False,
            )

            result = cerebro.run(maxcpus=1)[0]
            val = result.broker.getvalue()
            if val > best_val:
                best_val = val
                best = (fast, slow)

    return best


def test_on_window(data_path: Path, test_start, test_end, fast, slow):
    cerebro = bt.Cerebro(stdstats=False)
    data = make_csv_datafeed(data_path, fromdate=test_start, todate=test_end, name='asset_a')
    cerebro.adddata(data)

    configure_broker(cerebro, cash=100_000, commission=0.001, slippage_perc=0.0005)
    cerebro.addsizer(FractionalSizer, percents=0.2)
    cerebro.addstrategy(CrossoverStrategy, fast_period=fast, slow_period=slow, printlog=False)

    add_standard_analyzers(cerebro)
    initial_cash = cerebro.broker.getvalue()

    res = cerebro.run(maxcpus=1)[0]
    metrics = extract_metrics(res, initial_cash)
    return metrics


def main():
    out_dir = ROOT / 'outputs'
    out_dir.mkdir(parents=True, exist_ok=True)

    data_path = ROOT / 'data' / 'asset_a.csv'
    if not data_path.exists():
        raise FileNotFoundError(f'Missing data: {data_path}. Run scripts/generate_sample_data.py first.')

    windows = [
        ('2018-01-01', '2020-12-31', '2021-01-01', '2021-12-31'),
        ('2019-01-01', '2021-12-31', '2022-01-01', '2022-12-31'),
        ('2020-01-01', '2022-12-31', '2023-01-01', '2023-12-31'),
        ('2021-01-01', '2023-12-31', '2024-01-01', '2024-12-31'),
        ('2022-01-01', '2024-12-31', '2025-01-01', '2025-12-31'),
    ]

    rows = []

    for train_start, train_end, test_start, test_end in windows:
        best = optimize_on_window(
            data_path,
            train_start=pd.to_datetime(train_start),
            train_end=pd.to_datetime(train_end),
        )
        if not best:
            continue

        fast, slow = best

        metrics = test_on_window(
            data_path,
            test_start=pd.to_datetime(test_start),
            test_end=pd.to_datetime(test_end),
            fast=fast,
            slow=slow,
        )

        rows.append(
            {
                'train_start': train_start,
                'train_end': train_end,
                'test_start': test_start,
                'test_end': test_end,
                'best_fast': fast,
                'best_slow': slow,
                'test_return_pct': round(metrics.total_return_pct, 2),
                'test_max_dd_pct': None if metrics.max_drawdown_pct is None else round(metrics.max_drawdown_pct, 2),
                'test_sharpe': None if metrics.sharpe is None else round(metrics.sharpe, 3),
                'test_win_rate_pct': None if metrics.win_rate_pct is None else round(metrics.win_rate_pct, 2),
                'test_final_value': round(metrics.final_value, 2),
            }
        )

    df = pd.DataFrame(rows)
    out_path = out_dir / 'walk_forward_results.csv'
    df.to_csv(out_path, index=False)

    print('\nWalk-forward results:')
    print(df.to_string(index=False))

    if not df.empty:
        avg_ret = mean(df['test_return_pct'])
        print(f'\nAverage OOS Return (%): {avg_ret:.2f}')
    print(f'Saved walk-forward result: {out_path}')


if __name__ == '__main__':
    main()
