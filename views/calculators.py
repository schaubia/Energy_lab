import pandas as pd
import streamlit as st

from core.data import (ANY_PRESETS, APPLIANCES, CO2_KG, DEFAULT_PRICES, HEAT_SYSTEMS, HW_SYSTEMS,
                       PRICE_NOTES, PRICE_SOURCES)
from core.finance import analyze, flows
from core.ui import e_mix, eu, hbar, nf, prices, show_result, try_box

st.title("Твоите сметки: рентабилно ли е?")
st.markdown("Шест калкулатора с едни и същи общи цени и една и съща финансова логика. Цената на тока е реалната "
            "от 1 юли 2026 г. Полетата с „примерно“ смени с офертите, които имаш.")

with st.expander("Как да четеш резултатите: 4 числа, обяснени с пример"):
    st.markdown("""Пример: плащаш **1 000 €** днес, уредът спестява **200 €/год** в продължение на 10 години.
1. **Срок на изплащане** = 1 000 / 200 = **5 години**: след толкова време си си върнала парите.
2. **Нето за периода** = 10 × 200 − 1 000 = **1 000 €**, ако просто събереш парите.
3. **NPV (нетна сегашна стойност)**: 200 € след 8 години струват по-малко от 200 € днес, защото днешните пари можеш да вложиш другаде. При 4%: 200 / 1,04⁸ ≈ 146 €. Събираш всички години и вадиш инвестицията: ≈ **622 €**. Положителна NPV = по-добре от алтернативата при 4%.
4. **IRR**: годишната „лихва“, която носи инвестицията. Тук ≈ **15%**. Сравни я с депозит или с лихвата по кредит.""")

# ---------- Общи цени ----------
LABELS = dict(eD="Ток дневна, €/kWh с ДДС", eN="Ток нощна, €/kWh с ДДС", eS="Дял на нощна тарифа (отопление), %",
              pG="Природен газ, €/kWh", pW="Дърва, € / пространствен m³", pP="Пелети, € / тон", pT="Парно, €/MWh с ДДС",
              fB="Бензин, €/л", fD="Дизел, €/л", fC="Публично зареждане, €/kWh", gE="Поскъпване на енергията, %/год",
              gR="Дисконтов процент, %", gN="Хоризонт, години")
prices()
with st.expander("Общи цени и допускания (важат за всички калкулатори)", expanded=True):
    cols = st.columns(4)
    for i, k in enumerate(DEFAULT_PRICES):
        step = 1.0 if k in ("eS", "pW", "pP", "pT", "gN") else (.5 if k in ("gE", "gR") else .001)
        cols[i % 4].number_input(LABELS[k], key=f"p_{k}", step=step, format="%.0f" if step == 1.0 else ("%.1f" if step == .5 else "%.4f"),
                                 help=PRICE_NOTES.get(k))
    st.caption("Наведи мишката над „?“, за да видиш източника. Без бележка = твое допускане.")
P = prices()
N, R, ESC = int(P["gN"]), P["gR"] / 100, P["gE"] / 100


def growth_sum(n, e):
    return sum((1 + e) ** t for t in range(n))


tabs = st.tabs(["Отопление", "Слънчеви панели", "Топла вода", "Електромобил", "Всякаква инвестиция", "Уред"])

