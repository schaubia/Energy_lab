import math

import plotly.graph_objects as go
import streamlit as st

from core.models import freq_sim, line_loss
from core.ui import CU, hbar, layout, nf, try_box

st.title("Пренос и мрежи: как токът стига до контакта")
st.markdown("Мрежата е като пътна система: магистрали с високо напрежение и все по-малки улици към дома. "
            "Напрежението се сменя с **трансформатори**, които работят само с **променлив ток**. Това е основната причина мрежите да са AC.")
for col, (u, t) in zip(st.columns(5), [("15–24 kV", "Генератор"), ("400 / 220 kV", "Пренос (ЕСО)"), ("110 kV", "Регионални линии"),
                                        ("20 kV", "Разпределение"), ("400 / 230 V", "Твоят контакт")]):
    col.metric(t, u)

t1, t2 = st.tabs(["Загуби в линиите", "50 Hz: пулсът на мрежата"])
with t1:
    st.latex(r"I = \frac{P}{\sqrt3\,U} \qquad P_{загуби} = 3 I^2 R = \frac{P^2 R}{U^2}")
    c1, c2 = st.columns([1, 1.4])
    p = c1.slider("Пренасяна мощност, MW", 10, 2000, 500, 10)
    l_km = c1.slider("Дължина, km", 10, 500, 200, 10)
    u = c1.select_slider("Напрежение, kV", [20, 110, 220, 400], 400)
    loss = line_loss(p, l_km, u)
    c2.metric("Загуби", "невъзможно" if loss >= p else f"{nf(loss, 1)} MW ({nf(loss / p * 100, 1)}%)")
    c2.caption(f"Ток във всяка фаза ≈ {nf(p * 1e6 / (math.sqrt(3) * u * 1e3))} A, съпротивление {nf(.03 * l_km, 1)} Ω.")
    vals = [min(100, line_loss(p, l_km, k) / p * 100) for k in (20, 110, 220, 400)]
    c2.plotly_chart(hbar([f"{k} kV" for k in (20, 110, 220, 400)], vals,
                         [CU if k == u else "#9aa6ab" for k in (20, 110, 220, 400)], "%"), use_container_width=True)
    st.caption("Опростено: един и същ проводник 0,03 Ω/km за честно сравнение, без реактивна мощност.")
with t2:
    st.latex(r"\frac{df}{dt} = \frac{\Delta P \cdot 50}{2 H S}")
    c1, c2 = st.columns([1, 1.4])
    s = c1.radio("Синхронна система", ["Изолирана България (≈ 6 GW)", "Континентална Европа (≈ 300 GW)"], index=1)
    s_mw = 6000 if s.startswith("Изол") else 300000
    dp = c1.slider("Внезапно изключена мощност ΔP, MW", 100, 3000, 1000, 100)
    hs = c1.slider("Инерция H, s (по-малко при много слънце и вятър)", 1.0, 8.0, 5.0, .5)
    rocof = dp * 50 / (2 * hs * s_mw)
    ts, fs, ev = freq_sim(s_mw, dp, hs)
    c2.metric("Начална скорост на падане", f"{nf(rocof, 3)} Hz/s")
    c2.caption(f"Без резерви 49,0 Hz се достига за {nf(1 / rocof, 1)} s. Най-ниска честота: {nf(min(fs), 3)} Hz"
               + (" – с изключване на потребители." if ev else "."))
    fig = go.Figure(go.Scatter(x=ts, y=fs, line_color=CU, name="честота"))
    for y, col, t in [(50, "#9aa6ab", "50"), (49.8, "#e5a00d", "49,8 – резерви"), (49, "#d9534f", "49,0 – изключване на товари")]:
        fig.add_hline(y=y, line_dash="dot", line_color=col, annotation_text=t)
    if ev:
        fig.add_scatter(x=[e[0] for e in ev], y=[e[1] for e in ev], mode="markers", marker=dict(color="#d9534f", size=10), name="UFLS")
    fig.update_xaxes(title="s"); fig.update_yaxes(title="Hz")
    c2.plotly_chart(layout(fig, 300, showlegend=False), use_container_width=True)
    st.caption("Учебен модел. В Европа първичният резерв е оразмерен за загуба на 3 000 MW, пълно действие до 30 s.")

try_box("1) 500 MW на 200 km при 110 kV и после при 400 kV: загубите падат ~13 пъти ((400/110)² ≈ 13). "
        "2) „Изолирана България“ и 1 000 MW (един блок на Козлодуй), после намали инерцията.")
