"""Deep-learning PFT retrieval: multi-output residual MLP with uncertainty.

One network predicts all PFTs jointly (shared spectral representation) from
the full Rrs spectrum. Each output has a mean and a log-variance trained with
a masked Gaussian negative log-likelihood, so missing targets for some PFTs
do not discard the pixel. A deep ensemble (several seeds) adds epistemic
uncertainty: total variance = mean aleatoric variance + variance of the means.

Inputs per pixel-month: per-spectrum standardized Rrs (spectral shape, as in
Xi et al. 2020), log10 of the spectral mean (brightness, which the EOF approach
discards), and optionally month (sin/cos) and scaled lat/lon.
"""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd
import torch
from torch import nn

from .eof import standardize_spectra
from .features import scale_coord


def _device(name: str = "auto") -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


class ResBlock(nn.Module):
    def __init__(self, width: int, dropout: float):
        super().__init__()
        self.net = nn.Sequential(
            nn.LayerNorm(width), nn.Linear(width, width), nn.GELU(),
            nn.Dropout(dropout), nn.Linear(width, width),
        )

    def forward(self, x):
        return x + self.net(x)


class PFTNet(nn.Module):
    def __init__(self, n_in: int, n_out: int, width: int = 128, n_blocks: int = 3, dropout: float = 0.1):
        super().__init__()
        self.inp = nn.Linear(n_in, width)
        self.blocks = nn.Sequential(*[ResBlock(width, dropout) for _ in range(n_blocks)])
        self.head = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 2 * n_out))
        self.n_out = n_out

    def forward(self, x):
        h = self.head(self.blocks(self.inp(x)))
        mu, logvar = h[:, : self.n_out], h[:, self.n_out:]
        return mu, torch.clamp(logvar, -10.0, 5.0)


def masked_gaussian_nll(mu, logvar, y, mask):
    nll = 0.5 * (logvar + (y - mu) ** 2 * torch.exp(-logvar))
    return (nll * mask).sum() / mask.sum().clamp(min=1)


def masked_mse(mu, y, mask):
    return (((y - mu) ** 2) * mask).sum() / mask.sum().clamp(min=1)