# ---------- Отопление ----------
with tabs[0]:
    st.info("**Видове термопомпи.** Всички изпомпват топлина отвън навътре: **COP = топлина / ток**. Колкото по-топъл е "
            "източникът и по-хладна водата в радиаторите, толкова по-висок е COP. **Земя-вода** (земята е ~12 °C) и "
            "**вода-вода** (кладенец) имат по-висок SCOP от **въздух-вода**. **Подовото** (~35 °C) е по-добро от радиаторите "
            "(~55 °C). **Въздух-въздух** е най-евтина за монтаж, но не топли вода.")
    c1, c2 = st.columns([1, 1.6])
    with c1:
        area = st.number_input("Отоплявана площ, m²", 10, 2000, 100, key="h_area")
        ins = st.selectbox("Изолация", {"Стара, без изолация (~200 kWh/m²)": 200, "Частично изолирана (~140)": 140,
                                        "Добре изолирана (~80)": 80, "Нова, енергоефективна (~45)": 45}.items(),
                           index=1, format_func=lambda x: x[0], key="h_ins")[1]
        own = st.number_input("Или своя годишна топлина, kWh (0 = изчисли)", 0, 200000, 0, key="h_own")
        names = [s[1] for s in HEAT_SYSTEMS]
        now = st.selectbox("Сега", names, index=9, key="h_now")
        new = st.selectbox("Обмислям", names, index=0, key="h_new")
        sub = st.number_input("Субсидия, €", 0, 100000, 0, key="h_sub")
    Q = own or area * ins
    base = pd.DataFrame([dict(Система=s[1], тип=s[2], КПД=s[3], Инвестиция=s[4], Поддръжка=s[5]) for s in HEAT_SYSTEMS])
    st.caption("Редактирай КПД/SCOP, инвестиция и поддръжка директно в таблицата.")
    ed = st.data_editor(base, key="h_tab", hide_index=True, use_container_width=True, disabled=["Система", "тип"],
                        column_config={"тип": None, "КПД": st.column_config.NumberColumn("КПД / SCOP", step=.05, min_value=.05),
                                       "Инвестиция": st.column_config.NumberColumn("Инвестиция, €", step=100),
                                       "Поддръжка": st.column_config.NumberColumn("Поддръжка, €/год", step=10)})
    unit = dict(e=e_mix(P), n=P["eN"] * .85 + P["eD"] * .15, g=P["pG"], w=P["pW"] / 1500, p=P["pP"] / 4800, t=P["pT"] / 1000)
    ed = ed.assign(Енергия=lambda d: Q / d["КПД"] * d["тип"].map(unit))
    ed["Общо"] = ed["Инвестиция"] + (ed["Енергия"] + ed["Поддръжка"]) * growth_sum(N, ESC)
    ed["CO2"] = Q / ed["КПД"] * ed["тип"].map(CO2_KG) / 1000
    a, b = ed.set_index("Система").loc[now], ed.set_index("Система").loc[new]
    sav = (a["Енергия"] + a["Поддръжка"]) - (b["Енергия"] + b["Поддръжка"])
    inv = max(0, b["Инвестиция"] - sub)
    with c2:
        st.metric("Нужна топлина за отопление", f"{nf(Q)} kWh/год")
        st.markdown(f"Годишна икономия: **{eu(sav)}**, инвестиция след субсидия: **{eu(inv)}**. "
                    f"Най-евтино за {N} години: **{ed.loc[ed['Общо'].idxmin(), 'Система']}**.")
        show_result(analyze(flows(inv, sav, N, ESC), R), N, P["gR"])
    st.dataframe(ed[["Система", "Енергия", "Общо", "CO2"]].rename(columns={"Енергия": "Енергия, €/год", "Общо": f"Общо за {N} год., €", "CO2": "CO₂, t/год"})
                 .sort_values(f"Общо за {N} год., €").round({"Енергия, €/год": 0, f"Общо за {N} год., €": 0, "CO₂, t/год": 2}),
                 hide_index=True, use_container_width=True)
    st.caption("Ориентири; подовото не включва самото подово. Акумулиращите печки работят ~85% на нощна тарифа. "
               "CO₂: ток 0,35 kg/kWh, газ 0,20, парно 0,22, дърва и пелети ~0,03 (но с фини прахови частици). "
               "Дърва ≈ 1 500 kWh/пр. m³, пелети ≈ 4,8 kWh/kg.")

