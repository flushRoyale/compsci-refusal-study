"""Property tests T1, T2, T3, T6, T11 and the input rules (SPEC §4, §8) on small synthetic instances."""
import numpy as np
import pytest

from vpp_py.model import Battery, solve_block
from vpp_py.scenarios import run_scenario, SCENARIOS
from vpp_py.checks import check_T1, check_T2, check_T3, check_T11


def instance(N=3, T=48, seed=1, negative=True):
    rng = np.random.default_rng(seed)
    hours = np.arange(T) % 24
    p = 0.05 + 0.04 * np.sin((hours - 13) / 24 * 2 * np.pi) + rng.normal(0, 0.01, T)
    if negative:
        neg = [h for h in (11, 12, 35) if h < T]
        p[neg] = [-0.01, -0.02, -0.005][: len(neg)]
    solar_shape = np.clip(np.sin((hours - 6) / 12 * np.pi), 0, None)
    s = np.outer(rng.uniform(3, 5, N), solar_shape)
    d = 0.5 + rng.uniform(0, 1.0, (N, T))
    return p, d, s


@pytest.mark.parametrize("scenario", SCENARIOS)
@pytest.mark.parametrize("alpha", [0.0, 0.5, 1.0])
def test_T1_T2_T3_T11_all_scenarios(scenario, alpha):
    p, d, s = instance()
    bat = Battery(E=10, P=5)
    sol = run_scenario(scenario, p=p, d=d, s=s, battery=bat, alpha=alpha, lam=0.0, B_min=10.0)
    for check in (check_T1, check_T2, check_T3, check_T11):
        ok, detail = check(sol)
        assert ok, f"{check.__name__} {scenario}: {detail}"


@pytest.mark.parametrize("alpha", [0.0, 0.5, 1.0])
def test_T6_separable(alpha):
    p, d, s = instance(N=4, T=72, seed=7)
    bat = Battery(E=10, P=5)
    s4n = run_scenario("S4n", p=p, d=d, s=s, battery=bat, alpha=alpha, lam=0.0)
    s3 = run_scenario("S3", p=p, d=d, s=s, battery=bat, alpha=alpha, lam=0.0)
    assert abs(s4n.total_cost - s3.total_cost) <= max(1e-9, 1e-6 * abs(s3.total_cost))


def test_peak_charge_group_not_worse():
    # With lambda > 0 the group can always copy the independent plans, and its billed peak is at most
    # the sum of individual billed peaks, so S4n total cost <= S3 total cost.
    p, d, s = instance(N=3, T=48, seed=3, negative=False)
    bat = Battery(E=10, P=5)
    s4n = run_scenario("S4n", p=p, d=d, s=s, battery=bat, alpha=0.0, lam=2.0)
    s3 = run_scenario("S3", p=p, d=d, s=s, battery=bat, alpha=0.0, lam=2.0)
    assert s4n.total_cost <= s3.total_cost + 1e-7
    assert s3.peak_cost > 0


def test_input_rule_q_above_p_rejected():
    bat = Battery(E=1, P=1)
    with pytest.raises(ValueError):
        solve_block(p=np.array([0.1, 0.1]), q=np.array([0.2, 0.1]), d=np.ones((1, 2)), s=np.zeros((1, 2)),
                    battery=bat, lam=0.0)


def test_S4_precondition_min_bid():
    p, d, s = instance(N=2, T=24)
    with pytest.raises(ValueError):
        run_scenario("S4", p=p, d=d, s=s, battery=Battery(E=10, P=5), alpha=0.0, lam=0.0, B_min=100.0)


def test_S1_has_no_solar_or_battery():
    p, d, s = instance(N=2, T=24, negative=False)
    sol = run_scenario("S1", p=p, d=d, s=s, battery=Battery(E=10, P=5), alpha=1.0, lam=0.0)
    assert abs(sol.total_cost - float((p * d).sum())) <= 1e-7


def test_end_of_horizon_binds_free_energy():
    # Constant price, nothing to arbitrage: emptying the battery to sell is forbidden by e_T >= e_0.
    bat = Battery(E=10, P=5, r=0.2)
    p = np.full(4, 0.1)
    sol = solve_block(p=p, q=p.copy(), d=np.zeros((1, 4)), s=np.zeros((1, 4)), battery=bat, lam=0.0)
    assert sol.energy_cost >= -1e-9
