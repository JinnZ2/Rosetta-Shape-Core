"""Tests for the diagnostic module (Kuramoto sync analysis).

diagnostic.py requires numpy. The development dependencies install it so these
tests run in CI instead of silently skipping.
"""
import importlib.util

import numpy as np
import pytest

from rosetta_shape_core.diagnostic import (  # noqa: E402
    analyze_system,
    spectral_analysis,
    synchronisation_estimate,
)

SCIPY_AVAILABLE = importlib.util.find_spec("scipy") is not None

# ── Spectral analysis ────────────────────────────────────────────

def test_spectral_analysis_identity():
    """Identity matrix should have degenerate spectrum."""
    M = np.eye(4)
    spec = spectral_analysis(M)
    assert "eigenvalues" in spec
    assert len(spec["eigenvalues"]) == 4
    assert "spectral_gap" in spec
    assert "pr_mean" in spec


def test_spectral_analysis_symmetric():
    """Symmetric coupling matrix analysis."""
    M = np.array([
        [0, 1, 0, 0],
        [1, 0, 1, 0],
        [0, 1, 0, 1],
        [0, 0, 1, 0],
    ], dtype=float)
    spec = spectral_analysis(M)
    assert spec["spectral_gap"] >= 0


def test_spectral_analysis_zero():
    """Zero matrix should have zero gap."""
    M = np.zeros((3, 3))
    spec = spectral_analysis(M)
    assert spec["spectral_gap"] == 0.0


# ── Sync estimation ──────────────────────────────────────────────

def test_synchronisation_estimate_coupled():
    """Fully connected matrix should estimate some sync."""
    M = np.ones((4, 4)) - np.eye(4)
    sync = synchronisation_estimate(M)
    assert "order_parameter_estimate" in sync
    assert "lyapunov_estimate" in sync


def test_synchronisation_estimate_uncoupled():
    """Zero coupling should not look more ordered than full coupling.

    For four uncoupled oscillators a finite-time order-parameter average is
    not zero, so the old absolute `<= 0.5` assertion was not a valid
    synchronisation test. Compare against the coupled case when the
    numerical path is available.
    """
    M = np.zeros((4, 4))
    sync = synchronisation_estimate(M)
    order = sync["order_parameter_estimate"]
    if SCIPY_AVAILABLE:
        coupled = synchronisation_estimate(np.ones((4, 4)) - np.eye(4))
        assert 0.0 <= order <= 1.0
        assert order < coupled["order_parameter_estimate"]
    else:
        assert order is None


# ── analyze_system / RegimeReport ────────────────────────────────

def test_diagnostic_report_creation():
    """A 2x2 coupling matrix should produce a diagnostic report.

    With scipy, the numerical Kuramoto path must recover the fixed-point
    order parameter for the two coupled oscillators:
    R = cos(arcsin(|w1-w2| / 2) / 2) = 0.9948483007379278.
    Without scipy the module deliberately reports None (not measured), not
    zero synchronisation. The old unconditional `is not None` assertion
    confused that environment-dependent fallback with a module fault.
    """
    M = np.array([[0, 1], [1, 0]], dtype=float)
    report = analyze_system(M)
    if SCIPY_AVAILABLE:
        assert report.order_param == pytest.approx(0.9948483007379278, abs=1e-9)
    else:
        assert report.order_param is None


def test_diagnostic_report_render():
    """Report should render without crashing."""
    M = np.array([[0, 0.5], [0.5, 0]], dtype=float)
    report = analyze_system(M)
    text = str(report)
    assert isinstance(text, str)
    assert len(text) > 0
