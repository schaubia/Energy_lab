"""Физични и пазарни модели (учебни, опростени)."""
from __future__ import annotations

import math

import pandas as pd

RHO_AIR = 1.225
G = 9.81

# ---------- Лаборатория ----------

def wind_power(v: float, d: float, cp: float) -> float:
    """P = ½ρAv³Cp, W."""
    return 0.5 * RHO_AIR * math.pi * d ** 2 / 4 * v ** 3 * cp


def pv_power(g: float, area: float, eff: float) -> float:
    return g * area * eff


def hydro_power(q: float, h: float, eff: float) -> float:
    return eff * 1000 * G * q * h


def carnot(t_hot_c: float, t_cold_c: float) -> float:
    return 1 - (t_cold_c + 273.15) / (t_hot_c + 273.15)


def fmt_w(w: float) -> str:
    for div, unit in ((1e9, "GW"), (1e6, "MW"), (1e3, "kW")):
        if w >= div:
            return f"{w / div:,.3g} {unit}".replace(",", " ")
    return f"{w:,.3g} W"

# ---------- Диспечер ----------

DISPATCH = [  # ключ, име, цвят, макс GW, g CO2/kWh (жизнен цикъл)
    ("n", "Ядрена", "#7b5cd6", 4.0, 12),
    ("w", "Вятър", "#4fb3c9", 6.0, 11),
    ("s", "Слънце", "#f2b705", 12.0, 48),
    ("b", "Батерии (4 ч)", "#2ba36b", 4.0, 0),
    ("h", "ВЕЦ", "#2f6fd0", 3.5, 24),
    ("c", "Въглища", "#6b6b6b", 4.0, 820),
    ("g", "Газ", "#e07a2e", 4.0, 490),
]
PRESETS = {
    "Днешна България (прибл.)": dict(n=2, w=.7, s=4, b=.5, h=2.5, c=2.5, g=.6),
    "Без въглища": dict(n=2, w=1.5, s=5, b=1, h=2, c=0, g=1.5),
    "Само ВЕИ + съхранение": dict(n=0, w=3, s=8, b=2, h=2, c=0, g=0),
}
SEASONS = {"Зима, тих ден": "wc", "Зима, ветровит ден": "ww", "Лято, тих ден": "sc", "Лято, ветровит ден": "sw"}


def profiles(season: str):
    winter, windy = season[0] == "w", season[1] == "w"
    dem, sol, wnd = [], [], []
    for h in range(24):
        x = h + .5
        if winter:
            d = 4.3 + 1.3 * math.exp(-((x - 8.5) / 2) ** 2) + 1.6 * math.exp(-((x - 18.5) / 2.3) ** 2) + .6 * (7 < x < 22)
            r, st, pk = 7.5, 17, .38
        else:
            d = 3.6 + 1.2 * math.exp(-((x - 14) / 4) ** 2) + 1.3 * math.exp(-((x - 21) / 1.8) ** 2)
            r, st, pk = 6, 20.5, .72
        dem.append(d)
        sol.append(pk * math.sin(math.pi * (x - r) / (st - r)) if r < x < st else 0.0)
        base = (.5, .15) if windy else (.08, .04)
        wnd.append(base[0] + base[1] * math.sin(x / 24 * 2 * math.pi + (1 if windy else 0)))
    return dem, sol, wnd


