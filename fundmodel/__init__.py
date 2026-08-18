"""fund-model：一个独立、开源的基金研究与交易回测工具包。

本包与任何“工作台”类应用无关联，可单独克隆、运行、学习。
包含：数据加载、交易引擎（成本均价/分红/赎回费/流水）、净值预测模型、回测与风险分析。
"""

__version__ = "1.0.0"

from . import data
from . import engine
from . import model
from . import backtest

__all__ = ["data", "engine", "model", "backtest"]
