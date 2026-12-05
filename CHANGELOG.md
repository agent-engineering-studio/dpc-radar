# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- The rain map needs `icon2i` 0.2.0 (`demo` extra): the run of ICON-2I it
  shows is checked before it is kept (the run, the accumulation since the
  start, all 73 hours, with a manifest and its hash), and a run still being
  written is skipped for the one before. No change to the library.

## [0.9.1] - 2026-12-05

### Changed

- The rain map says what Play shows: the info cards ("The data", "This is
  not an alert", "How the numbers are made") now name the weather model
  ICON-2I of the Agenzia ItaliaMeteo past two hours, and tell the layers,
  measured rain, from Play, forecast rain.
- `icon2i>=0.1.1` in the `demo` group (its full README).
- Development dependencies updated (the `python` group, 7 packages).

## [0.9.0] - 2026-12-03

### Added

- `MergingArchive.hourly_series(points, start, end)`: the hourly rain with
  the origin of each value, `merging` (the «Merging» total shared out as the
  radar saw it), `merging_split` (split in equal parts because the radar saw
  nothing or missed an hour: the amount is measured, the timing is not),
  `radar` (no «Merging») or `missing`. `HourlySeries.share(origin)` gives the
  part of each point's hours with that origin, so the imputed share can enter
  the reliability of a series. `archive.block_origin` gives the origin of one
  hour of a block. `SriHistory.hourly_series` answers the same way (`radar` or
  `missing`). `hourly()` is unchanged. ([#60])
- `BiasMap.season` and `BiasMap.covers(time)`: the days the bias map was built
  on (9 June to 16 November 2026), and whether a time falls in that part of the
  year. A winter reading is outside the fit. ([#60])
- `Reliability.common()`: the reliability at a point on the scale every Limen
  library shares, a `limen_common.Reliability` (not measured outside the
  mosaic; the known parts as reasons). ([#61])
- `DPC_RADAR_DATA_DIR` moves this library's folder alone, before
  `DATA_ROOT`. ([#61])

[#60]: https://github.com/agent-engineering-studio/dpc-radar/issues/60
[#61]: https://github.com/agent-engineering-studio/dpc-radar/issues/61

### Changed

- `make ui` runs the rain map: it is a UI to use, not only a demo. `make demo`
  stays as its old name.
- The map opens on the whole of Italy when no place is given (it opened on
  Gioia del Colle). A place given opens at zoom 9 instead of 11, so the
  storms coming towards it are in the picture, and its name shows when the
  mouse is over its marker instead of always covering the map.
- The film at the bottom is the rain of the next 24 hours, from now, whatever
  layer the map shows: the newest radar frame, the nowcast every ten minutes
  up to two hours, then the weather model ICON-2I of the Agenzia ItaliaMeteo
  hour by hour (open data, CC BY 4.0, from MeteoHub, read with the new
  library [icon2i](https://github.com/agent-engineering-studio/icon2i), in the
  `demo` group: one `TOT_PREC` file a run in `$DATA_ROOT/icon2i`). Every time
  carries its day, every frame its source. The buttons at the top, the rain
  already fallen, wait for Pause while the film plays. API: `/api/film`,
  `/api/forecast.png?lead=<minutes>`, `/api/model.png?t=<hour>`.
- The library now depends on [limen-common](https://github.com/agent-engineering-studio/limen-common)
  (`limen-common[http]>=0.1.1`), the building blocks shared by the Limen libraries. ([#61])
- `RadarClient` retries with `limen_common.http.send`: the same statuses as
  before (429, 500, 502, 503, 504, never a frame that is gone), but a
  `Retry-After` in seconds is now honoured and no wait is longer than 30 s.
- The distances to the radars and the paths of the storms use
  `limen_common.haversine_m` (mean Earth radius 6,371.0088 km instead of
  6,371 km: under 0.2 m in 100 km).
- `default_directory()` follows `limen_common.data_dir` for the variables;
  without any, it is still `$XDG_CACHE_HOME/dpc-radar` or `~/.cache/dpc-radar`
  (not `./data/dpc-radar`), so a folder already filled keeps being read.
- The demo has a new interface: a dark page where the map fills the window and
  the rain is the brightest thing on it. The layers and their switches float
  over the map, the legend stands on its left, and the film is a bar at the
  bottom with the frames, the source and **Live**; the card of a place sits
  beside the map (under it on a phone), with the rain of now in large type, the
  rare sums marked and a ring for how far the radar can be trusted. The
  OpenStreetMap tiles are turned dark by the page; tiles given with
  `DPC_RADAR_TILES` are shown as they are.

### Fixed

- The map zooms with the mouse wheel again: the new interface fills the
  window, so the wheel no longer has a page to scroll.

### Removed

- The demo no longer uses Bootstrap Italia: its fonts, Inter and Space Grotesk,
  are served by the page itself.

## [0.8.0] - 2026-12-01

### Added

- `dpc_radar.irene` (extra `irene`): IRENE, the learned nowcast of FBK, as an
  optional engine asked over HTTP, up to 60 minutes. `Irene.chance` (the share
  of the members over a threshold), `Irene.rain_ahead` (their mean) and
  `Irene.members`, as `Forecast`s; the URL from `DPC_RADAR_IRENE_URL`. The
  extrapolation of `dpc_radar.nowcast` stays the default and the only one past
  the hour (#55).
- `compose.yaml`, profile `irene`: the server, built from the Hugging Face repo
  at commit `6a37e54`; the weights downloaded once and checked by sha256, run
  without privileges on a read-only disk, on `127.0.0.1:8086`.
- `tools/measure_irene.py` and the `irene` dependency group: IRENE (FBK) measured
  against the nowcast and persistence over HTTP, its weights kept in their own
  container. The results, on 2020 and on 2021–2025, are in the nowcast page (#55).
- `tools/measure_nowcast.cases` takes an `until` year.

## [0.7.0] - 2026-11-29

### Removed

- The MCP server (`dpc-radar mcp`, `dpc_radar.mcp_server`) and the `mcp`
  extra. dpc-radar is a data library: a tool server built elsewhere (Limen's)
  calls `dpc_radar.facts.Facts`, whose methods were the server's tools.

### Added

- `dpc_radar.facts.ANSWER_RULES`: the rules for whoever words an answer from
  the facts, formerly the server's instructions.
- The `facts` extra (scipy, shapely): every method of `Facts`, what the `mcp`
  extra installed besides the protocol.

### Changed

- `docker compose up` publishes the page on `127.0.0.1` only. Set
  `DPC_RADAR_BIND=0.0.0.0` to serve it to other machines, as before.
- `make help` lists the targets.
- The README states an open doubt on `SRT1`: this library calls it radar only,
  the ARCO Data Hub serves the same frames as `SRT1_adj`, adjusted with rain
  gauges. Not checked with the DPC; what is measured is that it is not the
  «Merging» (43 % to 118 % of `CUM3` on ten episodes of 2026).

## [0.6.0] - 2026-11-28

### Added

- `dpc_radar.arco` (extra `arco`): `ArcoClient` reads the radar stores of the
  [ARCO Data Hub](https://arcodatahub.com/) (Fondazione Bruno Kessler on DPC
  data) one frame at a time, as a `RainGrid`: `frame(name, time)`,
  `frames(name, start, end, limit=288)`, `times(name, start, end)`,
  `last(name)`, `store(name)`. Any frame since 2010 and the one of a few
  minutes ago, for `SRI`, `SRT1`, `VMI`, `CAPPI2`-`CAPPI8`, `VIL`, `ETM` and
  `OPERA` (the VMI of Europe at 2 km). Read without zarr or xarray: one
  request for a frame of `SRI`, two for the sharded stores. With `cache`, the
  time axis and every frame read are kept on disk and not asked again.
- It needs a free account (`ARCODATAHUB_USERNAME`, `ARCODATAHUB_ACCESS_KEY`,
  now in `.env.example`) and the subscription to each dataset: the only part
  of the library that is not open without a key. Nothing else depends on it.
- *No echo* is told from *not measured*: `-9998` in the store becomes `-inf`
  in a reflectivity and 0 in a height or a quantity of water, `-9999` becomes
  `NaN`.

## [0.5.0] - 2026-11-25

### Added

- `default_directory()` (`dpc_radar.local`): the library's own data folder,
  `$DATA_ROOT/dpc-radar`, otherwise `$XDG_CACHE_HOME/dpc-radar` or
  `~/.cache/dpc-radar`. `DATA_ROOT` is the root shared with Limen and the other
  libraries of agent-engineering-studio. Inside it, `merging/` and
  `it_dpc_sri/`.
- `init(directory=None, *, days=2, history=False, client=None, retries=3,
  concurrency=32)` and `dpc-radar init`: download what the library needs to
  work offline, the «Merging» of the last days and, with `history`, the
  IT-DPC-SRI store (~51 GB). Safe to run again; a file that fails is counted
  in the `InitReport`, not raised.
- `history.mirror(folder)`: copy IT-DPC-SRI file by file from ECMWF's object
  store, resumable, with the frames the store lacks written to `missing.txt`.

### Changed

- `MergingArchive()`, `SriHistory()` and `dpc-radar archive` take no folder:
  they default to the library's folder. A folder passed is used as before.
- `scripts/fetch-data.sh` and `docker compose run --rm init` run `dpc-radar
  init` into `data/dpc-radar/` (or `$DATA_ROOT/dpc-radar`), no longer
  `data/archive/`: move an archive you want to keep to `data/dpc-radar/merging`.
  Compose mounts `${DATA_ROOT:-./data}/dpc-radar` into the containers.

## [0.4.0] - 2026-11-23

### Added

- `check_claims(text, facts)` in `dpc_radar.report`: the numbers of a text
  said of the wrong fact. It reads the sentences of the report template and
  ties each number to its key in `facts.json`, so two figures swapped between
  the «Merging» and the radar alone, or one rounded the wrong way, are
  refused. `Report.save(text=...)` and `dpc-radar check` run it after
  `check_text`. A sentence in other words gets `check_text` only (#44).
- `benchmarks/faithful.py` and `faithful.json`: how faithfully a text quotes
  the facts of the tools. Five questions on the night of Melito, the facts
  recorded from the archive, and answers whose numbers are scored as
  faithful, rounded the wrong way, swapped or invented. Ten answers are
  written by hand with known faults; `score --check` runs in CI. `ask` and
  `label` add a model's answers and a second model's reading of them (API
  key). On the hand answers `check_text` lets through 8 of 17 wrong numbers,
  all swapped (#44).

- `benchmarks/faithful.py` measured on a model: Claude Opus 5.5 answered the
  five questions with 111 numbers, 110 right (5 of them rounded on purpose to
  a round number, a new kind, `approximate`) and none invented; the one
  counted as swapped is a 95th percentile read as "the wettest 5 %". Claude
  Sonnet 5.5, the reader, gives the hand-labelled numbers the same verdict on
  86 of 86. A threshold said as the key it is ("20 mm or more") now counts as
  faithful.
- `dpc_radar.report.numbers(text)`: the numbers of a text as written.

### Changed

- `check_text` reads a number with thousands separators as one number
  ("3,510", no longer 3 and 510) and a number with an ordinal ("99.99th", no
  longer 99), as a model writes them.
- The `agreement` of the reliability map leaves out the rain gauges that went
  wrong, as the bias map does: the windows of a `gauge_only` fault, and the
  2,660 km² around gauges that report rain under a dry radar most of the
  time, where it is now not known. Around Foggia the score goes from 0.18 to
  0.93, at 13.99E 41.69N from 0.35 to 1.00. The map was rebuilt on the same
  months, June to November 2026; visibility and coverage are the same to the
  pixel, but the agreement moves elsewhere too (median change 0.02; it is
  known on 418,188 km² against 408,641, so the first build seems to have read
  fewer «Merging» windows): around Palermo it is 0.29, no longer 0.11.
  643,792 km² are reliable, 6,002 more. `tools/build_reliability.py` reads the
  sums of `tools/build_bias.py` (`--cache` shares them) (#44).
- The pixel near 11.02E 45.59N, reported from Limen as fixed clutter, is not
  masked: hour by hour it is a core of rain that moves, and over the season it
  is wet as often as the land around it. The radar reads about twice the
  «Merging» there, and the new `agreement` says so (0.52). The catalogue page
  no longer calls it a clutter pixel (#44).
- The demo is a map, no longer a Streamlit page: all of Italy on OpenStreetMap,
  centred on Rome, with the rain of now or of the last 1 to 24 hours, the alert
  zones, the storms and the radars. A click on a point, a zone, a storm or a
  radar opens a card with the rain there, the forecast of the next two hours,
  the official alert and how far the radar can be trusted. It is two parts: a
  small API over the library (`demo/api.py`, Starlette) and the page
  (`demo/web`, Next.js and Leaflet). `docker compose up` and `make demo` serve
  it on http://localhost:3000 (it was 8501); `make demo` now needs Node too.
  The demo reads live only: `docker compose up` no longer downloads frames
  first (`docker compose run --rm init` still does).
- The map of the demo opens on Gioia del Colle, in Apulia, when no place is
  given, no longer on the whole of Italy; the mouse wheel scrolls the page, and the buttons zoom. The
  radars are drawn only when ticked.

### Fixed

- The card of a point in the demo no longer gives the motion of the rain where
  there is none within 50 km: it was the motion of the nearest storm, which
  could be hundreds of kilometres away.
- The film of the demo goes past a frame the DPC does not have, instead of
  waiting for it.

### Added

- The demo is a page for the site of a public body. It is built with
  Bootstrap Italia, with the header and the footer of the kit, and it opens on
  the place it is given: `DPC_RADAR_LAT`, `DPC_RADAR_LON`, `DPC_RADAR_ZOOM`
  and `DPC_RADAR_PLACE`, in the environment or in the address of the page
  (`?lat=…&lon=…&place=…`). The place has its name in the header, a marker,
  and its card open; **Back to …** returns there. `DPC_RADAR_LAYER`, or
  `layer=` in the address, chooses what the map shows first.
  `DPC_RADAR_TILES` changes the background map.
- The card of a point lists the storms within 50 km.
- `publiccode.yml`, the card for the software catalogue of Developers Italia,
  checked by CI; `SECURITY.md`; the page "Riuso nella PA" of the site.
- `.env.example`: every variable the project reads. `.env` is ignored by git
  and by Docker.
- `benchmarks/vision.py`: the cases of the benchmark as pictures, read by
  Claude through the Anthropic API and scored on the same checks. The first
  run passes 26 of 30 and points at three faulty rain gauges that were not
  among the cases.
- Three more cases in the benchmark: the faulty rain gauges Claude pointed
  at, checked on 580 three-hour frames. 33 checks; the library passes 31. The
  two it misses read 7 and 13 mm with a dry radar, under the 30 mm of the
  gauge rule.
- The README says where the project calls a language model and where it does
  not, and how that meets the AgID guidelines for AI in the public
  administration.
- The demo plays how the rain moved: the last thirteen frames of the layer
  shown, with a slider to stop on one (`/api/film/{layer}` in `demo/api.py`).
- The demo is in Italian and in English: it opens in the language of the
  browser, and a switch changes it.
- The containers of the demo have fixed names: `dpc-radar-api` and
  `dpc-radar-web`.
- `make down` stops the demo and removes its containers.

## [0.3.0] - 2026-11-17

### Added

- `dpc_radar.reliability(lon, lat)`: how much to trust the radar at a point, as
  a score between 0 and 1 and its parts (`visibility`: the height of the lowest
  beam that clears the mountains; `coverage`: how often the mosaic has data;
  `agreement`: radar alone against the «Merging»). The map ships with the
  package (720 kB, 1 km); `reliability_map().like(grid)` gives the score on the
  pixels of any frame, `SITES` the 24 radars of the mosaic. Lipari, where the
  radar missed the cloudburst of 10 October 2026, scores 0.42; the benchmark
  method `jump-sign-map` passes 19/19 confirmed checks (#3).
- `RainGrid.quality(previous=None, radar=None)`: what to trust in a frame,
  pixel by pixel, and why. A `Quality` with the cleaned grid, a mask, a score
  and the pixels named by each rule: `jump` (the frame before, as `check`),
  `beyond_record` (more than the Italian record for the window), `outlier` (a
  pixel far above its neighbours) and `gauge_only` (in a «Merging» frame, rain
  the radar alone did not see where it sees well: a rain gauge gone wrong).
  `radar_total(frames)` sums the hourly `SRT1` frames for the last rule. Rules
  with measured thresholds, not a trained model. On the benchmark it passes
  30/30 checks; on 1,270 `CUM3` frames it finds faulty gauges in 154 (#6).
- `dpc_radar.correct(grid)`: a radar-only frame (`SRI`, `SRT1`) multiplied by
  the factor «Merging» / radar of every pixel; `radar_factor(lon, lat)` and
  `bias_map()` give the factor. The map ships with the package (110 kB, 1 km):
  the rain of `CUM3` over the rain of the three `SRT1` hours of the same
  window, June to November 2026, over 9 km, on land. From June to November
  2026 the radar alone read 20 % more rain than the «Merging» and passed 30 mm
  in three hours 1.70 times as often; with the map of the other months, the
  mean error of a month goes from 1.91 to 1.55 mm and 30 mm is passed 0.89
  times as often. It lowers heavy rain and is not applied to the 2010–2025
  history: the limits are in the module's documentation.
  `tools/build_bias.py` builds and measures it (#8).
- `dpc_radar.rarity(window, lon, lat, mm)`: how rare a rain of 1, 3, 6 or 24
  hours is at a place, as a percentile and as a return period with its 90 %
  interval; `return_level(window, lon, lat, years)` is the rain of a return
  period and `return_period(grid, window=None)` the return period of every
  pixel of an accumulation frame. The map ships with the package (1.6 MB,
  5 km cells): a GEV of the highest window of the year, from the IT-DPC-SRI
  history of 2018–2025. 100 mm in 24 hours come every 1.7 years in Genoa and
  every 32 in Bari. It is in radar millimetres and stands on eight years: on
  held-out years its "10 years" came about every 7 and its "20 years" every
  13, and nothing is given beyond 50. `tools/build_climatology.py` builds and
  measures it (#4).
- `dpc_radar.storms(grid, threshold=)`: the patches of rain of a frame as
  objects (`Storm`: centre, area, peak, mean, box), and `track(grids,
  threshold=)` to follow them from frame to frame (`Track`: duration, path,
  distance, speed, heading, water). They need SciPy: the new extra `storms`.
- `dpc_radar.rare_events(frames)`: the rain of hourly frames, summed over 1,
  3, 6 and 24 hours, that is over the level of its place and where the radar
  is reliable, as `Event`s ranked the rarest first; `with_merging(event,
  archive)` adds what the «Merging» has there and whether it confirms the
  radar. `tools/build_catalogue.py` writes the list as a CSV: on 160 days of
  2026 it is 1,689 events over the 10-year level on land, 1,054 of them
  confirmed by the «Merging» (`docs/data/rare-rain-2026.csv`). They are
  candidates to check in the news, and the return period is a ranking: on
  those frames the levels are passed two to five times more often than their
  name says (#5).
- `dpc_radar.nowcast(frames)`: the rain of the next two hours, every five
  minutes: the latest SRI frame moved along the motion the rain had in the
  last half hour. `rain_ahead(frames, minutes=)` sums it into millimetres,
  `chance(frames, mm=, minutes=)` gives the chance of at least `mm` at every
  pixel, `motion(frames)` the speed and heading of the rain. All return a
  `Forecast`, never a `RainGrid`. They need SciPy: the new extra `nowcast`.
  On 120 moments of heavy rain of 2021–2025 it beats the last frame left
  still at every threshold and lead (rain of 1 mm/h at one hour: CSI 0.34
  against 0.27; 10 mm/h: 0.08 against 0.05), and it is poor on peaks: the
  rain is moved, not changed. `chance` is reliable (of the pixels given
  40–60 % of 10 mm in the hour, 39 % got them). `tools/measure_nowcast.py`
  measures it (#7).
- `dpc_radar.history.suspect(frame)`: whether a frame of the history is
  corrupted (the disk of a radar filled with violent rain, flat patches over
  100 mm/h): 752 of 1,039,785 frames, 229 of them in 2011 and 250 in 2014.
- `reliability_map().like(grid, part)` gives any part of the map on the pixels
  of a frame, not only the score.
- Benchmark: a case with `radar = true` also carries the radar-only rain of
  its window, and a method receives it.
- Benchmark: four new cases, three of them on the radar-only `SRT1`, and the
  two suspect cases settled on the hourly frames: the steady 1,152 mm bump is
  a stuck rain gauge (not rain), the "disks" west of Sardinia are a band of
  rain (the case now asks to keep it). 30 checks; the library passes 28 (#2).
- `tools/build_reliability.py` builds the map again from a local archive and
  open terrain tiles.
- Five notebooks in `notebooks/`, saved with their results and runnable in
  Colab: the first rain map, the anatomy of a storm, the frame check, the
  hourly archive, the official alert next to the radar.
- Four example programs in `examples/`: the rain at a place, a storm watch,
  a nightly archive and a Streamlit dashboard. `uv sync --group examples`
  installs what they need.
- The README explains in plain words how a radar measures rain and where it
  fails, the open data behind the library, its benefits and what can be built
  with it.
- `dpc-radar mcp`: an MCP server with eight tools on the rain over Italy
  (`latest`, `rain_at`, `area_summary`, `storm_now`, `rain_ahead`,
  `official_alert`, `rarity`, `radar_status`). Every answer is computed from a frame and
  names its product and time; the frame is checked with `quality` first, and
  "not measured" is `null`, never zero. `dpc_radar.facts.Facts` gives the
  same answers from Python. New extra `mcp` (#9).
- `dpc-radar archive FOLDER --days 2`: the frames of the last days, saved
  before the DPC deletes them. The command-line face of
  `dpc_radar.archive.archive`: it fetches what the folder lacks and says how
  it went in one line.
- A demo in `demo/`: one Streamlit page with a tab for each thing the library
  does (the rain at a place, the storms now, the next two hours, how rare a
  rain is, how far the radar can be trusted, the report of a day), each with
  the code that made it and the data it returned. It replaces
  `examples/app.py`.
- `scripts/init.sh` and `scripts/fetch-data.sh`: install everything with uv
  and download what the demo reads from disk (two days of frames, the borders
  of the maps) into `./data`.
- A `Dockerfile` and a `compose.yaml`: `docker compose up` builds an image
  with the library, every extra, the command line and the MCP server,
  downloads the data into a volume and serves the demo on
  http://localhost:8501. The image is built locally; none is published yet.
- `dpc-radar report --bbox W,S,E,N --day YYYY-MM-DD --out folder`: the report
  of a day of rain over a box, from the API or from a local archive:
  `facts.json`, `report.md`, a map of the radar alone next to the «Merging»
  and an hourly chart. Every number of the text is checked against the facts
  before it is saved (`dpc_radar.report.check_text`, `dpc-radar check`), and
  a text of your own with a number that is not there is refused. New extra
  `report` (#9).
- `bulletins.names()` and `bulletins.name_on(names, day)`: the bulletins the
  DPC keeps, and the one issued on a day (#9).
- `RadarClient.radar_status(time=None)`: which radars the DPC viewer reports
  as on, now or at a time of the last two weeks, as a `NetworkStatus`
  (`.off`, `.of(site)`, `.geojson()`), or `ABSENT` when not known. Also
  `dpc-radar sites [--time] [--out FILE]`, the MCP tool `radar_status`,
  `Facts.radar_status` and, in the demo, the radars reported off on the
  reliability map. `RadarSite.code` links `SITES` to the file. The file is
  public but not documented and has no licence, and it does not always
  agree with the mosaic (17 November 2026: Linate reported off with data
  all around it, Catania reported on with none), so it is a hint and never
  enters `reliability` or `quality`. The 23 radars the file shares with
  `SITES` are within 1.4 km of our positions; it names three more (Reggio
  Calabria, Desio, Flero) that leave no trace in the mosaic.
- `llms.txt`, `llms-full.txt` and an agent skill (`skills/dpc-radar/SKILL.md`),
  published with the documentation (#9).

### Changed

- The documentation presents dpc-radar as a library on its own, no longer as
  a part being extracted from Limen. What is still open on Limen's side is
  tracked in limen#643.

- `SriHistory.hourly` reads a corrupted frame as missing.

- The documentation site is built with Zensical (`zensical.toml`) instead of
  MkDocs Material (`mkdocs.yml`); pages and URLs are unchanged.

### Fixed

- `RainGrid.crop` raised `TypeError` with affine 2 (the version rasterio 1.4
  installs by default), which has no `@` operator. It now works with affine 2
  and 3.

## [0.2.1] - 2026-11-05

### Added

- `bulletins.latest`, `fetch` and `latest_name` take a `send=` hook, like
  `RadarClient`.
- The `dpc_radar.archive` logger says which frames failed or could not be read,
  and why. The signed download link is never logged.

### Fixed

- `MergingArchive` can be shared between threads. Its cache was not locked:
  under heavy thread switching, `read()` raised `KeyError` and could crash the
  interpreter with a segmentation fault.
- `MergingArchive.read` treats an `OSError` (no permission, a file removed while
  reading) as one unreadable frame, instead of losing the whole `hourly()` call.
- `RadarClient` and `bulletins` raise `DpcRadarError` when a 200 answer is not a
  JSON object, such as a proxy page or a body cut off. `archive()` now counts
  that as one failed frame instead of ending the run.
- `archive()` counts an `OSError` from a download, `TimeoutError` included, as
  one failed frame. The `send` hook contract is documented.

## [0.2.0] - 2026-11-05

### Added

- `archive`: `archive()` downloads the CUM3 and SRT1 frames an archive on disk
  lacks (oldest first, frames that are gone written to `absent.txt`, idempotent;
  reads Limen's layout and `assenti.txt`); `MergingArchive.hourly` gives the
  rain of every hour at lon/lat points, SRT1 rescaled so that each block adds
  up to its CUM3; `split_block`.
- `history` (extra `history`, `numcodecs`): `SriHistory` reads the IT-DPC-SRI
  Zarr store (2010-2025) with no zarr or xarray; `hourly` with the same
  signature as `MergingArchive.hourly`.
- `bulletins` (extra `bulletins`, `shapely`): the DPC criticality bulletin
  from its GitHub repository, today and tomorrow: `latest`, `fetch`,
  `latest_name`; each `Zone` with its levels (map, hydro-geological,
  hydraulic, thunderstorms; 0-3), municipalities and shape;
  `Bulletin.alerts()` and `Bulletin.zone_at(lon, lat)`.

### Changed

- `RainGrid.data` is float32, as published: half the memory, and exactly the
  values Limen reads.

### Fixed

- Compared with Limen's reader of IT-DPC-SRI, the first hour of a window now
  counts the frame issued at its start, and no hour after the window is
  returned.

## [0.1.0] - 2026-11-04

### Added

- `products`: the DPC radar products (SRI, SRT1, CUM3/6/12/24), the requests of
  `findLastProductByType` and `downloadProduct`, the parsers of their answers,
  and `is_expired` for a frame the DPC no longer keeps.
- `DpcRadarError`.
- `grid`: `RainGrid`, one frame as an array (NaN where there is no data), from
  its GeoTIFF; `sample` (median of the 3×3 pixels), `peak`, `crop`, and
  `check(previous, max_step=)`, the frame-level `jump-sign` rule: the frame
  that jumps up is rejected, the one after a corrupted frame kept whole.
  `discard_inconsistent` kept for comparison with Limen.
- `client`: `RadarClient` with an injectable `httpx.AsyncClient`, retries
  with backoff on network errors and 429/5xx, a `send=` hook; `latest`
  (with `cached=`), `at`, `download`, `last_product`; `ABSENT` for a frame the
  DPC no longer keeps, never retried.
- `Product.period`: 5 minutes for SRI and SRT1, 30 for the CUM products.
- Core dependencies: `httpx`, `numpy`, `rasterio`.
- `benchmarks/`: known cases of the DPC radar data (Melito and Lipari on
  10 October 2026, the corrupted :30 CUM24 series, calm days, two suspect
  artefacts), a runner that scores cleaning methods on them, and Limen's
  current rule as a baseline (#2). Checked in CI.
- `benchmarks`: `jump-sign`, a frame-level check (#6): the frame that jumps up
  more than 150 mm in 30 minutes is rejected whole, the one after it kept.
  17/18 confirmed checks (Limen today 8/18); on 96 whole-frame pairs it
  rejects the 44 corrupted :30 frames and no :00 frame.
  `benchmarks.season` runs a method on every pair of whole frames.

### Documentation

- README rewritten for a wider audience: what the DPC radar is, the products,
  a quick start, the traps, with maps and charts of the 10 October 2026 storm
  in Reggio Calabria drawn from real frames by `docs/make_images.py`.
- Documentation site (MkDocs Material) with the API reference, published to
  GitHub Pages by the `docs` workflow.
- Roadmap with an analysis of where AI and machine learning can improve the
  library, and through it Limen.
