# Walkthrough

Plain-English notes for explaining this project in an interview.

## One-minute version

A wearable garment reads sensors and changes pressure on the legs. I ask a security question: what if the sensor messages are forged? In my model, an attacker who reports "everything is normal" makes the controller switch the garment off, and the simulated deviation returns to the untreated level. With signed frames and a plausibility check, the forged messages are dropped and the garment keeps its last safe setting.

## Follow the code

1. `plant.py`: one equation. Without help, the deviation goes to 1. Pressure pulls it down.
2. `control.py`: the weighted score from the paper. The controller changes its level by at most 5 % per step.
3. `trust.py`: builds and checks frames. The order of the checks matters: first the tag, then sequence and time, then decryption. Nothing from an unverified frame is used.
4. `detector.py`: compares each reading with a slow forecast. Only accepted readings update the forecast, so an attacker cannot slowly train it with rejected values.
5. `simulation.py`: connects everything. `attack_from` starts the attack.

## Questions to expect

**Why does the adaptive curve stop at 0.10 and not at zero?** At full pressure the two actuators remove 45 % + 45 % of the disturbance. The last 10 % is out of reach. That is an assumption, and I can change it in `config.py`.

**Why both a signature and a z-score?** The signature stops outsiders. The z-score helps when the sensor itself is faulty or manipulated, because such a frame has a valid signature.

**Why truncate the HMAC to 16 bytes?** Sensor payloads are small, so every byte counts. A 128-bit tag is still far beyond guessing. The paper gives 16 to 28 bytes of overhead.

**Why is holding the last value acceptable?** In this model the disturbance is constant. In a real system the hold needs a time limit and then a safe default chosen by medical experts.

**Is this clinically validated?** No. It is a control and security model with invented units. I always say this first.