class DNNPFT:
    """Same interface as pilot.EOFPFT: fit(df, rcols) / predict(df, rcols)."""

    def __init__(self, pfts: list[str], ecfg: dict, mcfg: dict | None = None, members: int | None = None):
        self.pfts = pfts
        self.ecfg = ecfg
        self.cfg = dict(ecfg.get("dnn", {}))
        self.seed = (mcfg or {}).get("random_state", 42)
        self.members_n = members or self.cfg.get("members", 5)
        self.nets: list[PFTNet] = []
        self.x_mu = self.x_sd = self.y_mu = self.y_sd = None
        self.history: list[pd.DataFrame] = []

    # ---------- features ----------
    def _raw_features(self, df: pd.DataFrame, rcols: list[str]) -> np.ndarray:
        X = df[rcols].to_numpy(dtype=float)
        Z, mu = standardize_spectra(X)
        cols = [Z, np.log10(np.clip(mu, 1e-6, None))[:, None]]
        if self.cfg.get("use_month", True):
            m = pd.to_datetime(df["time"]).dt.month.to_numpy()
            cols += [np.sin(2 * np.pi * m / 12)[:, None], np.cos(2 * np.pi * m / 12)[:, None]]
        if self.cfg.get("use_coords", False):
            r = self.ecfg.get("_region")
            cols += [scale_coord(df["lat"], r["lat_min"], r["lat_max"])[:, None],
                     scale_coord(df["lon"], r["lon_min"], r["lon_max"])[:, None]]
        return np.hstack(cols)

    def _targets(self, df: pd.DataFrame) -> np.ndarray:
        return df[[f"y_{p}" for p in self.pfts]].to_numpy(dtype=float)

    # ---------- training ----------
    def _train_member(self, X, Y, M, seed: int, dev) -> tuple[PFTNet, pd.DataFrame]:
        c = self.cfg
        torch.manual_seed(seed)
        rng = np.random.default_rng(seed)
        n = len(X)
        idx = rng.permutation(n)
        n_val = max(int(c.get("val_fraction", 0.1) * n), 1)
        va, tr = idx[:n_val], idx[n_val:]
        t = lambda a: torch.as_tensor(a, dtype=torch.float32, device=dev)  # noqa: E731
        Xtr, Ytr, Mtr, Xva, Yva, Mva = t(X[tr]), t(Y[tr]), t(M[tr]), t(X[va]), t(Y[va]), t(M[va])

        net = PFTNet(X.shape[1], Y.shape[1], c.get("width", 128), c.get("n_blocks", 3), c.get("dropout", 0.1)).to(dev)
        opt = torch.optim.AdamW(net.parameters(), lr=c.get("lr", 1e-3), weight_decay=c.get("weight_decay", 1e-4))
        sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, factor=0.5, patience=max(c.get("patience", 10) // 3, 1))
        loss_kind, warmup = c.get("loss", "nll"), c.get("mse_warmup_epochs", 5)
        bs = c.get("batch_size", 2048)
        best, best_state, wait, rows = np.inf, None, 0, []

        for epoch in range(c.get("max_epochs", 200)):
            net.train()
            perm = torch.randperm(len(Xtr), device=dev)
            tot = 0.0
            for i in range(0, len(Xtr), bs):
                b = perm[i:i + bs]
                mu, logvar = net(Xtr[b])
                use_mse = loss_kind == "mse" or epoch < warmup  # stabilize means before learning variances
                loss = masked_mse(mu, Ytr[b], Mtr[b]) if use_mse else masked_gaussian_nll(mu, logvar, Ytr[b], Mtr[b])
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(), 5.0)
                opt.step()
                tot += loss.item() * len(b)
            net.eval()
            with torch.no_grad():
                mu, logvar = net(Xva)
                v_mse = masked_mse(mu, Yva, Mva).item()
                v_nll = masked_gaussian_nll(mu, logvar, Yva, Mva).item()
            monitor = v_mse if (loss_kind == "mse" or epoch < warmup) else v_nll
            rows.append({"seed": seed, "epoch": epoch, "train_loss": tot / len(Xtr), "val_mse": v_mse, "val_nll": v_nll})
            if epoch == warmup:
                best, wait = np.inf, 0  # loss changes from MSE to NLL
            sched.step(monitor)
            if monitor < best - 1e-5:
                best, best_state, wait = monitor, copy.deepcopy(net.state_dict()), 0
            else:
                wait += 1
                if wait >= c.get("patience", 10) and epoch >= warmup:
                    break
        if best_state is not None:
            net.load_state_dict(best_state)
        return net.cpu().eval(), pd.DataFrame(rows)

    def fit(self, df: pd.DataFrame, rcols: list[str]) -> "DNNPFT":
        X = self._raw_features(df, rcols)
        Y = self._targets(df)
        ok = np.isfinite(X).all(axis=1) & np.isfinite(Y).any(axis=1)
        X, Y = X[ok], Y[ok]
        self.x_mu, self.x_sd = X.mean(0), X.std(0) + 1e-8
        self.y_mu, self.y_sd = np.nanmean(Y, 0), np.nanstd(Y, 0) + 1e-8
        Xn = (X - self.x_mu) / self.x_sd
        M = np.isfinite(Y).astype(float)
        Yn = np.nan_to_num((Y - self.y_mu) / self.y_sd)
        dev = _device(self.cfg.get("device", "auto"))
        torch.set_num_threads(max(torch.get_num_threads(), 1))
        self.nets, self.history = [], []
        for k in range(self.members_n):
            net, hist = self._train_member(Xn, Yn, M, self.seed + k, dev)
            self.nets.append(net)
            self.history.append(hist.assign(member=k))
        return self

    # ---------- prediction ----------
    def predict(self, df: pd.DataFrame, rcols: list[str]) -> pd.DataFrame:
        X = self._raw_features(df, rcols)
        ok = np.isfinite(X).all(axis=1)
        Xn = torch.as_tensor((X[ok] - self.x_mu) / self.x_sd, dtype=torch.float32)
        mus, vars_ = [], []
        with torch.no_grad():
            for net in self.nets:
                parts = [net(Xn[i:i + 65536]) for i in range(0, len(Xn), 65536)]
                mu = torch.cat([p[0] for p in parts]).numpy()
                lv = torch.cat([p[1] for p in parts]).numpy()
                mus.append(mu)
                vars_.append(np.exp(lv) if self.cfg.get("loss", "nll") == "nll" else np.zeros_like(mu))
        mus, vars_ = np.stack(mus), np.stack(vars_)
        mean = mus.mean(0) * self.y_sd + self.y_mu
        aleatoric = vars_.mean(0) * self.y_sd**2
        epistemic = mus.var(0) * self.y_sd**2
        out = pd.DataFrame(index=df.index)
        for j, p in enumerate(self.pfts):
            for name, arr in (("yhat", mean[:, j]), ("sd", np.sqrt(aleatoric[:, j] + epistemic[:, j])),
                              ("sd_epi", np.sqrt(epistemic[:, j]))):
                col = np.full(len(df), np.nan)
                col[ok] = arr
                out[f"{name}_{p}"] = col
        return out

    def training_history(self) -> pd.DataFrame:
        return pd.concat(self.history, ignore_index=True) if self.history else pd.DataFrame()
