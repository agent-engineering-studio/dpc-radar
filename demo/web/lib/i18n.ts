// The words of the page, in Italian and in English. The numbers come from the API,
// which has no language: what it says in words (a source, an error) is put here too.

import { createContext, useContext } from "react";
import { when } from "./format";
import type { LayerKey, Moving, ZoneDay } from "./types";

export type Lang = "it" | "en";
export const LANGS: Lang[] = ["it", "en"];

const en = {
  locale: "en-GB",
  title: "dpc-radar · the rain over Italy",
  tagline: "the rain over Italy, live",
  language: "Language",
  mapLabel: "Map of Italy with the rain",
  layersLabel: "What the map shows",
  layers: {
    now: ["Now", "Rain rate now"],
    "1": ["1 h", "Rain of the last hour"],
    "3": ["3 h", "Rain of the last 3 hours"],
    "6": ["6 h", "Rain of the last 6 hours"],
    "12": ["12 h", "Rain of the last 12 hours"],
    "24": ["24 h", "Rain of the last 24 hours"],
  } as Record<LayerKey, [string, string]>,
  toggles: { rain: "Rain", zones: "Alert zones", storms: "Storms", radars: "Radars" },
  onAlert: (n: number) => `${n} on alert`,
  noAlert: "no alert",
  radarsOff: (n: number) => `${n} off`,
  hint: "Click anywhere on the map: a zone, a storm, a radar or any point.",
  notMeasuredDry: "not measured, which is not dry",
  frameOf: "Frame of",
  frameTitle: (product: string, time: string, source: string, verdict: string | null) =>
    `${product} of ${time}, ${source}; check against the frame before: ${verdict ?? "not made"}`,
  sources: {
    "radar only": "radar only",
    "radar and rain gauges («Merging»)": "radar and rain gauges («Merging»)",
  } as Record<string, string>,
  play: "Play",
  pauseFirst: "Pause the film to change what the map shows",
  filmLegend: "Rain rate, next 24 hours",
  filmSource: { radar: "Radar, now", nowcast: "Forecast · radar nowcast", model: "Forecast · model" } as Record<
    string,
    string
  >,
  modelSource: (name: string, run: string) => `Forecast · model ${name}, run of ${run.slice(11, 16)} UTC`,
  filmNote: {
    radar: "The newest radar frame of the DPC.",
    nowcast: "The newest radar frame moved the way the rain is moving: good for about two hours; storms born later are not in it.",
    model: "The weather model ICON-2I of the Agenzia ItaliaMeteo (2.2 km, CC BY 4.0): the rain of the hour that ends at this time.",
  } as Record<string, string>,
  pause: "Pause",
  playTitle: "Play the next 24 hours: radar for the first two, then the weather model",
  observed: "Observed",
  forecast: "Forecast",
  nowMark: "now",
  forecastFor: "Forecast for",
  forecastNote:
    "Forecast: the rain seen now, moved the way it is moving (nowcast). Storms born later are not in it.",
  inMin: (m: number) => `in ${m} min`,
  inHours: (h: number, m: number) => `in ${h} h ${m} min`,
  frame: "Frame",
  live: "Live",
  liveTitle: "Back to the newest frame, and the storms",
  readingFrames: "Reading the frames…",
  rainUnavailable: "The rain is not available right now.",
  readingNewest: "Reading the newest radar frame…",
  noAnswer: "it did not answer",
  justNow: "just now",
  minAgo: (m: number) => `${m} min ago`,
  hoursAgo: (h: number, m: number) => `${h} h ${m} min ago`,
  winds: ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"],
  almostStill: "almost still",
  towards: (kmh: number, wind: string) => `${kmh} km/h towards ${wind}`,
  colours: { none: "no alert", yellow: "yellow", orange: "orange", red: "red" } as Record<ZoneDay["colour"], string>,
  alertOf: (colour: string) => `${colour} alert`,
  storm: "Storm",
  radar: "Radar",
  point: "Point",
  status: { on: "on", off: "off", unknown: "status not known" },
  // The card
  notMeasured: "No data here, or masked by the quality check. Not measured is not dry.",
  loading: "Loading",
  close: "Close",
  risks: { hydrogeological: "hydrogeological", hydraulic: "hydraulic", thunderstorms: "thunderstorms" },
  last: "last",
  highest: "highest",
  mean: "mean",
  areaOver: "The area with 10 mm or more",
  notMeasuredShort: "not measured",
  rainHere: "Rain here",
  radarFrameOf: (time: string) => `radar frame of ${time}`,
  rightNow: "right now",
  notMeasuredNow: "not measured right now",
  lastHours: (h: number) => `last ${h} h`,
  nm: "n/m",
  comesBack: (mm: string, h: number) => `${mm} mm in ${h} h comes back here once in `,
  fiftyYears: "50 years or more",
  aboutYears: (y: number) => `about ${y} years`,
  nmNote: "n/m: not measured, which is not dry.",
  nextTwoHours: "Next two hours",
  aForecast: "a forecast",
  next: "next",
  notKnownDry: "Not known, which is not dry.",
  nk: "n/k",
  chanceOf: (mm: number) => `Chance of ${mm} mm or more in the next hour: `,
  rainAround: (moving: string, still: boolean) =>
    `The rain around is ${still ? moving : `moving at ${moving}`}. `,
  movedNotChanged: (time: string) =>
    `The radar frame of ${time}, moved and not changed: storms born later are not in it.`,
  alertZone: "Alert zone",
  noZone: "This point is in no alert zone of the bulletin (the sea, or abroad).",
  officialAlert: "Official alert",
  bulletinOf: (day: string) => `bulletin of ${day}`,
  rainInZone: "Rain in the whole zone",
  trust: "How far to trust it",
  outsideRadars: "Outside what the radars see: no reliability here.",
  radarSees: "The radar sees this place ",
  well: "well",
  badly: "badly",
  score: (s: string) => ` (score ${s} of 1)`,
  nearest: (name: string, km: number) => `: the nearest is ${name}, ${km} km away`,
  beam: (m: string) => `, and its beam passes ${m} m above the ground`,
  atPeak: (v: string) => `${v} mm/h at its peak`,
  outsideZones: "Outside the alert zones",
  thisStorm: "This storm",
  stormHint: "rain at 10 mm/h or more",
  peak: "Peak",
  meanLabel: "Mean",
  area: "Area",
  moving: "Moving",
  notKnown: "not known",
  stormNote: "An intensity at one instant, not the rain of an hour. Below: the rain at its peak.",
  thisRadar: "This radar",
  statusLabel: "Status",
  band: "Band",
  range: "Range",
  altitude: "Altitude",
  runBy: "Run by",
  statusNote: "The status is what the DPC viewer shows: a file that is not documented open data.",
  notInMosaic: "In the status file of the DPC viewer, but not among the radars of the mosaic.",
  rainInRange: "Rain inside its range",
  around: (km: number | null) => `${km} km around`,
  python: "The Python that gives this",
  footer: "Radar data, not an alert: the official alert is the DPC bulletin.",
  // The page around the map
  skip: "Skip to the content",
  owner: "Open data of the Italian Civil Protection Department",
  taglineHere: "the rain here, live from the radar",
  start: "Back to Italy",
  startPoint: "Back to the start",
  backTo: (place: string) => `Back to ${place}`,
  readTitle: "Read the rain at a place",
  stormsNear: "Storms within 50 km",
  stormsNearHint: "rain at 10 mm/h or more, now",
  noStormsNear: "None.",
  stormNear: (km: number, wind: string, peak: string) => `${km} km to the ${wind}, ${peak} mm/h at its peak`,
  dataTitle: "The data",
  dataText:
    "Radar and rain gauges of the Dipartimento della Protezione Civile: open data, CC BY-SA 4.0. The alert zones and their levels come from its criticality bulletin, CC BY 4.0. The forecast beyond two hours is the weather model ICON-2I of the Agenzia ItaliaMeteo, CC BY 4.0.",
  alertTitle: "This is not an alert",
  alertText:
    "The layers show rain that was measured; Play shows rain that is forecast, and says so on every frame. The official alert is the criticality bulletin of the Civil Protection Department, and the civil protection of your Region.",
  alertLink: "The official alerts",
  howTitle: "How the numbers are made",
  howText:
    "Every number is computed by open code that anyone can check. No language model writes them. The rain of the next two hours is an automatic forecast: the last radar frame, moved along its own motion. From two to 24 hours it is the national weather model ICON-2I, hour by hour: a forecast, not a measure.",
  code: "Source code (Apache-2.0)",
  docs: "Documentation",
};

