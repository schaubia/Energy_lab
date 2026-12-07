import math

from core.finance import analyze, flows, irr
from core.models import dispatch, line_loss, merit_order, wind_power, PRESETS


def test_finance_example_from_explainer():
    cf = flows(1000, 200, 10)
    r = analyze(cf, .04)
    assert math.isclose(r.payback, 5.0)
    assert math.isclose(r.net, 1000)
    assert abs(r.npv - 622.2) < 1
    assert abs(irr(cf) - .151) < .002


def test_never_pays_back():
    r = analyze(flows(1000, -10, 10), .04)
    assert r.payback is None and r.irr is None


def test_wind_cubic():
    assert math.isclose(wind_power(10, 100, .4) / wind_power(5, 100, .4), 8)


def test_line_loss_voltage_square():
    assert abs(line_loss(500, 200, 110) / line_loss(500, 200, 400) - (400 / 110) ** 2) < 1e-9


def test_dispatch_balance():
    df, k = dispatch(PRESETS["Днешна България (прибл.)"], "wc")
    served = df[["n", "w", "s", "b", "h", "c", "g"]].sum(axis=1) + df["unmet"]
    assert (abs(served - df["demand"]) < 1e-9).all()
    assert k["unmet"] < 1e-9 and round(k["intensity"]) == 333


def test_merit_order_gas_crisis_gas_sets_price():
    _, price, setter = merit_order(7, 0, 200, 80)
    assert setter.startswith("Газ") and price > 300
