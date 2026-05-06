from __future__ import annotations

import backtrader as bt


class MultiDataMultiTimeframeStrategy(bt.Strategy):
    """
    Example:
    - data0: daily bars of asset_a
    - data1: weekly bars (resampled from asset_a)
    - data2: daily bars of asset_b

    Logic:
    - Long asset_a when daily close > daily SMA and weekly close > weekly SMA.
    - Exit on daily close < daily SMA.
    - Trade asset_b using a simple momentum threshold.
    """

    params = (
        ('daily_sma_period', 20),
        ('weekly_sma_period', 10),
        ('mom_period', 15),
        ('printlog', True),
    )

    def __init__(self):
        self.order_refs = {}

        self.a_daily = self.datas[0]
        self.a_weekly = self.datas[1]
        self.b_daily = self.datas[2]

        self.a_daily_sma = bt.indicators.SMA(self.a_daily.close, period=self.p.daily_sma_period)
        self.a_weekly_sma = bt.indicators.SMA(self.a_weekly.close, period=self.p.weekly_sma_period)

        self.b_mom = bt.indicators.Momentum(self.b_daily.close, period=self.p.mom_period)

    def log(self, txt):
        if not self.p.printlog:
            return
        dt = self.datas[0].datetime.date(0).isoformat()
        print(f'[{dt}] {txt}')

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return

        name = order.data._name

        if order.status == order.Completed:
            side = 'BUY' if order.isbuy() else 'SELL'
            self.log(
                f'{name} {side} EXECUTED | Price={order.executed.price:.2f}, '
                f'Size={order.executed.size}, Comm={order.executed.comm:.2f}'
            )
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log(f'{name} ORDER FAILED | Status={order.getstatusname()}')

        self.order_refs[name] = None

    def _has_pending(self, data_name: str):
        return self.order_refs.get(data_name) is not None

    def _set_pending(self, data_name: str, order):
        self.order_refs[data_name] = order

    def next(self):
        # Asset A: daily + weekly filter
        if len(self.a_weekly) > self.p.weekly_sma_period:
            if not self._has_pending('asset_a'):
                pos_a = self.getposition(self.a_daily)
                cond_long = (
                    self.a_daily.close[0] > self.a_daily_sma[0]
                    and self.a_weekly.close[0] > self.a_weekly_sma[0]
                )
                cond_exit = self.a_daily.close[0] < self.a_daily_sma[0]

                if not pos_a and cond_long:
                    self.log('asset_a signal -> BUY')
                    self._set_pending('asset_a', self.buy(data=self.a_daily))
                elif pos_a and cond_exit:
                    self.log('asset_a signal -> SELL')
                    self._set_pending('asset_a', self.sell(data=self.a_daily))

        # Asset B: momentum
        if len(self.b_daily) > self.p.mom_period and not self._has_pending('asset_b'):
            pos_b = self.getposition(self.b_daily)
            if not pos_b and self.b_mom[0] > 0:
                self.log('asset_b momentum positive -> BUY')
                self._set_pending('asset_b', self.buy(data=self.b_daily))
            elif pos_b and self.b_mom[0] < 0:
                self.log('asset_b momentum negative -> SELL')
                self._set_pending('asset_b', self.sell(data=self.b_daily))
