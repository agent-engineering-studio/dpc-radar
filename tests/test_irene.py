from __future__ import annotations

import io
from datetime import timedelta

import h5py
import httpx
import numpy as np
import pytest
from scipy.io import netcdf_file

from dpc_radar import DpcRadarError, RainGrid
from dpc_radar.irene import Irene
from tests.test_nowcast import field, sri


def frames(count: int = 6, step: int = 5) -> list[RainGrid]:
    return [sri(field(60, 50 + 2 * k), step * (k - count + 1)) for k in range(count)]


class FakeIrene:
    """A server that answers member ``m`` with ``m + 1`` mm/h everywhere, at every step."""

    def __init__(self, wrong_shape: bool = False) -> None:
        self.calls: list[dict[str, str]] = []
        self.past: list[np.ndarray] = []
        self.wrong_shape = wrong_shape

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/model/info":
            return httpx.Response(200, json={"name": "irene"})
        params = dict(request.url.params)
        self.calls.append(params)
        body = request.read()
        start = body.index(b"CDF")
        nc = netcdf_file(io.BytesIO(body[start:]), "r", mmap=False)
        past = np.array(nc.variables["RR"][:])
        nc.close()
        self.past.append(past)
        members, steps = int(params["ensemble_size"]), int(params["forecast_steps"])
        shape = (members, steps, *past.shape[1:])
        if self.wrong_shape:
            shape = (members, steps, 32, 32)
        out = (
            np.ones(shape, np.float32)
            * (np.arange(members, dtype=np.float32) + 1)[:, None, None, None]
        )
        buffer = io.BytesIO()
        with h5py.File(buffer, "w") as f:
            f["precipitation_forecast"] = out
        return httpx.Response(200, content=buffer.getvalue())


def irene(server: FakeIrene, batch: int = 3) -> Irene:
    return Irene(
        "http://irene", batch=batch, client=httpx.Client(transport=httpx.MockTransport(server))
    )


def test_members_are_asked_in_batches() -> None:
    server = FakeIrene()
    out = irene(server, batch=2).members(frames(), minutes=30, members=5)
    assert [c["ensemble_size"] for c in server.calls] == ["2", "2", "1"]
    assert all(c["forecast_steps"] == "6" for c in server.calls)
    assert len(out) == 5 and len(out[0]) == 6
    first = out[0][0]
    assert first.unit == "mm/h" and first.lead == timedelta(minutes=5)
    assert out[-1][-1].lead == timedelta(minutes=30)
    assert first.issued == frames()[-1].time


def test_only_the_last_six_frames_are_sent_and_nan_is_sent_as_dry() -> None:
    server = FakeIrene()
    past = frames(8)
    past[-1].data[0, 0] = np.nan
    irene(server).members(past, minutes=5, members=1)
    sent = server.past[0]
    assert sent.shape[0] == 6
    assert np.array_equal(sent[-1][1:, 1:], np.nan_to_num(past[-1].data)[1:, 1:])
    assert sent[-1][0, 0] == 0.0


def test_where_a_frame_was_not_known_the_forecast_is_not_known() -> None:
    past = frames()
    past[2].data[5, 5] = np.nan
    ahead = irene(FakeIrene()).rain_ahead(past, minutes=60, members=2)
    assert np.isnan(ahead.data[5, 5])
    assert np.isfinite(ahead.data[6, 6])


def test_rain_ahead_is_the_mean_of_the_members() -> None:
    # Members of 1 and 2 mm/h for an hour: 1.5 mm.
    ahead = irene(FakeIrene()).rain_ahead(frames(), minutes=60, members=2)
    assert ahead.unit == "mm" and ahead.window == timedelta(hours=1)
    assert float(np.nanmean(ahead.data)) == pytest.approx(1.5)


def test_the_chance_is_the_share_of_members() -> None:
    # Ten members of 1 to 10 mm in the hour, in one call: four reach 7 mm.
    chance = irene(FakeIrene(), batch=10).chance(frames(), mm=7, minutes=60, members=10)
    assert chance.unit == "probability" and chance.threshold == 7
    assert float(np.nanmean(chance.data)) == pytest.approx(0.4)


@pytest.mark.parametrize("minutes", [0, 7, 65, 120])
def test_no_further_than_an_hour(minutes: int) -> None:
    with pytest.raises(DpcRadarError, match="5 to 60"):
        irene(FakeIrene()).members(frames(), minutes=minutes)


def test_six_frames_five_minutes_apart() -> None:
    with pytest.raises(DpcRadarError, match="last 6 frames"):
        irene(FakeIrene()).members(frames(4))
    with pytest.raises(DpcRadarError, match="apart"):
        irene(FakeIrene()).members(frames(step=10))


def test_an_answer_on_another_grid_is_refused() -> None:
    with pytest.raises(DpcRadarError, match="answered"):
        irene(FakeIrene(wrong_shape=True)).members(frames(), minutes=5, members=1)


def test_info_and_bad_arguments() -> None:
    assert irene(FakeIrene()).info() == {"name": "irene"}
    with pytest.raises(DpcRadarError):
        Irene(batch=0)
    with pytest.raises(DpcRadarError):
        irene(FakeIrene()).members(frames(), members=0)


def test_the_url_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DPC_RADAR_IRENE_URL", "http://irene:8000/")
    assert Irene().url == "http://irene:8000"
    assert Irene("http://elsewhere").url == "http://elsewhere"
    monkeypatch.delenv("DPC_RADAR_IRENE_URL")
    assert Irene().url == "http://127.0.0.1:8086"
