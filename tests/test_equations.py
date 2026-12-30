"""Equations in the families and principles: complete, balanced, and checked against numbers.

The units check cannot see a wrong sign or a wrong pure number, so the second half works
some of the equations out numerically.
"""
import math
from collections import Counter

import pytest

from rosetta_shape_core import equations as eqs
from rosetta_shape_core.families import SEED_FAMILIES, audit_families
from rosetta_shape_core.query import format_node_full, get_node

ALL = [pytest.param(node["id"], eq, id=f"{node['id']}-{eq['name']}") for node, eq in eqs.load()]


def by_name(node_id, name):
    return next(e for n, e in eqs.load() if n["id"] == node_id and e["name"] == name)


def rate(f, t, h=1e-5):
    return (f(t + h) - f(t - h)) / (2 * h)


def integral(f, a, b, n=20000):
    h = (b - a) / n
    return h * sum(f(a + (i + 0.5) * h) for i in range(n))


def damped_drive(m, c, k, f0, w):
    """Steady amplitude found by stepping the rate form, not from the closed form."""
    x, v, t, dt, peak = 0.0, 0.0, 0.0, 2 * math.pi / w / 2000, 0.0
    settle = 40 * m / c

    def acc(x, v, t):
        return (f0 * math.cos(w * t) - c * v - k * x) / m

    while t < settle + 2 * math.pi / w:
        a1 = acc(x, v, t)
        xm, vm = x + v * dt / 2, v + a1 * dt / 2
        a2 = acc(xm, vm, t + dt / 2)
        x, v, t = x + vm * dt, v + a2 * dt, t + dt
        if t > settle:
            peak = max(peak, abs(x))
    return peak


# ── every entry is filled ────────────────────────────────────────

@pytest.mark.parametrize("node_id, eq", ALL)
def test_equation_is_filled_and_balances(node_id, eq):
    assert eqs.findings(eq) == []


def test_every_family_and_principle_is_covered():
    count = Counter(node["id"] for node, _ in eqs.load())
    assert len([i for i in count if i.startswith("FAMILY.")]) == 20
    assert len([i for i in count if i.startswith("PRINCIPLE.")]) == 12
    assert min(count.values()) >= 4


def test_operator_families_each_have_an_equation():
    assert all(f.equations for f in SEED_FAMILIES)
    assert audit_families() == []


def test_units_check_catches_the_bcs_formula_as_first_written():
    eq = dict(by_name("FAMILY.F08", "BCS Gap Equation"), units_check="Δ ~ λ")
    assert "units differ" in eqs.check_units(eq)


def test_findings_name_what_is_missing():
    assert len(eqs.findings({"name": "x", "formula": "a = b"})) == 5
    eq = {"units_check": "a ~ b", "environment": [{"name": "a", "what": "a", "unit": "m"}]}
    assert "'b' has no unit" in eqs.check_units(eq)


def test_units_reject_anything_but_products_and_powers():
    assert eqs.unit("N*m") == eqs.unit("J")
    for text in ("m+s", "__import__('os')", "m^x", "furlong"):
        with pytest.raises(ValueError):
            eqs.unit(text)


def test_query_shows_the_relation_and_the_rate():
    text = format_node_full(get_node("FAMILY.F08"))
    assert "Landau Free Energy" in text and "rate:" in text and "correction 2026-12-29" in text


# ── worked numbers ───────────────────────────────────────────────

def test_bcs_gap_at_zero_temperature():
    lam, cutoff = 0.3, 1.0
    lo, hi = 1e-6, 1.0
    for _ in range(60):
        gap = (lo + hi) / 2
        total = lam * integral(lambda u: 1.0, 0, math.asinh(cutoff / gap), 10)
        lo, hi = (gap, hi) if total > 1 else (lo, gap)
    assert gap == pytest.approx(cutoff / math.sinh(1 / lam), rel=1e-6)


def test_driven_oscillator_amplitude_matches_its_rate_form():
    m, c, k, f0 = 1.0, 0.4, 4.0, 1.0
    for w in (1.0, 2.0, 3.0):
        closed = f0 / math.hypot(k - m * w * w, c * w)
        assert damped_drive(m, c, k, f0, w) == pytest.approx(closed, rel=2e-3)


def test_q_needs_the_two_pi():
    w0, q = 2.0, 50.0
    lost_per_cycle = 1 - math.exp(-(w0 / q) * 2 * math.pi / w0)
    assert 2 * math.pi / lost_per_cycle == pytest.approx(q, rel=0.07)
    assert 1 / lost_per_cycle < q / 5


