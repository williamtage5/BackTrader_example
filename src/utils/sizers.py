from __future__ import annotations

import backtrader as bt


class FractionalSizer(bt.Sizer):
    """Buy/sell size based on a fixed portfolio fraction."""

    params = (('percents', 0.2),)

    def _getsizing(self, comminfo, cash, data, isbuy):
        if isbuy:
            price = data.close[0]
            if price <= 0:
                return 0
            target_value = cash * self.p.percents
            size = int(target_value / price)
            return max(size, 0)

        position = self.broker.getposition(data)
        return position.size
