"""基金数据加载与清洗（离线优先，不依赖任何外部项目）。

数据来源支持：
1. 本地 CSV（默认，离线可用，见 data/sample_funds.csv）
2. 预留 akshare / 天天基金 接口（联网时可自行扩展）

CSV 约定（long 格式，一只基金多行）：
    代码,名称,日期,净值[,日涨幅]
例如：
    000001,华夏成长,2026-01-02,1.0234,0.012
"""
from __future__ import annotations

import os
from typing import Union

import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV = os.path.join(_HERE, "..", "data", "sample_funds.csv")


def load_nav(csv_path: Union[str, None] = None) -> pd.DataFrame:
    """读取净值 CSV，返回 long 格式 DataFrame：code, name, date, nav, growth。"""
    csv_path = csv_path or DEFAULT_CSV
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"找不到数据文件：{csv_path}")
    df = pd.read_csv(csv_path, dtype=str)  # 代码按字符串读，保留前导零
    rename = {}
    for c in df.columns:
        lc = str(c).strip().lower()
        if lc in ("代码", "code", "fundcode"):
            rename[c] = "code"
        elif lc in ("名称", "name", "fundname"):
            rename[c] = "name"
        elif lc in ("日期", "date", "navdate"):
            rename[c] = "date"
        elif lc in ("净值", "nav", "unitnav", "dwjz"):
            rename[c] = "nav"
        elif lc in ("日涨幅", "daygrowth", "growth"):
            rename[c] = "growth"
    df = df.rename(columns=rename)
    for need in ("code", "date", "nav"):
        if need not in df.columns:
            raise ValueError(f"数据缺少必要列: {need}（当前列: {list(df.columns)}）")
    df["date"] = pd.to_datetime(df["date"])
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    if "growth" in df.columns:
        df["growth"] = pd.to_numeric(df["growth"], errors="coerce")
    df = (
        df.dropna(subset=["nav"])
        .sort_values(["code", "date"])
        .reset_index(drop=True)
    )
    return df


def add_returns(df: pd.DataFrame) -> pd.DataFrame:
    """在 long 数据上计算每只基金的日收益率与累计净值（基准=首期净值）。"""
    df = df.copy()
    df["ret"] = df.groupby("code")["nav"].pct_change()
    df["cum_nav"] = df.groupby("code")["nav"].transform(lambda s: s / s.iloc[0])
    return df


def load_with_returns(csv_path: Union[str, None] = None) -> pd.DataFrame:
    """一步到位：读取 + 计算收益率。"""
    return add_returns(load_nav(csv_path))


def nav_series(df: pd.DataFrame, code: str) -> pd.Series:
    """抽取某只基金的净值序列（按日期升序）。"""
    g = df[df["code"].astype(str) == str(code)].sort_values("date")
    if g.empty:
        raise KeyError(f"数据中找不到基金代码：{code}")
    return g["nav"].reset_index(drop=True)
