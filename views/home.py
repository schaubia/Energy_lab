import plotly.graph_objects as go
import streamlit as st

from core.data import CHAINS, EQUIV, UNITS
from core.ui import CU, layout, nf, try_box

st.title("Енергийна лаборатория")
st.markdown(
    "Учебен път в стъпки: **единици → източници → физика с плъзгачи → балансиране на мрежата → "
    "пренос и честота → цена на тока → българският микс → тест**. Страницата *Твоите сметки* "
    "смята реални разходи и рентабилност. Започни оттук: въведи количество енергия и виж на какво се равнява."
)

c1, c2 = st.columns([1, 1.6])
with c1:
    val = st.number_input("Количество", min_value=0.0, value=1.0, step=1.0)
    unit = st.selectbox("Единица", list(UNITS), index=list(UNITS).index("литра бензин"))
    st.markdown(
        "**Енергия ≠ мощност.** Енергията (J, kWh) е *количество*. Мощността (W) е *скорост*: "
        "колко енергия за секунда. 1 W = 1 J/s. Печка 2 kW за 3 часа = 2 × 3 = **6 kWh**."
    )
with c2:
    joules = val * UNITS[unit]
    st.metric("Това е", f"{nf(joules / 3.6e6, 3)} kWh")
    cols = st.columns(2)
    for i, (div, label) in enumerate(EQUIV):
        x = joules / div
        cols[i % 2].markdown(f"**{nf(x, 2 if x < 100 else 0)}** {label}")

try_box("Избери „литра бензин“ = 50 (един резервоар). Колко km би изминал електромобил със същата енергия? "
        "После „хляба“ = 1: колко време би работила печката?")

st.header("Енергийната верига: колко стига до целта")
st.markdown("Всяко превръщане губи част от енергията (предимно като топлина). Затова се различават **първична** "
            "(въглищата в земята), **крайна** (токът в контакта) и **полезна** енергия (движение, светлина).")
cols = st.columns(2)
for col, (name, steps) in zip(cols, CHAINS.items()):
    fig = go.Figure(go.Bar(x=[s[1] for s in steps], y=[s[0] for s in steps], orientation="h",
                           marker_color=CU, text=[str(s[1]) for s in steps], textposition="outside"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, 115], title="единици енергия от 100")
    col.subheader(name)
    col.plotly_chart(layout(fig, 230), use_container_width=True)
st.caption("Стойностите са типични закръглени ориентири, не точни данни за конкретен модел.")
