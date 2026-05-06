from __future__ import annotations

import backtrader as bt


class CrossoverStrategy(bt.Strategy):
    """
    Classic moving-average crossover strategy with order-state logging.
    """

    params = (
        ('fast_period', 10),
        ('slow_period', 30),
        ('printlog', True),
    )

    def __init__(self):
        self.order = None
        self.trade_count = 0
        self.fast = bt.indicators.SMA(self.data.close, period=self.p.fast_period)
        self.slow = bt.indicators.SMA(self.data.close, period=self.p.slow_period)
        self.crossover = bt.indicators.CrossOver(self.fast, self.slow)

    def log(self, txt):
        if not self.p.printlog:
            return
        dt = self.datas[0].datetime.date(0).isoformat()
        print(f'[{dt}] {txt}')

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status == order.Completed:
            side = 'BUY' if order.isbuy() else 'SELL'
            self.log(
                f'ORDER {side} EXECUTED | Price={order.executed.price:.2f}, '
                f'Size={order.executed.size}, Comm={order.executed.comm:.2f}'
            )

        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log(f'ORDER FAILED | Status={order.getstatusname()}')

        self.order = None

    def notify_trade(self, trade):
        if trade.isclosed:
            self.trade_count += 1
            self.log(
                f'TRADE CLOSED | GrossPnL={trade.pnl:.2f}, NetPnL={trade.pnlcomm:.2f}, '
                f'Trades={self.trade_count}'
            )

    def next(self):
        if self.order:
            return

        if not self.position and self.crossover > 0:
            self.log('SIGNAL LONG -> BUY')
            self.order = self.buy()
        elif self.position and self.crossover < 0:
            self.log('SIGNAL EXIT -> SELL')
            self.order = self.sell()