type Words = typeof en;

const it: Words = {
  locale: "it-IT",
  title: "dpc-radar · la pioggia sull'Italia",
  tagline: "la pioggia sull'Italia, in diretta",
  language: "Lingua",
  mapLabel: "Mappa dell'Italia con la pioggia",
  layersLabel: "Che cosa mostra la mappa",
  layers: {
    now: ["Ora", "Intensità di pioggia ora"],
    "1": ["1 h", "Pioggia dell'ultima ora"],
    "3": ["3 h", "Pioggia delle ultime 3 ore"],
    "6": ["6 h", "Pioggia delle ultime 6 ore"],
    "12": ["12 h", "Pioggia delle ultime 12 ore"],
    "24": ["24 h", "Pioggia delle ultime 24 ore"],
  },
  toggles: { rain: "Pioggia", zones: "Zone di allerta", storms: "Temporali", radars: "Radar" },
  onAlert: (n) => `${n} in allerta`,
  noAlert: "nessuna allerta",
  radarsOff: (n) => (n === 1 ? "1 spento" : `${n} spenti`),
  hint: "Clicca sulla mappa: una zona, un temporale, un radar o un punto qualsiasi.",
  notMeasuredDry: "non misurato, che non vuol dire asciutto",
  frameOf: "Immagine delle",
  frameTitle: (product, time, source, verdict) =>
    `${product} delle ${time}, ${source}; confronto con l'immagine precedente: ${verdict ?? "non fatto"}`,
  sources: {
    "radar only": "solo radar",
    "radar and rain gauges («Merging»)": "radar e pluviometri («Merging»)",
  },
  play: "Play",
  pauseFirst: "Metti in pausa per cambiare quello che mostra la mappa",
  filmLegend: "Intensità di pioggia, prossime 24 ore",
  filmSource: { radar: "Radar, adesso", nowcast: "Previsto · nowcast radar", model: "Previsto · modello" },
  modelSource: (name, run) => `Previsto · modello ${name}, corsa delle ${run.slice(11, 16)} UTC`,
  filmNote: {
    radar: "L'ultima immagine radar del DPC.",
    nowcast: "L'ultima immagine radar spostata come si sta muovendo la pioggia: vale per circa due ore; i temporali che nascono dopo non ci sono.",
    model: "Il modello meteorologico ICON-2I dell'Agenzia ItaliaMeteo (2,2 km, CC BY 4.0): la pioggia dell'ora che finisce a quest'ora.",
  },
  pause: "Pausa",
  playTitle: "Guarda le prossime 24 ore: il radar per le prime due, poi il modello meteorologico",
  observed: "Osservato",
  forecast: "Previsto",
  nowMark: "adesso",
  forecastFor: "Previsione per le",
  forecastNote:
    "Previsione: la pioggia vista adesso, spostata come si sta muovendo (nowcast). I temporali che nascono dopo non ci sono.",
  inMin: (m) => `tra ${m} min`,
  inHours: (h, m) => `tra ${h} h ${m} min`,
  frame: "Immagine",
  live: "Diretta",
  liveTitle: "Torna all'ultima immagine, e ai temporali",
  readingFrames: "Leggo le immagini…",
  rainUnavailable: "La pioggia non è disponibile in questo momento.",
  readingNewest: "Leggo l'ultima immagine radar…",
  noAnswer: "non ha risposto",
  justNow: "adesso",
  minAgo: (m) => `${m} min fa`,
  hoursAgo: (h, m) => `${h} h ${m} min fa`,
  winds: ["nord", "nord-est", "est", "sud-est", "sud", "sud-ovest", "ovest", "nord-ovest"],
  almostStill: "quasi ferma",
  towards: (kmh, wind) => `${kmh} km/h verso ${wind}`,
  colours: { none: "nessuna allerta", yellow: "gialla", orange: "arancione", red: "rossa" },
  alertOf: (colour) => `allerta ${colour}`,
  storm: "Temporale",
  radar: "Radar",
  point: "Punto",
  status: { on: "acceso", off: "spento", unknown: "stato non noto" },
  notMeasured: "Nessun dato qui, o tolto dal controllo di qualità. Non misurato non vuol dire asciutto.",
  loading: "Carico",
  close: "Chiudi",
  risks: { hydrogeological: "idrogeologico", hydraulic: "idraulico", thunderstorms: "temporali" },
  last: "ultime",
  highest: "massima",
  mean: "media",
  areaOver: "L'area con 10 mm o più",
  notMeasuredShort: "non misurato",
  rainHere: "Pioggia qui",
  radarFrameOf: (time) => `immagine radar delle ${time}`,
  rightNow: "adesso",
  notMeasuredNow: "non misurato adesso",
  lastHours: (h) => `in ${h} h`,
  nm: "n/m",
  comesBack: (mm, h) => `${mm} mm in ${h} h qui tornano una volta ogni `,
  fiftyYears: "50 anni o più",
  aboutYears: (y) => `${y} anni circa`,
  nmNote: "n/m: non misurato, che non vuol dire asciutto.",
  nextTwoHours: "Prossime due ore",
  aForecast: "una previsione",
  next: "tra",
  notKnownDry: "Non noto, che non vuol dire asciutto.",
  nk: "n/n",
  chanceOf: (mm) => `Probabilità di ${mm} mm o più nella prossima ora: `,
  rainAround: (moving, still) => `La pioggia intorno ${still ? `è ${moving}` : `si muove a ${moving}`}. `,
  movedNotChanged: (time) =>
    `L'immagine radar delle ${time}, spostata e non cambiata: i temporali nati dopo non ci sono.`,
  alertZone: "Zona di allerta",
  noZone: "Questo punto non è in nessuna zona di allerta del bollettino (il mare, o l'estero).",
  officialAlert: "Allerta ufficiale",
  bulletinOf: (day) => `bollettino di ${day}`,
  rainInZone: "Pioggia in tutta la zona",
  trust: "Quanto fidarsi",
  outsideRadars: "Fuori da ciò che i radar vedono: qui nessuna affidabilità.",
  radarSees: "Il radar vede questo posto ",
  well: "bene",
  badly: "male",
  score: (s) => ` (punteggio ${s} su 1)`,
  nearest: (name, km) => `: il più vicino è ${name}, a ${km} km`,
  beam: (m) => `, e il suo fascio passa a ${m} m dal suolo`,
  atPeak: (v) => `${v} mm/h al picco`,
  outsideZones: "Fuori dalle zone di allerta",
  thisStorm: "Questo temporale",
  stormHint: "pioggia a 10 mm/h o più",
  peak: "Picco",
  meanLabel: "Media",
  area: "Area",
  moving: "Movimento",
  notKnown: "non noto",
  stormNote: "Un'intensità in un istante, non la pioggia di un'ora. Sotto: la pioggia al suo picco.",
  thisRadar: "Questo radar",
  statusLabel: "Stato",
  band: "Banda",
  range: "Portata",
  altitude: "Quota",
  runBy: "Gestito da",
  statusNote: "Lo stato è quello che mostra il visualizzatore del DPC: un file che non è open data documentato.",
  notInMosaic: "Nel file di stato del visualizzatore del DPC, ma non tra i radar del mosaico.",
  rainInRange: "Pioggia dentro la sua portata",
  around: (km) => `${km} km intorno`,
  python: "Il Python che dà questi numeri",
  footer: "Dati radar, non un'allerta: l'allerta ufficiale è il bollettino del DPC.",
  skip: "Vai al contenuto",
  owner: "Dati aperti del Dipartimento della Protezione Civile",
  taglineHere: "la pioggia qui, in diretta dal radar",
  start: "Torna all'Italia",
  startPoint: "Torna al punto di partenza",
  backTo: (place) => `Torna a ${place}`,
  readTitle: "Leggi la pioggia in un punto",
  stormsNear: "Temporali entro 50 km",
  stormsNearHint: "pioggia a 10 mm/h o più, adesso",
  noStormsNear: "Nessuno.",
  stormNear: (km, wind, peak) => `a ${km} km verso ${wind}, ${peak} mm/h al picco`,
  dataTitle: "I dati",
  dataText:
    "Radar e pluviometri del Dipartimento della Protezione Civile: dati aperti, CC BY-SA 4.0. Le zone di allerta e i loro livelli vengono dal suo bollettino di criticità, CC BY 4.0. La previsione oltre le due ore è il modello meteorologico ICON-2I dell'Agenzia ItaliaMeteo, CC BY 4.0.",
  alertTitle: "Non è un'allerta",
  alertText:
    "Gli strati mostrano pioggia misurata; Play mostra pioggia prevista, e lo dice su ogni immagine. L'allerta ufficiale è il bollettino di criticità del Dipartimento della Protezione Civile, e la protezione civile della tua Regione.",
  alertLink: "Le allerte ufficiali",
  howTitle: "Come nascono i numeri",
  howText:
    "Ogni numero è calcolato con codice aperto, che chiunque può controllare. Nessun modello linguistico li scrive. La pioggia delle prossime due ore è una previsione automatica: l'ultima immagine radar, spostata lungo il suo movimento. Da due a 24 ore è il modello meteorologico nazionale ICON-2I, ora per ora: una previsione, non una misura.",
  code: "Codice sorgente (Apache-2.0)",
  docs: "Documentazione",
};