def test_fluctuation_dissipation_adds_up_to_equipartition():
    m, c, k, kt = 1.0, 0.5, 2.0, 1.3

    def spectrum(w):
        lag = c * w / ((k - m * w * w) ** 2 + (c * w) ** 2)
        return 2 * kt / w * lag

    assert 2 * integral(spectrum, 0, 400, 400000) / (2 * math.pi) == pytest.approx(kt / k, rel=1e-3)


def test_lotka_volterra_has_a_balance_point():
    a, b, d, g = 1.1, 0.4, 0.1, 0.4
    x, y = g / d, a / b
    assert a * x - b * x * y == pytest.approx(0) and d * x * y - g * y == pytest.approx(0)


def test_percolation_reduces_to_the_random_network_case():
    mean = 4.0
    p = [math.exp(-mean) * mean**k / math.factorial(k) for k in range(60)]
    k1 = sum(k * q for k, q in enumerate(p))
    k2 = sum(k * k * q for k, q in enumerate(p))
    assert k1 / (k2 - k1) == pytest.approx(1 / mean)


def test_life_rule_moves_a_glider():
    def step(live):
        n = Counter((x + i, y + j) for x, y in live for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)
        return {c for c, k in n.items() if k == 3 or (k == 2 and c in live)}

    start = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}
    now = start
    for _ in range(4):
        now = step(now)
    assert now == {(x + 1, y + 1) for x, y in start}


def test_sandpile_rule_settles_and_keeps_count():
    n, lost = 7, 0
    z = {(i, j): 0 for i in range(n) for j in range(n)}
    for added in range(1, 601):
        z[(3, 3)] += 1
        while any(v >= 4 for v in z.values()):
            i, j = next(c for c, v in z.items() if v >= 4)
            z[(i, j)] -= 4
            for c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if c in z:
                    z[c] += 1
                else:
                    lost += 1
        assert sum(z.values()) + lost == added
    assert lost > 0


def test_flat_and_curved_triangles():
    excess = 3 * (math.pi / 2) - math.pi
    assert excess == pytest.approx((4 * math.pi / 8) * 1.0)


def test_fine_structure_constant_and_speed_of_light():
    e, eps, hbar, c, mu = 1.602176634e-19, 8.8541878128e-12, 1.054571817e-34, 299792458, 1.25663706212e-6
    assert 1 / (e * e / (4 * math.pi * eps * hbar * c)) == pytest.approx(137.036, abs=1e-3)
    assert 1 / math.sqrt(mu * eps) == pytest.approx(c, rel=1e-8)


def test_feigenbaum_ratio_from_the_logistic_map():
    def g(r, n):
        x, dx = 0.5, 0.0
        for _ in range(2**n):
            x, dx = r * x * (1 - x), x * (1 - x) + r * (1 - 2 * x) * dx
        return x - 0.5, dx

    r, ratio = [2.0, 1 + math.sqrt(5)], 4.0
    for n in range(2, 9):
        guess = r[-1] + (r[-1] - r[-2]) / ratio
        for _ in range(20):
            f, df = g(guess, n)
            guess -= f / df
        r.append(guess)
        ratio = (r[-2] - r[-3]) / (r[-1] - r[-2])
    assert ratio == pytest.approx(4.669, abs=2e-3)


# each pair: the quantity as a function of time, and its rate form worked out at t
def _k(t):
    return 300 + 5 * t


