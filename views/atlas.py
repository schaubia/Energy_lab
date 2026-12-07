import streamlit as st

from core.data import GROUPS, SOURCES
from core.ui import hbar, try_box

st.title("Атлас на източниците")
st.markdown("13 начина да получим или съхраним енергия. Избери източник: ще видиш веригата на превръщане "
            "стъпка по стъпка, ключовата формула, колко често работи централата и пример от България.")

names = [s["n"] for s in SOURCES]
pick = st.pills("Източник", names, default="Слънце (PV)") if hasattr(st, "pills") else st.radio("Източник", names, horizontal=True, index=6)
s = next(x for x in SOURCES if x["n"] == (pick or "Слънце (PV)"))

st.subheader(f"{s['n']}  ·  {GROUPS[s['g']]}")
cols = st.columns(4)
for i, (col, step) in enumerate(zip(cols, s["how"]), 1):
    col.markdown(f"**{i}.** {step}")
st.code(s["f"], language=None)
a, b = st.columns(2)
a.metric("Емисии (жизнен цикъл)", f"{s['co2']} g CO₂/kWh" if s["co2"] is not None else "зависи от източника")
b.metric("Капацитетен фактор", f"{s['cf'][0]}–{s['cf'][1]}%" if s["cf"] else "—")
st.markdown(f"**В България:** {s['bg']}  \n**Плюсове:** {s['p']}  \n**Минуси:** {s['m']}")

st.divider()
c1, c2 = st.columns(2)
with c1:
    st.subheader("Емисии през целия жизнен цикъл, g CO₂-екв./kWh")
    st.caption("Медиани на IPCC (AR5, 2014): строителство, гориво, експлоатация и извеждане от експлоатация.")
    rows = sorted([x for x in SOURCES if x["co2"] is not None], key=lambda x: -x["co2"])
    st.plotly_chart(hbar([x["n"] for x in rows], [x["co2"] for x in rows], [x["c"] for x in rows]), use_container_width=True)
with c2:
    st.subheader("Капацитетен фактор, %")
    st.caption("Типичен диапазон. 1 MW при 15% дава 1 × 8 760 h × 0,15 ≈ 1 314 MWh за година.")
    rows = sorted([x for x in SOURCES if x["cf"]], key=lambda x: -x["cf"][1])
    st.plotly_chart(hbar([x["n"] for x in rows], [sum(x["cf"]) / 2 for x in rows], [x["c"] for x in rows],
                         text=[f"{x['cf'][0]}–{x['cf'][1]}%" for x in rows]), use_container_width=True)

try_box("Сравни „Слънце (PV)“ и „Ядрена“. Колко MW слънчеви панели трябват, за да произведат за година "
        "колкото 1 000 MW ядрен блок? (Раздели капацитетните фактори: ~90% / 15%.)")
