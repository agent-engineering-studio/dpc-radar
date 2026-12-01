"""IRENE, the learned nowcast of FBK for the ARCO Data Hub, asked over HTTP.

`IRENE <https://huggingface.co/it4lia/irene>`_ is a recurrent convolutional
network trained on the SRI of 2021-2025: from the last half hour of frames it
gives a set of possible futures (*members*). This module does not run it. It
asks a server that does: the model's weights are a pickle, and loading a
pickle runs code, so they stay in their own container. ``docker compose
--profile irene up irene`` serves it on this machine (``compose.yaml``).

What it is good for is in the reference ("Against IRENE"), measured on 2020,
outside its training. Better than :mod:`dpc_radar.nowcast` on widespread rain
(1-5 mm/h) up to an hour, and its :meth:`Irene.chance` is better than
:func:`dpc_radar.nowcast.chance` at every threshold; not better on heavy rain,
which the mean of the members smooths away; trained to an hour, and poor past
it. So this engine goes to :data:`MAX_MINUTES` (60) and no further:
:mod:`dpc_radar.nowcast` stays the default, and the only one past the hour.

It is slow: about 18 seconds per member for two hours on a laptop CPU, so
about 10 for three members and one hour. The weights are public; whether
their licence (the code's is BSD-2-Clause) covers them, the authors have not
said yet.

It needs h5py and SciPy (extra ``irene``, ``pip install "dpc-radar[irene]"``)
and frames of the SRI five minutes apart, at least :data:`FRAMES`.
"""

from __future__ import annotations

import io
import itertools
import os
import tempfile
from collections.abc import Iterable
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from dpc_radar.errors import DpcRadarError
from dpc_radar.grid import RainGrid
from dpc_radar.nowcast import Forecast

#: Frames IRENE reads: the last half hour, the last one being now.
FRAMES = 6
#: The step it was trained on.
STEP = timedelta(minutes=5)
#: How far ahead this engine goes: what IRENE was trained to.
MAX_MINUTES = 60
#: The URL of ``docker compose --profile irene up irene``, unless
#: ``DPC_RADAR_IRENE_URL`` says another.
DEFAULT_URL = "http://127.0.0.1:8086"


def _modules() -> tuple[Any, Any]:
    try:
        import h5py
        from scipy.io import netcdf_file
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise DpcRadarError('IRENE needs h5py and SciPy: pip install "dpc-radar[irene]"') from exc
    return h5py, netcdf_file


