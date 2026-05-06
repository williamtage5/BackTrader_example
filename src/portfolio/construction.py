from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class PortfolioConstraints:
    gross_exposure: float = 1.0
    max_weight_per_asset: float = 0.08
    max_turnover: float = 0.30
    adv_limit: float = 0.10
    industry_cap: float = 0.35
    long_only: bool = True


def _winsorize_by_date(df: pd.DataFrame, col: str, lower_q: float = 0.05, upper_q: float = 0.95):
    def clip_group(s):
        low = s.quantile(lower_q)
        high = s.quantile(upper_q)
        return s.clip(low, high)

    out = df.copy()
    out[col] = out.groupby('date')[col].transform(clip_group)
    return out


def _zscore_by_date(df: pd.DataFrame, col: str):
    out = df.copy()

    def z_group(s):
        std = s.std(ddof=0)
        if std == 0 or np.isnan(std):
            return pd.Series(np.zeros(len(s)), index=s.index)
        return (s - s.mean()) / std

    out[f'{col}_z'] = out.groupby('date')[col].transform(z_group)
    return out


def _neutralize_by_date(df: pd.DataFrame, col: str, neutralize_cols: list[str]):
    out = df.copy()

    def neutralize(g):
        X_parts = []
        for c in neutralize_cols:
            if c == 'log_mcap':
                X_parts.append(np.log(g['market_cap'].clip(lower=1)))
            else:
                dummies = pd.get_dummies(g[c], drop_first=False).astype(float)
                X_parts.append(dummies)

        if not X_parts:
            return g[col]

        X = pd.concat(X_parts, axis=1)
        X = X.astype(float)
        X['intercept'] = 1.0

        y = g[col].astype(float)
        beta, *_ = np.linalg.lstsq(X.values, y.values, rcond=None)
        fitted = X.values @ beta
        resid = y.values - fitted
        return pd.Series(resid, index=g.index)

    out[f'{col}_neu'] = out.groupby('date', group_keys=False).apply(neutralize, include_groups=False)
    return out


def prepare_factor_scores(factor_df: pd.DataFrame) -> pd.DataFrame:
    df = factor_df.copy()
    df['date'] = pd.to_datetime(df['date'])

    df = _winsorize_by_date(df, 'factor_raw')
    df = _neutralize_by_date(df, 'factor_raw', neutralize_cols=['industry', 'log_mcap'])
    df = _zscore_by_date(df, 'factor_raw_neu')
    df = df.rename(columns={'factor_raw_neu_z': 'score'})
    return df


def _normalize_abs_sum(weights: pd.Series, target_abs_sum: float):
    abs_sum = weights.abs().sum()
    if abs_sum <= 1e-12:
        return weights * 0
    return weights * (target_abs_sum / abs_sum)


def _normalize_long_sum(weights: pd.Series, target_sum: float):
    s = weights.sum()
    if s <= 1e-12:
        return weights * 0
    return weights * (target_sum / s)


def _apply_box_limit(weights: pd.Series, max_abs: float, long_only: bool):
    if long_only:
        return weights.clip(lower=0.0, upper=max_abs)
    return weights.clip(lower=-max_abs, upper=max_abs)


def _apply_industry_cap(weights: pd.Series, industry: pd.Series, cap: float, long_only: bool):
    w = weights.copy()
    if long_only:
        ind_sum = w.groupby(industry).sum()
        for ind, gross in ind_sum.items():
            if gross > cap and gross > 1e-12:
                scale = cap / gross
                idx = industry[industry == ind].index
                w.loc[idx] = w.loc[idx] * scale
    else:
        ind_abs = w.groupby(industry).apply(lambda s: s.abs().sum())
        for ind, gross in ind_abs.items():
            if gross > cap and gross > 1e-12:
                scale = cap / gross
                idx = industry[industry == ind].index
                w.loc[idx] = w.loc[idx] * scale

    return w


def _apply_adv_limit(
    weights: pd.Series,
    prev_weights: pd.Series,
    prices: pd.Series,
    adv_shares: pd.Series,
    portfolio_value: float,
    adv_limit: float,
):
    w = weights.copy()
    prev = prev_weights.reindex(w.index).fillna(0.0)

    target_shares = (w * portfolio_value / prices).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    prev_shares = (prev * portfolio_value / prices).replace([np.inf, -np.inf], np.nan).fillna(0.0)

    delta_shares = target_shares - prev_shares
    max_delta = adv_shares * adv_limit

    scale = pd.Series(1.0, index=w.index)
    too_large = delta_shares.abs() > max_delta
    scale.loc[too_large] = (max_delta.loc[too_large] / delta_shares.loc[too_large].abs()).clip(upper=1.0)

    new_delta = delta_shares * scale
    new_target_shares = prev_shares + new_delta
    new_weights = new_target_shares * prices / portfolio_value
    return new_weights


def _normalize_for_mode(weights: pd.Series, constraints: PortfolioConstraints):
    if constraints.long_only:
        return _normalize_long_sum(weights, constraints.gross_exposure)
    return _normalize_abs_sum(weights, constraints.gross_exposure)


def compute_target_weights_for_date(
    day_df: pd.DataFrame,
    prev_weights: pd.Series,
    prices: pd.Series,
    adv_shares: pd.Series,
    portfolio_value: float,
    constraints: PortfolioConstraints,
):
    scores = day_df.set_index('symbol')['score'].astype(float)

    if constraints.long_only:
        # Long-only: keep positive alpha only.
        raw_w = scores.clip(lower=0.0)
    else:
        raw_w = scores.copy()

    # 1) score mapping -> raw weights
    w = _normalize_for_mode(raw_w, constraints)

    # 2) single-name cap
    w = _apply_box_limit(w, constraints.max_weight_per_asset, constraints.long_only)

    # 3) industry cap
    industry = day_df.set_index('symbol')['industry']
    w = _apply_industry_cap(w, industry, constraints.industry_cap, constraints.long_only)

    # 4) re-normalize after caps
    w = _normalize_for_mode(w, constraints)

    # 5) turnover limit
    prev = prev_weights.reindex(w.index).fillna(0.0)
    delta = w - prev
    turnover = delta.abs().sum()
    if turnover > constraints.max_turnover and turnover > 1e-12:
        w = prev + delta * (constraints.max_turnover / turnover)

    # 6) ADV limit
    px = prices.reindex(w.index).astype(float)
    adv = adv_shares.reindex(w.index).astype(float)
    w = _apply_adv_limit(
        weights=w,
        prev_weights=prev,
        prices=px,
        adv_shares=adv,
        portfolio_value=portfolio_value,
        adv_limit=constraints.adv_limit,
    )

    # 7) final cap and normalization
    w = _apply_box_limit(w, constraints.max_weight_per_asset, constraints.long_only)
    w = _normalize_for_mode(w, constraints)

    return w
