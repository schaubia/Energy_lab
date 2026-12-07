"""Общи помощни функции за интерфейса."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from core.data import DEFAULT_PRICES
from core.finance import Result

CU = "#b4521f"


def nf(x: float, d: int = 0) -> str:
    """Число в български формат: 12 345,6."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


def eu(x: float) -> str:
    return f"{nf(round(x))} €"


def try_box(text: str):
    st.info(f"**Опитай:** {text}", icon="🧪")


def layout(fig: go.Figure, h: int = 340, **kw) -> go.Figure:
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.2), **kw)
    return fig


def hbar(labels, values, colors, suffix="", h=None, text=None):
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors,
                           text=text or [f"{nf(v, 0 if v >= 10 else 1)}{suffix}" for v in values],
                           textposition="outside", cliponaxis=False))
    fig.update_yaxes(autorange="reversed")
    return layout(fig, h or 40 * len(labels) + 60)


# ---------- Цени, общи за калкулаторите ----------

def prices() -> dict:
    for k, v in DEFAULT_PRICES.items():
        st.session_state.setdefault(f"p_{k}", float(v))
    return {k: st.session_state[f"p_{k}"] for k in DEFAULT_PRICES}


def e_mix(p: dict) -> float:
    sh = min(100, max(0, p["eS"])) / 100
    return p["eD"] * (1 - sh) + p["eN"] * sh


# ---------- Финансови резултати ----------

def show_result(r: Result, years: int, rate_pct: float):
    c = st.columns(4)
    c[0].metric("Срок на изплащане", "не се изплаща" if r.payback is None else f"{nf(r.payback, 1)} год.")
    c[1].metric(f"NPV при {nf(rate_pct, 1)}%", eu(r.npv))
    c[2].metric("IRR (годишна доходност)", "—" if r.irr is None else (">100%" if r.irr >= 1 else f"{nf(r.irr * 100, 1)}%"))
    c[3].metric(f"Нето за {years} год.", eu(r.net))
    fig = go.Figure(go.Bar(x=list(range(len(r.cumulative))), y=r.cumulative,
                           marker_color=["#2e8b57" if v >= 0 else "#c0503a" for v in r.cumulative],
                           hovertemplate="Година %{x}: %{y:,.0f} €<extra></extra>"))
    fig.update_xaxes(title="години")
    fig.update_yaxes(title="натрупано, €")
    st.plotly_chart(layout(fig, 260), use_container_width=True)
