import plotly.graph_objects as go
import streamlit as st

from core.models import carnot, fmt_w, hydro_power, pv_power, wind_power
from core.ui import CU, hbar, layout, nf, try_box

st.title("Лаборатория: физиката с плъзгачи")
st.markdown("Четири формули, които обясняват повечето централи. Мести плъзгачите и следи резултата. "
            "Особено внимание: вятърът расте с **куба** на скоростта.")
HOUSE = 4000  # kWh/год, средно домакинство (приблизително)

t1, t2, t3, t4 = st.tabs(["Вятър", "Слънце", "ВЕЦ", "Топлинна машина"])
with t1:
    st.latex(r"P = \tfrac12 \rho A v^3 C_p")
    c1, c2 = st.columns([1, 1.4])
    v = c1.slider("Скорост на вятъра v, m/s", 0.0, 25.0, 8.0, .5)
    d = c1.slider("Диаметър на ротора, m", 10, 170, 120, 5)
    cp = c1.slider("Cp (макс. 0,593 – граница на Бец)", .10, .593, .45, .01)
    p = wind_power(v, d, cp)
    c2.metric("Мощност", fmt_w(p))
    c2.caption(f"При капацитетен фактор 30%: ≈ {nf(p * 8760 * .3 / 1e3 / HOUSE)} домакинства за година.")
    xs = [x / 2 for x in range(51)]
    fig = go.Figure(go.Scatter(x=xs, y=[wind_power(x, d, cp) / 1e6 for x in xs], line_color="#4fb3c9"))
    fig.add_scatter(x=[v], y=[p / 1e6], mode="markers", marker=dict(size=12, color=CU), showlegend=False)
    fig.update_xaxes(title="v, m/s"); fig.update_yaxes(title="MW")
    c2.plotly_chart(layout(fig, 250, showlegend=False), use_container_width=True)
    st.caption("Реалните турбини спират да растат над номиналната мощност (~12 m/s) и се изключват при буря (~25 m/s).")
with t2:
    st.latex(r"P = G \cdot A \cdot \eta")
    c1, c2 = st.columns([1, 1.4])
    g = c1.slider("Облъчване G, W/m² (ясен обед ≈ 1 000)", 0, 1100, 1000, 50)
    a = c1.slider("Площ, m²", 2, 200, 50, 2)
    e = c1.slider("КПД на панела", .05, .30, .21, .01)
    c2.metric("Пикова мощност", fmt_w(pv_power(g, a, e)))
    kwp = a * e
    c2.markdown(f"Инсталирана мощност ≈ **{nf(kwp, 1)} kWp** → около **{nf(kwp * 1300)} kWh/година** "
                f"≈ {nf(kwp * 1300 / HOUSE, 1)} домакинства (ориентир ~1 300 kWh на kWp в България).")
with t3:
    st.latex(r"P = \eta \rho g Q H")
    c1, c2 = st.columns([1, 1.4])
    q = c1.slider("Дебит Q, m³/s", .5, 200.0, 10.0, .5)
    h = c1.slider("Пад H, m", 2, 800, 100, 2)
    eh = c1.slider("КПД на турбината", .5, .95, .9, .01)
    ph = hydro_power(q, h, eh)
    c2.metric("Мощност", fmt_w(ph))
    c2.caption("1 m³ вода, паднала 100 m: m·g·h = 1 000 × 9,81 × 100 ≈ 0,98 MJ ≈ 0,27 kWh.")
with t4:
    st.latex(r"\eta_{Carnot} = 1 - T_{студ} / T_{гор}")
    c1, c2 = st.columns([1, 1.4])
    th = c1.slider("Горещ източник, °C", 100, 1500, 550, 10)
    tc = c1.slider("Охлаждане, °C", 0, 60, 25, 1)
    ce = carnot(th, tc) * 100
    c2.metric("Максимален теоретичен КПД", f"{nf(ce)}%")
    c2.plotly_chart(hbar(["Карно (теория)", "АЕЦ, пара ~300 °C", "Въглищна, пара ~550 °C", "Газ, комб. цикъл"],
                         [ce, 33, 40, 60], [CU, "#7b5cd6", "#4a4a4a", "#e07a2e"], "%"), use_container_width=True)
    st.caption("Температурите се вземат в келвини: T(K) = T(°C) + 273,15. Реалните централи постигат ~60–70% от границата на Карно.")

try_box("1) Смени v от 5 на 10 m/s: мощността расте 8 пъти (2³). 2) Вдигни горещия източник от 300 на 600 °C: "
        "затова газовите турбини (над 1 300 °C) са по-ефективни от АЕЦ с пара около 300 °C.")
