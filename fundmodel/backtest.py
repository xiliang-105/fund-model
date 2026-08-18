"""回测与组合分析（参考 GitHub 量化项目：walk-forward、风险指标、定投回测）。"""
from __future__ import annotations

from typing import List, Tuple

import numpy as np
import pandas as pd


def dca_backtest(nav_series, amount_per_period: float = 1000.0, periods: int = None) -> dict:
    """定投回测：每期固定金额买入，返回累计份额、成本、市值、收益率。"""
    s = pd.Series(nav_series, dtype=float).reset_index(drop=True)
    n = len(s)
    if periods is None:
        periods = n
    periods = min(periods, n)
    if periods <= 0:
        return {"shares": 0.0, "cost": 0.0, "value": 0.0, "return": 0.0}
    shares = 0.0
    cost = 0.0
    for i in range(periods):
        nav = s.iloc[i]
        if nav > 0:
            shares += amount_per_period / nav
            cost += amount_per_period
    value = shares * s.iloc[periods - 1]
    return {
        "shares": shares,
        "cost": cost,
        "value": value,
        "return": (value - cost) / cost if cost > 0 else 0.0,
    }


def risk_metrics(nav_series) -> dict:
    """夏普比率、最大回撤、年化波动率。"""
    s = pd.Series(nav_series, dtype=float).reset_index(drop=True)
    ret = s.pct_change().dropna()
    if len(ret) < 2:
        return {"sharpe": 0.0, "max_drawdown": 0.0, "ann_vol": 0.0}
    ann = 252
    sharpe = float(ret.mean() / (ret.std() + 1e-9) * np.sqrt(ann))
    cum = (1 + ret).cumprod()
    peak = cum.cummax()
    dd = (cum - peak) / peak
    max_dd = float(dd.min())
    ann_vol = float(ret.std() * np.sqrt(ann))
    return {"sharpe": sharpe, "max_drawdown": max_dd, "ann_vol": ann_vol}


def tactical_alloc(nav_df_long: pd.DataFrame, top_k: int = 3, lookback: int = 20) -> Tuple[List[str], list]:
    """战术配置：按近期动量对多只基金排序，选 top_k 等权配置。

    返回 (入选代码列表, 全部排名[(code, momentum), ...])。
    """
    rows = []
    for code, g in nav_df_long.groupby("code"):
        g = g.sort_values("date")
        if len(g) >= lookback:
            mom = g["nav"].iloc[-1] / g["nav"].iloc[-lookback] - 1
        else:
            mom = 0.0
        rows.append((str(code), float(mom)))
    ranked = sorted(rows, key=lambda x: x[1], reverse=True)
    return [c for c, _ in ranked[:top_k]], ranked
