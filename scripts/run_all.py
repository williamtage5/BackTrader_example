from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(script_name: str):
    script = ROOT / 'scripts' / script_name
    cmd = [sys.executable, str(script)]
    print(f'\n>>> Running: {script_name}')
    subprocess.run(cmd, check=True)


def main():
    run('generate_sample_data.py')
    run('generate_factor_data.py')
    run('run_single_backtest.py')
    run('run_multi_data_multi_timeframe.py')
    run('run_optimization.py')
    run('run_walk_forward.py')
    run('run_factor_portfolio.py')


if __name__ == '__main__':
    main()