def dispatch(cap: dict, season: str):
    """Почасово разпределение. Връща DataFrame (GW) и показатели."""
    dem, sol, wnd = profiles(season)
    soc, bcap, hb = 0.0, cap["b"] * 4, cap["h"] * 8
    rows = []
    for h in range(24):
        d, n, s, w = dem[h], cap["n"] * .92, cap["s"] * sol[h], cap["w"] * wnd[h]
        v = n + s + w
        o = dict(hour=h, demand=d, n=0., s=0., w=0., b=0., h=0., c=0., g=0., charge=0., curtail=0., unmet=0., R=0.)
        if v >= d:
            f = d / v
            o.update(n=n * f, s=s * f, w=w * f)
            ex = v - d
            o["charge"] = min(ex, cap["b"], (bcap - soc) / .9)
            soc += o["charge"] * .9
            o["curtail"] = ex - o["charge"]
        else:
            o.update(n=n, s=s, w=w)
            r = d - v
            o["b"] = min(r, cap["b"], soc)
            soc -= o["b"]
            o["R"] = r - o["b"]
        rows.append(o)
    # ВЕЦ се пази за пиковите часове
    for o in sorted(rows, key=lambda r: -r["R"]):
        o["h"] = min(o["R"], cap["h"], hb)
        hb -= o["h"]
        o["R"] -= o["h"]
    em = lc = tot = 0.0
    for o in rows:
        r = o["R"]
        o["c"] = min(r, cap["c"]); r -= o["c"]
        o["g"] = min(r, cap["g"]); r -= o["g"]
        o["unmet"] = r
        for k, _, _, _, f in DISPATCH:
            em += o[k] * f
            if f < 100:
                lc += o[k]
        tot += o["demand"] - o["unmet"]
    df = pd.DataFrame(rows)
    kpi = dict(intensity=em / tot if tot else 0, lowcarbon=lc / tot if tot else 0,
               unmet=df["unmet"].sum(), curtail=df["curtail"].sum())
    return df, kpi

# ---------- Мрежа ----------

def line_loss(p_mw: float, l_km: float, u_kv: float, r_per_km: float = .03) -> float:
    """Загуби, MW: P²R/U² (трифазно, без реактивна мощност)."""
    return (p_mw * 1e6) ** 2 * (r_per_km * l_km) / (u_kv * 1e3) ** 2 / 1e6


def freq_sim(s_mw: float, dp_mw: float, h_s: float, t_end: float = 40, dt: float = .05):
    """Честота след внезапна загуба на мощност. Връща (t, f, събития UFLS)."""
    reserve = 3000 if s_mw > 1e5 else 200
    f, shed, steps = 50.0, 0.0, [49.0, 48.8, 48.6, 48.4]
    ts, fs, ev = [], [], []
    t = 0.0
    while t <= t_end:
        rt = min(reserve, dp_mw) * min(1, t / 30)
        relief = -.02 * s_mw * (f - 50)
        if steps and f <= steps[0]:
            steps.pop(0); shed += .05 * s_mw; ev.append((t, f))
        f = min(50.5, f + (-dp_mw + rt + relief + shed) * 50 / (2 * h_s * s_mw) * dt)
        ts.append(t); fs.append(f)
        t += dt
    return ts, fs, ev

# ---------- Пазар ----------

def merit_order(demand: float, solar: float, gas: float, co2: float):
    plants = [
        ("Слънце", solar, 0, "#f2b705"), ("Вятър", .5, 0, "#4fb3c9"), ("Ядрена", 2, 10, "#7b5cd6"),
        ("ВЕЦ", 1.5, 70, "#2f6fd0"), ("Лигнит", 2.5, 12 + 1.2 * co2, "#6b6b6b"),
        ("Газ, комб. цикъл", 1, gas / .55 + .37 * co2, "#e07a2e"),
        ("Пикова газова турбина", .5, gas / .38 + .53 * co2, "#c0392b"),
    ]
    plants = sorted([p for p in plants if p[1] > 0], key=lambda p: p[2])
    acc, price, setter, out = 0.0, None, None, []
    for name, capg, cost, col in plants:
        used = max(0.0, min(capg, demand - acc))
        if used > 0 and price is None and acc + capg >= demand - 1e-9:
            price, setter = cost, name
        out.append(dict(name=name, cap=capg, cost=cost, color=col, start=acc, used=used))
        acc += capg
    return pd.DataFrame(out), price, setter
