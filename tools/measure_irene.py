"""Measure IRENE (it4lia/irene, FBK) against the nowcast and persistence, on the same storms.

IRENE runs in its own container, never in this environment: its weights are a
pickle, and loading a pickle runs code. Build its image from the Hugging Face
repo pinned to a commit, and serve it on this machine only::

    docker run --rm -p 127.0.0.1:8000:8000 \\
        -v <folder>/model.ckpt:/app/model.ckpt:ro irene-serve:6a37e54

Then::

    uv run --extra history --extra nowcast --group irene python -m tools.measure_irene \\
        --history italian-radar-dpc-sri.zarr --since 2020 --until 2020 [--cases 120]

The moments are drawn as in :mod:`tools.measure_nowcast` (same rule, same
seed), from the years asked. IRENE was trained on SRI from 2021-01-01 to
2025-12-11, so only moments outside those years are a fair test; 2020 is the
first year with a frame every five minutes (from spring), which IRENE needs.
``--melito`` reads instead the night of Melito di Porto Salvo (10 October 2026)
from the ARCO Data Hub, with ``ARCODATAHUB_USERNAME`` and ``ARCODATAHUB_ACCESS_KEY``.

Besides CSI, bias and Brier skill as in :mod:`tools.measure_nowcast`:

* **IRENE mean** is the mean of the members, **IRENE member** each member
  scored on its own (the counts summed over the members): the mean smooths the
  peaks away, a member keeps them;
* the chance of IRENE is the share of members over the threshold, against
  :func:`dpc_radar.nowcast.chance`;
* FSS at 10 mm/h over squares of 5, 10 and 20 km: a core two pixels off is a
  miss for CSI and not for whoever lives there (1 is perfect);
* the seconds per forecast, of IRENE (as the server counts them) and of the nowcast.

IRENE was trained to 60 minutes: the rows at 120 are outside its training.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import io
import pickle
import tempfile
import time
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from affine import Affine
from rasterio.crs import CRS

from dpc_radar import SRI, RainGrid
from dpc_radar.history import SriHistory
from tools.measure_nowcast import AHEAD, BACK, LEADS, RATES, SUMS, Score, cases

_nowcast = importlib.import_module("dpc_radar.nowcast")

FSS_RATE = 10.0  # mm/h
FSS_KM = (5, 10, 20)
MELITO = (15.78, 37.92)  # lon, lat
MELITO_ISSUES = [
    datetime(2026, 10, 9, 23, 30, tzinfo=UTC) + timedelta(minutes=30 * k) for k in range(10)
]


class Irene:
    """The served model: frames of mm/h in, members x steps of mm/h out."""

    def __init__(self, url: str, members: int, timeout: float, batch: int = 10) -> None:
        self.url = url.rstrip("/")
        self.members = members
        self.batch = batch  # members asked in one call: fewer calls, more memory on the server
        self.http = httpx.Client(timeout=timeout)
        self.seconds: list[float] = []

    def info(self) -> dict[str, Any]:
        response = self.http.get(f"{self.url}/model/info")
        response.raise_for_status()
        return dict(response.json())

    def __call__(self, frames: np.ndarray, steps: int) -> np.ndarray:
        """``(members, steps, y, x)``, asked ``batch`` members at a time."""
        import h5py
        from scipy.io import netcdf_file

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "past.nc"
            nc = netcdf_file(path, "w", version=2)
            nc.createDimension("time", frames.shape[0])
            nc.createDimension("y", frames.shape[1])
            nc.createDimension("x", frames.shape[2])
            rr = nc.createVariable("RR", "f4", ("time", "y", "x"))
            rr[:] = np.nan_to_num(frames, nan=0.0).astype(np.float32)
            rr.units = "mm/h"
            nc.close()
            payload = path.read_bytes()
        out: list[np.ndarray] = []
        while len(out) < self.members:
            ask = min(self.batch, self.members - len(out))
            response = self.http.post(
                f"{self.url}/predict",
                params={"forecast_steps": steps, "ensemble_size": ask},
                files={"file": ("past.nc", payload, "application/x-netcdf")},
            )
            response.raise_for_status()
            self.seconds.append(float(response.headers.get("X-Elapsed-Seconds", "nan")))
            with h5py.File(io.BytesIO(response.content), "r") as f:
                out.extend(np.asarray(f["precipitation_forecast"], dtype=np.float32))
        return np.stack(out)


class Fss:
    """Fractions skill score, summed over the cases."""

    def __init__(self) -> None:
        self.diff = self.ref = 0.0

    def add(self, forecast: np.ndarray, seen: np.ndarray, threshold: float, size: int) -> None:
        from scipy.ndimage import uniform_filter

        valid = np.isfinite(seen)
        f = ((np.nan_to_num(forecast) >= threshold) & valid).astype(np.float32)
        o = ((np.nan_to_num(seen) >= threshold) & valid).astype(np.float32)
        pf = uniform_filter(f, size=size, mode="constant")[valid]
        po = uniform_filter(o, size=size, mode="constant")[valid]
        self.diff += float(((pf - po) ** 2).sum())
        self.ref += float((pf**2).sum() + (po**2).sum())

    def __str__(self) -> str:
        return f"{1 - self.diff / self.ref:.2f}" if self.ref else "-"


METHODS = ("persistence", "nowcast", "IRENE mean", "IRENE member")


def measure(args: argparse.Namespace, irene: Irene) -> None:
    history = SriHistory(args.history)
    transform = Affine(history._dx, 0, history._x0, 0, history._dy, history._y0)
    crs = CRS.from_wkt(history._crs_wkt)
    km = abs(history._dx) / 1000.0

    def frame(i: int) -> np.ndarray:
        data = history.frame(i)
        assert data is not None
        return data.astype(np.float32)

    chosen = cases(history, args.cases, args.seed, args.since, args.until)
    # The sums so far, saved after every case: a run of hours can stop and go on.
    key = (args.seed, args.since, args.until, tuple(chosen), irene.members)
    state: dict[str, Any] = {
        "key": key,
        "done": 0,
        "rate": defaultdict(Score),
        "total": defaultdict(Score),
        "fss": defaultdict(Fss),
        "brier": defaultdict(float),
        "pixels": defaultdict(int),
        "rained": defaultdict(int),
        "ours": [],
        "seconds": [],
    }
    if args.state is not None and args.state.exists():
        saved = pickle.loads(args.state.read_bytes())  # our own file, written below
        if saved["key"] == key:
            state = saved
            print(f"going on from case {state['done'] + 1}", flush=True)
    rate: dict[tuple[float, int, str], Score] = state["rate"]
    total: dict[tuple[float, str], Score] = state["total"]
    fss: dict[tuple[int, int, str], Fss] = state["fss"]
    brier: dict[tuple[float, int, str], float] = state["brier"]
    pixels: dict[tuple[float, int], int] = state["pixels"]
    rained: dict[tuple[float, int], int] = state["rained"]
    ours: list[float] = state["ours"]
    irene.seconds = state["seconds"]
    for n, i in enumerate(chosen, start=1):
        if n <= state["done"]:
            continue
        grids = [
            RainGrid(SRI, history.time(k), frame(k), transform, crs) for k in range(i - BACK, i + 1)
        ]
        now = grids[-1].data
        t0 = time.perf_counter()
        moved = [f.data for f in _nowcast.nowcast(grids, minutes=5 * AHEAD)]
        ours.append(time.perf_counter() - t0)
        members = irene(np.stack([g.data for g in grids[1:]]), AHEAD)
        mean = members.mean(axis=0)
        seen = [frame(k) for k in range(i + 1, i + AHEAD + 1)]
        for lead in LEADS:
            k = lead // 5 - 1
            single = {"persistence": now, "nowcast": moved[k], "IRENE mean": mean[k]}
            for threshold in RATES:
                for name, field in single.items():
                    rate[threshold, lead, name].add(field, seen[k], threshold)
                for m in members:
                    rate[threshold, lead, "IRENE member"].add(m[k], seen[k], threshold)
            for size_km in FSS_KM:
                size = round(size_km / km)
                for name, field in single.items():
                    fss[size_km, lead, name].add(field, seen[k], FSS_RATE, size)
                for m in members:
                    fss[size_km, lead, "IRENE member"].add(m[k], seen[k], FSS_RATE, size)
        for lead in LEADS:
            steps = lead // 5
            fell = np.sum(seen[:steps], axis=0) / 12.0
            ahead = np.sum(moved[:steps], axis=0) / 12.0
            theirs = members[:, :steps].sum(axis=1) / 12.0
            if lead == 60:
                for mm in SUMS:
                    total[mm, "persistence"].add(now * (lead / 60.0), fell, mm)
                    total[mm, "nowcast"].add(ahead, fell, mm)
                    total[mm, "IRENE mean"].add(theirs.mean(axis=0), fell, mm)
                    for t in theirs:
                        total[mm, "IRENE member"].add(t, fell, mm)
            both = np.isfinite(ahead) & np.isfinite(fell)
            reach = round(_nowcast.SPREAD_KM_PER_MINUTE * lead / km)
            for mm in SUMS:
                yes = fell[both] >= mm
                chance = _nowcast._share(ahead, mm, reach)[both]
                share = (theirs >= mm).mean(axis=0)[both]
                brier[mm, lead, "chance"] += float(((chance - yes) ** 2).sum())
                brier[mm, lead, "IRENE"] += float(((share - yes) ** 2).sum())
                pixels[mm, lead] += int(both.sum())
                rained[mm, lead] += int(yes.sum())
        state["done"] = n
        if args.state is not None:
            part = args.state.with_suffix(".part")
            part.write_bytes(pickle.dumps(state))
            part.replace(args.state)
        print(f"{n}/{len(chosen)} {history.time(i):%Y-%m-%d %H:%M}", flush=True)

    first, last = history.time(min(chosen)), history.time(max(chosen))
    print(
        f"\n{len(chosen)} cases from {first:%Y-%m-%d} to {last:%Y-%m-%d}, seed {args.seed}, "
        f"{irene.members} members of IRENE"
    )
    print(
        f"seconds per forecast of two hours: nowcast {np.median(ours):.1f} (median), "
        f"IRENE {np.median(irene.seconds):.1f} per member (median, as the server counts them)"
    )
    head = " | ".join(METHODS)
    print(
        f"\nIntensity: CSI (bias)\n| mm/h | Minutes | {head} |\n|---|---|" + "---|" * len(METHODS)
    )
    for threshold in RATES:
        for lead in LEADS:
            cells = " | ".join(str(rate[threshold, lead, m]) for m in METHODS)
            print(f"| {threshold:g} | {lead} | {cells} |")
    print(f"\nRain of the next hour: CSI (bias)\n| mm | {head} |\n|---|" + "---|" * len(METHODS))
    for mm in SUMS:
        print(f"| {mm:g} | " + " | ".join(str(total[mm, m]) for m in METHODS) + " |")
    print(
        f"\nFSS at {FSS_RATE:g} mm/h\n| km | Minutes | {head} |\n|---|---|" + "---|" * len(METHODS)
    )
    for size_km in FSS_KM:
        for lead in LEADS:
            cells = " | ".join(str(fss[size_km, lead, m]) for m in METHODS)
            print(f"| {size_km} | {lead} | {cells} |")
    print(
        "\nChance: Brier skill\n| mm | Minutes | Pixels that got it | chance() | IRENE members |"
        "\n|---|---|---|---|---|"
    )
    for mm in SUMS:
        for lead in LEADS:
            base = rained[mm, lead] / pixels[mm, lead]
            reference = base * (1 - base) * pixels[mm, lead]
            print(
                f"| {mm:g} | {lead} | {100 * base:.2f} % "
                f"| {1 - brier[mm, lead, 'chance'] / reference:+.2f} "
                f"| {1 - brier[mm, lead, 'IRENE'] / reference:+.2f} |"
            )


async def _melito_frames() -> list[RainGrid]:
    from dpc_radar.arco import ArcoClient

    start = MELITO_ISSUES[0] - timedelta(minutes=5 * BACK)
    end = MELITO_ISSUES[-1] + timedelta(minutes=5 * AHEAD)
    async with ArcoClient() as arco:  # the account from the environment
        return await arco.frames("SRI", start, end)


def melito(irene: Irene) -> None:
    grids = asyncio.run(_melito_frames())
    at = {g.time: g for g in grids}
    point = [MELITO]
    print(
        "| Issued (UTC) | Nowcast, 1 h | IRENE mean, 1 h | Seen, 1 h | Nowcast, 2 h "
        "| IRENE mean, 2 h | Seen, 2 h | chance() of 20 mm, 2 h | IRENE share of 20 mm, 2 h |"
        "\n|---|---|---|---|---|---|---|---|---|"
    )
    for issued in MELITO_ISSUES:
        past = [at.get(issued - timedelta(minutes=5 * k)) for k in range(BACK, -1, -1)]
        after = [at.get(issued + timedelta(minutes=5 * k)) for k in range(1, AHEAD + 1)]
        if any(g is None for g in past + after):
            print(f"| {issued:%H:%M} | frames missing |")
            continue
        here = past[-1]

        def sample(field: np.ndarray, like: RainGrid = here) -> float:
            value = RainGrid(SRI, like.time, field, like.transform, like.crs).sample(point)[0]
            return float("nan") if value is None else value

        moved = [f.data for f in _nowcast.nowcast(past, minutes=5 * AHEAD)]
        members = irene(np.stack([g.data for g in past[1:]]), AHEAD)
        cells = [f"{issued:%H:%M}"]
        for steps in (12, 24):
            ours = sample(np.sum(moved[:steps], axis=0) / 12.0)
            theirs = members[:, :steps].sum(axis=1) / 12.0
            seen = sample(np.sum([g.data for g in after[:steps]], axis=0) / 12.0)
            cells += [f"{ours:.1f} mm", f"{sample(theirs.mean(axis=0)):.1f} mm", f"{seen:.1f} mm"]
        two_hours = members.sum(axis=1) / 12.0
        ours_chance = _nowcast.chance(past, mm=20.0, minutes=120).sample(point)[0]
        share = sample((two_hours >= 20.0).mean(axis=0).astype(np.float32))
        cells += [f"{ours_chance:.2f}", f"{share:.2f}"]
        print("| " + " | ".join(cells) + " |", flush=True)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--history", type=Path)
    parser.add_argument("--cases", type=int, default=120)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--since", type=int, default=2020)
    parser.add_argument("--until", type=int, default=2020)
    parser.add_argument("--melito", action="store_true")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--members", type=int, default=10)
    parser.add_argument(
        "--batch", type=int, default=3, help="members per call: 10 at once need over 8 GB"
    )
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument(
        "--state", type=Path, help="where the sums are saved after each case, to go on after a stop"
    )
    args = parser.parse_args(argv)
    irene = Irene(args.url, args.members, args.timeout, args.batch)
    print(f"IRENE: {irene.info()}")
    if args.melito:
        melito(irene)
    else:
        if args.history is None:
            parser.error("--history is needed, unless --melito")
        measure(args, irene)


if __name__ == "__main__":
    main()
