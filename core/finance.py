"""Финансова логика: паричен поток, срок на изплащане, NPV, IRR."""
from __future__ import annotations

from dataclasses import dataclass


def flows(inv: float, yr1: float, years: int, esc: float = 0.0, deg: float = 0.0,
          mt: float = 0.0, extra: dict[int, float] | None = None) -> list[float]:
    """Паричен поток по години.

    inv   – инвестиция в година 0 (положително число)
    yr1   – икономия/полза през първата година, €
    esc   – годишно поскъпване на енергията (0.03 = 3%)
    deg   – годишна деградация на ползата (напр. панели 0.005)
    mt    – поддръжка, €/год
    extra – еднократни разходи {година: €}
    """
    extra = extra or {}
    cf = [-inv]
    for t in range(1, years + 1):
        cf.append(yr1 * (1 + esc) ** (t - 1) * (1 - deg) ** (t - 1) - mt - extra.get(t, 0.0))
    return cf


def npv(cf: list[float], rate: float) -> float:
    return sum(x / (1 + rate) ** t for t, x in enumerate(cf))


def irr(cf: list[float]) -> float | None:
    """Вътрешна норма на възвръщаемост чрез бисекция в [0, 100%)."""
    if npv(cf, 0) <= 0:
        return None
    lo, hi = 0.0, 0.999
    if npv(cf, hi) > 0:
        return 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if npv(cf, mid) > 0:
            lo = mid
        else:
            hi = mid
    return lo


@dataclass
class Result:
    cumulative: list[float]
    payback: float | None
    npv: float
    irr: float | None
    net: float


def analyze(cf: list[float], rate: float) -> Result:
    cum, total, pb = [], 0.0, None
    for t, x in enumerate(cf):
        prev = total
        total += x
        if pb is None and t > 0 and prev < 0 <= total and x:
            pb = t - 1 + (-prev) / x
        cum.append(total)
    return Result(cum, pb, npv(cf, rate), irr(cf), total)
