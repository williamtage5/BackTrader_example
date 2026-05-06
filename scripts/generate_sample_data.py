from pathlib import Path

import numpy as np
import pandas as pd


def generate_ohlcv(symbol: str, start='2018-01-01', end='2025-12-31', seed=42, drift=0.00025, vol=0.015):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start, end=end)

    rets = rng.normal(loc=drift, scale=vol, size=len(dates))
    close = 100 * np.exp(np.cumsum(rets))

    overnight = rng.normal(0, vol * 0.25, size=len(dates))
    open_ = close * np.exp(overnight)

    intraday = np.abs(rng.normal(0, vol * 0.6, size=len(dates)))
    high = np.maximum(open_, close) * (1 + intraday)
    low = np.minimum(open_, close) * (1 - intraday)

    volume = rng.integers(800_000, 5_500_000, size=len(dates))

    df = pd.DataFrame(
        {
            'datetime': dates,
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume,
            'openinterest': 0,
        }
    )

    for col in ['open', 'high', 'low', 'close']:
        df[col] = df[col].round(2)

    return df


def main():
    data_dir = Path(__file__).resolve().parents[1] / 'data'
    data_dir.mkdir(parents=True, exist_ok=True)

    # Keep legacy symbols for earlier scripts, and extend to 30 assets for factor workflow.
    assets = [
        ('asset_a', 42, 0.00025, 0.015),
        ('asset_b', 7, 0.00015, 0.018),
        ('asset_c', 99, 0.00035, 0.013),
    ]

    rng = np.random.default_rng(20260506)
    for i in range(1, 31):
        symbol = f'asset_{i:02d}'
        seed = int(rng.integers(1, 1_000_000))
        drift = float(rng.uniform(0.00005, 0.00040))
        vol = float(rng.uniform(0.010, 0.022))
        assets.append((symbol, seed, drift, vol))

    for symbol, seed, drift, vol in assets:
        df = generate_ohlcv(symbol=symbol, seed=seed, drift=drift, vol=vol)
        out = data_dir / f'{symbol}.csv'
        df.to_csv(out, index=False)
        print(f'Generated: {out}')


if __name__ == '__main__':
    main()
