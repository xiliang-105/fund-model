"""命令行演示：在示例数据上跑完整流水线。

运行方式（任选其一）：
1. 本地：  python main.py
2. Colab： 直接运行本文件所有单元格（见 notebooks/demo.ipynb）

无需联网、无需 API key。
"""
from fundmodel import analysis, engine, data


def demo_engine():
    """演示交易引擎：加仓/减仓/分红/赎回费/流水。"""
    print("=" * 60)
    print("交易引擎演示")
    print("=" * 60)
    h = engine.Holding("000001", "华夏成长", shares=0, avg_cost=0, redeem_fee=0.005)
    h.buy(100, 1.00, when="2026-01-02", note="建仓")          # 100份 @1.00
    h.buy(100, 1.50, when="2026-02-02", note="加仓")          # 均价->1.25
    h.cash_dividend(0.05, when="2026-03-02", note="现金分红") # 均价->1.20
    h.sell(50, 1.40, when="2026-04-02", note="减仓")          # 扣赎回费
    print("持仓摘要(假设当前净值1.40):", h.summary(1.40))
    print("交易流水:")
    for e in h.ledger:
        print(f"  {e.date} {e.op:8s} 份额={e.shares:.2f} 价={e.price:.4f} "
              f"均价后={e.avg_after:.4f} 已实现={e.realized:.2f} 备注={e.note}")


def demo_pipeline():
    """演示预测 + 回测 + 战术配置。"""
    print()
    print("=" * 60)
    print("预测 / 回测 / 战术配置演示（示例使用数据）")
    print("=" * 60)
    out = analysis.run_pipeline(verbose=True)
    print(f"\n组合入选: {out['selected']}")


if __name__ == "__main__":
    demo_engine()
    demo_pipeline()
