from __future__ import annotations

from pathlib import Path
import sys

import backtrader as bt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzers.metrics import add_standard_analyzers, extract_metrics, print_metrics
from src.portfolio.construction import PortfolioConstraints, prepare_factor_scores
from src.strategies.factor_target_weight_strategy import FactorTargetWeightStrategy
from src.utils.backtest_utils import configure_broker, make_csv_datafeed


def main():
    data_dir = ROOT / 'data'
    out_dir = ROOT / 'outputs'
    out_dir.mkdir(parents=True, exist_ok=True)

    factor_path = data_dir / 'factor_exposure.csv'
    if not factor_path.exists():
        raise FileNotFoundError('Missing factor file. Run scripts/generate_factor_data.py first.')

    symbols = [f'asset_{i:02d}' for i in range(1, 31)]
    for sym in symbols:
        if not (data_dir / f'{sym}.csv').exists():
            raise FileNotFoundError(f'Missing {sym}.csv. Run scripts/generate_sample_data.py first.')

    factor_raw = pd.read_csv(factor_path)
    factor_scored = prepare_factor_scores(factor_raw)

    scored_out = out_dir / 'factor_scored_preview.csv'
    factor_scored[['date', 'symbol', 'industry', 'score']].to_csv(scored_out, index=False)

    cerebro = bt.Cerebro(stdstats=False)

    for sym in symbols:
        data = make_csv_datafeed(data_dir / f'{sym}.csv', name=sym)
        cerebro.adddata(data, name=sym)

    configure_broker(cerebro, cash=1_000_000, commission=0.001, slippage_perc=0.0005)

    constraints = PortfolioConstraints(
        gross_exposure=1.0,
        max_weight_per_asset=0.08,
        max_turnover=0.30,
        adv_limit=0.10,
        industry_cap=0.35,
        long_only=True,
    )

    cerebro.addstrategy(
        FactorTargetWeightStrategy,
        factor_df=factor_scored[['date', 'symbol', 'industry', 'score']],
        rebalance_freq=5,
        constraints=constraints,
        printlog=True,
    )
    add_standard_analyzers(cerebro)

    initial_cash = cerebro.broker.getvalue()
    print(f'Initial Value: {initial_cash:,.2f}')

    strat = cerebro.run(maxcpus=1)[0]
    metrics = extract_metrics(strat, initial_cash)
    print_metrics('Long-Only Factor Target-Weight Portfolio (30 Assets)', metrics)


if __name__ == '__main__':
    main()