R = 8.314
RATES = {
    "orbit period": (lambda t: (1 + 0.1 * t) ** 1.5, lambda t: 1.5 * 0.1 / (1 + 0.1 * t) * (1 + 0.1 * t) ** 1.5),
    "orbit speed": (lambda t: (1 + 0.1 * t) ** -0.5, lambda t: -0.5 * 0.1 / (1 + 0.1 * t) * (1 + 0.1 * t) ** -0.5),
    "tide": (lambda t: (1 + 0.1 * t) ** -3, lambda t: -3 * 0.1 / (1 + 0.1 * t) * (1 + 0.1 * t) ** -3),
    "carnot": (lambda t: 1 - 280 / _k(t), lambda t: 280 / _k(t) ** 2 * 5),
    "arrhenius": (lambda t: math.exp(-5e4 / (R * _k(t))),
                  lambda t: math.exp(-5e4 / (R * _k(t))) * 5e4 / (R * _k(t) ** 2) * 5),
    "transition state": (lambda t: _k(t) * math.exp(-(5e4 - _k(t) * 20) / (R * _k(t))),
                         lambda t: _k(t) * math.exp(-(5e4 - _k(t) * 20) / (R * _k(t)))
                         * (1 / _k(t) + 5e4 / (R * _k(t) ** 2)) * 5),
    "channel": (lambda t: 3 * math.log2(1 + 2 + t), lambda t: 3 / math.log(2) / (3 + t)),
    "entropy": (lambda t: -sum(p * math.log2(p) for p in (0.3 + t / 10, 0.7 - t / 10)),
                lambda t: -(0.1 * math.log2(0.3 + t / 10) - 0.1 * math.log2(0.7 - t / 10))),
    "divergence": (lambda t: sum(p * math.log(p / q) for p, q in ((0.3 + t / 10, 0.4), (0.7 - t / 10, 0.6))),
                   lambda t: 0.1 * math.log((0.3 + t / 10) / 0.4) - 0.1 * math.log((0.7 - t / 10) / 0.6)),
    "sigmoid": (lambda t: 1 / (1 + math.exp(-2 * t)),
                lambda t: 2 * math.exp(-2 * t) / (1 + math.exp(-2 * t)) ** 2),
    "partition": (lambda t: math.log(sum(math.exp(-e / (1 + t)) for e in (0, 1, 3))),
                  lambda t: sum(e * math.exp(-e / (1 + t)) for e in (0, 1, 3))
                  / sum(math.exp(-e / (1 + t)) for e in (0, 1, 3)) / (1 + t) ** 2),
    "legendre": (lambda t: t**3 - t * 3 * t**2, lambda t: -t * 6 * t),
    "clock": (lambda t: t * math.sqrt(1 - 0.36), lambda t: 0.8),
}


@pytest.mark.parametrize("name", RATES)
def test_rate_form_matches_the_slope(name):
    f, slope = RATES[name]
    assert rate(f, 0.7) == pytest.approx(slope(0.7), rel=1e-5)


def test_relation_audit_rejects_a_false_numeric_relation():
    eq = dict(by_name("PRINCIPLE.P12", "Einstein's Mass-Energy"), relation="0 = 1")
    status, detail = eqs.relation_status(eq)
    assert status == "fail" and "false" in detail
    assert any("relation is false" in f for f in eqs.findings(eq))


def test_relation_audit_says_when_it_did_not_read(capsys):
    eq = by_name("PRINCIPLE.P12", "Einstein's Mass-Energy")
    status, detail = eqs.relation_status(eq)
    assert status in ("unchecked", "partial") and "not checked" in detail
    assert eqs.main([]) == 0
    summary = capsys.readouterr().out
    assert "Unparsed relation clauses are NOT checked" in summary
    assert "not checked" in summary


def test_relation_audit_keeps_negative_superscript_exponents():
    assert eqs.relation_status({"environment": [], "relation": "2⁻¹ = 2"})[0] == "fail"
    assert eqs.relation_status({"environment": [], "relation": "2⁻¹ = 0.5"})[0] == "pass"
    env = [{"name": "x", "what": "length", "unit": "m"},
           {"name": "k", "what": "inverse length", "unit": "1/m"}]
    assert eqs.relation_status({"environment": env, "relation": "x = x⁻¹"})[0] == "fail"
    assert eqs.relation_status({"environment": env, "relation": "k = x⁻¹"})[0] == "pass"


def test_relation_audit_rejects_a_dimensioned_quantity_equal_to_a_bare_number():
    env = [{"name": "E", "what": "energy", "unit": "J"}]
    status, detail = eqs.relation_status({"environment": env, "relation": "E = 5"})
    assert status == "fail" and "does not balance" in detail


def test_relation_audit_counts_clauses_it_cannot_read():
    env = [{"name": "E", "what": "energy", "unit": "J"},
           {"name": "m", "what": "mass", "unit": "kg"},
           {"name": "c", "what": "speed", "unit": "m/s"}]
    status, detail = eqs.relation_status(
        {"environment": env, "relation": "E = m c², and pigs fly"})
    assert status == "partial" and "1 clauses checked, 1 not checked" in detail
    status, detail = eqs.relation_status({"environment": [], "relation": "1 > 2"})
    assert status == "unchecked" and "1 clauses not checked" in detail


def test_relation_audit_treats_an_arrow_as_a_mapping():
    assert eqs.relation_status({"environment": [], "relation": "1 → 2"}) == ("pass", "")


def test_g_and_gprime_keep_distinct_keys():
    assert eqs.key("g") == "g" and eqs.key("g'") == "gp"
    eq = by_name("PRINCIPLE.P12", "Electroweak Unification")
    assert eqs.check_units(eq) is None


def test_units_rejects_two_names_colliding_with_different_units():
    eq = {"environment": [{"name": "m", "what": "a", "unit": "m"},
                          {"name": "m̄", "what": "b", "unit": "s"}],
          "units_check": "m ~ m"}
    assert "share key" in eqs.check_units(eq)