# ---------- Слънчеви панели ----------
with tabs[1]:
    c1, c2 = st.columns([1, 1.6])
    with c1:
        K = st.number_input("Мощност, kWp", .5, 100.0, 5.0, .5, key="pv_k")
        cost = st.number_input("Цена на системата, €/kWp (примерно)", 100, 3000, 850, 10, key="pv_c")
        yld = st.number_input("Добив, kWh на kWp", 500, 2000, 1317, key="pv_y", help="София, 36° на юг (PVGIS). Изток/запад ≈ −15%.")
        deg = st.number_input("Деградация, %/год", 0.0, 3.0, .5, .1, key="pv_d")
        mt = st.number_input("Поддръжка, €/год", 0, 2000, 50, key="pv_m")
        invr = st.number_input("Смяна на инвертора на 12-та година, €", 0, 10000, 800, key="pv_i")
        use = st.number_input("Годишно потребление, kWh", 0, 100000, 4500, key="pv_u")
        sc = st.slider("Самопотребление без батерия, %", 0, 100, 35, key="pv_s", help="Обикновено 25–40%")
        sell = st.number_input("Изкупна цена на излишъка, €/kWh (примерно)", 0.0, .5, .04, .005, format="%.3f", key="pv_p")
        bat = st.number_input("Батерия, kWh (0 = без)", 0.0, 100.0, 0.0, 1.0, key="pv_b")
        batc = st.number_input("Цена на батерията, €/kWh (примерно)", 0, 2000, 350, key="pv_bc")
        sub = st.number_input("Субсидия, €", 0, 100000, 0, key="pv_sub")
    prod = K * yld
    self0 = min(prod * sc / 100, use)
    ex0 = prod - self0
    shift = min(bat * .9 * 250, ex0, max(0, use - self0) * .7)
    own_use, export = self0 + shift, ex0 - shift
    yr1 = own_use * P["eD"] + export * sell
    inv = max(0, K * cost + bat * batc - sub)
    extra = {12: invr + bat * batc * .6}
    res = analyze(flows(inv, yr1, N, ESC, deg / 100, mt, extra), R)
    dc = inv + sum((mt + extra.get(t, 0)) / (1 + R) ** t for t in range(1, N + 1))
    de = sum(prod * (1 - deg / 100) ** (t - 1) / (1 + R) ** t for t in range(1, N + 1))
    with c2:
        st.markdown(f"Производство **{nf(prod)} kWh/год**. Ползваш сама **{nf(own_use)} kWh** "
                    f"({nf(own_use / max(prod, 1) * 100)}%, покрива {nf(own_use / max(use, 1) * 100)}% от потреблението ти), "
                    f"продаваш {nf(export)} kWh. Полза през 1-вата година: **{eu(yr1)}** при инвестиция {eu(inv)}.")
        show_result(res, N, P["gR"])
        st.caption(f"Себестойност на твоя соларен kWh (LCOE) ≈ {nf(dc / max(de, 1), 3)} €/kWh срещу {nf(P['eD'], 3)} €/kWh от мрежата."
                   + (f" Батерията премества ~{nf(shift)} kWh/год към вечерта; сменя се на 12-та година за ~60% от цената." if bat else ""))
    try_box("Сложи изкупна цена 0 и виж колко зависи сметката от самопотреблението. После добави батерия 10 kWh.")

