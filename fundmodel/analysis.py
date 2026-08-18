"""顶层分析 API：把数据、模型、回测串成一条流水线，方便直接调用。"""
from __future__ import annotations

from typing import Optional

from . import backtest, data, model


def run_pipeline(csv_path: Optional[str] = None, verbose: bool = True) -> dict:
    """在整份数据上跑一遍：预测 + 回测 + 战术配置。

    返回汇总字典，包含每只基金的预测、定投回测、风险指标，以及组合入选名单。
    """
    df = data.load_with_returns(csv_path)
    codes = df["code"].astype(str).unique().tolist()

    fund_reports = {}
    for code in codes:
        s = data.nav_series(df, code)
        row = {"name": str(df[df["code"].astype(str) == code]["name"].iloc[0])}
        # 预测
        try:
            m, metrics, best = model.train_and_eval(s, verbose=False)
            pred = model.predict_next(m, s)
            row["pred"] = pred
            row["best_model"] = best
            row["metrics"] = metrics
        except Exception as e:  # 数据太短等情况
            row["pred"] = None
            row["error"] = str(e)
        # 回测
        row["dca"] = backtest.dca_backtest(s)
        row["risk"] = backtest.risk_metrics(s)
        fund_reports[code] = row
        if verbose:
            nm = row["name"]
            if row.get("pred"):
                p = row["pred"]
                print(f"  {code} {nm}: 预测下期收益 {p['pred_return']*100:+.2f}% "
                      f"(净值 {p['last_nav']:.4f}→{p['pred_nav']:.4f}) | "
                      f"定投收益 {row['dca']['return']*100:+.1f}% | "
                      f"夏普 {row['risk']['sharpe']:.2f} | 最大回撤 {row['risk']['max_drawdown']*100:.1f}%")
            else:
                print(f"  {code} {nm}: 数据不足以建模 ({row.get('error','')})")

    selected, ranked = backtest.tactical_alloc(df, top_k=3)
    if verbose:
        print(f"  战术配置入选（按动量 top3）: {selected}")

    return {"funds": fund_reports, "selected": selected, "ranked": ranked}
