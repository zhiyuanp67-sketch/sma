from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"


REQUIRED_COLUMNS = ["t", "u_l", "u_r", "i_l", "i_r", "v_l", "v_r", "r_l", "r_r", "x"]


def load_data(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV缺少列: {missing}\n需要列名: {REQUIRED_COLUMNS}")
    df = df[REQUIRED_COLUMNS].copy()
    df = df.replace([np.inf, -np.inf], np.nan).dropna().reset_index(drop=True)
    return df


def add_physics_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add physics-inspired features for antagonistic SMA modeling."""

    out = df.copy()
    dt = np.gradient(out["t"].to_numpy())
    dt = np.clip(dt, 1e-6, None)

    out["p_l"] = out["i_l"] ** 2 * out["r_l"]
    out["p_r"] = out["i_r"] ** 2 * out["r_r"]
    out["p_diff"] = out["p_l"] - out["p_r"]
    out["p_sum"] = out["p_l"] + out["p_r"]
    out["r_diff"] = out["r_l"] - out["r_r"]
    out["i_diff"] = out["i_l"] - out["i_r"]
    out["u_diff"] = out["u_l"] - out["u_r"]
    out["x_dot"] = np.gradient(out["x"].to_numpy(), out["t"].to_numpy())
    out["x_prev"] = out["x"].shift(1).bfill()
    out["x_next"] = out["x"].shift(-1).ffill()

    # Equivalent thermal proxy states from measured power, not true temperature.
    # This gives the model a simple memory term before we move to PyTorch PINN.
    tau = 1.5
    heat_l = np.zeros(len(out))
    heat_r = np.zeros(len(out))
    p_l = out["p_l"].to_numpy()
    p_r = out["p_r"].to_numpy()
    for k in range(1, len(out)):
        heat_l[k] = heat_l[k - 1] + dt[k] * (p_l[k] - heat_l[k - 1]) / tau
        heat_r[k] = heat_r[k - 1] + dt[k] * (p_r[k] - heat_r[k - 1]) / tau
    out["heat_l"] = heat_l
    out["heat_r"] = heat_r
    out["heat_diff"] = heat_l - heat_r

    return out


def make_window_features(df: pd.DataFrame, window: int) -> tuple[np.ndarray, np.ndarray, list[str]]:
    base_features = [
        "u_l",
        "u_r",
        "i_l",
        "i_r",
        "r_l",
        "r_r",
        "p_l",
        "p_r",
        "p_diff",
        "p_sum",
        "r_diff",
        "i_diff",
        "u_diff",
        "x",
        "x_dot",
        "heat_l",
        "heat_r",
        "heat_diff",
    ]

    x_all = df[base_features].to_numpy(dtype=np.float64)
    y_all = df["x_next"].to_numpy(dtype=np.float64)

    rows = []
    y = []
    names = []
    for lag in range(window):
        for name in base_features:
            names.append(f"{name}_t-{window - lag - 1}")

    for k in range(window, len(df) - 1):
        rows.append(x_all[k - window + 1 : k + 1].reshape(-1))
        y.append(y_all[k])
    return np.asarray(rows), np.asarray(y), names


def train_model(x_train: np.ndarray, y_train: np.ndarray) -> Pipeline:
    model = MLPRegressor(
        hidden_layer_sizes=(96, 64, 32),
        activation="tanh",
        solver="adam",
        alpha=2e-4,
        learning_rate_init=6e-4,
        max_iter=900,
        random_state=42,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=50,
        verbose=False,
    )
    return Pipeline([("scaler", StandardScaler()), ("mlp", model)]).fit(x_train, y_train)


def physics_diagnostics(t: np.ndarray, y_true: np.ndarray, y_pred: np.ndarray, p_diff: np.ndarray) -> dict[str, float]:
    """Diagnostic residuals that will later become differentiable PINN losses."""

    x_dot = np.gradient(y_pred, t)
    x_ddot = np.gradient(x_dot, t)

    # Normalized force-balance proxy:
    # m*x_ddot + c*x_dot + k*x should correlate with left-right heating power difference.
    m = 1.0
    c = 1.2
    k = 0.8
    dyn = m * x_ddot + c * x_dot + k * y_pred
    p = (p_diff - np.mean(p_diff)) / (np.std(p_diff) + 1e-9)
    d = (dyn - np.mean(dyn)) / (np.std(dyn) + 1e-9)
    force_proxy_residual = float(np.mean((d - p) ** 2))

    smooth_residual = float(np.mean(np.diff(y_pred, n=2) ** 2))
    data_rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    return {
        "data_rmse_mm": data_rmse,
        "force_proxy_residual": force_proxy_residual,
        "smooth_residual": smooth_residual,
    }


def plot_outputs(
    t_test: np.ndarray,
    y_test: np.ndarray,
    y_pred: np.ndarray,
    train_loss: list[float],
    val_scores: list[float],
) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(11, 5))
    plt.plot(t_test, y_test, label="measured x", linewidth=1.8)
    plt.plot(t_test, y_pred, label="predicted x", linewidth=1.6)
    plt.xlabel("time / s")
    plt.ylabel("slider displacement / mm")
    plt.title("Antagonistic SMA displacement prediction")
    plt.legend()
    plt.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "prediction_plot.png", dpi=180)
    plt.close()

    plt.figure(figsize=(9, 5))
    if train_loss:
        plt.plot(train_loss, label="training loss")
    if val_scores:
        plt.plot(val_scores, label="validation score")
    plt.xlabel("iteration")
    plt.title("MLP training curve")
    plt.legend()
    plt.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(OUT_DIR / "training_curve.png", dpi=180)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DATA_DIR / "sim_antagonistic_sma.csv")
    parser.add_argument("--window", type=int, default=20)
    args = parser.parse_args()

    if not args.csv.exists():
        raise FileNotFoundError(
            f"找不到数据文件: {args.csv}\n"
            f"先运行: python sma_pinn/simulate_data.py"
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = load_data(args.csv)
    df = add_physics_features(raw)
    x, y, feature_names = make_window_features(df, args.window)

    split = int(len(x) * 0.78)
    x_train, x_test = x[:split], x[split:]
    y_train, y_test = y[:split], y[split:]

    model = train_model(x_train, y_train)
    y_pred = model.predict(x_test)

    t_test = df["t"].to_numpy()[args.window : len(df) - 1][split:]
    p_diff_test = df["p_diff"].to_numpy()[args.window : len(df) - 1][split:]

    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    diag = physics_diagnostics(t_test, y_test, y_pred, p_diff_test)

    mlp = model.named_steps["mlp"]
    plot_outputs(
        t_test,
        y_test,
        y_pred,
        list(getattr(mlp, "loss_curve_", [])),
        list(getattr(mlp, "validation_scores_", [])),
    )

    with open(OUT_DIR / "sma_physics_informed_mlp.pkl", "wb") as f:
        pickle.dump({"model": model, "feature_names": feature_names, "window": args.window}, f)

    report = [
        "Antagonistic SMA physics-informed MLP result",
        f"csv: {args.csv}",
        f"samples: {len(df)}",
        f"window: {args.window}",
        f"RMSE/mm: {rmse:.6f}",
        f"MAE/mm: {mae:.6f}",
        f"R2: {r2:.6f}",
        "",
        "Physics diagnostics:",
        *[f"{k}: {v:.6f}" for k, v in diag.items()],
        "",
        "Outputs:",
        str(OUT_DIR / "prediction_plot.png"),
        str(OUT_DIR / "training_curve.png"),
        str(OUT_DIR / "sma_physics_informed_mlp.pkl"),
    ]
    (OUT_DIR / "physics_residuals.txt").write_text("\n".join(report), encoding="utf-8")

    print("\n".join(report))


if __name__ == "__main__":
    main()

