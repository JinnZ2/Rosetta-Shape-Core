"""The regime label needs more than phases that sit close together.

These tests need numpy and scipy, because the label they check only comes out
of the full integration. Without either one they are skipped, not passed.
"""
import pytest

np = pytest.importorskip("numpy", reason="diagnostic.py requires numpy")
pytest.importorskip("scipy", reason="the label under test needs the full integration")

from rosetta_shape_core.diagnostic import (  # noqa: E402
    analyze_system,
    regime_classify,
    spectral_analysis,
    synchronisation_estimate,
)


@pytest.mark.parametrize("n", [2, 4, 5, 12])
def test_zero_coupling_is_incoherent(n):
    """Free phases keep their own rates, and a nudge neither grows nor shrinks.

    So the drift ratio is 1 and the Lyapunov number 0, both by hand. Before,
    these four sizes read synchronized, synchronized, edge and chaotic.
    """
    M = np.zeros((n, n))
    sync = synchronisation_estimate(M)
    assert sync["drift_ratio"] == pytest.approx(1.0, abs=1e-6)
    assert sync["lyapunov_estimate"] == pytest.approx(0.0, abs=1e-3)
    assert analyze_system(M).regime == "incoherent"


@pytest.mark.parametrize("n", [2, 4, 12])
def test_full_coupling_is_synchronized(n):
    """Locked phases turn together, and a small nudge does not grow."""
    M = np.ones((n, n)) - np.eye(n)
    sync = synchronisation_estimate(M)
    assert sync["drift_ratio"] < 1e-3
    assert sync["lyapunov_estimate"] <= 1e-3
    assert analyze_system(M).regime == "synchronized"


@pytest.mark.parametrize("drift, regime", [
    (None, "synchronized"),   # not measured: the rule on R alone, as before
    (0.0, "synchronized"),
    (0.45, "synchronized"),
    (0.55, "edge"),
    (0.85, "edge"),
    (0.95, "incoherent"),
])
def test_close_phases_need_coupling_to_count_as_synchronized(drift, regime):
    """Same high R each time. Only what coupling did to the rates differs."""
    spec = spectral_analysis(np.zeros((4, 4)))
    sync = {"order_parameter_estimate": 0.8, "lyapunov_estimate": 0.0, "drift_ratio": drift}
    assert regime_classify(spec, sync)[0] == regime


def test_a_growing_nudge_is_not_called_incoherent():
    """Rates unchanged, but a nudge grows: that isn't free rotation."""
    spec = spectral_analysis(np.zeros((4, 4)))
    sync = {"order_parameter_estimate": 0.2, "lyapunov_estimate": 1.0, "drift_ratio": 0.95}
    assert regime_classify(spec, sync)[0] == "chaotic"
