"""Parameters. Values marked [T2] are printed in Table 2 of IAC-26,A1,IP,99,x108105."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    """All model parameters. Deviations are in normalised, arbitrary units."""

    weights: tuple[float, float, float, float] = (0.40, 0.25, 0.15, 0.20)  # [T2]
    compression_mmhg: tuple[float, float] = (20.0, 60.0)  # [T2]
    lbnp_mmhg: tuple[float, float] = (10.0, 30.0)  # [T2], magnitude of negative pressure
    sample_period_s: int = 1  # [T2]
    control_period_s: int = 10  # [T2]
    z_threshold: float = 3.0  # [T2]
    tag_bytes: int = 16  # [T2], lower end of 16 to 28 bytes
    sequence_timestamp_bytes: int = 12  # [T2], 28 bytes with the tag

    # Assumptions: the paper gives no plant model.
    shift_time_constant_s: float = 300.0
    compression_gain: float = 0.45  # share of the disturbance removed at 60 mmHg
    lbnp_gain: float = 0.45  # share of the disturbance removed at -30 mmHg
    session_interval_s: int = 1200  # static LBNP: one session every 20 minutes
    session_length_s: int = 600
    score_for_full_actuation: float = 0.25
    slew_per_control_step: float = 0.05
    sensor_noise: float = 0.03
    duration_s: int = 3600

    # Detector assumptions
    baseline_samples: int = 600
    spoof_offset: float = 0.5
    spoof_offset_spread: float = 0.2
