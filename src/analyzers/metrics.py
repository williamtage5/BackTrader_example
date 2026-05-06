from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import backtrader as bt


@dataclass
class BacktestMetrics:
    final_value: float
    total_return_pct: float
    max_drawdown_pct: float | None
    sharpe: float | None
    total_trades: int | None
    win_rate_pct: float | None


def add_standard_analyzers(cerebro: bt.Cerebro):
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe', timeframe=bt.TimeFrame.Days, annualize=True)
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')


def _safe_get(dct: dict[str, Any], *keys, default=None):
    cur = dct
    for key in keys:
        if key not in cur:
            return default
        cur = cur[key]
    return cur


def extract_metrics(strategy, initial_cash: float) -> BacktestMetrics:
    final_value = strategy.broker.getvalue()
    total_return_pct = (final_value / initial_cash - 1) * 100

    dd = strategy.analyzers.drawdown.get_analysis()
    max_dd = _safe_get(dd, 'max', 'drawdown', default=None)

    sharpe_res = strategy.analyzers.sharpe.get_analysis()
    sharpe = sharpe_res.get('sharperatio')

    trades = strategy.analyzers.trades.get_analysis()
    total_trades = _safe_get(trades, 'total', 'closed', default=0)
    won = _safe_get(trades, 'won', 'total', default=0)
    win_rate_pct = (won / total_trades * 100) if total_trades else None

    return BacktestMetrics(
        final_value=final_value,
        total_return_pct=total_return_pct,
        max_drawdown_pct=max_dd,
        sharpe=sharpe,
        total_trades=total_trades,
        win_rate_pct=win_rate_pct,
    )


def print_metrics(title: str, metrics: BacktestMetrics):
    print(f'\n=== {title} ===')
    print(f'Final Value      : {metrics.final_value:,.2f}')
    print(f'Total Return (%) : {metrics.total_return_pct:,.2f}')
    print(
        'Max Drawdown (%) : '
        + ('N/A' if metrics.max_drawdown_pct is None else f'{metrics.max_drawdown_pct:,.2f}')
    )
    print('Sharpe Ratio     : ' + ('N/A' if metrics.sharpe is None else f'{metrics.sharpe:,.3f}'))
    print('Closed Trades    : ' + ('N/A' if metrics.total_trades is None else str(metrics.total_trades)))
    print('Win Rate (%)     : ' + ('N/A' if metrics.win_rate_pct is None else f'{metrics.win_rate_pct:,.2f}'))
