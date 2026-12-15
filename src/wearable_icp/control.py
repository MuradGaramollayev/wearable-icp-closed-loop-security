"""Priority-weighted control law (Section 3.3).

P = w1*dICP_proxy + w2*HRV_trend + w3*Temp_dev + w4*Perfusion_dev
"""

import numpy as np

from .config import Config


class AdaptiveController:
    """Integrates the score slowly, so the actuation level changes in small steps."""

    def __init__(self, config: Config):
        self.config = config
        self.level = 0.0

    def score(self, readings: np.ndarray) -> float:
        """Priority score of one set of readings (HRV, temperature, perfusion)."""
        w1, w2, w3, w4 = self.config.weights
        hrv, temperature, perfusion = readings
        proxy = float(np.mean(readings))
        return w1 * proxy + w2 * hrv + w3 * temperature + w4 * perfusion

    def update(self, readings: np.ndarray) -> float:
        """New actuation level in [0, 1]."""
        c = self.config
        demand = self.score(readings) / c.score_for_full_actuation
        step = np.clip(demand, -1, 1) * c.slew_per_control_step
        self.level = float(np.clip(self.level + step, 0, 1))
        return self.level


def static_session_level(second: int, config: Config) -> float:
    """Fixed LBNP timetable, independent of any sensor."""
    if second < config.session_interval_s:
        return 0.0
    return float(second % config.session_interval_s < config.session_length_s)
