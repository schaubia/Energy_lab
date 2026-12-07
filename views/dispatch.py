import plotly.graph_objects as go
import streamlit as st

from core.models import DISPATCH, PRESETS, SEASONS, dispatch
from core.ui import layout, nf, try_box

st.title("Игра „Диспечер“: опази светлините 24 часа")
st.markdown("Ти управляваш системата за едно денонощие. Подреждане: ядрена, слънце и вятър → батерии → ВЕЦ "
            "(водата стига за ~8 часа на пълна мощност и се пази за пиковете) → въглища → газ. "
            "**Цел: 0 недоставена енергия и под 150 g CO₂/kWh.**")

for k, v in PRESETS["Днешна България (прибл.)"].items():
    st.session_state.setdefault(f"cap_{k}", float(v))

cols = st.columns(len(PRESETS))
for col, (name, caps) in zip(cols, PRESETS.items()):
    if col.button(name, use_container_width=True):
        for k, v in caps.items():
            st.session_state[f"cap_{k}"] = float(v)

left, right = st.columns([1, 2.2])
with left:
    season = SEASONS[st.selectbox("Сезон и време", list(SEASONS))]
    cap = {k: st.slider(f"{name}, GW", 0.0, mx, step=.1, key=f"cap_{k}") for k, name, _, mx, _ in DISPATCH}

df, kpi = dispatch(cap, season)
with right:
    c = st.columns(4)
    c[0].metric("g CO₂/kWh", nf(kpi["intensity"]))
    c[1].metric("Нисковъглеродна", f"{nf(kpi['lowcarbon'] * 100)}%")
    c[2].metric("GWh недоставени", nf(kpi["unmet"], 2))
    c[3].metric("GWh излишък", nf(kpi["curtail"], 2))
    fig = go.Figure()
    for k, name, col, _, _ in DISPATCH:
        fig.add_bar(x=df["hour"], y=df[k], name=name, marker_color=col)
    fig.add_bar(x=df["hour"], y=df["charge"], name="Зареждане", marker_color="rgba(43,163,107,.4)")
    fig.add_bar(x=df["hour"], y=df["curtail"], name="Излишък", marker_color="rgba(154,166,171,.45)")
    fig.add_bar(x=df["hour"], y=df["unmet"], name="Недостиг", marker_color="rgba(255,122,107,.85)")
    fig.add_scatter(x=df["hour"], y=df["demand"], name="Потребление", line=dict(color="#111", width=3, shape="hvh"))
    fig.update_layout(barmode="stack", bargap=.08)
    fig.update_xaxes(title="час", dtick=3); fig.update_yaxes(title="GW")
    st.plotly_chart(layout(fig, 420), use_container_width=True)
    if kpi["unmet"] > .01:
        st.error(f"**Тъмнина!** {nf(kpi['unmet'], 2)} GWh не стигнаха до потребителите. Добави управляема мощност или съхранение.")
    elif kpi["intensity"] < 150:
        st.success(f"**Успех.** Интензитет {nf(kpi['intensity'])} g CO₂/kWh."
                   + (f" Но изхвърляш {nf(kpi['curtail'], 2)} GWh излишък: би ли помогнала още батерия?" if kpi["curtail"] > .5 else ""))
    else:
        st.warning(f"**Светлините светят**, но интензитетът е {nf(kpi['intensity'])} g/kWh. Замени част от въглищата и газа.")

st.caption("Опростен модел: профилите на потребление, слънце и вятър са приблизителни, в мащаба на България (~3,5–6,5 GW). "
           "Без внос/износ, мрежови ограничения и минимална мощност на въглищните блокове.")
try_box("1) „Само ВЕИ + съхранение“ и „Зима, тих ден“: виж вечерната дупка. 2) Колко GW батерии трябват, за да изчезне? "
        "3) Лято с 10 GW слънце без батерии: какво става по обед?")
