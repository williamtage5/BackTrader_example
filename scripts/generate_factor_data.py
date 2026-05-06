from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def main(seed: int = 20260506):
    root = Path(__file__).resolve().parents[1]
    data_dir = root / 'data'
    data_dir.mkdir(parents=True, exist_ok=True)

    symbols = [f'asset_{i:02d}' for i in range(1, 31)]

    industries = ['tech', 'finance', 'healthcare', 'energy', 'consumer']
    industry_map = {sym: industries[(i - 1) % len(industries)] for i, sym in enumerate(symbols, start=1)}

    ref_path = data_dir / 'asset_01.csv'
    if not ref_path.exists():
        raise FileNotFoundError('Please run scripts/generate_sample_data.py first.')

    dates = pd.read_csv(ref_path, parse_dates=['datetime'])['datetime']

    rng = np.random.default_rng(seed)

    rows = []
    for i, symbol in enumerate(symbols, start=1):
        # Slight cross-sectional structure by industry bucket and symbol id.
        industry_bias = ((i - 1) % len(industries) - 2) * 0.08
        style_bias = (i - 15) * 0.005

        noise = rng.normal(0, 1.0, size=len(dates))
        trend = np.linspace(-0.3, 0.3, len(dates))
        raw_factor = industry_bias + style_bias + 0.4 * trend + noise * 0.65

        market_caps = rng.uniform(2e9, 2e11, size=len(dates))

        for dt, fac, mcap in zip(dates, raw_factor, market_caps):
            rows.append(
                {
                    'date': dt.strftime('%Y-%m-%d'),
                    'symbol': symbol,
                    'factor_raw': round(float(fac), 6),
                    'industry': industry_map[symbol],
                    'market_cap': round(float(mcap), 2),
                }
            )

    factor_df = pd.DataFrame(rows)
    factor_df = factor_df.sort_values(['date', 'symbol']).reset_index(drop=True)

    out = data_dir / 'factor_exposure.csv'
    factor_df.to_csv(out, index=False)
    print(f'Generated factor file: {out}')


if __name__ == '__main__':
    main()
