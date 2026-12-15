"""Z-score plausibility check of sensor readings (Sections 3.4 and 4.4)."""

import numpy as np

from .config import Config


class PlausibilityDetector:
    """Compares each reading with a slow forecast of the same channel.

    The forecast follows accepted readings only. A rejected reading therefore
    cannot pull the expected value towards itself.
    """

    def __init__(self, config: Config, smoothing: float = 0.1):
        self.threshold = config.z_threshold
        self.smoothing = smoothing
        self.scale = np.full(3, np.nan)
        self.expected = np.zeros(3)

    def fit(self, clean: np.ndarray) -> "PlausibilityDetector":
        """Learn the normal forecast error from a clean recording."""
        expected = clean[0].copy()
        errors = np.empty_like(clean)
        for i, reading in enumerate(clean):
            errors[i] = reading - expected
            expected += self.smoothing * errors[i]
        self.scale = errors[10:].std(axis=0)
        self.expected = expected
        return self

    def is_anomalous(self, reading: np.ndarray) -> bool:
        """Check one set of readings and learn from it only when it is plausible."""
        error = reading - self.expected
        anomalous = bool(np.any(np.abs(error) > self.threshold * self.scale))
        if not anomalous:
            self.expected = self.expected + self.smoothing * error
        return anomalous


def spoof(rng: np.random.Generator, reading: np.ndarray, config: Config) -> np.ndarray:
    """Replace one random channel by a shifted value."""
    forged = reading.copy()
    offset = rng.normal(config.spoof_offset, config.spoof_offset_spread) * rng.choice([-1, 1])
    forged[rng.integers(3)] += offset
    return forged


def evaluate(rng: np.random.Generator, config: Config, intensity: float, samples: int = 5000):
    """Detection and false-positive rate on a settled signal."""
    clean = rng.normal(0, config.sensor_noise, (config.baseline_samples, 3))
    detector = PlausibilityDetector(config).fit(clean)
    attacked = rng.random(samples) < intensity
    flagged = np.empty(samples, dtype=bool)
    for i in range(samples):
        reading = rng.normal(0, config.sensor_noise, 3)
        if attacked[i]:
            reading = spoof(rng, reading, config)
        flagged[i] = detector.is_anomalous(reading)
    return float(flagged[attacked].mean()), float(flagged[~attacked].mean())
