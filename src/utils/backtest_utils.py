from __future__ import annotations

from pathlib import Path

import backtrader as bt


def make_csv_datafeed(csv_path: Path, fromdate=None, todate=None, name: str | None = None):
    return bt.feeds.GenericCSVData(
        dataname=str(csv_path),
        dtformat='%Y-%m-%d',
        datetime=0,
        open=1,
        high=2,
        low=3,
        close=4,
        volume=5,
        openinterest=6,
        fromdate=fromdate,
        todate=todate,
        name=name,
    )


def configure_broker(
    cerebro: bt.Cerebro,
    cash: float = 100_000,
    commission: float = 0.001,
    slippage_perc: float = 0.0005,
):
    cerebro.broker.setcash(cash)
    cerebro.broker.setcommission(commission=commission)
    cerebro.broker.set_slippage_perc(slippage_perc)