# ---------- Топла вода ----------
with tabs[2]:
    c1, c2 = st.columns([1, 1.6])
    with c1:
        pers = st.number_input("Хора", 1, 20, 3, key="w_p")
        lit = st.number_input("Литра топла вода на човек на ден (50 °C)", 10, 200, 50, key="w_l")
        wn = st.slider("Дял на нагряването по нощна тарифа, %", 0, 100, 70, key="w_n")
        wf = st.slider("Дял, покрит от слънчевия колектор, %", 0, 100, 65, key="w_f")
        names = [s[1] for s in HW_SYSTEMS]
        now = st.selectbox("Сега", names, 0, key="w_now")
        new = st.selectbox("Обмислям", names, 1, key="w_new")
    Qw = pers * lit * 365 * 4.186 * 35 / 3600
    wm = P["eD"] * (1 - wn / 100) + P["eN"] * wn / 100
    base = pd.DataFrame([dict(Система=s[1], тип=s[2], КПД=s[3], Инвестиция=s[4], Поддръжка=s[5]) for s in HW_SYSTEMS])
    ed = st.data_editor(base, key="w_tab", hide_index=True, use_container_width=True, disabled=["Система", "тип"],
                        column_config={"тип": None, "КПД": st.column_config.NumberColumn("КПД / COP", step=.05, min_value=.05)})
    price_of = {"eb": wm, "sol": wm * (1 - wf / 100), "g": P["pG"]}
    ed["Енергия"] = Qw / ed["КПД"] * ed["тип"].map(price_of)
    a, b = ed.set_index("Система").loc[now], ed.set_index("Система").loc[new]
    sav = (a["Енергия"] + a["Поддръжка"]) - (b["Енергия"] + b["Поддръжка"])
    with c2:
        st.metric("Топлина за вода", f"{nf(Qw)} kWh/год")
        st.markdown(f"Годишна икономия: **{eu(sav)}** при инвестиция **{eu(b['Инвестиция'])}**.")
        show_result(analyze(flows(b["Инвестиция"], sav, N, ESC), R), N, P["gR"])
    st.caption("Топлина = литри × 4,186 kJ/(kg·K) × 35 K (от 15 до 50 °C). Стойностите в таблицата са примерни.")

# ---------- Електромобил ----------
with tabs[3]:
    c1, c2 = st.columns([1, 1.6])
    with c1:
        km = st.number_input("Km годишно", 0, 200000, 12000, 500, key="v_k")
        vs = st.radio("Сравни с", ["Бензин", "Дизел"], horizontal=True, key="v_c")
        lp = st.number_input("Бензин, л/100 km", 1.0, 30.0, 6.5, .1, key="v_p")
        ld = st.number_input("Дизел, л/100 km", 1.0, 30.0, 5.5, .1, key="v_d")
        ke = st.number_input("Електромобил, kWh/100 km", 5.0, 50.0, 17.0, .5, key="v_e")
        home = st.slider("Зареждане у дома (нощна тарифа), %", 0, 100, 80, key="v_h")
        mp = st.number_input("Поддръжка бензин, €/год", 0, 5000, 500, key="v_mp")
        md = st.number_input("Поддръжка дизел, €/год", 0, 5000, 550, key="v_md")
        me = st.number_input("Поддръжка електромобил, €/год", 0, 5000, 250, key="v_me")
        prem = st.number_input("С колко е по-скъп електромобилът, € (примерно)", 0, 100000, 8000, 500, key="v_x")
        sub = st.number_input("Субсидия, €", 0, 50000, 0, key="v_s")
    k100 = km / 100
    ce = k100 * ke * (home / 100 * P["eN"] * 1.1 + (1 - home / 100) * P["fC"])
    cp_, cd = k100 * lp * P["fB"], k100 * ld * P["fD"]
    ci, mi = (cp_, mp) if vs == "Бензин" else (cd, md)
    sav = (ci + mi) - (ce + me)
    with c2:
        m = st.columns(3)
        m[0].metric("Бензин / 100 km", f"{nf(cp_ / max(k100, 1e-9), 2)} €")
        m[1].metric("Дизел / 100 km", f"{nf(cd / max(k100, 1e-9), 2)} €")
        m[2].metric("Електромобил / 100 km", f"{nf(ce / max(k100, 1e-9), 2)} €")
        st.markdown(f"Годишна икономия с поддръжката: **{eu(sav)}**.")
        show_result(analyze(flows(max(0, prem - sub), sav, N, ESC), R), N, P["gR"])
        co = [k100 * lp * 2.31 / 1000, k100 * ld * 2.68 / 1000, k100 * ke * 1.1 * .35 / 1000]
        st.plotly_chart(hbar(["Бензин", "Дизел", "Електромобил"], co, ["#8a5a2b", "#4a4a4a", "#2ba36b"],
                             text=[f"{nf(x, 2)} t CO₂" for x in co]), use_container_width=True)
    st.caption("Домашно зареждане с 10% загуби. CO₂: бензин 2,31 kg/л, дизел 2,68 kg/л, ток 0,35 kg/kWh. Без застраховки и данъци.")

