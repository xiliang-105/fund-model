"""生成示例净值数据（模拟真实基金，离线可跑，无需联网）。

用法：python tools/gen_sample.py
输出：data/sample_funds.csv
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample_funds.csv")

# 5 只风格不同的示例基金
FUNDS = [
    ("000001", "华夏成长混合", 1.0000, 0.0006, 0.08),
    ("000002", "易方达蓝筹精选", 1.2000, 0.0004, 0.12),
    ("000003", "中欧医疗健康", 0.9000, 0.0009, 0.20),
    ("000004", "招商中证白酒", 1.5000, 0.0005, 0.16),
    ("000005", "天弘沪深300", 1.1000, 0.0003, 0.10),
]

START = "2025-01-02"
N = 250  # 约一年的交易日


def gen():
    rng = np.random.default_rng(42)
    frames = []
    dates = pd.bdate_range(START, periods=N)
    for code, name, nav0, drift, vol in FUNDS:
        nav = nav0
        rows = []
        for i, d in enumerate(dates):
            # 几何随机游走 + 轻微趋势
            shock = rng.normal(drift, vol / np.sqrt(252))
            nav = max(nav * (1 + shock), 0.2)
            growth = (nav / (rows[-1][3] if rows else nav0) - 1) if rows else 0.0
            rows.append((code, name, d.strftime("%Y-%m-%d"), round(nav, 4), round(growth, 6)))
        frames.append(pd.DataFrame(rows, columns=["代码", "名称", "日期", "净值", "日涨幅"]))
    out = pd.concat(frames, ignore_index=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"已生成示例数据：{OUT}（{len(out)} 行，{out['代码'].nunique()} 只基金）")


if __name__ == "__main__":
    gen()
