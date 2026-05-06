from __future__ import annotations

from pathlib import Path
import sys

import backtrader as bt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.strategies.crossover_strategy import CrossoverStrategy
from src.utils.backtest_utils import configure_broker, make_csv_datafeed
from src.utils.sizers import FractionalSizer


def run_single_param_backtest(data_path: Path, fast_period: int, slow_period: int) -> float:
    cerebro = bt.Cerebro(stdstats=False)
    data = make_csv_datafeed(data_path, name='asset_a')
    cerebro.adddata(data)

    configure_broker(cerebro, cash=100_000, commission=0.001, slippage_perc=0.0005)
    cerebro.addsizer(FractionalSizer, percents=0.2)
    cerebro.addstrategy(
        CrossoverStrategy,
        fast_period=fast_period,
        slow_period=slow_period,
        printlog=False,
    )

    result = cerebro.run(maxcpus=1)[0]
    return result.broker.getvalue()


def main():
    out_dir = ROOT / 'outputs'
    out_dir.mkdir(parents=True, exist_ok=True)

    data_path = ROOT / 'data' / 'asset_a.csv'
    if not data_path.exists():
        raise FileNotFoundError(f'Missing data: {data_path}. Run scripts/generate_sample_data.py first.')

    rows = []
    for fast in range(5, 21, 5):
        for slow in range(20, 61, 10):
            if fast >= slow:
                continue

            final_value = run_single_param_backtest(data_path, fast, slow)
            total_return_pct = (final_value / 100_000 - 1) * 100

            rows.append(
                {
                    'fast_period': fast,
                    'slow_period': slow,
                    'final_value': round(final_value, 2),
                    'total_return_pct': round(total_return_pct, 2),
                }
            )

    df = pd.DataFrame(rows).sort_values('total_return_pct', ascending=False)
    out_path = out_dir / 'optimization_results.csv'
    df.to_csv(out_path, index=False)

    print('\nTop 10 parameter sets by return:')
    print(df.head(10).to_string(index=False))
    print(f'\nSaved optimization result: {out_path}')


if __name__ == '__main__':
    main()
