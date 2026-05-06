# BackTrader项目示例演示

这个项目是一个从入门到进阶的 `backtrader` 学习脚手架，覆盖：

- 单标的日线回测
- 多数据 + 多周期
- 参数优化
- Walk-forward（样本外验证）
- 因子分数 -> 约束 -> 目标权重 -> 下单执行（30股票，long-only）

---

## 项目目录

```text
BackTrader_example/
├─ data/                       # 行情与因子数据
├─ outputs/                    # 各类回测输出结果
├─ scripts/                    # 可直接运行的入口脚本
├─ src/
│  ├─ analyzers/               # 指标提取与绩效汇总
│  ├─ strategies/              # 策略实现
│  ├─ utils/                   # 回测工具（datafeed、broker、sizer）
│  └─ portfolio/               # 因子组合构建与约束引擎
├─ requirements.txt
└─ README.md
```

---

## 快速开始

### 1) 安装依赖

```bash
python -m pip install -r requirements.txt
```

### 2) 生成示例行情数据

```bash
python scripts/generate_sample_data.py
```

### 3) 跑单标的回测

```bash
python scripts/run_single_backtest.py
```

---

## 数据生成说明

数据生成脚本：`scripts/generate_sample_data.py`

生成逻辑：

1. 先生成收益率路径，再累计成 `close`。
2. 基于 `close` 生成 `open/high/low`，保证K线关系合理。
3. 生成 `volume`，`openinterest` 固定为 0。
4. 输出 backtrader 常用 CSV 列格式。

时间范围：

- `2018-01-01` 到 `2025-12-31`
- 交易日频率（`bdate_range`）

当前会生成两类资产：

1. 兼容旧脚本的 `asset_a/asset_b/asset_c`
2. 因子组合使用的 `asset_01` 到 `asset_30`

---

## 核心模块说明（src）

### analyzers

- `metrics.py`
- 统一添加 analyzers，并提取：收益、最大回撤、Sharpe、交易统计、胜率等。

### strategies

- `crossover_strategy.py`
- 单标的均线交叉策略（含订单状态与成交日志）。

- `multi_data_multi_timeframe_strategy.py`
- 多标的 + 多周期策略示例。

- `factor_target_weight_strategy.py`
- 因子目标权重策略：按调仓频率读取目标权重并执行 `order_target_percent`。

### utils

- `backtest_utils.py`
- CSV 数据加载、Broker 参数（资金/手续费/滑点）配置。

- `sizers.py`
- 仓位管理器（按现金比例下单）。

### portfolio

- `construction.py`
- 因子预处理与组合构建引擎：
  - 去极值（winsorize）
  - 行业+市值中性化
  - zscore 标准化
  - 分数映射目标权重
  - 约束处理（单票上限、行业上限、换手率上限、ADV上限）
  - `long_only=True`（只做多）

---

## scripts入口说明

### 数据相关

- `generate_sample_data.py`
- 生成行情 CSV。

- `generate_factor_data.py`
- 生成因子暴露文件：`data/factor_exposure.csv`
- 文件会按 `date, symbol` 排序。

### 回测相关

- `run_single_backtest.py`
- 单标的日线回测（策略/执行成本/仓位/绩效）。

- `run_multi_data_multi_timeframe.py`
- 多标的 + 多周期回测。

- `run_optimization.py`
- 遍历参数网格并输出 `outputs/optimization_results.csv`。

- `run_walk_forward.py`
- 训练窗口选参 + 下一窗口样本外测试，输出 `outputs/walk_forward_results.csv`。

### 30股票因子组合（重点）

- `run_factor_portfolio.py`
- 使用 `asset_01` 到 `asset_30` 做 long-only 因子组合回测。

流程：

1. 读取 `factor_exposure.csv`
2. 计算分数（去极值/中性化/zscore）
3. 得到 long-only 目标权重
4. 应用约束：
   - 单票上限（默认 8%）
   - 行业上限（默认 35%）
   - 换手率上限（默认 30%）
   - ADV 交易量上限（默认 10%）
5. 每5个bar调仓一次，执行目标权重

运行命令：

```bash
python scripts/generate_sample_data.py
python scripts/generate_factor_data.py
python scripts/run_factor_portfolio.py
```

---

## 输出文件

- `outputs/optimization_results.csv`
- `outputs/walk_forward_results.csv`
- `outputs/factor_scored_preview.csv`

---

## 推荐学习顺序

1. `python scripts/run_single_backtest.py`
2. `python scripts/run_multi_data_multi_timeframe.py`
3. `python scripts/run_optimization.py`
4. `python scripts/run_walk_forward.py`
5. `python scripts/run_factor_portfolio.py`

---

## 一键运行

```bash
python scripts/run_all.py
```

会按顺序执行数据生成 + 各类回测脚本。
