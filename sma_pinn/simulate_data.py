from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"


def generate_antagonistic_sma_data(n: int = 4500, dt: float = 0.02, seed: int = 7) -> pd.DataFrame:
    """Generate a synthetic antagonistic SMA dataset.

    The synthetic model is intentionally simple but has the right structure:
    PWM -> current/resistance/power -> temperature-like state -> force difference -> slider position.
    It lets the learning pipeline run before the real experiment data is available.
    """

    rng = np.random.default_rng(seed)
    t = np.arange(n) * dt

    # Smooth random PWM commands, with left/right antagonistic behavior.
    base = 0.5 + 0.18 * np.sin(2 * np.pi * 0.035 * t) + 0.08 * np.sin(2 * np.pi * 0.11 * t)
    chirp = 0.15 * np.sin(2 * np.pi * (0.015 + 0.00001 * t) * t)
    noise = rng.normal(0, 0.025, size=n)
    u_l = np.clip(base + chirp + noise, 0.05, 0.95)
    u_r = np.clip(1.0 - base + 0.7 * chirp + rng.normal(0, 0.025, size=n), 0.05, 0.95)

    v_supply = 5.0
    r0_l = 10.6
    r0_r = 10.9
    alpha_r = 0.018
    tau_heat = 1.15
    tau_cool = 2.6
    ambient = 25.0

    temp_l = np.zeros(n)
    temp_r = np.zeros(n)
    temp_l[0] = ambient
    temp_r[0] = ambient

    r_l = np.zeros(n)
    r_r = np.zeros(n)
    i_l = np.zeros(n)
    i_r = np.zeros(n)
    x = np.zeros(n)
    v_l = v_supply * u_l
    v_r = v_supply * u_r

    for k in range(1, n):
        r_l[k - 1] = r0_l * (1.0 + alpha_r * np.tanh((temp_l[k - 1] - 45.0) / 25.0))
        r_r[k - 1] = r0_r * (1.0 + alpha_r * np.tanh((temp_r[k - 1] - 45.0) / 25.0))
        i_l[k - 1] = v_l[k - 1] / max(r_l[k - 1], 1e-6)
        i_r[k - 1] = v_r[k - 1] / max(r_r[k - 1], 1e-6)

        p_l = i_l[k - 1] ** 2 * r_l[k - 1]
        p_r = i_r[k - 1] ** 2 * r_r[k - 1]

        # First-order equivalent thermal states.
        dtemp_l = (8.0 * p_l - (temp_l[k - 1] - ambient) / tau_cool) / tau_heat
        dtemp_r = (8.0 * p_r - (temp_r[k - 1] - ambient) / tau_cool) / tau_heat
        temp_l[k] = temp_l[k - 1] + dt * dtemp_l
        temp_r[k] = temp_r[k - 1] + dt * dtemp_r

        # Antagonistic force proxy and slider dynamics.
        f_l = 0.22 * np.tanh((temp_l[k] - 45.0) / 22.0)
        f_r = 0.22 * np.tanh((temp_r[k] - 45.0) / 22.0)
        target = 8.0 * (f_l - f_r)
        x[k] = x[k - 1] + dt * (target - x[k - 1]) / 0.55

    r_l[-1] = r0_l * (1.0 + alpha_r * np.tanh((temp_l[-1] - 45.0) / 25.0))
    r_r[-1] = r0_r * (1.0 + alpha_r * np.tanh((temp_r[-1] - 45.0) / 25.0))
    i_l[-1] = v_l[-1] / r_l[-1]
    i_r[-1] = v_r[-1] / r_r[-1]

    # Add measurement noise to imitate the real acquisition board.
    x_meas = x + rng.normal(0, 0.015, size=n)
    i_l_meas = i_l + rng.normal(0, 0.003, size=n)
    i_r_meas = i_r + rng.normal(0, 0.003, size=n)
    r_l_meas = r_l + rng.normal(0, 0.015, size=n)
    r_r_meas = r_r + rng.normal(0, 0.015, size=n)

    return pd.DataFrame(
        {
            "t": t,
            "u_l": u_l,
            "u_r": u_r,
            "i_l": i_l_meas,
            "i_r": i_r_meas,
            "v_l": v_l,
            "v_r": v_r,
            "r_l": r_l_meas,
            "r_r": r_r_meas,
            "x": x_meas,
        }
    )


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out = DATA_DIR / "sim_antagonistic_sma.csv"
    df = generate_antagonistic_sma_data()
    df.to_csv(out, index=False, encoding="utf-8")
    print(f"saved: {out}")
    print(df.head())


if __name__ == "__main__":
    main()

