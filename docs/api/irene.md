# IRENE, a learned nowcast

[IRENE](https://huggingface.co/it4lia/irene) (FBK, for the ARCO Data Hub)
gives a set of possible futures of the next hour from the last half hour of
SRI frames. `dpc_radar.irene` asks a server that runs it; the model never
runs in the library, because its weights are a pickle, and loading a pickle
runs code.

```bash
docker compose --profile irene up -d irene   # http://127.0.0.1:8086
pip install "dpc-radar[irene]"
```

```python
from dpc_radar.irene import Irene

irene = Irene()  # or Irene("http://irene:8000"), or DPC_RADAR_IRENE_URL
frames = ...  # the last six SRI frames, five minutes apart, as for nowcast()
melito = [(15.78, 37.92)]

irene.chance(frames, mm=20, minutes=60).sample(melito)  # the share of ten members
irene.rain_ahead(frames, minutes=60).sample(melito)  # the mean of three members, mm
irene.members(frames, minutes=30, members=3)  # [member][step], mm/h
```

## When to use it, and when not

Measured on 2020, outside its training, against
[`dpc_radar.nowcast`](nowcast.md#against-irene-a-learned-nowcast):

- **Use it** for the chance of rain in the next hour: `Irene.chance` is better
  than `nowcast.chance` at every threshold (5, 10, 20 mm) and every lead. And
  for widespread rain (1-5 mm/h) up to an hour.
- **Not** for heavy rain. At 10 mm/h it is no better than the extrapolation,
  and the mean of the members (`rain_ahead`) forecasts heavy rain on a quarter
  of the pixels that get it.
- **Not** past the hour: IRENE was trained to 60 minutes, and the engine
  stops there. `dpc_radar.nowcast` stays the default, and the only one to two
  hours.

It is slow: about 18 seconds per member for two hours on a laptop CPU, a
little more than a third of that for an hour. `batch` members are asked in
one call (3 by default); ten in one call need more than 7 GB on the server.

The server's weights are downloaded from Hugging Face, at the commit of the
code, by whoever turns the profile on, and their sha256 is checked every
time. The code is BSD-2-Clause; whether that covers the weights, the authors
have not said yet.

::: dpc_radar.irene
