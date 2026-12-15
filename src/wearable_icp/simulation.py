"""Closed-loop runs: three countermeasures, and an attack on the sensor link."""

import json
from dataclasses import dataclass

import numpy as np

from .config import Config
from .control import AdaptiveController, static_session_level
from .detector import PlausibilityDetector
from .plant import Plant, read_sensors
from .trust import Channel, FrameRejected


@dataclass(frozen=True)
class Trace:
    """Time series of one run."""

    deviation: np.ndarray
    level: np.ndarray
    rejected: int = 0


def run_open_loop(config: Config, *, sessions: bool) -> Trace:
    """No countermeasure, or LBNP sessions on a fixed timetable."""
    plant = Plant(config)
    deviation = np.empty(config.duration_s)
    level = np.zeros(config.duration_s)
    for t in range(config.duration_s):
        level[t] = static_session_level(t, config) if sessions else 0.0
        deviation[t] = plant.step(0.0, level[t])
    return Trace(deviation, level)


def run_adaptive(
    config: Config,
    seed: int,
    *,
    attack_from: int | None = None,
    protected: bool = True,
) -> Trace:
    """Adaptive control. From `attack_from` on, an attacker reports "no deviation".

    The attacker has no key. With `protected`, frames are authenticated and
    implausible readings are dropped; without it, the controller trusts whatever
    arrives. When no valid reading exists, the last safe level is held.
    """
    rng = np.random.default_rng(seed)
    plant, controller = Plant(config), AdaptiveController(config)
    node, receiver = (Channel(bytes(32), device=7, epoch=1) for _ in range(2))
    detector = PlausibilityDetector(config).fit(
        rng.normal(0, config.sensor_noise, (config.baseline_samples, 3))
    )
    deviation, level = np.empty(config.duration_s), np.empty(config.duration_s)
    rejected = 0
    accepted: list[np.ndarray] = []

    for t in range(config.duration_s):
        now_ms = t * 1000
        reading = read_sensors(rng, plant.deviation, config)
        if attack_from is not None and t >= attack_from:
            # The attacker blocks the real frame and sends a forged one.
            forged = json.dumps([-0.6, -0.6, -0.6]).encode()
            frame = bytes(16) + forged + bytes(16)
            if protected:
                try:
                    receiver.open(frame, now_ms)
                except FrameRejected:
                    rejected += 1
            else:
                accepted.append(np.array(json.loads(forged)))
        else:
            payload = receiver.open(
                node.seal(json.dumps(reading.tolist()).encode(), now_ms), now_ms
            )
            values = np.array(json.loads(payload))
            if protected and detector.is_anomalous(values):
                rejected += 1
            else:
                accepted.append(values)

        if t % config.control_period_s == 0 and accepted:
            controller.update(np.mean(accepted, axis=0))
            accepted.clear()
        level[t] = controller.level
        deviation[t] = plant.step(controller.level, controller.level)
    return Trace(deviation, level, rejected)
