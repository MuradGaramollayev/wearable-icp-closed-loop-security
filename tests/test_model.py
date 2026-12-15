import numpy as np
import pytest

from wearable_icp.config import Config
from wearable_icp.control import AdaptiveController, static_session_level
from wearable_icp.detector import PlausibilityDetector, evaluate
from wearable_icp.plant import pressures
from wearable_icp.simulation import run_adaptive, run_open_loop

CONFIG = Config()


def test_without_countermeasure_the_deviation_settles_at_one():
    trace = run_open_loop(CONFIG, sessions=False)
    assert trace.deviation[-1] == pytest.approx(1, abs=0.01)
    assert np.all(np.diff(trace.deviation) > 0)


def test_static_sessions_only_help_while_active():
    trace = run_open_loop(CONFIG, sessions=True)
    assert trace.deviation[1790] < trace.deviation[1199]
    assert trace.deviation[2399] > trace.deviation[1790]


def test_adaptive_control_ends_lower_than_both_alternatives():
    adaptive = run_adaptive(CONFIG, seed=1).deviation[-600:].mean()
    static = run_open_loop(CONFIG, sessions=True).deviation[-600:].mean()
    assert adaptive < static < 1


def test_level_stays_in_range_and_moves_slowly():
    controller = AdaptiveController(CONFIG)
    levels = [controller.update(np.full(3, v)) for v in (9.0, 9.0, -9.0, -9.0, -9.0)]
    assert all(0 <= level <= 1 for level in levels)
    assert np.max(np.abs(np.diff([0, *levels]))) <= CONFIG.slew_per_control_step + 1e-12


def test_pressures_stay_inside_the_published_range():
    assert pressures(0, CONFIG) == (0, 0)
    assert pressures(1, CONFIG) == (60, -30)
    compression, lbnp = pressures(0.01, CONFIG)
    assert compression >= 20
    assert lbnp <= -10


def test_session_timetable():
    assert static_session_level(0, CONFIG) == 0
    assert static_session_level(1200, CONFIG) == 1
    assert static_session_level(1800, CONFIG) == 0


def test_attack_matters_only_without_the_trust_layer():
    clean = run_adaptive(CONFIG, 3).deviation[-600:].mean()
    unprotected = run_adaptive(CONFIG, 3, attack_from=1800, protected=False)
    protected = run_adaptive(CONFIG, 3, attack_from=1800, protected=True)
    assert unprotected.deviation[-600:].mean() > clean + 0.4
    assert protected.deviation[-600:].mean() < clean + 0.1
    assert protected.rejected >= 1800


def test_rejected_readings_do_not_move_the_baseline():
    rng = np.random.default_rng(0)
    detector = PlausibilityDetector(CONFIG).fit(rng.normal(0, 0.03, (600, 3)))
    before = detector.expected.copy()
    assert all(detector.is_anomalous(np.full(3, 5.0)) for _ in range(50))
    assert np.array_equal(before, detector.expected)


def test_detector_rates():
    rates = np.mean([evaluate(np.random.default_rng(s), CONFIG, 0.2) for s in range(5)], axis=0)
    assert rates[0] > 0.9
    assert rates[1] < 0.05
