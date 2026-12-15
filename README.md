# wearable-icp-closed-loop-security

Illustrative simulation of a closed-loop countermeasure for fluid shift in microgravity, and of the security layer that protects its sensor link.

[![CI](https://github.com/MuradGaramollayev/wearable-icp-closed-loop-security/actions/workflows/ci.yml/badge.svg)](https://github.com/MuradGaramollayev/wearable-icp-closed-loop-security/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> **This is an engineering model, not a medical device.** It contains no clinical or physiological data. All deviations are in arbitrary units. Nothing here was tested on people or on hardware, and it must not be used for any medical decision.

It accompanies the paper *"Adaptive Fluid Redistribution and Intracranial Pressure Stabilization Architecture for Long-Duration Spaceflight"* (M. Garamollayev, A. Salayev, N. Alizade, S. Aliyeva), 77th International Astronautical Congress, Antalya, 2026 (IAC-26,A1,IP,99,x108105).

## Why security matters here

In microgravity, body fluid moves towards the head. The paper proposes a garment that applies compression and lower-body negative pressure (LBNP) according to sensor readings. If someone can forge those readings, they control the actuators. This repository shows both halves: the control loop, and what happens to it under attack.

```mermaid
flowchart LR
    S[Sensors<br/>HRV, temperature, perfusion] -->|encrypted and signed frame| V{Valid tag,<br/>sequence, time?}
    V -->|yes| Z{Plausible?<br/>z-score}
    V -->|no| H[Hold last safe level]
    Z -->|yes| C[Priority-weighted<br/>controller]
    Z -->|no| H
    C --> A[Compression and LBNP]
    H --> A
    A --> B[Fluid-shift model]
    B --> S
```

## Results

Produced by `python -m wearable_icp.reproduce` (seed 2026) and stored in [results/results.json](results/results.json).

**Control.** Mean deviation from the 1 g baseline in the last 10 minutes of a 60-minute run:

| Countermeasure | Deviation (a.u.) |
|---|---|
| None | 1.00 |
| Static LBNP, 10 minutes every 20 minutes | 0.83 |
| Adaptive closed loop | 0.10 |

![Control response](docs/figures/control_response.png)

The sizes of these differences follow from the gains assumed in `config.py`. They illustrate the control concept and say nothing about medical benefit. The behaviour follows the description in Section 4.2 of the paper; the curves are computed by this model and are not a copy of Fig. 5.

**Attack.** From minute 30 an attacker blocks the real frames and reports "no deviation":

| Case | Deviation in the last 10 minutes |
|---|---|
| No attack | 0.10 |
| Attack, no trust layer | 0.99 |
| Attack, with trust layer | 0.10 |

![Attack response](docs/figures/attack_response.png)

The trust layer rejects the forged frames, and the controller holds its last safe level. This works because the disturbance in the model is constant. With a changing disturbance, holding is safe only for a limited time.

**Overhead and detector**, compared with the paper:

| Quantity | Paper | This code |
|---|---|---|
| Authentication overhead | 16 to 28 bytes per frame | 28 bytes |
| Overhead at 8-byte payload | 350 % | 350 % |
| Detection of spoofed readings, 5 to 30 % intensity | 94.1 to 99.2 % | 97.9 to 98.1 % |
| False positives | 3.2 to 4.4 % | 0.8 to 0.9 % |

The detector rates do not match the paper exactly. The paper gives the threshold (z > 3) but not the noise model or the size of the spoofed change, so both are assumed here. The detection rate depends directly on that size: small changes pass.

## What is implemented

- Control law `P = 0.40*ICP proxy + 0.25*HRV + 0.15*temperature + 0.20*perfusion`, updated every 10 s
- Pressures limited to the published ranges: 20 to 60 mmHg compression, -10 to -30 mmHg LBNP
- Frames with AES-CTR encryption, a truncated HMAC-SHA-256 tag, a sequence number and a timestamp
- Separate keys for each device, mission epoch and direction
- Z-score check that learns only from accepted readings
- Hold-last-safe-level behaviour when no valid reading arrives

Described in the paper but not implemented: separate control of the calf, thigh and abdomen zones, signed over-the-air updates, and the manual override console.

## Quick start

```bash
pip install -e ".[dev]"
python -m wearable_icp.reproduce
pytest
```

## Limitations

- The plant is one first-order equation. It is not fitted to any measurement.
- The three sensor channels are noisy copies of one state. Real HRV, skin temperature and perfusion behave differently, and their link to intracranial pressure is an open research question.
- The master key is all zeros in the simulation. Key storage is outside the scope.
- An attacker who holds the key, or who manipulates the sensor physically and slowly, is not stopped.

## Project status and history

The code was written in December 2026 from the published paper, as a reference implementation. It is not the original script behind the paper's figures. An AI coding assistant was used, as the commit trailers show. The paper is copyrighted by the IAF and is not included.

## Citation

See [CITATION.cff](CITATION.cff).

## License

[MIT](LICENSE)