# ---------- Всякаква инвестиция ----------
with tabs[4]:
    keys = ("a_i", "a_m", "a_k", "a_p", "a_e", "a_l", "a_mt")
    for k, v in zip(keys, ANY_PRESETS["Изолация 10 cm, къща 100 m²"]):
        st.session_state.setdefault(k, v)
    for col, (name, vals) in zip(st.columns(len(ANY_PRESETS)), ANY_PRESETS.items()):
        if col.button(name, use_container_width=True):
            for k, v in zip(keys, vals):
                st.session_state[k] = v
    c1, c2 = st.columns([1, 1.6])
    with c1:
        inv = st.number_input("Инвестиция, €", 0, 1_000_000, step=100, key="a_i")
        mode = st.radio("Икономия в", ["kWh", "€"], horizontal=True, key="a_m")
        if mode == "kWh":
            kwh = st.number_input("Спестени kWh на година", 0, 1_000_000, step=100, key="a_k")
            pr = st.number_input("Цена на спестения kWh, €", 0.0, 2.0, step=.005, format="%.3f", key="a_p",
                                 help="Цената на енергията, която спираш да купуваш (за топлина: при дърва ≈ 0,09)")
            yr = kwh * pr
        else:
            yr = st.number_input("Икономия, €/год", 0, 1_000_000, step=10, key="a_e")
        life = st.number_input("Живот на мярката, години", 1, 60, key="a_l")
        amt = st.number_input("Поддръжка, €/год", 0, 100000, key="a_mt")
    with c2:
        st.markdown(f"Икономия през първата година: **{eu(yr)}** при инвестиция **{eu(inv)}**, за {life} години живот.")
        show_result(analyze(flows(inv, yr, int(life), ESC, mt=amt), R), int(life), P["gR"])

# ---------- Уред ----------
with tabs[5]:
    pick = st.selectbox("Пример", ["—"] + list(APPLIANCES), key="ap_pick")
    dflt = APPLIANCES.get(pick, (2000, 2.0, 365, "Дневна"))
    c1, c2 = st.columns(2)
    with c1:
        w = st.number_input("Мощност, W", 0, 50000, int(dflt[0]), key=f"ap_w_{pick}")
        hrs = st.number_input("Часа на ден", 0.0, 24.0, float(dflt[1]), .1, key=f"ap_h_{pick}")
        days = st.number_input("Дни в годината", 0, 366, int(dflt[2]), key=f"ap_d_{pick}")
        tar = st.radio("Тарифа", ["Дневна", "Нощна", "Смесена"], index=["Дневна", "Нощна", "Смесена"].index(dflt[3]),
                       horizontal=True, key=f"ap_t_{pick}")
    kwh = w / 1000 * hrs * days
    pr = {"Дневна": P["eD"], "Нощна": P["eN"], "Смесена": e_mix(P)}[tar]
    c2.metric("Годишно", eu(kwh * pr))
    c2.caption(f"{nf(kwh)} kWh/год × {nf(pr, 3)} €/kWh. По нощна тарифа: {eu(kwh * P['eN'])}.")

st.divider()
st.caption("Източници: " + " · ".join(f"[{t}]({u})" for t, u in PRICE_SOURCES)
           + ". Сметките са ориентировъчни, не са професионален енергиен одит или финансов съвет.")