const WORDS: Record<Lang, Words> = { en, it };

/** The words of a language, and what is written with them: a day, a number, a time ago. */
function text(lang: Lang) {
  const w = WORDS[lang];
  const dayFormat = new Intl.DateTimeFormat(w.locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "Europe/Rome",
  });
  const stampFormat = new Intl.DateTimeFormat(w.locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Europe/Rome",
  });
  return {
    ...w,
    lang,
    /** A time with its day, in Italy: "mer 2 dic, 19:40". */
    dayClock: (stamp: string) => stampFormat.format(when(stamp)),
    day: (date: string) => dayFormat.format(new Date(`${date}T12:00:00Z`)),
    whole: (value: number) => Math.round(value).toLocaleString(w.locale),
    mm: (value: number | null | undefined) =>
      value === null || value === undefined
        ? "–"
        : value.toLocaleString(w.locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
    ago(stamp: string, now = Date.now()): string {
      const minutes = Math.max(0, Math.round((now - when(stamp).getTime()) / 60000));
      if (minutes < 1) return w.justNow;
      if (minutes < 60) return w.minAgo(minutes);
      return w.hoursAgo(Math.floor(minutes / 60), minutes % 60);
    },
    /** How long until a time to come, or how long ago if it is past. */
    until(stamp: string, now = Date.now()): string {
      const minutes = Math.round((when(stamp).getTime() - now) / 60000);
      if (minutes < 1) return w.justNow;
      if (minutes < 60) return w.inMin(minutes);
      return w.inHours(Math.floor(minutes / 60), minutes % 60);
    },
    going(moving: Moving): string | null {
      if (!moving) return null;
      if (moving.kmh < 2) return w.almostStill;
      return w.towards(Math.round(moving.kmh), w.winds[Math.round(moving.towards_degrees / 45) % 8]);
    },
    alert: (zone: ZoneDay) => (zone.level ? w.alertOf(w.colours[zone.colour]) : w.noAlert),
    state: (on: boolean | null) => (on === null ? w.status.unknown : on ? w.status.on : w.status.off),
    source: (source: string) => w.sources[source] ?? source,
  };
}

export type Text = ReturnType<typeof text>;
export const TEXT: Record<Lang, Text> = { en: text("en"), it: text("it") };

export const LangContext = createContext<Text>(TEXT.en);
export const useText = () => useContext(LangContext);
