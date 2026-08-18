"""基金交易引擎：成本均价、分红、赎回费、交易流水。

这是一个完全独立的实现，不依赖任何外部项目。
会计口径（参考公募基金通用做法）：

- 加仓（买入）：新均价 = (旧份额×旧均价 + 新份额×买入价) / (旧份额 + 新份额)
- 减仓 / 清仓：份额减少，持仓成本价（avg_cost）保持不变
- 现金分红：总成本不变、份额不变，单价按每股分红额下调（总回报口径，使收益更真实）
- 红利再投资：分红额按分红当日净值换成份额，均价被摊薄
- 赎回费：卖出 / 清仓按费率从到账金额中扣除，差额计入已实现盈亏
- 每笔交易写入 ledger 流水，可审计、可回滚
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List, Optional


@dataclass
class LedgerEntry:
    date: str
    code: str
    name: str
    op: str                 # buy / sell / clear / dividend / reinvest
    shares: float
    price: float
    amount: float           # 现金流入/流出（卖出为到账金额，分红为分红总额）
    fee: float              # 赎回费
    avg_after: float        # 交易后持仓成本价
    realized: float = 0.0   # 该笔实现的盈亏（仅卖出/清仓有值）
    note: str = ""


class Holding:
    """单只基金的持仓与交易引擎。"""

    def __init__(
        self,
        code: str,
        name: str = "",
        shares: float = 0.0,
        avg_cost: float = 0.0,
        redeem_fee: float = 0.005,
    ) -> None:
        self.code = str(code)
        self.name = name or str(code)
        self.shares = float(shares)
        self.avg_cost = float(avg_cost)
        self.redeem_fee = float(redeem_fee)
        self.ledger: List[LedgerEntry] = []

    # ---- 内部工具 ----
    def _today(self) -> str:
        return date.today().isoformat()

    # ---- 交易操作 ----
    def buy(self, shares: float, price: float, when: Optional[str] = None, note: str = "") -> "Holding":
        shares = float(shares)
        price = float(price)
        if shares <= 0 or price <= 0:
            raise ValueError("份额与价格必须为正数")
        new_shares = self.shares + shares
        new_avg = (self.shares * self.avg_cost + shares * price) / new_shares
        self.shares = new_shares
        self.avg_cost = new_avg
        self.ledger.append(
            LedgerEntry(when or self._today(), self.code, self.name, "buy",
                        shares, price, shares * price, 0.0, self.avg_cost, 0.0, note)
        )
        return self

    def sell(self, shares: float, price: float, when: Optional[str] = None, note: str = "") -> "Holding":
        shares = float(shares)
        price = float(price)
        if shares <= 0:
            raise ValueError("卖出份额必须为正数")
        if shares > self.shares:
            shares = self.shares  # 不允许卖超，截断到清仓
        proceeds = shares * price * (1 - self.redeem_fee)
        fee = shares * price * self.redeem_fee
        realized = (price - self.avg_cost) * shares - fee
        self.shares -= shares
        # 减仓不改变 avg_cost
        self.ledger.append(
            LedgerEntry(when or self._today(), self.code, self.name, "sell",
                        shares, price, proceeds, fee, self.avg_cost, realized, note)
        )
        return self

    def clear(self, price: float, when: Optional[str] = None, note: str = "") -> "Holding":
        return self.sell(self.shares, price, when=when, note=note or "清仓")

    def cash_dividend(self, per_share: float, when: Optional[str] = None, note: str = "") -> "Holding":
        """现金分红：下调成本价（总回报口径）。"""
        per_share = float(per_share)
        if self.shares <= 0 or per_share <= 0:
            return self
        self.avg_cost = max(self.avg_cost - per_share, 0.0)
        self.ledger.append(
            LedgerEntry(when or self._today(), self.code, self.name, "dividend",
                        0.0, per_share, per_share * self.shares, 0.0,
                        self.avg_cost, 0.0, note or "现金分红")
        )
        return self

    def reinvest(self, per_share: float, nav: float, when: Optional[str] = None, note: str = "") -> "Holding":
        """红利再投资：分红额按分红净值换成份额，均价摊薄。"""
        per_share = float(per_share)
        nav = float(nav)
        if self.shares <= 0 or nav <= 0 or per_share <= 0:
            return self
        div_amount = per_share * self.shares
        new_shares = div_amount / nav
        total_shares = self.shares + new_shares
        # 分红不增加成本，原价被新份额摊薄
        new_avg = (self.shares * self.avg_cost) / total_shares
        self.shares = total_shares
        self.avg_cost = new_avg
        self.ledger.append(
            LedgerEntry(when or self._today(), self.code, self.name, "reinvest",
                        new_shares, nav, div_amount, 0.0, self.avg_cost, 0.0,
                        note or "红利再投资")
        )
        return self

    # ---- 查询 ----
    def market_value(self, nav: float) -> float:
        return self.shares * float(nav)

    def unrealized(self, nav: float) -> float:
        return self.shares * (float(nav) - self.avg_cost)

    def realized_pnl(self) -> float:
        return sum(e.realized for e in self.ledger if e.op in ("sell", "clear"))

    def total_return(self, nav: float) -> float:
        """总收益 = 浮动盈亏 + 已实现盈亏。"""
        return self.unrealized(nav) + self.realized_pnl()

    def summary(self, nav: float) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "shares": round(self.shares, 4),
            "avg_cost": round(self.avg_cost, 4),
            "nav": float(nav),
            "market_value": round(self.market_value(nav), 2),
            "unrealized": round(self.unrealized(nav), 2),
            "realized": round(self.realized_pnl(), 2),
            "total_return": round(self.total_return(nav), 2),
            "redeem_fee": self.redeem_fee,
            "trades": len(self.ledger),
        }
