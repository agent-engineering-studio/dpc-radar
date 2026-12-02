"""The rain of the next hours from ICON-2I, the weather model of the Agenzia ItaliaMeteo.

The radar sees the rain that is falling; moved along its motion it says the next
two hours (:mod:`dpc_radar.nowcast`). After that only a weather model can say
where it will rain. ICON-2I is the national one: 2.2 km over Italy, run at 00
and 12 UTC, 72 hours ahead, open data of the Agenzia ItaliaMeteo with ARPAE
(CC BY 4.0) on MeteoHub, no key and no account.

Of each run this module downloads one file, ``TOT_PREC`` (about 80 MB): the
precipitation since the start of the run, one GRIB2 message an hour. The rain
of one hour is the difference of two of them. The file is read with rasterio
(the GRIB driver of GDAL), which dpc-radar already needs.

It is kept apart from the API so that it can become a library of its own, as
the readers of the other sources are: nothing here knows of the radar.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import httpx
import numpy as np
import rasterio
from affine import Affine
from limen_common import atomic_write, data_dir

_log = logging.getLogger(__name__)

#: Where MeteoHub lists the runs: one folder ``YYYYMMDDHH`` each.
BASE: Final = "https://meteohub.agenziaitaliameteo.it/nwp/ICON-2I_SURFACE_PRESSURE_LEVELS"
#: Who to credit, on the map and in the API.
CREDIT: Final = "Agenzia ItaliaMeteo, modello ICON-2I, CC BY 4.0"
_RUN = re.compile(r'href="(\d{10})/"')
_FILE = re.compile(r'href="([^"]+\.grib)"')
_KEEP_RUNS = 2


def run_url(run: datetime) -> str:
    """The folder of the ``TOT_PREC`` file of a run."""
    return f"{BASE}/{run:%Y%m%d%H}/TOT_PREC/"


@dataclass(frozen=True)
class HourOfRain:
    """The rain of one hour, ``(time - 1 h, time]``, in mm, on the grid of the model."""

    run: datetime
    time: datetime
    data: np.ndarray
    transform: Affine
    crs: Any


class Icon2i:
    """The newest run of ICON-2I on disk, and the rain of its hours.

    ``folder`` defaults to ``icon2i`` in the data folder of the Limen libraries
    (``$DATA_ROOT/icon2i``). Only the newest two runs are kept.
    """

    def __init__(self, client: httpx.AsyncClient, folder: Path | None = None) -> None:
        self.client = client
        self.folder = folder if folder is not None else data_dir("icon2i")
        self._lock = asyncio.Lock()

    async def runs(self) -> list[datetime]:
        """The runs MeteoHub lists, the newest first."""
        page = await self.client.get(f"{BASE}/", timeout=30)
        page.raise_for_status()
        found = {
            datetime.strptime(m, "%Y%m%d%H").replace(tzinfo=UTC) for m in _RUN.findall(page.text)
        }
        return sorted(found, reverse=True)

    def path(self, run: datetime) -> Path:
        return self.folder / f"icon2i_tot_prec_{run:%Y%m%d%H}.grib"

    async def newest(self) -> Path | None:
        """The file of the newest run that has its ``TOT_PREC``, downloaded if missing.

        ``None`` when MeteoHub lists no run with the file. A failure on a run
        falls back to the one before, if it is already on disk.
        """
        async with self._lock:
            for run in (await self.runs())[:_KEEP_RUNS]:
                file = self.path(run)
                if file.exists():
                    return file
                try:
                    listing = await self.client.get(run_url(run), timeout=30)
                    listing.raise_for_status()
                    names = _FILE.findall(listing.text)
                    if not names:
                        continue  # the run is still being written
                    _log.info("downloading ICON-2I %s", run)
                    data = await self.client.get(run_url(run) + names[0], timeout=600)
                    data.raise_for_status()
                except httpx.HTTPError as exc:
                    _log.warning("ICON-2I %s not downloaded: %s", run, exc)
                    continue
                await asyncio.to_thread(atomic_write, file, data.content)
                self._prune()
                return file
            older = sorted(self.folder.glob("icon2i_tot_prec_*.grib"), reverse=True)
            return older[0] if older else None

    def _prune(self) -> None:
        for old in sorted(self.folder.glob("icon2i_tot_prec_*.grib"), reverse=True)[_KEEP_RUNS:]:
            old.unlink(missing_ok=True)


def run_of(file: Path) -> datetime:
    """The start of the run a file holds, from its name."""
    stamp = file.stem.rsplit("_", 1)[-1]
    return datetime.strptime(stamp, "%Y%m%d%H").replace(tzinfo=UTC)


def hour_of_rain(file: Path, time: datetime) -> HourOfRain | None:
    """The rain of the hour that ends at ``time`` (a full hour), from a run on disk.

    ``None`` if the run does not reach it: before its start plus one hour, or
    past its last hour.
    """
    run = run_of(file)
    lead = (time - run) // timedelta(hours=1)
    if time != run + timedelta(hours=lead) or lead < 1:
        return None
    with rasterio.open(file) as src:
        if lead + 1 > src.count:  # band k is the total at run + (k - 1) h
            return None
        after = src.read(lead + 1).astype("float32")
        before = src.read(lead).astype("float32")
        transform, crs = src.transform, src.crs
    rain = np.clip(after - before, 0.0, None)  # rounding can make a hair below zero
    return HourOfRain(run, time, rain, transform, crs)


__all__ = ["BASE", "CREDIT", "HourOfRain", "Icon2i", "hour_of_rain", "run_of", "run_url"]
