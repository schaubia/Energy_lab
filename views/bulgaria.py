import streamlit as st

from core.data import BG_MIX, BG_SOURCES
from core.ui import hbar

st.title("Откъде идва токът в България")
c1, c2 = st.columns([1.3, 1])
with c1:
    st.caption("Дял от производството за последните 12 месеца (ноември 2025 – октомври 2026), закръглено.")
    st.plotly_chart(hbar([x[0] for x in BG_MIX], [x[1] for x in BG_MIX], [x[2] for x in BG_MIX], "%"), use_container_width=True)
with c2:
    st.subheader("Какво се промени")
    st.markdown("Ядрената енергия остава най-големият източник, а слънцето вече почти се изравни с въглищата. През 2025 г. "
                "ВЕИ общо за пръв път надминаха въглищата и станаха втори източник след АЕЦ. При обедните излишъци "
                "ЕСО понякога ограничава ВЕИ, а големите батерии започнаха да изместват енергия към вечерта – същото, "
                "което виждаш в играта „Диспечер“.")
st.markdown("**Източници:**  \n" + "  \n".join(f"- [{t}]({u})" for t, u in BG_SOURCES))
