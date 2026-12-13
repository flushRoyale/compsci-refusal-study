"""Hand-checked tests T4, T5, T11, T12. Expected values come from HAND_DERIVATIONS.md
(derived from SPEC v1.0.1 before the model code was written), never from another implementation."""
import numpy as np
import pytest

from vpp_py.model import Battery, solve_block
from vpp_py.scenarios import run_scenario, export_price_ind
from vpp_py.accounting import value_row

REL, ABS = 1e-6, 1e-9


def close(a, b, rel=REL, abs_=ABS):
    return abs(a - b) <= max(abs_, rel * abs(b))


# ---------- T4: two-period benchmark ----------
@pytest.mark.parametrize("p1,p2,expected_cost", [
    (1.00, 3.00, -(3.00 * 0.95 - 1.00 / 0.95)),   # -1.7973684
    (0.10, 0.50, -(0.50 * 0.95 - 0.10 / 0.95)),   # -0.3697368
    (1.00, 1.05, 0.0),                             # unprofitable: do nothing
])
def test_T4_two_period(p1, p2, expected_cost):
    bat = Battery(E=1.0, P=2.0, eta_c=0.95, eta_d=0.95, r=0.0, e0=0.0)
    p = np.array([p1, p2])
    sol = solve_block(p=p, q=p.copy(), d=np.zeros((1, 2)), s=np.zeros((1, 2)), battery=bat, lam=0.0)
    assert close(sol.energy_cost, expected_cost, abs_=1e-7), (sol.energy_cost, expected_cost)


def test_T4_hand_value():
    assert close(-(3.00 * 0.95 - 1.00 / 0.95), -1.7973684, rel=1e-7)


# ---------- T5: S2 closed form and S3(E=0) == S2 ----------
D5 = np.array([[1.0, 2.0, 1.0]])
S5 = np.array([[3.0, 0.0, 2.0]])
P5 = np.array([0.10, 0.20, -0.05])


@pytest.mark.parametrize("alpha,expected", [(1.0, 0.15), (0.5, 0.25), (0.0, 0.35)])
def test_T5_S2_closed_form(alpha, expected):
    sol = run_scenario("S2", p=P5, d=D5, s=S5, battery=Battery(E=10, P=5), alpha=alpha, lam=0.0)
    assert close(sol.total_cost, expected), (sol.total_cost, expected)


@pytest.mark.parametrize("alpha", [0.0, 0.5, 1.0])
def test_T5_S3_zero_storage_equals_S2(alpha):
    s2 = run_scenario("S2", p=P5, d=D5, s=S5, battery=Battery(E=10, P=5), alpha=alpha, lam=0.0)
    s3 = run_scenario("S3", p=P5, d=D5, s=S5, battery=Battery(E=0, P=5), alpha=alpha, lam=0.0)
    assert close(s3.total_cost, s2.total_cost)


def test_export_price_rule():
    q = export_price_ind(np.array([0.1, -0.05]), 0.5)
    assert np.allclose(q, [0.05, -0.05])  # min(alpha*p, p)


# ---------- T11: economic curtailment hand example ----------
def test_T11_hand_example():
    sol = run_scenario("S2", p=np.array([-0.02]), d=np.array([[1.0]]), s=np.array([[3.0]]),
                       battery=Battery(E=10, P=5), alpha=1.0, lam=0.0)
    assert close(sol.total_cost, -0.02)
    assert sol.gm.max() <= 1e-9
    assert close(sol.u.sum(), 3.0, abs_=1e-7)


# ---------- T12: value accounting ----------
def test_T12_value_accounting():
    row = value_row(cost_s3=100, cost_s4n=90, cost_s4=70, N=2, hours=8760, alpha=0, beta=0.25, signup=500)
    assert close(row["coordination_value"], 10)
    assert close(row["market_access_value"], 20)
    assert close(row["total_value"], 30)
    assert close(row["coordination_value"] + row["market_access_value"], row["total_value"])
    assert close(row["value_per_household_year"], 15)
    assert close(row["household_payment_year"], 3.75)
    assert close(row["aggregator_margin_year"], 11.25)
    assert close(row["household_payment_year"] + row["aggregator_margin_year"], row["value_per_household_year"])
    assert close(row["signup_payback_years"], 500 / 11.25)


def test_T12_never_payback():
    row = value_row(cost_s3=100, cost_s4n=100, cost_s4=110, N=2, hours=8760, alpha=0, beta=0.25, signup=500)
    assert row["signup_payback_years"] == "never"
