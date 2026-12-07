import plotly.graph_objects as go
import streamlit as st

from core.models import merit_order
from core.ui import CU, layout, nf, try_box

st.title("Цената на тока: кой я определя")
st.markdown("Борсата за следващия ден (в България БНЕБ / IBEX) работи по **merit order**. Производителите офертират "
            "по **пределния си разход** (гориво + CO₂). Офертите се нареждат от най-евтината нагоре, докато покрият потреблението. "
            "**Последната нужна централа определя цената за всички.**")

MP = {"Зимна вечер": (6.5, 0.0, 35, 80), "Летен обед": (4.5, 5.0, 35, 80), "Газова криза (като 2022)": (7.0, 0.0, 200, 80)}
for k, v in zip(("m_d", "m_s", "m_g", "m_c"), MP["Зимна вечер"]):
    st.session_state.setdefault(k, v)
for col, (name, vals) in zip(st.columns(3), MP.items()):
    if col.button(name, use_container_width=True):
        for k, v in zip(("m_d", "m_s", "m_g", "m_c"), vals):
            st.session_state[k] = v

c1, c2 = st.columns([1, 2])
with c1:
    d = st.slider("Потребление в този час, GW", 3.0, 8.0, step=.1, key="m_d")
    s = st.slider("Налично слънце, GW", 0.0, 6.0, step=.1, key="m_s")
    g = st.slider("Цена на газа, €/MWh топлина", 10, 250, step=5, key="m_g")
    co2 = st.slider("Цена на CO₂, €/тон", 0, 150, step=5, key="m_c")
    st.caption("Стойностите при зареждане са примерни.")
df, price, setter = merit_order(d, s, g, co2)
with c2:
    m = st.columns(2)
    m[0].metric("Пазарна цена, €/MWh", "таван (недостиг)" if price is None else nf(price))
    m[1].metric("Определя цената", setter or "Недостиг!")
    fig = go.Figure()
    for _, r in df.iterrows():
        fig.add_bar(x=[r["start"] + r["cap"] / 2], y=[max(r["cost"], 2)], width=[r["cap"] * .97], name=r["name"],
                    marker_color=r["color"], opacity=1 if r["start"] < d else .35,
                    hovertemplate=f"{r['name']}: {nf(r['cap'], 1)} GW, {nf(r['cost'])} €/MWh<extra></extra>")
    fig.add_vline(x=d, line_width=3, line_color="#111", annotation_text="потребление")
    if price is not None:
        fig.add_hline(y=price, line_dash="dash", line_color=CU, annotation_text=f"цена {nf(price)} €/MWh")
    fig.update_xaxes(title="GW (натрупано)"); fig.update_yaxes(title="€/MWh")
    st.plotly_chart(layout(fig, 380), use_container_width=True)

tab = df.assign(**{"Работи, GW": df["used"].round(2),
                   "Печалба над разхода, €/MWh": [round(price - c) if (u > 0 and price is not None) else None for c, u in zip(df["cost"], df["used"])]})
st.dataframe(tab.rename(columns={"name": "Централа", "cap": "Мощност, GW", "cost": "Пределен разход, €/MWh"})
             [["Централа", "Мощност, GW", "Пределен разход, €/MWh", "Работи, GW", "Печалба над разхода, €/MWh"]]
             .round(1), hide_index=True, use_container_width=True)
st.caption("Учебен модел с примерни мощности в мащаба на България. Лигнит ≈ 12 €/MWh + 1,2 t CO₂/MWh; газ комб. цикъл: "
           "газ/0,55 + 0,37 t CO₂; пикова турбина: газ/0,38 + 0,53 t CO₂. ВЕЦ офертира по „стойността на водата“.")

f = st.columns(4)
f[0].metric("Интервал на търговия", "15 минути", help="От 1 октомври 2025 г. в целия европейски пазар ден напред")
f[1].metric("Средна цена 2025, BG", "≈ 106 €/MWh", help="Electricity Maps")
f[2].metric("Часове с отрицателна цена 2025", "164", help="В 40 дни; най-ниската около −100 €/MWh")
f[3].metric("Слънцето > цялото потребление", "юни 2025", help="За първи път в определени часове")
st.markdown("**Какво има в сметката ти:** борсовата цена е само част от нея. Към нея се добавят мрежови такси "
            "(пренос и разпределение), такси и ДДС. Затова двойно по-скъпа борса не означава двойно по-скъпа сметка.")
try_box("1) „Газова криза“: колко печели ядрената централа над разхода си? 2) CO₂ от 20 на 100 €/t: лигнитът минава зад газа. "
        "3) „Летен обед“ + слънце 6 GW: цената пада до 0.")
st.caption("Източници: [Европейска комисия](https://energy.ec.europa.eu/news/eu-electricity-trading-day-ahead-markets-becomes-more-dynamic-2025-10-01_en) · "
           "[Electricity Maps 2025](https://www.electricitymaps.com/grid-in-review-2025/bulgaria) · "
           "[Balkan Green Energy News](https://balkangreenenergynews.com/solar-power-exceeds-bulgarias-entire-electricity-demand-for-first-time/)")
