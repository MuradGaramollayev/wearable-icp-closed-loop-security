"""Toy model of the headward fluid shift.

The normalised deviation x follows one first-order lag:

    dx/dt = (1 - relief - x) / tau

x = 0 is the 1 g baseline and x = 1 is the settled deviation without any
countermeasure. The model is not derived from physiological measurements.
"""

from dataclasses import dataclass

import numpy as np

from .config import Config


@dataclass
class Plant:
    """State of the simulated crew member."""

    config: Config
    deviation: float = 0.0

    def step(self, compression: float, lbnp: float) -> float:
        """Advance one sample. Both inputs are actuation levels from 0 to 1."""
        c = self.config
        relief = c.compression_gain * compression + c.lbnp_gain * lbnp
        self.deviation += (
            c.sample_period_s * (1 - relief - self.deviation) / c.shift_time_constant_s
        )
        return self.deviation


def read_sensors(rng: np.random.Generator, deviation: float, config: Config) -> np.ndarray:
    """HRV, skin temperature and perfusion deviations, as noisy copies of x."""
    return deviation + rng.normal(0, config.sensor_noise, 3)


def pressures(level: float, config: Config) -> tuple[float, float]:
    """Compression and LBNP pressure in mmHg for an actuation level above zero."""
    if level <= 0:
        return 0.0, 0.0
    low, high = config.compression_mmhg
    low_lbnp, high_lbnp = config.lbnp_mmhg
    return low + level * (high - low), -(low_lbnp + level * (high_lbnp - low_lbnp))
