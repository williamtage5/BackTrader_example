from __future__ import annotations

import backtrader as bt
import pandas as pd

from src.portfolio.construction import PortfolioConstraints, compute_target_weights_for_date


class FactorTargetWeightStrategy(bt.Strategy):
    params = (
        ('factor_df', None),
        ('rebalance_freq', 5),
        ('printlog', True),
        ('constraints', None),
    )

    def __init__(self):
        if self.p.factor_df is None:
            raise ValueError('factor_df is required')

        self.factor_df = self.p.factor_df.copy()
        self.factor_df['date'] = pd.to_datetime(self.factor_df['date'])

        self.constraints = self.p.constraints or PortfolioConstraints()
        self.bar_count = 0

        self.symbol_to_data = {d._name: d for d in self.datas}

    def log(self, txt):
        if self.p.printlog:
            dt = self.datas[0].datetime.date(0).isoformat()
            print(f'[{dt}] {txt}')

    def _current_date(self):
        return pd.Timestamp(self.datas[0].datetime.date(0))

    def _get_prev_weights(self, symbols, total_value):
        vals = {}
        for sym in symbols:
            data = self.symbol_to_data[sym]
            pos = self.getposition(data)
            vals[sym] = pos.size * data.close[0]
        s = pd.Series(vals, dtype=float)
        if total_value <= 0:
            return s * 0
        return s / total_value

    def _estimate_adv_shares(self, symbols):
        adv = {}
        for sym in symbols:
            data = self.symbol_to_data[sym]
            lookback = min(len(data), 20)
            if lookback <= 1:
                adv[sym] = max(float(data.volume[0]), 1.0)
                continue

            vols = [float(data.volume[-i]) for i in range(lookback)]
            adv[sym] = max(sum(vols) / len(vols), 1.0)
        return pd.Series(adv, dtype=float)

    def next(self):
        self.bar_count += 1
        if self.bar_count % self.p.rebalance_freq != 0:
            return

        cur_date = self._current_date()
        day_df = self.factor_df[self.factor_df['date'] == cur_date]
        if day_df.empty:
            return

        # Keep only symbols that are actually loaded in the current Cerebro run.
        day_df = day_df[day_df['symbol'].isin(self.symbol_to_data.keys())]
        if day_df.empty:
            return

        symbols = list(day_df['symbol'])
        prices = pd.Series({sym: float(self.symbol_to_data[sym].close[0]) for sym in symbols})
        total_value = float(self.broker.getvalue())
        prev_weights = self._get_prev_weights(symbols, total_value)
        adv_shares = self._estimate_adv_shares(symbols)

        target_weights = compute_target_weights_for_date(
            day_df=day_df,
            prev_weights=prev_weights,
            prices=prices,
            adv_shares=adv_shares,
            portfolio_value=total_value,
            constraints=self.constraints,
        )

        for sym, tw in target_weights.items():
            data = self.symbol_to_data[sym]
            self.order_target_percent(data=data, target=float(tw))

        w_text = ', '.join([f'{k}:{v:+.2%}' for k, v in target_weights.items()])
        self.log(f'Rebalance target weights -> {w_text}')
