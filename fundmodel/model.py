"""基金净值 / 收益预测模型。

参考 GitHub 高赞基金模型的通用做法：
- 特征工程：动量（5/10/20 日）、波动率、移动平均、RSI、MA 比率
- 时间衰减：越近的样本权重越高（指数衰减）
- 模型集成：对比 Ridge / RandomForest，按 RMSE 选最优
- 评估：walk-forward 时序切分，防未来函数（leakage guard）
- 指标：RMSE / MAE / R²
"""
from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def build_features(nav_series) -> pd.DataFrame:
    """从单只基金净值序列构造监督学习特征，预测下一期收益。"""
    s = pd.Series(nav_series, dtype=float).reset_index(drop=True)
    ret = s.pct_change()
    df = pd.DataFrame(index=s.index)
    df["nav"] = s
    df["ret"] = ret
    for w in (5, 10, 20):
        df[f"mom{w}"] = s.pct_change(w)
        df[f"vol{w}"] = ret.rolling(w).std()
    df["ma5"] = s.rolling(5).mean()
    df["ma20"] = s.rolling(20).mean()
    df["ma_ratio"] = df["ma5"] / df["ma20"]
    # RSI(14)
    delta = s.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / (loss + 1e-9)
    df["rsi"] = 100 - 100 / (1 + rs)
    # 目标：下一期收益（只用 t 及之前信息，杜绝未来函数）
    df["fwd_ret"] = ret.shift(-1)
    df = df.dropna()
    return df


def time_decay_weights(n: int, decay: float = 0.985) -> np.ndarray:
    """指数时间衰减权重，越近越大。"""
    w = np.array([decay ** (n - 1 - i) for i in range(n)])
    return w / w.sum()


def _walk_forward(df: pd.DataFrame, test_size: float = 0.2):
    """按时间顺序切分：前 (1-test) 训练，后 test 测试（防未来函数）。"""
    n = len(df)
    k = max(1, int(n * (1 - test_size)))
    return df.iloc[:k], df.iloc[k:]


def train_and_eval(nav_series, verbose: bool = True) -> Tuple[object, Dict, str]:
    """训练并评估多个模型，返回 (最优模型, 各模型指标, 最优模型名)。"""
    df = build_features(nav_series)
    X = df.drop(columns=["fwd_ret"])
    y = df["fwd_ret"]
    Xtr, Xte = _walk_forward(X)
    ytr, yte = _walk_forward(y)
    w = time_decay_weights(len(Xtr))

    models = {
        "Ridge": Ridge(alpha=1.0),
        "RandomForest": RandomForestRegressor(
            n_estimators=120, max_depth=6, random_state=42, n_jobs=-1
        ),
    }
    results: Dict[str, dict] = {}
    best_name, best_rmse = None, float("inf")
    for name, m in models.items():
        if name == "Ridge":
            m.fit(Xtr, ytr, sample_weight=w)
        else:
            m.fit(Xtr, ytr)
        pred = m.predict(Xte)
        rmse = float(np.sqrt(mean_squared_error(yte, pred)))
        mae = float(mean_absolute_error(yte, pred))
        r2 = float(r2_score(yte, pred))
        results[name] = {"rmse": rmse, "mae": mae, "r2": r2}
        if rmse < best_rmse:
            best_rmse, best_name = rmse, name

    if verbose:
        for name, r in results.items():
            print(f"  {name:12s} RMSE={r['rmse']:.5f} MAE={r['mae']:.5f} R²={r['r2']:.3f}")
        print(f"  → 最优模型: {best_name}")
    return models[best_name], results, best_name


def predict_next(model, nav_series) -> dict:
    """用训练好的模型预测下一期：收益率与净值。"""
    df = build_features(nav_series)
    last = df.drop(columns=["fwd_ret"]).iloc[[-1]]
    pred_ret = float(model.predict(last)[0])
    last_nav = float(pd.Series(nav_series).iloc[-1])
    return {
        "pred_return": pred_ret,
        "pred_nav": last_nav * (1 + pred_ret),
        "last_nav": last_nav,
    }