class Irene:
    """A server of IRENE: frames of mm/h in, members of mm/h out.

    ``batch`` is how many members are asked in one call: the server holds them
    all in memory, and ten in one call need more than 7 GB. ``client`` is an
    :class:`httpx.Client` of your own (a proxy, a transport for tests).
    """

    def __init__(
        self,
        url: str | None = None,
        *,
        timeout: float = 600.0,
        batch: int = 3,
        client: httpx.Client | None = None,
    ) -> None:
        if batch < 1:
            raise DpcRadarError(f"batch is at least one member, not {batch}")
        self.url = (url or os.environ.get("DPC_RADAR_IRENE_URL") or DEFAULT_URL).rstrip("/")
        self.batch = batch
        self._http = client or httpx.Client(timeout=timeout)

    def info(self) -> dict[str, Any]:
        """What the server says of the model it loaded."""
        response = self._http.get(f"{self.url}/model/info")
        response.raise_for_status()
        return dict(response.json())

    def _past(self, grids: Iterable[RainGrid]) -> tuple[RainGrid, np.ndarray]:
        frames = list(grids)[-FRAMES:]
        if len(frames) < FRAMES:
            raise DpcRadarError(f"IRENE reads the last {FRAMES} frames, not {len(frames)}")
        now = frames[-1]
        for a, b in itertools.pairwise(frames):
            if b.time - a.time != STEP:
                raise DpcRadarError(
                    f"IRENE reads frames {STEP} apart, not {b.time - a.time} "
                    f"({b.time:%Y-%m-%d %H:%M})"
                )
            if b.data.shape != a.data.shape or b.transform != a.transform:
                raise DpcRadarError("IRENE reads frames on one grid")
        return now, np.stack([f.data for f in frames]).astype(np.float32)

    def _ask(self, past: np.ndarray, steps: int, members: int) -> np.ndarray:
        h5py, netcdf_file = _modules()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "past.nc"
            nc = netcdf_file(path, "w", version=2)
            nc.createDimension("time", past.shape[0])
            nc.createDimension("y", past.shape[1])
            nc.createDimension("x", past.shape[2])
            rr = nc.createVariable("RR", "f4", ("time", "y", "x"))
            rr[:] = np.nan_to_num(past, nan=0.0)
            rr.units = "mm/h"
            nc.close()
            payload = path.read_bytes()
        out: list[np.ndarray] = []
        while len(out) < members:
            ask = min(self.batch, members - len(out))
            response = self._http.post(
                f"{self.url}/predict",
                params={"forecast_steps": steps, "ensemble_size": ask},
                files={"file": ("past.nc", payload, "application/x-netcdf")},
            )
            response.raise_for_status()
            with h5py.File(io.BytesIO(response.content), "r") as f:
                got = np.asarray(f["precipitation_forecast"], dtype=np.float32)
            if got.ndim != 4 or got.shape[0] != ask or got.shape[2:] != past.shape[1:]:
                raise DpcRadarError(f"IRENE answered {got.shape}, not {ask} members on the grid")
            out.extend(got)
        # The model reads NaN as dry; where any frame was not known, the
        # forecast is not known either.
        unknown = ~np.all(np.isfinite(past), axis=0)
        members_ = np.stack(out)
        members_[:, :, unknown] = np.nan
        return members_

    def _run(
        self, grids: Iterable[RainGrid], minutes: int, members: int
    ) -> tuple[RainGrid, np.ndarray]:
        if members < 1:
            raise DpcRadarError(f"members is at least one, not {members}")
        if not 5 <= minutes <= MAX_MINUTES or minutes % 5:
            raise DpcRadarError(
                f"IRENE goes from 5 to {MAX_MINUTES} minutes, by five; not {minutes}"
            )
        now, past = self._past(grids)
        return now, self._ask(past, minutes // 5, members)

    def members(
        self, grids: Iterable[RainGrid], *, minutes: int = MAX_MINUTES, members: int = 3
    ) -> list[list[Forecast]]:
        """The intensity (mm/h) of each member at every step: ``[member][step]``.

        A single member keeps the peaks that the mean of the members smooths
        away, and it is as likely as any other.
        """
        now, fields = self._run(grids, minutes, members)
        return [
            [
                Forecast(now.time, STEP * (k + 1), "mm/h", step, now.transform, now.crs)
                for k, step in enumerate(member)
            ]
            for member in fields
        ]

    def rain_ahead(
        self, grids: Iterable[RainGrid], *, minutes: int = MAX_MINUTES, members: int = 3
    ) -> Forecast:
        """The millimetres of the next ``minutes``, the mean of the members.

        The mean is the best single guess on widespread rain and the worst on
        heavy rain: it forecasts 10 mm/h on a quarter of the pixels that get them.
        """
        now, fields = self._run(grids, minutes, members)
        total = fields.sum(axis=1).mean(axis=0) * np.float32(STEP / timedelta(hours=1))
        window = STEP * fields.shape[1]
        data = total.astype(np.float32)
        return Forecast(now.time, window, "mm", data, now.transform, now.crs, window)

    def chance(
        self,
        grids: Iterable[RainGrid],
        *,
        mm: float,
        minutes: int = MAX_MINUTES,
        members: int = 10,
    ) -> Forecast:
        """The chance (0 to 1) of at least ``mm`` in the next ``minutes``: the share of members.

        With ``members`` members the chance moves by ``1 / members``: ten give
        tenths, the measure used ten.
        """
        now, fields = self._run(grids, minutes, members)
        totals = fields.sum(axis=1) * np.float32(STEP / timedelta(hours=1))
        share = np.mean(totals >= mm, axis=0).astype(np.float32)
        share[~np.all(np.isfinite(totals), axis=0)] = np.nan
        window = STEP * fields.shape[1]
        return Forecast(now.time, window, "probability", share, now.transform, now.crs, window, mm)
