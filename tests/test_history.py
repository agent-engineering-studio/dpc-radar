from __future__ import annotations

import json
import shutil
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest
from numcodecs import Blosc
from rasterio.crs import CRS

from dpc_radar import DpcRadarError
from dpc_radar.history import EPOCH, SriHistory, suspect
from tests.conftest import TMERC

DATA = Path(__file__).parent / "data"
SHAPE = (1400, 1200)


def store(folder: Path, minutes: list[int], frames: dict[int, np.ndarray]) -> Path:
    """A minimal IT-DPC-SRI Zarr v2 store: the files SriHistory reads."""
    codec = Blosc(cname="zstd")
    root = folder / "italian-radar-dpc-sri.zarr"
    for name in ("RR", "time", "crs"):
        (root / name).mkdir(parents=True)
    (root / "RR" / ".zarray").write_text(json.dumps({"shape": [len(minutes), *SHAPE]}))
    (root / "crs" / ".zattrs").write_text(
        json.dumps(
            {
                "GeoTransform": "-600000.0 1000.0 0.0 650000.0 0.0 -1000.0",
                "crs_wkt": CRS.from_proj4(TMERC).to_wkt(),
            }
        )
    )
    (root / "time" / "0").write_bytes(codec.encode(np.array(minutes, dtype="<i8").tobytes()))
    for i, frame in frames.items():
        (root / "RR" / f"{i}.0.0").write_bytes(codec.encode(frame.astype("<f4").tobytes()))
    return root


def _frame(mmh: float) -> np.ndarray:
    data = np.full(SHAPE, mmh, dtype="f4")
    data[:, :100] = np.nan  # no coverage on the western edge
    return data


MELITO = (15.78, 37.92)
WEST = (4.6, 45.0)  # inside the grid, in the no-coverage strip
FAR = (0.0, 60.0)  # outside the grid


def test_hourly_weights_each_frame_by_the_time_it_covers(tmp_path: Path) -> None:
    hour = 8 * 60  # 2010-01-01 08:00
    # 07:00, 07:15, 07:30, 07:45 at 4, 8, 8, 4 mm/h: one hour, 6 mm
    minutes = [hour - 60, hour - 45, hour - 30, hour - 15, hour]
    frames = {0: _frame(4), 1: _frame(8), 2: _frame(8), 3: _frame(4), 4: _frame(0)}
    sri = SriHistory(store(tmp_path, minutes, frames))
    assert len(sri) == 5 and sri.first == EPOCH + timedelta(hours=7)
    assert sri.last == EPOCH + timedelta(hours=8) and sri.time(1).minute == 15
    rain = sri.hourly([MELITO, WEST, FAR], EPOCH + timedelta(hours=7), EPOCH + timedelta(hours=8))
    assert rain == {EPOCH + timedelta(hours=8): [6.0, None, None]}
    series = sri.hourly_series(
        [MELITO, WEST, FAR], EPOCH + timedelta(hours=7), EPOCH + timedelta(hours=8)
    )
    assert series.values == rain
    assert series.origins == {EPOCH + timedelta(hours=8): ["radar", "missing", "missing"]}
    assert series.share("merging_split") == [0.0, 0.0, 0.0]  # radar only: nothing imputed


def test_an_hour_covered_less_than_half_is_not_measured(tmp_path: Path) -> None:
    hour = 8 * 60
    minutes = [hour - 60, hour - 45, hour - 30, hour - 15]
    frames = {0: _frame(4), 3: _frame(4)}  # two of four chunks missing: 30 min... minus one
    sri = SriHistory(store(tmp_path, minutes, {0: frames[0]}))
    rain = sri.hourly([MELITO], EPOCH + timedelta(hours=7), EPOCH + timedelta(hours=8))
    assert rain == {EPOCH + timedelta(hours=8): [None]}  # 15 minutes covered
    sri = SriHistory(store(tmp_path / "b", minutes, {0: _frame(4), 1: _frame(4)}))
    rain = sri.hourly([MELITO], EPOCH + timedelta(hours=7), EPOCH + timedelta(hours=8))
    assert rain == {EPOCH + timedelta(hours=8): [4.0]}  # 30 minutes: enough


def test_a_gap_counts_15_minutes_at_most(tmp_path: Path) -> None:
    sri = SriHistory(store(tmp_path, [7 * 60, 9 * 60], {0: _frame(10), 1: _frame(10)}))
    assert sri.frame(5) is None
    rain = sri.hourly([MELITO], EPOCH + timedelta(hours=7), EPOCH + timedelta(hours=10))
    # 07:00 covers 15 minutes only: not measured. The last frame covers 5 minutes.
    assert rain == {EPOCH + timedelta(hours=8): [None], EPOCH + timedelta(hours=10): [None]}


def _storm(violent: int, heavy: int, wet: int) -> np.ndarray:
    """A frame with that many pixels at 120, 60 and 5 mm/h, dry elsewhere."""
    data = np.zeros(SHAPE, dtype="f4").ravel()
    data[:violent] = 120
    data[violent : violent + heavy] = 60
    data[violent + heavy : violent + heavy + wet] = 5
    return data.reshape(SHAPE)


def test_what_a_corrupted_frame_looks_like() -> None:
    assert not suspect(_frame(4))
    assert not suspect(_storm(90, 0, 0))  # a few pixels: too little to tell
    assert not suspect(_storm(400, 1500, 30_000))  # a large storm inside its rain
    assert suspect(_storm(400, 1500, 3_000))  # violent rain with little rain around it
    assert suspect(_storm(400, 100, 30_000))  # a flat patch: nothing between 50 and 100
    assert suspect(_storm(2500, 9000, 200_000))  # more violent rain than a frame ever had
    assert suspect(_storm(0, 5000, 10_000))  # a disk of heavy rain (2010 stops at 100 mm/h)
    assert not suspect(_storm(0, 5000, 100_000))
    assert not suspect(_storm(150, 150, 10_000))  # under 200 heavy pixels the share does not count


def test_hourly_reads_a_corrupted_frame_as_missing(tmp_path: Path) -> None:
    hour = 8 * 60
    minutes = [hour - 60, hour - 45, hour - 30, hour - 15, hour]
    frames = {0: _frame(4), 1: _frame(8), 2: _frame(120), 3: _frame(4), 4: _frame(0)}
    sri = SriHistory(store(tmp_path, minutes, frames))
    rain = sri.hourly([MELITO], EPOCH + timedelta(hours=7), EPOCH + timedelta(hours=8))
    assert rain[EPOCH + timedelta(hours=8)][0] == pytest.approx((4 + 8 + 4) / 3)


def test_a_real_chunk_decodes(tmp_path: Path) -> None:
    root = store(tmp_path, [0], {})
    shutil.copy(DATA / "it-dpc-sri-RR-166809.0.0", root / "RR" / "0.0.0")
    frame = SriHistory(root).frame(0)
    assert frame is not None and frame.shape == SHAPE
    assert int(np.isfinite(frame).sum()) == 809_736
    assert float(np.nanmax(frame)) == pytest.approx(10.109375)


def test_not_a_store(tmp_path: Path) -> None:
    with pytest.raises(DpcRadarError, match="IT-DPC-SRI"):
        SriHistory(tmp_path)
