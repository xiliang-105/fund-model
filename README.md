# fund-model · 基金研究与交易回测工具包

> 一个**独立开源**的 Python 基金研究工具：净值预测、交易引擎（成本均价/分红/赎回费/流水）、定投与组合回测、风险分析。
> 本项目**与任何“工作台”类应用无任何关联**，可单独克隆、运行、学习、二次开发。

---

## 这个项目能做什么

| 模块 | 功能 | 对应文件 |
|------|------|----------|
| 数据层 | 读取/清洗净值 CSV，计算收益率与累计净值（离线优先） | `fundmodel/data.py` |
| 交易引擎 | 加仓加权成本、减仓保价、现金分红降成本、红利再投资、赎回费、交易流水 | `fundmodel/engine.py` |
| 预测模型 | 动量/波动率/RSI 等特征 + 时间衰减 + 多模型集成（Ridge/RandomForest），walk-forward 防未来函数 | `fundmodel/model.py` |
| 回测分析 | 定投回测、夏普/最大回撤、按动量战术配置 top-k | `fundmodel/backtest.py` |
| 流水线 | 一键跑完“预测 + 回测 + 战术配置” | `fundmodel/analysis.py` |

参考了 GitHub 上高赞基金/量化项目的通用做法（数据清洗 → 特征工程 → 多模型对比选优 → 时序回测 → 风险指标 → 排名配置），并把**交易引擎（成本/分红/赎回费/流水）**这一常被忽略的环节做扎实。

---

## 0 基础能跑吗？

能。两种方式，**都不需要装 Python**：

### 方式 A：Google Colab（最推荐，浏览器里点一点就跑）
1. 先把本仓库上传到你的 GitHub（见 `GitHub上传指南.md`）。
2. 打开 <https://colab.research.google.com> → 「GitHub」标签 → 粘贴你的仓库地址 → 打开 `notebooks/demo.ipynb`。
3. 菜单「运行时 → 全部运行」。结果直接显示在页面里。

### 方式 B：本地运行（需装 Python）
```bash
pip install -r requirements.txt
python main.py
```

---

## 目录结构

```
fund-model/
├── README.md              # 本文件
├── requirements.txt       # 依赖
├── LICENSE                # MIT
├── main.py                # 命令行演示
├── GitHub上传指南.md       # 0 基础上传 GitHub 步骤
├── fundmodel/             # 核心包
│   ├── data.py            # 数据加载与清洗
│   ├── engine.py          # 交易引擎
│   ├── model.py           # 净值预测模型
│   ├── backtest.py        # 回测与风险
│   └── analysis.py        # 流水线
├── data/
│   └── sample_funds.csv   # 示例数据（模拟，可替换为真实数据）
├── notebooks/
│   └── demo.ipynb         # Colab 演示笔记本
└── tools/
    └── gen_sample.py      # 重新生成示例数据
```

---

## 快速上手（Python 示例）

```python
from fundmodel import analysis, engine, data

# 1) 交易引擎：建仓 → 加仓 → 现金分红 → 减仓（自动算成本与赎回费）
h = engine.Holding("000001", "华夏成长", redeem_fee=0.005)
h.buy(100, 1.00, note="建仓")        # 100 份 @1.00
h.buy(100, 1.50, note="加仓")        # 均价变为 1.25
h.cash_dividend(0.05, note="分红")   # 均价变为 1.20
h.sell(50, 1.40, note="减仓")        # 扣 0.5% 赎回费
print(h.summary(1.40))               # 当前净值 1.40 下的持仓摘要
print([ (e.date, e.op, e.avg_after) for e in h.ledger ])  # 交易流水

# 2) 预测 + 回测
out = analysis.run_pipeline()        # 在示例数据上跑完整流水线
print("战术配置入选:", out["selected"])
```

---

## 换成你自己的数据

把你的净值导出成 CSV，列名为：`代码,名称,日期,净值`（可选 `日涨幅`），替换 `data/sample_funds.csv` 即可。格式说明见 `fundmodel/data.py` 顶部注释。

> 想接天天基金 / akshare 实时数据？在 `fundmodel/data.py` 里照注释扩展一个 `fetch_*` 函数即可（联网时）。

---

## 已知边界（诚实说明）

- 预测模型是**线性/树模型 + 技术特征**，样本小时效果有限，仅作研究演示，**不构成投资建议**。
- 当前为单数据源、无财报/宏观因子；无券商实盘对接；未做组合相关性/回撤约束。
- 这些正好是未来可升级的方向（见下方路线图）。

## 未来路线

- [ ] 接入真实数据源（akshare / 天天基金）
- [ ] 增加财报、估值、宏观等基本面特征
- [ ] 更密的样本 + 深度学习/AutoML 集成（参考 AutoGluon 方案）
- [ ] 组合层：相关性约束、风险平价、最大回撤控制
- [ ] 可解释性（特征重要性、预测依据可视化）

---

## 许可证

MIT —— 随便用、随便改、欢迎提 PR。
