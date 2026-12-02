"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";
import Card from "@/components/Card";
import type { Shown } from "@/components/MapView";
import { ask, clock, failed } from "@/lib/format";
import { LANGS, LangContext, TEXT, type Lang } from "@/lib/i18n";
import type { Start, Tiles } from "@/lib/start";
import type {
  AheadData,
  Collection,
  Failed,
  Film,
  Layer,
  LayerKey,
  PointData,
  RadarProps,
  RadarRain,
  Selection,
  StormProps,
  ZoneDay,
} from "@/lib/types";

// Leaflet needs a window: the map is drawn in the browser only.
const MapView = dynamic(() => import("@/components/MapView"), { ssr: false });

const LAYERS: LayerKey[] = ["now", "1", "3", "6", "12", "24"];
const TOGGLES: (keyof Shown)[] = ["rain", "zones", "storms", "radars"];
const REFRESH_MS = 120_000;
// The film: one frame every 600 ms, and a longer look at the newest before it starts again.
const FRAME_MS = 600;
const LAST_FRAME_MS = 1800;

const wrong = (error: unknown): Failed => ({
  error: error instanceof Error ? error.message : "—",
});

/** Italian for who reads Italian, English for everyone else; a choice made is kept. */
function useLang(): [Lang, (lang: Lang) => void] {
  const [lang, setLang] = useState<Lang>("en");
  useEffect(() => {
    let kept: string | null = null;
    try {
      kept = localStorage.getItem("lang");
    } catch {}
    const first = LANGS.find((one) => one === kept) ?? (navigator.language.startsWith("it") ? "it" : "en");
    setLang(first);
  }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  const choose = (next: Lang) => {
    setLang(next);
    try {
      localStorage.setItem("lang", next);
    } catch {}
  };
  return [lang, choose];
}

/** Ask the API again every two minutes: a new radar frame comes every five. */
function useLive<T>(path: string): T | Failed | null {
  const [found, setFound] = useState<{ path: string; value: T | Failed } | null>(null);
  useEffect(() => {
    const stop = new AbortController();
    const read = () =>
      ask<T>(path, stop.signal)
        .then((value) => setFound({ path, value }))
        .catch((error) => stop.signal.aborted || setFound({ path, value: wrong(error) }));
    read();
    const timer = setInterval(read, REFRESH_MS);
    return () => {
      stop.abort();
      clearInterval(timer);
    };
  }, [path]);
  return found?.path === path ? found.value : null;
}

/** Ask once for what was clicked; the answer to an older click is dropped. */
function useAnswer<T>(path: string | null): T | Failed | null {
  const [found, setFound] = useState<{ path: string; value: T | Failed } | null>(null);
  useEffect(() => {
    if (!path) return;
    const stop = new AbortController();
    ask<T>(path, stop.signal)
      .then((value) => setFound({ path, value }))
      .catch((error) => stop.signal.aborted || setFound({ path, value: wrong(error) }));
    return () => stop.abort();
  }, [path]);
  return found?.path === path ? found.value : null;
}

const good = <T,>(value: T | Failed | null): T | null => (value === null || failed(value) ? null : value);

const DOCS = "https://agentengineering.it/dpc-radar/";
const CODE = "https://github.com/agent-engineering-studio/dpc-radar";
const ALERTS = "https://rischi.protezionecivile.gov.it/it/meteo-idro/allertamento/";

export default function Demo({ start, tiles }: { start: Start; tiles: Tiles }) {
  const [lang, setLang] = useLang();
  const t = TEXT[lang];
  const [key, setKey] = useState<LayerKey>(start.layer);
  const [shown, setShown] = useState<Shown>({ rain: true, zones: true, storms: true, radars: false });
  // A page about a place opens with the numbers of that place.
  const place: Selection | null = start.given ? { kind: "point", lon: start.lon, lat: start.lat } : null;
  const [selection, setSelection] = useState<Selection | null>(place);
  const [home, setHome] = useState(0);
  const [, tick] = useState(0);
  // The film of the next 24 hours: null is the live map, a number the frame shown.
  const [frame, setFrame] = useState<number | null>(start.frame);
  const [playing, setPlaying] = useState(false);
  const loaded = useRef(new Set<string>());
  const missing = useRef(new Set<string>());
  const [arrived, setArrived] = useState(0);

  const layer = useLive<Layer>(`/api/layer/${key}`);
  const film = good(useLive<Film>("/api/film"));
  const frames = film?.frames ?? null;
  const filming = frame !== null;
  const zones = useLive<Collection<ZoneDay>>("/api/zones");
  const storms = useLive<Collection<StormProps>>("/api/storms");
  const radars = useLive<Collection<RadarProps>>("/api/radars");

  const at = selection && `lon=${selection.lon.toFixed(4)}&lat=${selection.lat.toFixed(4)}`;
  const point = useAnswer<PointData>(at && `/api/point?${at}`);
  const ahead = useAnswer<AheadData>(at && `/api/ahead?${at}`);
  const radarRain = useAnswer<RadarRain>(
    selection?.kind === "radar" && selection.radar.in_mosaic
      ? `/api/radar?name=${encodeURIComponent(selection.radar.name)}`
      : null,
  );

  // "5 min ago" grows old by itself.
  useEffect(() => {
    const timer = setInterval(() => tick((n) => n + 1), 30_000);
    return () => clearInterval(timer);
  }, []);
  useEffect(() => {
    const close = (e: KeyboardEvent) => e.key === "Escape" && setSelection(null);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  // The pictures are asked for at once, and the film waits for the one it needs next.
  useEffect(() => {
    if (!filming) return;
    for (const one of frames ?? []) {
      if (loaded.current.has(one.image)) continue;
      const picture = new Image();
      picture.onload = () => {
        loaded.current.add(one.image);
        setArrived((n) => n + 1);
      };
      // A frame the DPC does not have: the film goes past it, it does not wait for it.
      picture.onerror = () => {
        missing.current.add(one.image);
        setArrived((n) => n + 1);
      };
      picture.src = one.image;
    }
  }, [frames, filming]);
  useEffect(() => {
    if (!playing || !frames || frame === null) return;
    const last = frames.length - 1;
    const timer = setTimeout(
      () =>
        setFrame((now) => {
          if (now === null) return now;
          let next = now >= last ? 0 : now + 1;
          while (next !== now && missing.current.has(frames[next].image)) next = next >= last ? 0 : next + 1;
          return loaded.current.has(frames[next].image) ? next : now;
        }),
      frame >= last ? LAST_FRAME_MS : FRAME_MS,
    );
    return () => clearTimeout(timer);
  }, [playing, frames, frame, arrived]);

  const play = () => {
    if (frame === null) setFrame(0);
    setPlaying(!playing);
  };
  const live = () => {
    setFrame(null);
    setPlaying(false);
  };
  const select = useCallback((next: Selection) => setSelection(next), []);
  const drawn = good(layer);
  const still = frames && frame !== null ? frames[Math.min(frame, frames.length - 1)] : null;
  const zone = point && !failed(point) && point.zone && !failed(point.zone) ? point.zone.name : null;
  const stormCount = good(storms)?.features.length;
  const off = good(radars)?.features.filter((f) => f.properties.on === false).length;
  const alerts = good(zones)?.features.filter((f) => f.properties.level > 0).length;
  const counts: Partial<Record<keyof Shown, string | undefined>> = {
    zones: alerts === undefined ? undefined : alerts ? t.onAlert(alerts) : t.noAlert,
    storms: stormCount === undefined ? undefined : String(stormCount),
    radars: off === undefined ? undefined : off ? t.radarsOff(off) : undefined,
  };
  const problems = [layer, zones, storms, radars].filter(failed);

  const atPlace =
    place !== null && selection?.kind === "point" && selection.lon === place.lon && selection.lat === place.lat;
  const goHome = () => {
    setSelection(place);
    setHome((n) => n + 1);
  };

  // The film starts at now: the newest radar frame, then the nowcast, then the model.
  const current = frames && frame !== null ? Math.min(frame, frames.length - 1) : frames ? 0 : null;
  const shownTime = still?.time ?? drawn?.time ?? null;
  const foreseen = still?.forecast === true;
  // While the film is on the map, its legend: the rain of a moment, in mm/h.
  const legend = filming && film ? film.legend : drawn?.legend;
  const sourceOf = (one: { source: string }) =>
    one.source === "model" && film?.model ? t.modelSource(film.model.name, film.model.run) : t.filmSource[one.source];

  return (
    <LangContext.Provider value={t}>
      <title>{start.place ? `${start.place} · ${t.title}` : t.title}</title>
      <a className="skip" href="#content">
        {t.skip}
      </a>
      <header className="top">
        <div className="brand">
          <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden>
            <circle cx="14" cy="14" r="12" fill="none" stroke="#5cc8ff" strokeWidth="1.5" opacity="0.4" />
            <circle cx="14" cy="14" r="7" fill="none" stroke="#5cc8ff" strokeWidth="1.5" opacity="0.7" />
            <path d="M14 14 L24 6" stroke="#5cc8ff" strokeWidth="2" strokeLinecap="round" />
            <circle cx="14" cy="14" r="2.5" fill="#5cc8ff" />
          </svg>
          <h1>{start.place ?? "dpc-radar"}</h1>
          <p>{start.place ? t.taglineHere : t.tagline}</p>
        </div>
        {shownTime && (
          <span className="fresh" data-film={filming} title={t.owner}>
            <span>
              {foreseen ? t.forecastFor : filming ? t.frameOf : t.live} · <b className="num">{clock(shownTime)}</b> ·{" "}
              {foreseen ? t.until(shownTime) : t.ago(shownTime)}
            </span>
          </span>
        )}
        <span className="spacer" />
        <button type="button" className="ghost" onClick={goHome}>
          {start.place ? t.backTo(start.place) : start.given ? t.startPoint : t.start}
        </button>
        <div className="segmented langs" role="radiogroup" aria-label={t.language}>
          {LANGS.map((one) => (
            <button key={one} type="button" role="radio" aria-checked={lang === one} onClick={() => setLang(one)}>
              {one.toUpperCase()}
            </button>
          ))}
        </div>
      </header>

      <main id="content" className="app">
        <section className="stage" aria-label={t.mapLabel}>
          <MapView
            start={start}
            tiles={tiles}
            home={home}
            layer={drawn}
            image={still?.image ?? null}
            shown={shown}
            text={t}
            zones={good(zones)}
            storms={frame === null ? good(storms) : null}
            radars={good(radars)}
            selection={selection}
            zone={zone}
            onSelect={select}
          />

          <div className="float controls">
            <div className="segmented" role="radiogroup" aria-label={t.layersLabel}>
              {LAYERS.map((one) => (
                <button
                  key={one}
                  type="button"
                  role="radio"
                  aria-checked={key === one}
                  // While the film plays the layer stays the same: Pause frees the buttons.
                  disabled={playing}
                  title={playing ? t.pauseFirst : t.layers[one][1]}
                  onClick={() => {
                    setKey(one);
                    // A layer is the rain already fallen: choosing one leaves the film.
                    setFrame(null);
                  }}
                >
                  {t.layers[one][0]}
                </button>
              ))}
            </div>
            <div className="chips">
              {TOGGLES.map((one) => (
                <button
                  key={one}
                  type="button"
                  className="chip"
                  data-layer={one}
                  aria-pressed={shown[one]}
                  disabled={playing}
                  title={playing ? t.pauseFirst : undefined}
                  onClick={() => setShown({ ...shown, [one]: !shown[one] })}
                >
                  <span className="mark" aria-hidden />
                  {t.toggles[one]}
                  {counts[one] && <small>{counts[one]}</small>}
                </button>
              ))}
            </div>
          </div>

          {problems.length > 0 && (
            <div className="float problems">
              {problems.map((problem, k) => (
                <div key={k} className="problem" role="alert">
                  {problem.error === "—" ? t.noAnswer : problem.error}
                </div>
              ))}
            </div>
          )}

          {drawn && (
            <div className="float glass legend">
              <h2>
                {filming ? t.filmLegend : t.layers[drawn.key][1]} <small>{filming ? "mm/h" : drawn.unit}</small>
              </h2>
              <ol>
                {(legend ?? []).map((step) => (
                  <li key={step.from}>
                    <i style={{ background: step.colour }} />
                    {step.from.toLocaleString(t.locale)}
                  </li>
                ))}
              </ol>
              <p>
                <span className="veil" /> {t.notMeasuredDry}
              </p>
            </div>
          )}

          <div className="float glass film">
            {drawn ? (
              <>
                <button
                  type="button"
                  className="play"
                  onClick={play}
                  title={t.playTitle}
                  aria-label={playing ? t.pause : t.play}
                  aria-pressed={playing}
                >
                  {playing ? (
                    <svg viewBox="0 0 16 16" aria-hidden>
                      <rect x="3.5" y="2.5" width="3" height="11" rx="1" fill="currentColor" />
                      <rect x="9.5" y="2.5" width="3" height="11" rx="1" fill="currentColor" />
                    </svg>
                  ) : (
                    <svg viewBox="0 0 16 16" aria-hidden>
                      <path d="M4 2.5 L13 8 L4 13.5Z" fill="currentColor" />
                    </svg>
                  )}
                </button>
                <div className="reel">
                  {frames && current !== null ? (
                    <>
                      <div className="frames" aria-hidden>
                        {frames.map((one, k) => (
                          <span
                            key={one.image}
                            data-ready={loaded.current.has(one.image)}
                            data-missing={missing.current.has(one.image)}
                            data-now={k === current}
                            data-source={one.source}
                            data-edge={k > 0 && frames[k - 1].source !== one.source}
                          />
                        ))}
                      </div>
                      <input
                        type="range"
                        aria-label={t.frame}
                        min={0}
                        max={frames.length - 1}
                        value={current}
                        onChange={(e) => {
                          setPlaying(false);
                          setFrame(Number(e.target.value));
                        }}
                      />
                      <div className="times">
                        <span className="now-mark">
                          {t.nowMark} · {t.dayClock(frames[0].time)}
                        </span>
                        <span>{t.dayClock(frames[frames.length - 1].time)}</span>
                      </div>
                      <div className="at" data-source={frames[current].source} title={t.filmNote[frames[current].source]}>
                        <b>{sourceOf(frames[current])}</b> · {t.dayClock(frames[current].time)}
                      </div>
                    </>
                  ) : (
                    <span className="waiting-film">{t.readingFrames}</span>
                  )}
                </div>
                <div
                  className="source"
                  title={
                    filming && film?.model
                      ? film.model.credit
                      : t.frameTitle(drawn.product, drawn.time, t.source(drawn.source), drawn.quality.verdict)
                  }
                >
                  <span>{filming && still ? sourceOf(still) : t.source(drawn.source)}</span>
                </div>
                <button type="button" className="live" onClick={live} title={t.liveTitle} aria-pressed={!filming}>
                  {t.live}
                </button>
              </>
            ) : (
              <span className="waiting-film">{layer && failed(layer) ? t.rainUnavailable : t.readingNewest}</span>
            )}
          </div>
        </section>

        <div className="side">
          {selection ? (
            <Card
              selection={selection}
              layer={key}
              point={point}
              ahead={ahead}
              radarRain={radarRain}
              storms={frame === null ? good(storms) : null}
              name={atPlace ? start.place : null}
              onClose={() => setSelection(null)}
            />
          ) : (
            <>
              <div className="box welcome">
                <h2>{t.readTitle}</h2>
                <p>{t.hint}</p>
              </div>
              <section className="box about">
                <h2>{t.alertTitle}</h2>
                <p>
                  {t.alertText} <a href={ALERTS}>{t.alertLink}</a>
                </p>
              </section>
              <section className="box about">
                <h2>{t.dataTitle}</h2>
                <p>{t.dataText}</p>
              </section>
              <section className="box about">
                <h2>{t.howTitle}</h2>
                <p>{t.howText}</p>
              </section>
              <nav className="links">
                <a href={DOCS}>dpc-radar · {t.docs}</a>
                <a href={CODE}>{t.code}</a>
              </nav>
            </>
          )}
        </div>
      </main>
    </LangContext.Provider>
  );
}
