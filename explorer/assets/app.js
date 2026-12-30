/* SSC Static Explorer + Helioviewer v2 Overlay (zero-backend, DuckDB-Wasm) */

const DUCKDB_VERSION = "1.32.0";
const DUCKDB_CDN = `https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@${DUCKDB_VERSION}/dist`;
const DUCKDB_ESM = `https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@${DUCKDB_VERSION}/+esm`;
const HV_API_BASE = "https://api.helioviewer.org/v2";
// Verified via getClosestImage/ on 2026-12-29: sourceId=18 & 19 start at 2010-12-06 06:53:41 UTC.
const HV_HMI_EARLIEST_ISO = "2010-12-06T06:53:41Z";
const HV_HMI_EARLIEST_MS = Date.parse(HV_HMI_EARLIEST_ISO);

const FULL_DISK_VIEW = { x0: 0, y0: 0, width: 900, height: 900, imageScale: 2.42 };
const CUTOUT_SIZE = 600;
const AU_M = 149597870700;
const SCRUB_DEBOUNCE_MS = 400;
const SOLAR_DISK_RADIUS_ARCSEC_REF = 960; // approximate reference circle for optional reticle only

const EXPORT_COLUMNS = [
  "time", "noaa", "harpnum", "spots", "umbrae", "unsplit_spots",
  "area_msh", "area_km2", "largest_spot_fraction",
  "positive_flux_mx", "negative_flux_mx", "signed_flux_mx", "unsigned_flux_mx", "flux_imbalance",
  "x_arcsec", "y_arcsec", "r_arcsec", "lat_deg", "lcm_deg", "lon_deg", "mu_aw",
  "x_arcsec_min", "x_arcsec_max", "y_arcsec_min", "y_arcsec_max",
  "contrast_aw", "mean_field_g", "quality_flags",
];

const SORTABLE_COLS = new Set(EXPORT_COLUMNS);

// Active-region column selector (regions_enriched.parquet; see DATA_DICTIONARY.md).
const DEFAULT_REGION_COLS = [
  "time", "noaa", "spots", "area_msh", "lat_deg", "lon_deg", "mu_aw", "quality_flags",
];
const REGION_COLS_STORAGE_KEY = "ssc-explorer-region-cols";
const REGION_COL_CATEGORIES = [
  ["Identifiers & counts", ["time", "noaa", "harpnum", "spots", "umbrae", "unsplit_spots"]],
  ["Area & size", ["area_msh", "area_km2", "largest_spot_fraction"]],
  ["Position & geometry", ["lat_deg", "lon_deg", "lcm_deg", "mu_aw", "x_arcsec", "y_arcsec", "r_arcsec", "x_arcsec_min", "x_arcsec_max", "y_arcsec_min", "y_arcsec_max"]],
  ["Intensity & magnetic (experimental)", ["contrast_aw", "unsigned_flux_mx", "signed_flux_mx", "positive_flux_mx", "negative_flux_mx", "flux_imbalance", "mean_field_g"]],
  ["Quality", ["quality_flags"]],
];
const REGION_INT_COLS = new Set(["noaa", "harpnum", "spots", "umbrae", "unsplit_spots"]);

const COVERAGE_LABELS = {
  detections: "Detections recorded",
  no_spots: "Quiet slot: numbered region processed with no retained detections",
  no_numbered_harp: "No numbered HARP available at this slot",
  missing_continuum: "Missing HMI continuum input",
  missing_magnetogram: "Missing HMI magnetogram input",
  missing_harp: "Missing HARP bitmap input",
  rejected_quality: "Excluded by conservative header quality screening",
  failed: "Processing failed at recorded stage",
  pending: "Processing did not reach a final decision",
};

// Spot-level column selector (Schema 2.5 measurement rows; see DATA_DICTIONARY.md).
const DEFAULT_SPOT_COLS = [
  "spot_id", "area_msh", "x_arcsec", "y_arcsec", "lat_deg", "lon_deg", "mu",
  "umbra_count", "circularity", "intensity_contrast", "unsigned_flux_mx", "quality_flags",
];
// Always queried (cutout leader labels + hover), even if not displayed.
const REQUIRED_SPOT_COLS = ["spot_id", "x_arcsec", "y_arcsec", "area_msh", "mu"];
const SPOT_COLS_STORAGE_KEY = "ssc-explorer-spot-cols";
const SPOT_COL_CATEGORIES = [
  ["Identifiers & provenance", ["spot_id", "parent_spot_id", "spot_key", "feature_id", "time", "noaa", "harpnum", "feature", "obs_type", "quantity", "unit", "area_method"]],
  ["Position & geometry", ["x_arcsec", "y_arcsec", "r_arcsec", "theta_deg", "lat_deg", "lon_deg", "lcm_deg", "mu", "limb_distance_arcsec", "x_px", "y_px"]],
  ["Area & size", ["area_msh", "area_deg2", "area_km2", "spherical_area_msh", "spherical_area_deg2", "spherical_area_km2", "diameter_km", "n_pixels", "n_valid", "valid_fraction", "area_disagreement"]],
  ["Morphology", ["umbra_count", "has_umbra", "umbra_fraction", "circularity", "eccentricity", "orientation_deg", "solidity", "convexity", "perimeter_px", "touches_boundary"]],
  ["Intensity statistics", ["intensity_contrast", "mean", "min", "max", "std", "sum", "background_intensity", "boundary_intensity", "intensity_skewness", "intensity_excess_kurtosis"]],
  ["Magnetic (experimental)", ["unsigned_flux_mx", "signed_flux_mx", "positive_flux_mx", "negative_flux_mx", "flux_imbalance", "flux_valid_fraction", "boundary_field_g", "field_skewness", "field_excess_kurtosis", "magnetic_x_px", "magnetic_y_px", "centroid_offset_px"]],
  ["Model & quality", ["quality_flags", "nn_mean_probability", "nn_boundary_probability"]],
];
const SPOT_COL_OPEN_GROUPS = 3; // first N categories expanded by default
const SPOT_INT_COLS = new Set([
  "spot_id", "parent_spot_id", "noaa", "harpnum", "umbra_count", "n_pixels", "n_valid",
]);
const SPOT_BOOL_COLS = new Set(["has_umbra", "touches_boundary"]);
const SPOT_MAG_COLS = new Set([
  "unsigned_flux_mx", "signed_flux_mx", "positive_flux_mx", "negative_flux_mx",
  "flux_imbalance", "flux_valid_fraction", "boundary_field_g", "field_skewness",
  "field_excess_kurtosis", "magnetic_x_px", "magnetic_y_px", "centroid_offset_px",
]);

function combineQualityFlags(a, b) {
  const tokens = new Set();
  for (const raw of [a, b]) {
    if (raw === null || raw === undefined) continue;
    for (const part of String(raw).split("|")) {
      const t = part.trim();
      if (t && t !== "ok") tokens.add(t);
    }
  }
  if (!tokens.size) {
    const hasA = a !== null && a !== undefined && String(a).trim() !== "";
    const hasB = b !== null && b !== undefined && String(b).trim() !== "";
    return hasA || hasB ? "ok" : null;
  }
  return [...tokens].sort().join("|");
}

function spotColUnit(col) {
  if (col === "area_msh" || col === "spherical_area_msh") return "MSH";
  if (col.endsWith("_arcsec")) return "″";
  if (col.endsWith("_deg2")) return "deg²";
  if (col.endsWith("_deg")) return "°";
  if (col.endsWith("_km2")) return "km²";
  if (col.endsWith("_km")) return "km";
  if (col.endsWith("_mx")) return "Mx";
  if (col.endsWith("_g")) return "G";
  if (col.endsWith("_px")) return "px";
  if (col === "n_pixels" || col === "n_valid") return "px";
  if (col === "time") return "UTC";
  return "";
}

const state = {
  manifestUrl: null,
  manifest: null,
  files: { regions: null, coverage: null, spots: [] },
  db: null,
  conn: null,
  slots: [], // [{ timeIso, timeMs, regions, ... }]
  slotByIso: new Map(), // time_iso -> slot metadata (status, stage, reason, flags)
  coverageSchema: null, // { isSscSchema, hasStage, countCol }
  selectedSlotIso: null,
  useDayPicker: false,
  selectedDay: null,
  detectionsOnly: false,
  navSlots: [], // active slot list stepped by prev/next and scrubber
  days: [], // [{ day, total, detections, quiet, failed, missing, noHarp }]
  schematicDisk: false,
  placeholdersSet: false,
  layerSourceId: 18, // 18 = HMI Continuum, 19 = HMI Magnetogram
  view: { ...FULL_DISK_VIEW },
  actualView: { ...FULL_DISK_VIEW },
  overlay: { pins: true, boxes: true, labels: true, reticle: false },
  sort: { col: "area_msh", dir: "desc" },
  slotRows: [], // regions for the currently selected UTC slot (always used for SVG overlay)
  tableRows: [], // filtered regions matching table scope + filters
  selectedRegionKey: null, // `${time_iso}|${noaa}|${harpnum}`
  selectedRegion: null,
  cutoutView: null,
  cutoutActual: { cont: null, mag: null },
  spotRows: [],
  cutoutRequestKey: null,
  autoSelectedSlot: null,
  activeSqlTab: "sql",
  imageCache: new Map(), // url -> { w, h }
  activeImageUrl: null,
  scrubTimer: null,
  lastQueryMs: null,
  lastWhereSql: "1 = 1",
  lastRegionSql: "",
  hasMagnetogramMean: false,
  regionColumns: [], // [{ name, type }] discovered from regions_enriched.parquet
  selectedRegionCols: new Set(DEFAULT_REGION_COLS),
  spotColumns: [], // [{ name, type }] discovered from the spot shard schema
  selectedSpotCols: new Set(DEFAULT_SPOT_COLS),
  spotColsTimer: null,
  display: { crop: true, tint: true }, // display-only: trim polar caps, solar colour map
};

const $ = (id) => document.getElementById(id);

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function sqlString(value) {
  return `'${String(value).replace(/'/g, "''")}'`;
}

function sqlTsExpr(isoUtc) {
  return `CAST(${sqlString(isoUtc)} AS TIMESTAMPTZ)`;
}

function slotSecondRangeSql(col, isoUtc) {
  // Half-open 1-second UTC window matches sub-second DATE-OBS and enables Parquet min/max pruning.
  const nextIso = new Date(Date.parse(isoUtc) + 1000).toISOString().replace(".000Z", "Z");
  return `${col} >= ${sqlTsExpr(isoUtc)} AND ${col} < ${sqlTsExpr(nextIso)}`;
}

function num(value) {
  if (value === null || value === undefined || value === "") return null;
  const n = typeof value === "bigint" ? Number(value) : Number(value);
  return Number.isFinite(n) ? n : null;
}

function fmt(value, digits = 1) {
  const n = num(value);
  return n === null ? "-" : n.toFixed(digits);
}

function fmtInt(value) {
  const n = num(value);
  return n === null ? "-" : Math.round(n).toLocaleString("en-US");
}

function fmtSci(value) {
  const n = num(value);
  if (n === null) return "-";
  if (n === 0) return "0";
  return n.toExponential(2);
}

function fmtShortUtc(iso) {
  if (!iso) return "-";
  return iso.replace("T", " ").replace("Z", " UTC");
}

function regionKey(row) {
  return `${row.time_iso}|${row.noaa}|${row.harpnum}`;
}

function hasFlag(flagStr, token) {
  if (!flagStr) return false;
  return String(flagStr).split("|").map((s) => s.trim()).includes(token);
}

function renderFlagChips(flagStr) {
  if (!flagStr || flagStr === "ok") {
    return `<span class="flag-chip ok">ok</span>`;
  }
  return String(flagStr)
    .split("|")
    .map((s) => s.trim())
    .filter(Boolean)
    .map((tok) => {
      const warn = tok !== "ok" && tok !== "no_spots";
      return `<span class="flag-chip ${warn ? "warn" : ""}">${escapeHtml(tok)}</span>`;
    })
    .join("");
}

function setEngineStatus(text, kind = "") {
  const el = $("engine-status");
  el.textContent = text;
  el.className = `status-pill ${kind}`.trim();
}

function showError(message) {
  $("error-banner-text").textContent = message;
  $("error-banner").hidden = false;
  setEngineStatus("Error", "error");
}

function clearError() {
  $("error-banner").hidden = true;
}

function resolveFileUrl(manifestUrl, dataBaseUrl, name) {
  const base = new URL(dataBaseUrl || "./", manifestUrl);
  return new URL(name, base).toString();
}

function parseManifestUrl() {
  const params = new URLSearchParams(window.location.search);
  const custom = params.get("manifest");
  return new URL(custom || "./data/catalog-v0.1/manifest.json", window.location.href).toString();
}

function rowsFromArrowTable(table) {
  const fields = table.schema.fields.map((f) => f.name);
  const out = new Array(table.numRows);
  for (let i = 0; i < table.numRows; i++) {
    const obj = {};
    for (const f of fields) {
      const v = table.getChild(f).get(i);
      obj[f] = typeof v === "bigint" ? Number(v) : v;
    }
    out[i] = obj;
  }
  return out;
}

async function runQuery(sql) {
  const t0 = performance.now();
  const table = await state.conn.query(sql);
  state.lastQueryMs = performance.now() - t0;
  return rowsFromArrowTable(table);
}

async function initDuckDb() {
  setEngineStatus("Loading data…");
  const duckdb = await import(DUCKDB_ESM);

  const bundles = {
    mvp: {
      mainModule: `${DUCKDB_CDN}/duckdb-mvp.wasm`,
      mainWorker: `${DUCKDB_CDN}/duckdb-browser-mvp.worker.js`,
    },
    eh: {
      mainModule: `${DUCKDB_CDN}/duckdb-eh.wasm`,
      mainWorker: `${DUCKDB_CDN}/duckdb-browser-eh.worker.js`,
    },
  };
  const bundle = await duckdb.selectBundle(bundles);

  // Classic Blob wrapper avoids cross-origin Worker security errors on GitHub Pages.
  const workerBlob = new Blob([`importScripts("${bundle.mainWorker}");`], {
    type: "text/javascript",
  });
  const workerUrl = URL.createObjectURL(workerBlob);
  const worker = new Worker(workerUrl);
  const logger = new duckdb.ConsoleLogger(duckdb.LogLevel.WARNING);
  const db = new duckdb.AsyncDuckDB(logger, worker);
  await db.instantiate(bundle.mainModule, bundle.pthreadWorker);
  URL.revokeObjectURL(workerUrl);

  const conn = await db.connect();
  state.duckdb = duckdb;
  state.db = db;
  state.conn = conn;
  state.worker = worker;
}

async function loadManifestAndRegister() {
  state.manifestUrl = parseManifestUrl();
  const resp = await fetch(state.manifestUrl, { cache: "no-cache" });
  if (!resp.ok) {
    throw new Error(`Failed to fetch manifest (${resp.status}) from ${state.manifestUrl}`);
  }
  const manifest = await resp.json();
  state.manifest = manifest;

  const base = manifest.data_base_url || "./";
  const files = manifest.files || [];
  const enriched = files.find((f) => f.role === "regions_enriched" || f.name.includes("regions_enriched") || f.name.includes("regions_geo"));
  const coverage = files.find((f) => f.role === "coverage" || f.name === "coverage.parquet");
  const spots = files.filter((f) => f.role === "spots" || f.name.startsWith("ssc_spots_") || f.name === "catalog.parquet");

  if (!enriched) {
    throw new Error("manifest.json must declare a regions_enriched Parquet file.");
  }

  state.files = {
    regions: { ...enriched, url: resolveFileUrl(state.manifestUrl, base, enriched.name) },
    coverage: coverage ? { ...coverage, url: resolveFileUrl(state.manifestUrl, base, coverage.name) } : null,
    spots: spots.map((s) => ({ ...s, url: resolveFileUrl(state.manifestUrl, base, s.name) })),
  };

  // Update UI metadata from manifest
  const schemaLabel = `Schema ${manifest.schema_version || "2.5"} · SSC ${manifest.ssc_version || "-"}`;
  $("manifest-meta").textContent = manifest.dataset_label || schemaLabel;
  if ($("meta-schema")) $("meta-schema").textContent = schemaLabel;
  const doi = manifest.zenodo_doi && !String(manifest.zenodo_doi).startsWith("PENDING")
    ? `DOI: ${manifest.zenodo_doi}`
    : "Zenodo DOI pending full 16.6-yr run";
  $("footer-doi").textContent = doi;

  const switcher = $("btn-switch-dataset");
  if (manifest.is_demo) {
    $("demo-banner-title").textContent = "Prototype dataset:";
    $("demo-banner-text").textContent = `${manifest.dataset_label}. ${manifest.pilot_note || ""} Use ?manifest=<url> to load another manifest.`;
    $("demo-banner").hidden = false;
    $("notice-dataset").textContent = " on a sample dataset (with solar imagery)";
    if (switcher) {
      switcher.href = "./";
      switcher.textContent = "Back to v0.1 preview (May 2010)";
      switcher.hidden = false;
    }
  } else if (manifest.catalogue_version && /^catalog-v0\./.test(String(manifest.catalogue_version))) {
    $("demo-banner-title").textContent = `${manifest.catalogue_version} preview:`;
    $("demo-banner-text").textContent = `${manifest.dataset_label || ""} Switch to the 2010-2025 sample to browse with live solar imagery.`;
    $("demo-banner").hidden = false;
    $("notice-dataset").textContent = ` on ${manifest.catalogue_version} preview`;
    if (switcher) {
      switcher.href = "?manifest=./data/manifest.json";
      switcher.textContent = "View 2010–2025 sample (with solar imagery)";
      switcher.hidden = false;
    }
  } else {
    $("demo-banner").hidden = true;
    $("notice-dataset").textContent = "";
    if (switcher) switcher.hidden = true;
  }

  if (manifest.helioviewer_check_closest_image) {
    $("meta-closest").textContent = "Checking nearest HMI image…";
  } else {
    $("meta-closest").textContent = "Nearest HMI image";
  }

  // Register core Parquet URLs using HTTP Range (directIO=true).
  // (Fallback inside ensureFileReady uses directIO=false only if a host rejects Range.)
  state.registeredShards = new Set();
  await state.db.registerFileURL(
    "regions_enriched.parquet",
    state.files.regions.url,
    state.duckdb.DuckDBDataProtocol.HTTP,
    false
  );
  if (state.files.coverage) {
    await state.db.registerFileURL(
      "coverage.parquet",
      state.files.coverage.url,
      state.duckdb.DuckDBDataProtocol.HTTP,
      false
    );
  }
  for (const shard of state.files.spots) {
    await state.db.registerFileURL(
      shard.name,
      shard.url,
      state.duckdb.DuckDBDataProtocol.HTTP,
      true
    );
    state.registeredShards.add(shard.name);
  }

  // Discover whether optional mean_field_g column exists & has any non-null values
  try {
    const colCheck = await runQuery(`SELECT COUNT(mean_field_g) AS n FROM 'regions_enriched.parquet'`);
    state.hasMagnetogramMean = (colCheck[0]?.n || 0) > 0;
  } catch {
    state.hasMagnetogramMean = false;
  }

  // Detect real SSC coverage.parquet schema (requested_utc/time_utc/measurements) vs legacy demo (slot/actual/spots).
  state.coverageSchema = null;
  if (state.files.coverage) {
    try {
      const cols = await runQuery(`DESCRIBE SELECT * FROM 'coverage.parquet'`);
      const names = new Set(cols.map((c) => String(c.column_name)));
      state.coverageSchema = {
        isSscSchema: names.has("requested_utc") && names.has("time_utc"),
        hasStage: names.has("stage"),
        countCol: names.has("measurements") ? "measurements" : "spots",
      };
    } catch (err) {
      console.warn("Could not inspect coverage.parquet schema:", err);
      state.coverageSchema = null;
    }
  }
}

function normalizeCoverageIso(raw) {
  if (!raw) return null;
  const s = String(raw).trim().replace(" ", "T");
  // Drop fractional seconds and ensure trailing Z for consistent 1-second slot keys.
  const base = s.slice(0, 19);
  return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/.test(base) ? `${base}Z` : null;
}

async function loadSlots() {
  const regRows = await runQuery(`
    SELECT
      strftime(CAST(time AS TIMESTAMP), '%Y-%m-%dT%H:%M:%SZ') AS time_iso,
      CAST(epoch_ms(CAST(time AS TIMESTAMP)) AS DOUBLE) AS time_ms,
      COUNT(*) AS regions,
      COALESCE(SUM(spots), 0) AS spots,
      COALESCE(SUM(area_msh), 0) AS area_msh
    FROM 'regions_enriched.parquet'
    GROUP BY time
    ORDER BY time ASC
  `);

  let rows = regRows;
  if (state.coverageSchema?.isSscSchema) {
    const stageExpr = state.coverageSchema.hasStage ? "stage" : "NULL AS stage";
    const covRows = await runQuery(`
      SELECT
        requested_utc,
        time_utc,
        status,
        ${stageExpr},
        reason,
        flags
      FROM 'coverage.parquet'
      ORDER BY requested_utc ASC
    `);
    const regByIso = new Map(regRows.map((r) => [r.time_iso, r]));
    const seen = new Set();
    const merged = [];
    for (const c of covRows) {
      const obsIso = normalizeCoverageIso(c.time_utc);
      const reqIso = normalizeCoverageIso(c.requested_utc);
      const timeIso = obsIso || reqIso;
      if (!timeIso) continue;
      const reg = obsIso ? regByIso.get(obsIso) : null;
      if (reg) seen.add(obsIso);
      merged.push({
        time_iso: timeIso,
        time_ms: Date.parse(timeIso),
        requested_iso: reqIso,
        has_obs_time: Boolean(obsIso),
        status: c.status ? String(c.status) : null,
        stage: c.stage ? String(c.stage) : null,
        reason: c.reason ? String(c.reason) : null,
        flags: c.flags ? String(c.flags) : null,
        regions: reg ? reg.regions : 0,
        spots: reg ? reg.spots : 0,
        area_msh: reg ? reg.area_msh : 0,
      });
    }
    for (const r of regRows) {
      if (!seen.has(r.time_iso)) merged.push(r);
    }
    merged.sort((a, b) => a.time_ms - b.time_ms);
    rows = merged;
  }

  state.slots = rows;
  state.slotByIso = new Map(rows.map((s) => [s.time_iso, s]));
  state.useDayPicker = rows.length > 60;
  state.detectionsOnly = false;
  $("toggle-detections-only").checked = false;

  const hasNonDetection = rows.some((s) => (num(s.spots) || 0) === 0);
  $("select-day").hidden = !state.useDayPicker;
  $("wrap-detections-only").hidden = !(state.useDayPicker && hasNonDetection);
  $("select-slot").classList.toggle("is-time-only", state.useDayPicker);

  // Prefer URL ?date=..., else 2023-07-01 if available, else slot with the most spots & area.
  const params = new URLSearchParams(window.location.search);
  const reqDate = params.get("date");
  let initial = null;
  if (reqDate && rows.length) {
    initial = findNearestSlot(Date.parse(reqDate));
  }
  if (!initial) {
    initial = rows.find((s) => s.time_iso.startsWith("2023-07-01"));
  }
  if (!initial && rows.length) {
    const score = (s) => (num(s.spots) || 0) * 1000 + (num(s.area_msh) || 0) + (num(s.regions) || 0);
    initial = rows.reduce((best, cur) => (score(cur) > score(best) ? cur : best), rows[0]);
  }

  // Date bounds for filter inputs
  if (rows.length) {
    $("filter-date-from").min = rows[0].time_iso.slice(0, 10);
    $("filter-date-from").max = rows[rows.length - 1].time_iso.slice(0, 10);
    $("filter-date-to").min = rows[0].time_iso.slice(0, 10);
    $("filter-date-to").max = rows[rows.length - 1].time_iso.slice(0, 10);
  }

  state.selectedSlotIso = initial ? initial.time_iso : null;
  state.selectedDay = initial ? slotDayKey(initial) : null;

  // Give visitors immediate context when a high-cadence preview has mostly quiet/solar-minimum slots.
  if (state.useDayPicker && state.manifest?.catalogue_version && /^catalog-v0\./.test(String(state.manifest.catalogue_version))) {
    const detCount = rows.filter((s) => (num(s.spots) || 0) > 0).length;
    $("notice-dataset").textContent = ` on ${state.manifest.catalogue_version} preview (${detCount}/${rows.length.toLocaleString("en-US")} slots have spots)`;
  }

  rebuildSlotPickers();
  syncSlotControls();
}

function slotDayKey(s) {
  // Group by requested cadence day so 23:59:53 obs times stay with their 00:00 UTC day.
  return (s.requested_iso || s.time_iso || "").slice(0, 10);
}

function isDetectionSlot(s) {
  return (num(s.spots) || 0) > 0;
}

function summarizeDayCounts(slots) {
  let det = 0;
  let quiet = 0;
  let failed = 0;
  let noHarp = 0;
  let missHarp = 0;
  let missCont = 0;
  for (const s of slots) {
    if (isDetectionSlot(s)) det++;
    else if (s.status === "no_spots") quiet++;
    else if (s.status === "failed") failed++;
    else if (s.status === "no_numbered_harp") noHarp++;
    else if (s.status === "missing_harp") missHarp++;
    else if (s.status === "missing_continuum") missCont++;
  }
  const parts = [];
  if (det) parts.push(`${det} det`);
  if (quiet) parts.push(`${quiet} quiet`);
  if (noHarp) parts.push(`${noHarp} no HARP`);
  if (missHarp) parts.push(`${missHarp} miss`);
  if (failed) parts.push(`${failed} fail`);
  if (missCont) parts.push(`${missCont} no cont`);
  return parts.join(", ") || `${slots.length} slots`;
}

function formatSlotOptionText(s, timeOnly) {
  const hasRegions = !s.status || s.status === "detections" || s.status === "no_spots";
  const suffix = hasRegions ? `(${s.regions} AR · ${s.spots} sp)` : `[${s.status}]`;
  const ts = timeOnly ? `${s.time_iso.slice(11, 16)} UTC` : fmtShortUtc(s.time_iso);
  return `${ts} ${suffix}`;
}

function rebuildSlotPickers() {
  state.navSlots = state.detectionsOnly
    ? state.slots.filter(isDetectionSlot)
    : state.slots;
  if (!state.navSlots.length) state.navSlots = state.slots;

  const scrubber = $("slot-scrubber");
  scrubber.min = "0";
  scrubber.max = String(Math.max(0, state.navSlots.length - 1));

  if (!state.useDayPicker) {
    $("select-slot").innerHTML = state.navSlots
      .map((s) => `<option value="${escapeHtml(s.time_iso)}">${escapeHtml(formatSlotOptionText(s, false))}</option>`)
      .join("");
    return;
  }

  const byDay = new Map();
  for (const s of state.navSlots) {
    const d = slotDayKey(s);
    if (!byDay.has(d)) byDay.set(d, []);
    byDay.get(d).push(s);
  }
  state.days = [...byDay.entries()].map(([day, list]) => ({ day, list }));

  $("select-day").innerHTML = state.days
    .map(({ day, list }) => `<option value="${escapeHtml(day)}">${escapeHtml(day)} · ${escapeHtml(summarizeDayCounts(list))}</option>`)
    .join("");

  const curSlot = state.slotByIso.get(state.selectedSlotIso);
  const curDay = curSlot ? slotDayKey(curSlot) : state.selectedDay;
  const activeDay = byDay.has(curDay) ? curDay : (state.days[0]?.day || null);
  state.selectedDay = activeDay;
  $("select-day").value = activeDay || "";
  populateTimeSelectForDay(activeDay);
}

function populateTimeSelectForDay(day) {
  const entry = state.days.find((d) => d.day === day);
  const list = entry ? entry.list : [];
  $("select-slot").innerHTML = list
    .map((s) => `<option value="${escapeHtml(s.time_iso)}">${escapeHtml(formatSlotOptionText(s, true))}</option>`)
    .join("");
}

function findNearestSlot(targetMs) {
  if (!Number.isFinite(targetMs) || !state.slots.length) return null;
  let best = state.slots[0];
  let bestDiff = Math.abs(best.time_ms - targetMs);
  for (const s of state.slots) {
    const diff = Math.abs(s.time_ms - targetMs);
    if (diff < bestDiff) {
      best = s;
      bestDiff = diff;
    }
  }
  return best;
}

function syncSlotControls() {
  const activeList = state.navSlots.length ? state.navSlots : state.slots;
  if (state.useDayPicker && state.selectedSlotIso) {
    const slot = state.slotByIso.get(state.selectedSlotIso);
    const day = slot ? slotDayKey(slot) : null;
    if (day && day !== state.selectedDay) {
      const hasDay = state.days.some((d) => d.day === day);
      if (hasDay) {
        state.selectedDay = day;
        $("select-day").value = day;
        populateTimeSelectForDay(day);
      }
    }
  }

  const idx = activeList.findIndex((s) => s.time_iso === state.selectedSlotIso);
  if (idx >= 0) {
    $("select-slot").value = state.selectedSlotIso;
    $("slot-scrubber").value = String(idx);
    $("scrubber-readout").textContent = `${idx + 1} / ${activeList.length}`;
    $("input-utc-snap").value = state.selectedSlotIso.slice(0, 16);
    $("btn-prev-slot").disabled = idx === 0;
    $("btn-next-slot").disabled = idx === activeList.length - 1;
  } else {
    $("btn-prev-slot").disabled = true;
    $("btn-next-slot").disabled = true;
  }
  $("meta-utc").textContent = state.selectedSlotIso ? fmtShortUtc(state.selectedSlotIso) : "-";
  updateHelioviewerDeepLink();
}

function getFilterState() {
  const noaaRaw = $("filter-noaa").value.trim();
  const harpRaw = $("filter-harp").value.trim();
  const minAreaRaw = $("filter-min-area").value.trim();
  const dateFrom = $("filter-date-from").value.trim();
  const dateTo = $("filter-date-to").value.trim();
  const hideUnsplit = $("filter-hide-unsplit").checked;
  const hideLimb = $("filter-hide-limb").checked;
  const scope = $("filter-scope").value;

  const noaa = /^\d+$/.test(noaaRaw) ? Number(noaaRaw) : null;
  const harpnum = /^\d+$/.test(harpRaw) ? Number(harpRaw) : null;
  const minArea = minAreaRaw !== "" && Number.isFinite(Number(minAreaRaw)) ? Number(minAreaRaw) : null;

  return {
    noaa,
    harpnum,
    minArea,
    dateFrom: /^\d{4}-\d{2}-\d{2}$/.test(dateFrom) ? dateFrom : null,
    dateTo: /^\d{4}-\d{2}-\d{2}$/.test(dateTo) ? dateTo : null,
    hideUnsplit,
    hideLimb,
    scope,
  };
}

function buildWhereClauses(f, forceSlotIso = null) {
  const clauses = [];
  if (forceSlotIso) {
    clauses.push(slotSecondRangeSql("time", forceSlotIso));
  } else if (f.scope === "slot" && state.selectedSlotIso) {
    clauses.push(slotSecondRangeSql("time", state.selectedSlotIso));
  }
  if (f.noaa !== null) clauses.push(`noaa = ${f.noaa}`);
  if (f.harpnum !== null) clauses.push(`harpnum = ${f.harpnum}`);
  if (f.minArea !== null && f.minArea > 0) clauses.push(`area_msh >= ${f.minArea}`);
  if (f.dateFrom) clauses.push(`time >= ${sqlTsExpr(`${f.dateFrom}T00:00:00Z`)}`);
  if (f.dateTo) clauses.push(`time <= ${sqlTsExpr(`${f.dateTo}T23:59:59.999999Z`)}`);
  if (f.hideUnsplit) clauses.push(`COALESCE(unsplit_spots, 0) = 0`);
  if (f.hideLimb) clauses.push(`NOT contains(COALESCE(quality_flags, ''), 'near_limb')`);
  return clauses;
}

function countActiveFilters(f) {
  let n = 0;
  if (f.noaa !== null) n++;
  if (f.harpnum !== null) n++;
  if (f.minArea !== null && f.minArea > 0) n++;
  if (f.dateFrom) n++;
  if (f.dateTo) n++;
  if (f.hideUnsplit) n++;
  if (f.hideLimb) n++;
  return n;
}

function selectSqlForRegions(whereSql, orderBy = true) {
  const orderCol = SORTABLE_COLS.has(state.sort.col) ? state.sort.col : "area_msh";
  const orderDir = state.sort.dir === "asc" ? "ASC" : "DESC";
  const orderClause = orderBy ? `ORDER BY ${orderCol} ${orderDir} NULLS LAST, noaa ASC` : "";
  return `
    SELECT
      strftime(CAST(time AS TIMESTAMP), '%Y-%m-%dT%H:%M:%SZ') AS time_iso,
      time,
      noaa,
      harpnum,
      spots,
      umbrae,
      unsplit_spots,
      area_msh,
      area_km2,
      largest_spot_fraction,
      positive_flux_mx,
      negative_flux_mx,
      signed_flux_mx,
      unsigned_flux_mx,
      flux_imbalance,
      x_arcsec,
      y_arcsec,
      r_arcsec,
      lat_deg,
      lcm_deg,
      lon_deg,
      mu_aw,
      x_arcsec_min,
      x_arcsec_max,
      y_arcsec_min,
      y_arcsec_max,
      contrast_aw,
      mean_field_g,
      quality_flags
    FROM 'regions_enriched.parquet'
    WHERE ${whereSql}
    ${orderClause}
  `.trim();
}

async function refreshDataAndView({ reloadImage = true } = {}) {
  if (!state.conn) return;
  const f = getFilterState();
  const nFilters = countActiveFilters(f);
  $("active-filter-count").textContent = String(nFilters);
  $("active-filter-count").hidden = nFilters === 0;
  $("regions-table").classList.toggle("scope-slot", f.scope === "slot");

  // 1. Always fetch overlay rows for the currently selected UTC slot (applying attribute filters)
  const slotClauses = buildWhereClauses(f, state.selectedSlotIso);
  const slotWhere = slotClauses.length ? slotClauses.join(" AND ") : "1 = 1";
  state.slotRows = await runQuery(selectSqlForRegions(slotWhere));

  // 2. Fetch table rows according to table scope
  const tableClauses = buildWhereClauses(f, null);
  const tableWhere = tableClauses.length ? tableClauses.join(" AND ") : "1 = 1";
  state.lastWhereSql = tableWhere;
  state.lastRegionSql = selectSqlForRegions(tableWhere);
  state.tableRows = f.scope === "slot" ? state.slotRows : await runQuery(state.lastRegionSql);

  if (!state.placeholdersSet) {
    const sampleRow = state.tableRows.find((r) => r.noaa || r.harpnum) || state.slotRows.find((r) => r.noaa || r.harpnum);
    if (sampleRow) {
      if (sampleRow.noaa) $("filter-noaa").placeholder = `e.g. ${sampleRow.noaa}`;
      if (sampleRow.harpnum) $("filter-harp").placeholder = `e.g. ${sampleRow.harpnum}`;
      state.placeholdersSet = true;
    }
  }

  updateSummaryStats();
  renderTable();
  renderOverlay();

  // Keep selected region in sync if still visible; otherwise default-select the largest group in this slot.
  const matchingSelected = state.selectedRegionKey
    ? state.slotRows.find((r) => regionKey(r) === state.selectedRegionKey)
    : null;
  if (matchingSelected) {
    state.selectedRegion = matchingSelected;
    renderDetailCard(matchingSelected);
    if (state.cutoutRequestKey !== state.selectedRegionKey) {
      loadCutouts(matchingSelected);
    }
  } else {
    await autoSelectLargest();
  }

  await updateCoverageBanner();
  if (reloadImage) {
    loadHelioviewerImage();
    maybeCheckClosestImage();
  }
}

function isUnmeasuredSlotStatus(status) {
  return Boolean(status) && status !== "detections" && status !== "no_spots";
}

async function updateCoverageBanner() {
  const banner = $("coverage-banner");
  if (!state.files.coverage || !state.selectedSlotIso) {
    banner.hidden = true;
    return;
  }

  // Optional UI verification query hook (?preview_status=failed|no_spots): never alters data.
  const previewStatus = new URLSearchParams(window.location.search).get("preview_status");
  if (previewStatus && previewStatus !== "detections" && COVERAGE_LABELS[previewStatus]) {
    $("coverage-banner-title").textContent = `UI preview (${previewStatus}):`;
    $("coverage-banner-text").textContent = `${COVERAGE_LABELS[previewStatus]}. Illustrative banner preview requested via URL query parameter; underlying Parquet data is unchanged.`;
    banner.hidden = false;
    return;
  }

  let cov = null;
  if (state.coverageSchema?.isSscSchema) {
    cov = state.slotByIso.get(state.selectedSlotIso) || null;
  } else {
    const rows = await runQuery(`
      SELECT
        strftime(CAST(slot AS TIMESTAMP), '%Y-%m-%dT%H:%M:%SZ') AS slot_iso,
        strftime(CAST(actual AS TIMESTAMP), '%Y-%m-%dT%H:%M:%SZ') AS actual_iso,
        status,
        reason,
        flags,
        regions,
        spots
      FROM 'coverage.parquet'
      WHERE ${slotSecondRangeSql("slot", state.selectedSlotIso)}
      LIMIT 1
    `);
    cov = rows[0] || null;
  }

  if (!cov) {
    banner.hidden = true;
    return;
  }
  let flags = [];
  try {
    flags = cov.flags ? JSON.parse(cov.flags) : [];
  } catch {
    flags = cov.flags ? [cov.flags] : [];
  }

  if (cov.status !== "detections" || (Array.isArray(flags) && flags.length > 0)) {
    const label = COVERAGE_LABELS[cov.status] || cov.status;
    $("coverage-banner-title").textContent = `Coverage status: ${cov.status}`;
    const parts = [label];
    if (cov.stage) parts.push(`Stage: ${cov.stage}`);
    if (cov.reason) parts.push(`Reason: ${cov.reason}`);
    if (Array.isArray(flags) && flags.length) parts.push(`Flags: ${flags.join(", ")}`);
    parts.push("Missing/failed slots are never shown as zero measurements.");
    $("coverage-banner-text").textContent = parts.join(" · ");
    banner.hidden = false;
  } else {
    banner.hidden = true;
  }
}

function updateSummaryStats() {
  const rows = state.tableRows;
  const f = getFilterState();
  const slotMeta = f.scope === "slot" ? state.slotByIso.get(state.selectedSlotIso) : null;
  const unmeasured = rows.length === 0 && isUnmeasuredSlotStatus(slotMeta?.status);

  if (unmeasured) {
    $("stat-regions").textContent = "-";
    $("stat-spots").textContent = "-";
    $("stat-area").textContent = "-";
    $("stat-query").textContent = state.lastQueryMs !== null ? `${state.lastQueryMs.toFixed(1)} ms` : "-";
    return;
  }

  const totalSpots = rows.reduce((s, r) => s + (num(r.spots) || 0), 0);
  const allAreasFinite = rows.every((r) => num(r.area_msh) !== null);
  const totalArea = allAreasFinite ? rows.reduce((s, r) => s + (num(r.area_msh) || 0), 0) : null;

  $("stat-regions").textContent = rows.length.toLocaleString("en-US");
  $("stat-spots").textContent = totalSpots.toLocaleString("en-US");
  $("stat-area").textContent = rows.length === 0 ? "0 MSH" : totalArea !== null ? `${Math.round(totalArea).toLocaleString("en-US")} MSH` : "area incomplete";
  $("stat-query").textContent = state.lastQueryMs !== null ? `${state.lastQueryMs.toFixed(1)} ms` : "-";
}

function buildHelioviewerUrl(isoUtc, sourceId, view) {
  // Helioviewer v2 takeScreenshot() interprets y0 as positive-SOUTH (screen-down),
  // opposite of helioprojective +y_arcsec North-up (verified on NOAA 13615, 2024-03-24).
  const apiY0 = view.y0 === 0 ? 0 : -view.y0;
  const params = new URLSearchParams({
    date: isoUtc,
    imageScale: String(view.imageScale),
    layers: `[${sourceId},1,100]`,
    events: "",
    eventLabels: "false",
    x0: String(Math.round(view.x0 * 100) / 100),
    y0: String(Math.round(apiY0 * 100) / 100),
    width: String(Math.round(view.width)),
    height: String(Math.round(view.height)),
    display: "true",
    watermark: "true",
  });
  return `${HV_API_BASE}/takeScreenshot/?${params.toString()}`;
}

function updateHelioviewerDeepLink() {
  const link = $("link-helioviewer");
  if (!state.selectedSlotIso) {
    link.href = "https://helioviewer.org/";
    return;
  }
  const params = new URLSearchParams({
    date: state.selectedSlotIso,
    imageScale: String(state.view.imageScale),
    centerX: String(Math.round(state.view.x0)),
    centerY: String(Math.round(state.view.y0)),
    imageLayers: `[SDO,HMI,${state.layerSourceId === 18 ? "continuum" : "magnetogram"},1,100]`,
  });
  link.href = `https://helioviewer.org/?${params.toString()}`;
}

function isBeforeHelioviewerHmi(isoUtc) {
  const ms = Date.parse(isoUtc);
  return Number.isFinite(ms) && ms < HV_HMI_EARLIEST_MS;
}

function loadHelioviewerImage() {
  if (!state.selectedSlotIso) return;
  const img = $("hv-image");
  const loading = $("stage-loading");
  const empty = $("stage-empty");

  if (isBeforeHelioviewerHmi(state.selectedSlotIso)) {
    state.schematicDisk = true;
    state.activeImageUrl = null;
    updateHelioviewerDeepLink();
    img.removeAttribute("src");
    img.dataset.loaded = "false";
    loading.hidden = true;
    empty.hidden = true;
    state.actualView = { ...FULL_DISK_VIEW };
    $("overlay-svg").setAttribute("viewBox", `0 0 ${FULL_DISK_VIEW.width} ${FULL_DISK_VIEW.height}`);
    $("meta-center").textContent = `(${Math.round(state.view.x0)}, ${Math.round(state.view.y0)})`;
    $("meta-scale").textContent = `schematic · ${FULL_DISK_VIEW.imageScale.toFixed(2)}″/px`;
    $("meta-closest").textContent = "No HMI image before 2010-12-06 06:53 UTC";
    $("btn-retry-image").hidden = true;
    applyDisplayPrefs();
    renderOverlay();
    return;
  }

  state.schematicDisk = false;
  applyDisplayPrefs();
  $("btn-retry-image").hidden = false;
  const url = buildHelioviewerUrl(state.selectedSlotIso, state.layerSourceId, state.view);
  state.activeImageUrl = url;
  updateHelioviewerDeepLink();
  empty.hidden = true;

  $("meta-center").textContent = `(${Math.round(state.view.x0)}, ${Math.round(state.view.y0)})`;
  $("meta-scale").textContent = `${state.view.imageScale.toFixed(2)}″/px · loading…`;

  const cached = state.imageCache.get(url);
  if (cached) {
    loading.hidden = true;
    applyActualDimensions(cached.w, cached.h);
    if (img.src !== url) img.src = url;
    img.dataset.loaded = "true";
    return;
  }

  loading.hidden = false;
  img.onload = () => {
    if (state.activeImageUrl !== url) return;
    loading.hidden = true;
    empty.hidden = true;
    img.dataset.loaded = "true";
    const w = img.naturalWidth || state.view.width;
    const h = img.naturalHeight || state.view.height;
    state.imageCache.set(url, { w, h });
    if (state.imageCache.size > 60) {
      const oldest = state.imageCache.keys().next().value;
      state.imageCache.delete(oldest);
    }
    applyActualDimensions(w, h);
  };
  img.onerror = () => {
    if (state.activeImageUrl !== url) return;
    loading.hidden = true;
    img.dataset.loaded = "false";
    $("stage-empty-text").textContent = "Helioviewer v2 PNG could not be fetched (network or upstream limit). Table browsing still works.";
    empty.hidden = false;
    $("meta-scale").textContent = `${state.view.imageScale.toFixed(2)}″/px · failed`;
  };
  img.src = url;
}

function applyActualDimensions(naturalWidth, naturalHeight) {
  // Match SVG viewBox to actual PNG dimensions and rescale imageScale if Helioviewer rounds sizes.
  const scaleFactorX = state.view.width / naturalWidth;
  state.actualView = {
    x0: state.view.x0,
    y0: state.view.y0,
    width: naturalWidth,
    height: naturalHeight,
    imageScale: state.view.imageScale * scaleFactorX,
  };
  $("overlay-svg").setAttribute("viewBox", `0 0 ${naturalWidth} ${naturalHeight}`);
  $("meta-scale").textContent = `${state.actualView.imageScale.toFixed(2)}″/px · ${naturalWidth}×${naturalHeight}`;
  renderOverlay();
}

async function maybeCheckClosestImage() {
  if (!state.manifest?.helioviewer_check_closest_image || !state.selectedSlotIso) return;
  try {
    const url = `${HV_API_BASE}/getClosestImage/?date=${encodeURIComponent(state.selectedSlotIso)}&sourceId=${state.layerSourceId}`;
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    const matchedIso = `${String(data.date).replace(" ", "T")}Z`;
    const dtMin = (Date.parse(matchedIso) - Date.parse(state.selectedSlotIso)) / 60000;
    const warn = Math.abs(dtMin) > 5 ? " ⚠" : "";
    $("meta-closest").textContent = `Δt = ${dtMin >= 0 ? "+" : ""}${dtMin.toFixed(1)} min (${matchedIso})${warn}`;
  } catch {
    $("meta-closest").textContent = "Nearest HMI image (CORS unavailable)";
  }
}

// Helioviewer normalises every HMI frame to a 1 AU observer (scale = cdelt * dsun / AU_M).
// SSC x_arcsec/y_arcsec are observed from SDO (~Earth distance), so multiply by dsun/AU.
function earthSunDistanceAu(isoUtc) {
  const ms = Date.parse(isoUtc);
  if (!Number.isFinite(ms)) return 1;
  const jd = ms / 86400000 + 2440587.5;
  const n = jd - 2451545.0;
  const g = ((357.529 + 0.98560028 * n) * Math.PI) / 180;
  return 1.00014 - 0.01671 * Math.cos(g) - 0.00014 * Math.cos(2 * g);
}

function sscToHv(x_arcsec, y_arcsec, isoUtc) {
  const f = earthSunDistanceAu(isoUtc);
  return { x: x_arcsec * f, y: y_arcsec * f };
}

// Exact Helioprojective -> SVG mapping (flip Y: +y_arcsec is North/UP, SVG +y is DOWN)
function arcsecToSvg(x_arcsec, y_arcsec, view) {
  return {
    x: view.width / 2 + (x_arcsec - view.x0) / view.imageScale,
    y: view.height / 2 - (y_arcsec - view.y0) / view.imageScale,
  };
}

function renderOverlay() {
  const svg = $("overlay-svg");
  const view = state.actualView;
  const W = view.width;
  const H = view.height;
  const parts = [];

  if (state.schematicDisk) {
    const c = arcsecToSvg(0, 0, view);
    const rPx = SOLAR_DISK_RADIUS_ARCSEC_REF / view.imageScale;
    const rMu03 = rPx * Math.sqrt(1 - 0.09); // approximate mu = 0.3 limb ring
    parts.push(`<defs><radialGradient id="ssc-schematic-fill" cx="46%" cy="42%" r="62%"><stop offset="0%" stop-color="#6b5530"/><stop offset="68%" stop-color="#3f3422"/><stop offset="100%" stop-color="#29231a"/></radialGradient></defs>`);
    parts.push(`<circle class="ov-schem-disk" cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${rPx.toFixed(1)}" fill="url(#ssc-schematic-fill)" stroke="#f4bd58" stroke-width="2.5" />`);
    parts.push(`<circle class="ov-schem-ring" cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${rMu03.toFixed(1)}" />`);
    parts.push(`<line class="ov-schem-axis" x1="${(c.x - rPx).toFixed(1)}" y1="${c.y.toFixed(1)}" x2="${(c.x + rPx).toFixed(1)}" y2="${c.y.toFixed(1)}" />`);
    parts.push(`<line class="ov-schem-axis" x1="${c.x.toFixed(1)}" y1="${(c.y - rPx).toFixed(1)}" x2="${c.x.toFixed(1)}" y2="${(c.y + rPx).toFixed(1)}" />`);
    parts.push(`<text class="ov-schem-card" x="${c.x.toFixed(1)}" y="${(c.y - rPx - 14).toFixed(1)}">N</text>`);
    parts.push(`<text class="ov-schem-card" x="${c.x.toFixed(1)}" y="${(c.y + rPx + 16).toFixed(1)}">S</text>`);
    parts.push(`<text class="ov-schem-card" x="${(c.x - rPx - 16).toFixed(1)}" y="${c.y.toFixed(1)}">E</text>`);
    parts.push(`<text class="ov-schem-card" x="${(c.x + rPx + 16).toFixed(1)}" y="${c.y.toFixed(1)}">W</text>`);
    parts.push(`<text class="ov-schem-note" x="${c.x.toFixed(1)}" y="${(H - 18).toFixed(1)}">Schematic solar disc · No Helioviewer HMI image before 2010-12-06 06:53 UTC</text>`);
  }

  if (state.overlay.reticle && !state.schematicDisk) {
    const c = arcsecToSvg(0, 0, view);
    const rPx = SOLAR_DISK_RADIUS_ARCSEC_REF / view.imageScale;
    parts.push(`<circle class="ov-reticle ov-reticle-limb" cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${rPx.toFixed(1)}" />`);
    parts.push(`<line class="ov-reticle" x1="${(c.x - rPx).toFixed(1)}" y1="${c.y.toFixed(1)}" x2="${(c.x + rPx).toFixed(1)}" y2="${c.y.toFixed(1)}" />`);
    parts.push(`<line class="ov-reticle" x1="${c.x.toFixed(1)}" y1="${(c.y - rPx).toFixed(1)}" x2="${c.x.toFixed(1)}" y2="${(c.y + rPx).toFixed(1)}" />`);
  }

  // Only draw regions that have finite coordinates (quiet patches have NULL geometry).
  const drawable = state.slotRows.filter((r) => num(r.x_arcsec) !== null && num(r.y_arcsec) !== null);
  if (state.schematicDisk && !drawable.length) {
    const c = arcsecToSvg(0, 0, view);
    const slotMeta = state.slotByIso.get(state.selectedSlotIso);
    const msg = slotMeta && isUnmeasuredSlotStatus(slotMeta.status)
      ? `${slotMeta.status}${slotMeta.reason ? ` · ${slotMeta.reason}` : ""}`
      : "No detected spots at this slot";
    parts.push(`<text class="ov-schem-status" x="${c.x.toFixed(1)}" y="${c.y.toFixed(1)}">${escapeHtml(msg)}</text>`);
  }
  const pinRadius = Math.max(4.5, Math.min(7, W / 140));
  const labelFontSize = Math.max(12, Math.round(W / 54));

  for (const r of drawable) {
    const key = regionKey(r);
    const isSelected = state.selectedRegionKey === key;
    const isLimb = hasFlag(r.quality_flags, "near_limb");
    const hv = sscToHv(num(r.x_arcsec), num(r.y_arcsec), state.selectedSlotIso);
    const pt = arcsecToSvg(hv.x, hv.y, view);

    // Skip if wildly outside current viewport
    if (pt.x < -80 || pt.x > W + 80 || pt.y < -80 || pt.y > H + 80) continue;

    const cls = ["ov-group", isLimb ? "is-limb" : "", isSelected ? "is-selected" : ""].filter(Boolean).join(" ");
    parts.push(`<g class="${cls}" data-key="${escapeHtml(key)}" tabindex="0" role="button" aria-label="NOAA ${r.noaa}, HARP ${r.harpnum}, ${fmt(r.area_msh)} MSH">`);

    if (
      state.overlay.boxes
      && num(r.x_arcsec_min) !== null
      && num(r.x_arcsec_max) !== null
      && num(r.y_arcsec_min) !== null
      && num(r.y_arcsec_max) !== null
    ) {
      const hvTl = sscToHv(num(r.x_arcsec_min), num(r.y_arcsec_max), state.selectedSlotIso);
      const hvBr = sscToHv(num(r.x_arcsec_max), num(r.y_arcsec_min), state.selectedSlotIso);
      const tl = arcsecToSvg(hvTl.x, hvTl.y, view);
      const br = arcsecToSvg(hvBr.x, hvBr.y, view);
      const bx = Math.min(tl.x, br.x);
      const by = Math.min(tl.y, br.y);
      const bw = Math.max(10, Math.abs(br.x - tl.x));
      const bh = Math.max(10, Math.abs(br.y - tl.y));
      const adjX = Math.abs(br.x - tl.x) < 10 ? pt.x - 5 : bx;
      const adjY = Math.abs(br.y - tl.y) < 10 ? pt.y - 5 : by;
      parts.push(`<rect class="ov-box" x="${adjX.toFixed(1)}" y="${adjY.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" />`);
    }

    if (state.overlay.pins) {
      parts.push(`<circle class="ov-pin-ring" cx="${pt.x.toFixed(1)}" cy="${pt.y.toFixed(1)}" r="${(pinRadius + 1.2).toFixed(1)}" />`);
      parts.push(`<circle class="ov-pin" cx="${pt.x.toFixed(1)}" cy="${pt.y.toFixed(1)}" r="${pinRadius.toFixed(1)}" />`);
    }

    if (state.overlay.labels) {
      const text = `AR ${r.noaa}`;
      const padX = 5;
      const textW = text.length * (labelFontSize * 0.61) + padX * 2;
      const textH = labelFontSize + 6;
      const placeLeft = pt.x + pinRadius + 6 + textW > W - 8;
      const lx = placeLeft ? pt.x - pinRadius - 6 - textW : pt.x + pinRadius + 6;
      const ly = Math.max(6, Math.min(H - textH - 6, pt.y - textH / 2));
      parts.push(`<rect class="ov-label-bg" x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" width="${textW.toFixed(1)}" height="${textH.toFixed(1)}" />`);
      parts.push(`<text class="ov-label" x="${(lx + padX).toFixed(1)}" y="${(ly + textH - 5).toFixed(1)}" style="font-size:${labelFontSize}px">${escapeHtml(text)}</text>`);
    }

    parts.push(`</g>`);
  }

  svg.innerHTML = parts.join("");

  const byKey = new Map(drawable.map((r) => [regionKey(r), r]));
  svg.querySelectorAll(".ov-group").forEach((el) => {
    const r = byKey.get(el.dataset.key);
    if (!r) return;
    el.addEventListener("mouseenter", (ev) => showTooltip(r, ev));
    el.addEventListener("mousemove", (ev) => positionTooltip(ev));
    el.addEventListener("mouseleave", hideTooltip);
    el.addEventListener("focus", (ev) => showTooltip(r, ev));
    el.addEventListener("blur", hideTooltip);
    el.addEventListener("click", () => selectRegion(r));
    el.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        selectRegion(r);
      }
    });
  });
}

function showTooltip(r, ev) {
  const tt = $("hv-tooltip");
  const unsplitNote = num(r.unsplit_spots) > 0
    ? `<div class="tt-note">⚠ ${r.unsplit_spots} of ${r.spots} spot(s) are <code>unsplit</code>; umbral absence is not physically proven.</div>`
    : "";
  tt.innerHTML = `
    <div class="tt-head">NOAA ${escapeHtml(r.noaa)} · HARP ${escapeHtml(r.harpnum)}</div>
    <div class="tt-grid">
      <span class="tt-k">UTC</span><span class="tt-v">${escapeHtml(fmtShortUtc(r.time_iso))}</span>
      <span class="tt-k">Spots / Umbrae</span><span class="tt-v">${fmtInt(r.spots)} / ${fmtInt(r.umbrae)}</span>
      <span class="tt-k">Area</span><span class="tt-v">${fmt(r.area_msh, 1)} MSH</span>
      <span class="tt-k">Lat / Lon (circ.)</span><span class="tt-v">${fmt(r.lat_deg, 1)}° / ${fmt(r.lon_deg, 1)}°</span>
      <span class="tt-k">Unsigned Φ*</span><span class="tt-v">${fmtSci(r.unsigned_flux_mx)} Mx</span>
      <span class="tt-k">Signed Φ*</span><span class="tt-v">${fmtSci(r.signed_flux_mx)} Mx</span>
      <span class="tt-k">μ<sub>aw</sub></span><span class="tt-v">${fmt(r.mu_aw, 2)}</span>
      <span class="tt-k">Flags</span><span class="tt-v">${escapeHtml(r.quality_flags || "ok")}</span>
    </div>
    ${unsplitNote}
    <div class="tt-note" style="color:#9cb2c5;border-top-color:rgba(255,255,255,.1)">*Magnetic flux is experimental. Box = centroid spread.</div>
  `;
  tt.hidden = false;
  positionTooltip(ev);
}

function positionTooltip(ev) {
  const tt = $("hv-tooltip");
  if (tt.hidden) return;
  const wrap = $("stage-wrap").getBoundingClientRect();
  const clientX = ev.clientX || (ev.target ? ev.target.getBoundingClientRect().right : wrap.left + 20);
  const clientY = ev.clientY || (ev.target ? ev.target.getBoundingClientRect().top : wrap.top + 20);
  const x = clientX - wrap.left + 14;
  const y = clientY - wrap.top + 14;
  const ttRect = tt.getBoundingClientRect();
  const maxX = Math.max(8, wrap.width - ttRect.width - 8);
  const maxY = Math.max(8, wrap.height - ttRect.height - 8);
  tt.style.left = `${Math.max(8, Math.min(x, maxX))}px`;
  tt.style.top = `${Math.max(8, Math.min(y, maxY))}px`;
}

function hideTooltip() {
  $("hv-tooltip").hidden = true;
}

async function discoverRegionColumns() {
  let cols = [];
  try {
    const rows = await runQuery(`DESCRIBE SELECT * FROM 'regions_enriched.parquet'`);
    cols = rows.map((r) => ({ name: String(r.column_name), type: String(r.column_type || "") }));
  } catch (err) {
    console.warn("Active-region schema discovery failed; falling back to default column list.", err);
  }
  if (!cols.length) {
    cols = REGION_COL_CATEGORIES.flatMap(([, list]) => list).map((name) => ({ name, type: "" }));
  }
  state.regionColumns = cols;

  const available = new Set(cols.map((c) => c.name));
  let saved = null;
  try {
    saved = JSON.parse(localStorage.getItem(REGION_COLS_STORAGE_KEY) || "null");
  } catch { /* ignore corrupt storage */ }
  const initial = Array.isArray(saved) ? saved : DEFAULT_REGION_COLS;
  state.selectedRegionCols = new Set(initial.filter((c) => available.has(c)));
  if (available.has("noaa")) state.selectedRegionCols.add("noaa");
  renderRegionFeatureSelector();
}

function regionColumnGroups() {
  const available = new Map(state.regionColumns.map((c) => [c.name, c]));
  const seen = new Set();
  const groups = [];
  for (const [title, list] of REGION_COL_CATEGORIES) {
    const cols = list.filter((c) => available.has(c));
    cols.forEach((c) => seen.add(c));
    if (cols.length) groups.push({ title, cols });
  }
  const other = state.regionColumns.map((c) => c.name).filter((c) => !seen.has(c));
  if (other.length) groups.push({ title: "Other", cols: other });
  return groups;
}

function orderedSelectedRegionCols() {
  const groups = regionColumnGroups();
  if (!groups.length) return DEFAULT_REGION_COLS.filter((c) => state.selectedRegionCols.has(c));
  return groups.flatMap((g) => g.cols).filter((c) => state.selectedRegionCols.has(c));
}

function regionColType(col) {
  return state.regionColumns.find((c) => c.name === col)?.type || "";
}

function isNumericRegionCol(col) {
  const t = regionColType(col).toUpperCase();
  if (t) return /INT|DOUBLE|FLOAT|DECIMAL|REAL|NUMERIC/.test(t);
  return col !== "time" && col !== "quality_flags";
}

function isExperimentalRegionCol(col) {
  return col.endsWith("_mx") || col === "flux_imbalance" || col === "mean_field_g";
}

function renderRegionFeatureSelector() {
  const host = $("region-feature-groups");
  const groups = regionColumnGroups();
  if (!groups.length) {
    host.innerHTML = `<p class="feature-empty">No active-region columns available.</p>`;
    $("region-feature-count").textContent = "-";
    return;
  }
  host.innerHTML = groups
    .map((g, i) => {
      const chips = g.cols
        .map((c) => {
          const on = state.selectedRegionCols.has(c);
          const locked = c === "noaa";
          const unit = spotColUnit(c);
          const type = regionColType(c);
          return `<label class="feature-chip${on ? " is-on" : ""}${locked ? " is-locked" : ""}" data-col="${escapeHtml(c)}" title="${escapeHtml(c)}${type ? ` · ${escapeHtml(type)}` : ""}${locked ? " · always shown" : ""}">
            <input type="checkbox" value="${escapeHtml(c)}"${on ? " checked" : ""}${locked ? " disabled" : ""} />
            <span class="mono">${escapeHtml(c)}</span>${unit ? `<span class="unit">${escapeHtml(unit)}</span>` : ""}
          </label>`;
        })
        .join("");
      return `<details class="feature-group" data-group="${escapeHtml(g.title)}"${i < SPOT_COL_OPEN_GROUPS ? " open" : ""}>
        <summary>
          <span class="feature-group-title">${escapeHtml(g.title)}</span>
          <span class="feature-group-count mono"></span>
          <button type="button" class="feature-group-toggle" data-action="toggle-region-group">All</button>
        </summary>
        <div class="feature-chips">${chips}</div>
      </details>`;
    })
    .join("");
  updateRegionFeatureCounts();
  applyRegionFeatureSearch();
}

function updateRegionFeatureCounts() {
  const host = $("region-feature-groups");
  host.querySelectorAll(".feature-chip").forEach((chip) => {
    const on = state.selectedRegionCols.has(chip.dataset.col);
    chip.classList.toggle("is-on", on);
    const input = chip.querySelector("input");
    if (input) input.checked = on;
  });
  host.querySelectorAll(".feature-group").forEach((grp) => {
    const cols = [...grp.querySelectorAll(".feature-chip")].map((c) => c.dataset.col);
    const n = cols.filter((c) => state.selectedRegionCols.has(c)).length;
    grp.querySelector(".feature-group-count").textContent = `${n}/${cols.length}`;
    const allOn = cols.filter((c) => c !== "noaa").every((c) => state.selectedRegionCols.has(c));
    grp.querySelector(".feature-group-toggle").textContent = allOn ? "None" : "All";
  });
  $("region-feature-count").textContent = `${state.selectedRegionCols.size}/${state.regionColumns.length}`;
}

function applyRegionFeatureSearch() {
  const q = ($("region-feature-search").value || "").trim().toLowerCase();
  $("region-feature-groups").querySelectorAll(".feature-group").forEach((grp) => {
    let visible = 0;
    grp.querySelectorAll(".feature-chip").forEach((chip) => {
      const match = !q || chip.dataset.col.toLowerCase().includes(q) || grp.dataset.group.toLowerCase().includes(q);
      chip.hidden = !match;
      if (match) visible++;
    });
    grp.hidden = visible === 0;
    if (q && visible) grp.open = true;
  });
}

function setSelectedRegionCols(cols) {
  const available = new Set(state.regionColumns.map((c) => c.name));
  state.selectedRegionCols = new Set(cols.filter((c) => available.has(c)));
  if (available.has("noaa")) state.selectedRegionCols.add("noaa");
  onRegionColsChanged();
}

function onRegionColsChanged() {
  try {
    localStorage.setItem(REGION_COLS_STORAGE_KEY, JSON.stringify(orderedSelectedRegionCols()));
  } catch { /* storage may be unavailable */ }
  updateRegionFeatureCounts();
  renderTable();
}

function regionHeaderLabel(col) {
  if (col === "time") return "UTC";
  if (col === "noaa") return "NOAA";
  if (col === "harpnum") return "HARP";
  if (col === "mu_aw") return `<span class="no-upper">μ<sub>aw</sub></span>`;
  if (col === "quality_flags") return "Flags";
  return escapeHtml(col);
}

function renderRegionTableHead() {
  const cols = orderedSelectedRegionCols();
  $("regions-thead").innerHTML = `<tr>${cols
    .map((c) => {
      const unit = spotColUnit(c);
      const exp = isExperimentalRegionCol(c);
      const sortable = SORTABLE_COLS.has(c);
      const sortCls = sortable && state.sort.col === c
        ? (state.sort.dir === "asc" ? " sort-asc" : " sort-desc")
        : "";
      const cls = [
        c === "time" ? "col-time" : "",
        isNumericRegionCol(c) && c !== "noaa" && c !== "harpnum" ? "num" : "",
      ].filter(Boolean).join(" ") + sortCls;
      const sortAttr = sortable ? ` data-sort="${escapeHtml(c)}"` : "";
      const useRawLabel = c === "time" || c === "noaa" || c === "harpnum" || c === "mu_aw" || c === "quality_flags";
      const labelHtml = useRawLabel ? `${regionHeaderLabel(c)}${exp ? "*" : ""}` : `<span class="no-upper mono">${regionHeaderLabel(c)}${exp ? "*" : ""}</span>`;
      return `<th class="${cls.trim()}"${sortAttr} title="${escapeHtml(regionColType(c) || c)}${exp ? " · experimental magnetic quantity" : ""}">${labelHtml}${unit && c !== "time" ? `<span class="col-unit">${escapeHtml(unit)}</span>` : ""}</th>`;
    })
    .join("")}</tr>`;
}

function fmtRegionCell(col, r) {
  if (col === "time") return escapeHtml(r.time_iso.slice(0, 16).replace("T", " "));
  if (col === "noaa") return `<strong>${escapeHtml(r.noaa)}</strong>`;
  if (col === "harpnum") return escapeHtml(r.harpnum);
  if (col === "quality_flags") return renderFlagChips(r.quality_flags);
  const v = r[col];
  if (v === null || v === undefined) return `<span class="null-val">-</span>`;
  if (REGION_INT_COLS.has(col)) return fmtInt(v);
  if (col.endsWith("_mx") || col === "area_km2") return fmtSci(v);
  if (col === "area_msh") return fmt(v, 1);
  if (col === "mu_aw") return fmt(v, 2);
  if (col === "lat_deg" || col === "lon_deg" || col === "lcm_deg" || col === "mean_field_g" || col.endsWith("_arcsec") || col.endsWith("_min") || col.endsWith("_max")) {
    return fmt(v, 1);
  }
  const n = num(v);
  if (n === null) return `<span class="null-val">-</span>`;
  return fmtSpotNumber(n);
}

function renderTable() {
  const tbody = $("regions-tbody");
  const rows = state.tableRows;
  const cols = orderedSelectedRegionCols();
  renderRegionTableHead();

  if (!rows.length) {
    const f = getFilterState();
    const slotMeta = f.scope === "slot" ? state.slotByIso.get(state.selectedSlotIso) : null;
    const span = Math.max(1, cols.length);
    if (slotMeta && isUnmeasuredSlotStatus(slotMeta.status)) {
      const detail = slotMeta.reason ? ` (${slotMeta.reason})` : "";
      tbody.innerHTML = `<tr><td colspan="${span}" class="table-empty">Slot status: <code>${escapeHtml(slotMeta.status)}</code>${escapeHtml(detail)}. Missing or failed slots are never shown as zero measurements.</td></tr>`;
    } else {
      tbody.innerHTML = `<tr><td colspan="${span}" class="table-empty">No regions match the current filters.</td></tr>`;
    }
    return;
  }

  const byKey = new Map();
  tbody.innerHTML = rows
    .map((r) => {
      const k = regionKey(r);
      byKey.set(k, r);
      const selected = state.selectedRegionKey === k ? "is-selected" : "";
      const cells = cols
        .map((c) => {
          const cls = [
            c === "time" ? "mono col-time" : "",
            c === "noaa" || c === "harpnum" ? "mono" : "",
            isNumericRegionCol(c) && c !== "noaa" && c !== "harpnum" ? "num" : "",
          ].filter(Boolean).join(" ");
          return `<td${cls ? ` class="${cls}"` : ""}>${fmtRegionCell(c, r)}</td>`;
        })
        .join("");
      return `<tr class="${selected}" data-key="${escapeHtml(k)}" title="HARP ${escapeHtml(r.harpnum)} · ${fmtInt(r.umbrae)} umbrae">${cells}</tr>`;
    })
    .join("");

  tbody.querySelectorAll("tr[data-key]").forEach((tr) => {
    tr.addEventListener("click", () => {
      const r = byKey.get(tr.dataset.key);
      if (r) selectRegion(r);
    });
  });
}

function computeCutoutView(r) {
  if (!r) return null;
  const xMin = num(r.x_arcsec_min);
  const xMax = num(r.x_arcsec_max);
  const yMin = num(r.y_arcsec_min);
  const yMax = num(r.y_arcsec_max);
  const cxFallback = num(r.x_arcsec);
  const cyFallback = num(r.y_arcsec);

  const rawCx = xMin !== null && xMax !== null ? (xMin + xMax) / 2 : cxFallback;
  const rawCy = yMin !== null && yMax !== null ? (yMin + yMax) / 2 : cyFallback;
  if (rawCx === null || rawCy === null) return null;

  const f = earthSunDistanceAu(r.time_iso);
  const cx = rawCx * f;
  const cy = rawCy * f;
  const spanW = xMin !== null && xMax !== null ? Math.abs(xMax - xMin) * f : 0;
  const spanH = yMin !== null && yMax !== null ? Math.abs(yMax - yMin) * f : 0;
  const extent = Math.max(spanW, spanH) + 150;
  const rawScale = extent / (CUTOUT_SIZE * 0.8);
  const imageScale = Math.round(Math.max(0.5, Math.min(2.0, rawScale)) * 100) / 100;

  // Shift center slightly south so solar content sits higher, clear of Helioviewer's bottom watermark bar.
  const y0 = cy - 0.06 * CUTOUT_SIZE * imageScale;
  return { x0: cx, y0, width: CUTOUT_SIZE, height: CUTOUT_SIZE, imageScale };
}

function loadCutouts(r) {
  const titleEl = $("cutouts-title");
  const subEl = $("cutouts-subtitle");
  const contSvg = $("cutout-cont-svg");
  const magSvg = $("cutout-mag-svg");

  const view = computeCutoutView(r);
  if (!r || !view) {
    state.cutoutView = null;
    state.cutoutActual = { cont: null, mag: null };
    state.cutoutRequestKey = null;
    titleEl.textContent = "No region selected";
    subEl.textContent = "No active region with spots at this date";
    for (const label of ["cont", "mag"]) {
      const img = $(`cutout-${label}-img`);
      const msg = $(`cutout-${label}-msg`);
      const meta = $(`cutout-${label}-meta`);
      img.removeAttribute("src");
      img.dataset.url = "";
      img.dataset.loaded = "false";
      msg.textContent = "No drawable active region at this slot";
      msg.hidden = false;
      meta.textContent = "-";
    }
    contSvg.innerHTML = "";
    magSvg.innerHTML = "";
    return;
  }

  const key = regionKey(r);
  state.cutoutRequestKey = key;
  state.cutoutView = view;
  titleEl.textContent = `NOAA ${r.noaa}`;
  subEl.textContent = `HARP ${r.harpnum} · ${fmtShortUtc(r.time_iso)}`;

  const contLabel = $("cutout-cont-label");
  const magLabel = $("cutout-mag-label");
  const spotsSub = $("spots-subtitle");

  if (isBeforeHelioviewerHmi(r.time_iso)) {
    state.cutoutActual = { cont: null, mag: null };
    if (contLabel) contLabel.textContent = "Continuum (unavailable before 2010-12-06)";
    if (magLabel) magLabel.textContent = "Magnetogram (unavailable before 2010-12-06)";
    if (spotsSub) spotsSub.textContent = "Individual sunspots of the selected region (imagery unavailable before 2010-12-06)";
    for (const domKey of ["cont", "mag"]) {
      const img = $(`cutout-${domKey}-img`);
      const svg = $(`cutout-${domKey}-svg`);
      const msg = $(`cutout-${domKey}-msg`);
      const meta = $(`cutout-${domKey}-meta`);
      img.removeAttribute("src");
      img.dataset.url = "";
      img.dataset.loaded = "false";
      svg.innerHTML = "";
      msg.textContent = "No Helioviewer HMI imagery before 2010-12-06 06:53 UTC.";
      msg.hidden = false;
      meta.textContent = "unavailable (pre-2010-12-06)";
    }
    return;
  }

  if (contLabel) contLabel.innerHTML = `Continuum · numbers are <span class="mono">spot_id</span>`;
  if (magLabel) magLabel.textContent = "Magnetogram · hover a spot to locate it";
  if (spotsSub) spotsSub.textContent = "Individual sunspots of the selected region · hover a row to find it on the cutouts";

  const targets = [
    ["cont", "cont", 18],
    ["mag", "mag", 19],
  ];
  for (const [slotKey, domKey, sourceId] of targets) {
    const img = $(`cutout-${domKey}-img`);
    const svg = $(`cutout-${domKey}-svg`);
    const msg = $(`cutout-${domKey}-msg`);
    const meta = $(`cutout-${domKey}-meta`);
    const url = buildHelioviewerUrl(r.time_iso, sourceId, view);

    // Avoid duplicate requests when the exact cutout URL is already loaded/in flight.
    if (img.dataset.url === url && img.getAttribute("src")) {
      renderCutoutSpotLabels();
      continue;
    }

    state.cutoutActual[slotKey] = null;
    svg.innerHTML = "";
    img.dataset.url = url;
    img.dataset.loaded = "false";
    msg.textContent = "Loading…";
    msg.hidden = false;
    meta.textContent = `${view.imageScale.toFixed(2)}″/px · loading…`;

    img.onload = () => {
      if (img.dataset.url !== url) return;
      const w = img.naturalWidth || view.width;
      const h = img.naturalHeight || view.height;
      const actualScale = view.imageScale * (view.width / w);
      state.cutoutActual[slotKey] = {
        ...view,
        width: w,
        height: h,
        imageScale: actualScale,
      };
      svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
      img.dataset.loaded = "true";
      msg.hidden = true;
      meta.textContent = `${actualScale.toFixed(2)}″/px · centre (${Math.round(view.x0)}, ${Math.round(view.y0)})`;
      renderCutoutSpotLabels();
    };
    img.onerror = () => {
      if (img.dataset.url !== url) return;
      state.cutoutActual[slotKey] = null;
      img.dataset.loaded = "false";
      msg.textContent = "Helioviewer cutout could not be fetched.";
      msg.hidden = false;
      meta.textContent = `${view.imageScale.toFixed(2)}″/px · failed`;
    };
    img.src = url;
  }
}

function setSpotPinHot(spotId, hot) {
  const idStr = String(spotId);
  for (const svgId of ["cutout-cont-svg", "cutout-mag-svg"]) {
    const svg = $(svgId);
    if (!svg) continue;
    const pin = svg.querySelector(`g.spot-pin[data-spot-id="${CSS.escape(idStr)}"]`);
    if (pin) pin.classList.toggle("is-hot", hot);
  }
}

function setSpotRowHot(spotId, hot) {
  const tbody = $("spots-tbody");
  if (!tbody) return;
  const tr = tbody.querySelector(`tr[data-spot-id="${CSS.escape(String(spotId))}"]`);
  if (tr) tr.classList.toggle("is-hot", hot);
}

function renderCutoutSpotLabels() {
  const contSvg = $("cutout-cont-svg");
  const magSvg = $("cutout-mag-svg");
  if (!contSvg || !magSvg) return;
  contSvg.innerHTML = "";
  magSvg.innerHTML = "";

  if (!state.spotRows || !state.spotRows.length) return;
  const iso = state.selectedRegion ? state.selectedRegion.time_iso : state.selectedSlotIso;
  const ns = "http://www.w3.org/2000/svg";

  const drawable = state.spotRows
    .map((sp) => {
      const sx = num(sp.x_arcsec);
      const sy = num(sp.y_arcsec);
      if (sx === null || sy === null) return null;
      return {
        sp,
        hv: sscToHv(sx, sy, iso),
        areaVal: num(sp.area_msh),
      };
    })
    .filter(Boolean)
    .sort((a, b) => (b.areaVal ?? -Infinity) - (a.areaVal ?? -Infinity) || Number(a.sp.spot_id) - Number(b.sp.spot_id));

  if (!drawable.length) return;

  const wirePinHover = (g, spotId) => {
    g.addEventListener("mouseenter", () => {
      setSpotPinHot(spotId, true);
      setSpotRowHot(spotId, true);
    });
    g.addEventListener("mouseleave", () => {
      setSpotPinHot(spotId, false);
      setSpotRowHot(spotId, false);
    });
  };

  const makeTitle = (sp, areaVal) => {
    const title = document.createElementNS(ns, "title");
    const areaText = areaVal !== null ? `${fmt(areaVal, 2)} MSH` : "area NULL";
    const muVal = num(sp.mu);
    const muText = muVal !== null ? fmt(muVal, 3) : "NULL";
    title.textContent = `spot ${sp.spot_id} · ${areaText} · μ ${muText}`;
    return title;
  };

  // Continuum: leader lines from centroid outward to spot_id labels (no visible circles)
  const contView = state.cutoutActual.cont;
  if (contView) {
    const W = contView.width;
    const H = contView.height;
    const projected = drawable.map((item) => ({
      ...item,
      p: arcsecToSvg(item.hv.x, item.hv.y, contView),
    }));

    const cx = projected.reduce((acc, it) => acc + it.p.x, 0) / projected.length;
    const cy = projected.reduce((acc, it) => acc + it.p.y, 0) / projected.length;
    const placedBoxes = [];

    const boxesOverlap = (a, b) => !(a.x1 < b.x0 || a.x0 > b.x1 || a.y1 < b.y0 || a.y0 > b.y1);
    const frag = document.createDocumentFragment();

    for (const { sp, p, areaVal } of projected) {
      const spotId = sp.spot_id;
      const label = String(spotId);
      const boxW = 8 * label.length + 4;
      const boxH = 14;

      let vx = p.x - cx;
      let vy = p.y - cy;
      const dist = Math.hypot(vx, vy);
      const baseDx = dist < 4 ? 0.7071 : vx / dist;
      const baseDy = dist < 4 ? -0.7071 : vy / dist;
      const baseLen = 22 + Math.min(12, Math.sqrt(areaVal && areaVal > 0 ? areaVal : 0));

      let chosen = null;
      for (let attempt = 0; attempt <= 4; attempt += 1) {
        const ang = (attempt * 20 * Math.PI) / 180;
        const cosA = Math.cos(ang);
        const sinA = Math.sin(ang);
        const dx = baseDx * cosA - baseDy * sinA;
        const dy = baseDx * sinA + baseDy * cosA;
        const len = baseLen + attempt * 10;

        const qx = Math.max(10, Math.min(W - 10, p.x + dx * len));
        const qy = Math.max(12, Math.min(H - 40, p.y + dy * len));
        const alignRight = dx >= 0;
        const tx = Math.max(6, Math.min(W - 6, qx + dx * 3));
        const ty = Math.max(10, Math.min(H - 38, qy + dy * 3));
        const box = {
          x0: alignRight ? tx : tx - boxW,
          x1: alignRight ? tx + boxW : tx,
          y0: ty - boxH / 2,
          y1: ty + boxH / 2,
        };
        chosen = { qx, qy, tx, ty, alignRight, box };
        if (!placedBoxes.some((b) => boxesOverlap(box, b))) break;
      }
      placedBoxes.push(chosen.box);

      const g = document.createElementNS(ns, "g");
      g.setAttribute("class", "spot-pin");
      g.dataset.spotId = label;

      const halo = document.createElementNS(ns, "line");
      halo.setAttribute("class", "leader-halo");
      halo.setAttribute("x1", p.x.toFixed(1));
      halo.setAttribute("y1", p.y.toFixed(1));
      halo.setAttribute("x2", chosen.qx.toFixed(1));
      halo.setAttribute("y2", chosen.qy.toFixed(1));
      g.appendChild(halo);

      const leader = document.createElementNS(ns, "line");
      leader.setAttribute("class", "leader");
      leader.setAttribute("x1", p.x.toFixed(1));
      leader.setAttribute("y1", p.y.toFixed(1));
      leader.setAttribute("x2", chosen.qx.toFixed(1));
      leader.setAttribute("y2", chosen.qy.toFixed(1));
      g.appendChild(leader);

      const text = document.createElementNS(ns, "text");
      text.setAttribute("x", chosen.tx.toFixed(1));
      text.setAttribute("y", chosen.ty.toFixed(1));
      text.setAttribute("text-anchor", chosen.alignRight ? "start" : "end");
      text.setAttribute("dominant-baseline", "middle");
      text.textContent = label;
      g.appendChild(text);

      const hit = document.createElementNS(ns, "circle");
      hit.setAttribute("class", "hit");
      hit.setAttribute("cx", p.x.toFixed(1));
      hit.setAttribute("cy", p.y.toFixed(1));
      hit.setAttribute("r", "8");
      g.appendChild(hit);

      g.appendChild(makeTitle(sp, areaVal));
      wirePinHover(g, spotId);
      frag.appendChild(g);
    }
    contSvg.appendChild(frag);
  }

  // Magnetogram: no persistent markers (keeps polarity readable); red crosshair on hover only.
  const magView = state.cutoutActual.mag;
  if (magView) {
    const frag = document.createDocumentFragment();
    for (const { sp, hv, areaVal } of drawable) {
      const p = arcsecToSvg(hv.x, hv.y, magView);
      const spotId = sp.spot_id;
      const g = document.createElementNS(ns, "g");
      g.setAttribute("class", "spot-pin spot-pin-mag");
      g.dataset.spotId = String(spotId);

      const hLine = document.createElementNS(ns, "line");
      hLine.setAttribute("x1", (p.x - 5).toFixed(1));
      hLine.setAttribute("y1", p.y.toFixed(1));
      hLine.setAttribute("x2", (p.x + 5).toFixed(1));
      hLine.setAttribute("y2", p.y.toFixed(1));
      g.appendChild(hLine);

      const vLine = document.createElementNS(ns, "line");
      vLine.setAttribute("x1", p.x.toFixed(1));
      vLine.setAttribute("y1", (p.y - 5).toFixed(1));
      vLine.setAttribute("x2", p.x.toFixed(1));
      vLine.setAttribute("y2", (p.y + 5).toFixed(1));
      g.appendChild(vLine);

      g.appendChild(makeTitle(sp, areaVal));
      wirePinHover(g, spotId);
      frag.appendChild(g);
    }
    magSvg.appendChild(frag);
  }
}

async function autoSelectLargest() {
  const candidates = state.slotRows.filter(
    (r) => num(r.x_arcsec) !== null && num(r.y_arcsec) !== null
  );
  if (!candidates.length) {
    state.selectedRegionKey = null;
    state.selectedRegion = null;
    state.spotRows = [];
    loadCutouts(null);
    $("region-facts").innerHTML = "";
    $("detail-grid").innerHTML = "";
    $("spots-count").textContent = "";
    $("btn-export-spots").disabled = true;
    setSpotTableMessage("No region with spots at this date.");
    $("drilldown-note").textContent = "No drawable active region at this slot.";
    renderTable();
    renderOverlay();
    return;
  }

  let best = candidates[0];
  let bestArea = num(best.area_msh) ?? -Infinity;
  for (let i = 1; i < candidates.length; i += 1) {
    const a = num(candidates[i].area_msh) ?? -Infinity;
    if (a > bestArea) {
      best = candidates[i];
      bestArea = a;
    }
  }
  await selectRegion(best, { scroll: false });
}

async function selectRegion(r, { scroll = true } = {}) {
  const key = regionKey(r);
  state.selectedRegionKey = key;
  state.selectedRegion = r;

  // If user selected a row from another UTC slot in "All matching slots" mode, jump viewer to that slot.
  if (r.time_iso !== state.selectedSlotIso) {
    state.selectedSlotIso = r.time_iso;
    syncSlotControls();
    await refreshDataAndView({ reloadImage: true });
  } else {
    renderTable();
    renderOverlay();
  }

  renderDetailCard(r);
  loadCutouts(r);
  if (scroll) {
    $("cutouts-panel").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  await loadSpotDrilldown();
}

function renderDetailCard(r) {
  const fact = (k, v, note = "") =>
    `<div class="fact"><span class="fact-k">${k}</span><span class="fact-v mono">${v}</span>${note ? `<span class="fact-note">${note}</span>` : ""}</div>`;
  const dash = "-";
  const hasPos = num(r.lat_deg) !== null && num(r.lon_deg) !== null;
  $("region-facts").innerHTML = [
    fact("Area", num(r.area_msh) !== null ? `${fmt(r.area_msh, 0)} <small>MSH</small>` : dash),
    fact("Spots", fmtInt(r.spots)),
    fact("Umbrae", fmtInt(r.umbrae)),
    fact("Lat / Lon", hasPos ? `${fmt(r.lat_deg, 1)}°, ${fmt(r.lon_deg, 1)}°` : dash),
    fact(`<span class="no-upper">μ</span>`, num(r.mu_aw) !== null ? fmt(r.mu_aw, 2) : dash),
    fact("Unsigned flux", num(r.unsigned_flux_mx) !== null ? `${fmtSci(r.unsigned_flux_mx)} <small>Mx</small>` : dash, "experimental"),
    `<div class="fact fact-flags"><span class="fact-k">Flags</span><span class="fact-v">${renderFlagChips(r.quality_flags)}</span></div>`,
  ].join("");

  const spreadX = num(r.x_arcsec_min) !== null ? `[${fmt(r.x_arcsec_min, 1)}, ${fmt(r.x_arcsec_max, 1)}]″` : "NULL";
  const spreadY = num(r.y_arcsec_min) !== null ? `[${fmt(r.y_arcsec_min, 1)}, ${fmt(r.y_arcsec_max, 1)}]″` : "NULL";
  const magNote = state.hasMagnetogramMean ? `${fmt(r.mean_field_g, 1)} G` : "NULL (no mag rows)";

  $("detail-grid").innerHTML = `
    <div class="detail-card">
      <h3>Counts &amp; Splitting</h3>
      <dl class="kv-list">
        <dt>Whole spots</dt><dd>${fmtInt(r.spots)}</dd>
        <dt>Umbral cores</dt><dd>${fmtInt(r.umbrae)}</dd>
        <dt>Unsplit spots</dt><dd>${fmtInt(r.unsplit_spots)}${num(r.unsplit_spots) > 0 ? " ⚠" : ""}</dd>
        <dt>Largest spot frac.</dt><dd>${num(r.largest_spot_fraction) !== null ? fmt(r.largest_spot_fraction, 3) : "NULL"}</dd>
        <dt>Area-wtd contrast</dt><dd>${num(r.contrast_aw) !== null ? fmt(r.contrast_aw, 3) : "NULL"}</dd>
      </dl>
    </div>
    <div class="detail-card">
      <h3>Area &amp; Position (aw)</h3>
      <dl class="kv-list">
        <dt>Area (MSH)</dt><dd>${num(r.area_msh) !== null ? fmt(r.area_msh, 2) : "NULL"}</dd>
        <dt>Area (km²)</dt><dd>${num(r.area_km2) !== null ? fmtSci(r.area_km2) : "NULL"}</dd>
        <dt>x″, y″ (aw)</dt><dd>${num(r.x_arcsec) !== null ? `${fmt(r.x_arcsec, 1)}, ${fmt(r.y_arcsec, 1)}` : "NULL"}</dd>
        <dt>r″ (aw)</dt><dd>${num(r.r_arcsec) !== null ? fmt(r.r_arcsec, 1) : "NULL"}</dd>
        <dt>μ<sub>aw</sub></dt><dd>${num(r.mu_aw) !== null ? fmt(r.mu_aw, 3) : "NULL"}</dd>
      </dl>
    </div>
    <div class="detail-card">
      <h3>Heliographic &amp; Spread Box</h3>
      <dl class="kv-list">
        <dt>Lat (Stonyhurst)</dt><dd>${num(r.lat_deg) !== null ? `${fmt(r.lat_deg, 2)}°` : "NULL"}</dd>
        <dt>LCM</dt><dd>${num(r.lcm_deg) !== null ? `${fmt(r.lcm_deg, 2)}°` : "NULL"}</dd>
        <dt>Lon (Carr., circ.)</dt><dd>${num(r.lon_deg) !== null ? `${fmt(r.lon_deg, 2)}°` : "NULL"}</dd>
        <dt>Spread x″</dt><dd>${spreadX}</dd>
        <dt>Spread y″</dt><dd>${spreadY}</dd>
      </dl>
    </div>
    <div class="detail-card">
      <h3>Magnetic (experimental)</h3>
      <dl class="kv-list">
        <dt>Unsigned Φ</dt><dd>${num(r.unsigned_flux_mx) !== null ? `${fmtSci(r.unsigned_flux_mx)} Mx` : "NULL"}</dd>
        <dt>Signed Φ</dt><dd>${num(r.signed_flux_mx) !== null ? `${fmtSci(r.signed_flux_mx)} Mx` : "NULL"}</dd>
        <dt>Positive Φ</dt><dd>${num(r.positive_flux_mx) !== null ? `${fmtSci(r.positive_flux_mx)} Mx` : "NULL"}</dd>
        <dt>Negative Φ</dt><dd>${num(r.negative_flux_mx) !== null ? `${fmtSci(r.negative_flux_mx)} Mx` : "NULL"}</dd>
        <dt>Imbalance / Mean B</dt><dd>${num(r.flux_imbalance) !== null ? fmt(r.flux_imbalance, 3) : "NULL"} / ${magNote}</dd>
      </dl>
    </div>
  `;
}

function findMatchingSpotShards(isoUtc) {
  const targetMs = Date.parse(isoUtc);
  return state.files.spots.filter((s) => {
    const rawStart = s.start_utc ? Date.parse(s.start_utc) : NaN;
    const rawEnd = s.end_utc ? Date.parse(s.end_utc) : NaN;
    const startMs = Number.isFinite(rawStart) ? Math.floor(rawStart / 1000) * 1000 : -Infinity;
    const endMs = Number.isFinite(rawEnd) ? Math.max(rawEnd, Math.floor(rawEnd / 1000) * 1000 + 999) : Infinity;
    return targetMs >= startMs && targetMs <= endMs;
  });
}

async function discoverSpotColumns() {
  const first = state.files.spots[0];
  let cols = [];
  if (first) {
    try {
      const rows = await runQuery(`DESCRIBE SELECT * FROM ${sqlString(first.name)}`);
      cols = rows.map((r) => ({ name: String(r.column_name), type: String(r.column_type || "") }));
    } catch (err) {
      console.warn("Spot schema discovery failed; falling back to the Schema 2.5 column list.", err);
    }
  }
  if (!cols.length) {
    cols = SPOT_COL_CATEGORIES.flatMap(([, list]) => list).map((name) => ({ name, type: "" }));
  }
  state.spotColumns = cols;

  const available = new Set(cols.map((c) => c.name));
  let saved = null;
  try {
    saved = JSON.parse(localStorage.getItem(SPOT_COLS_STORAGE_KEY) || "null");
  } catch { /* ignore corrupt storage */ }
  const initial = Array.isArray(saved) ? saved : DEFAULT_SPOT_COLS;
  state.selectedSpotCols = new Set(initial.filter((c) => available.has(c)));
  if (available.has("spot_id")) state.selectedSpotCols.add("spot_id");
  renderFeatureSelector();
}

function spotColumnGroups() {
  const available = new Map(state.spotColumns.map((c) => [c.name, c]));
  const seen = new Set();
  const groups = [];
  for (const [title, list] of SPOT_COL_CATEGORIES) {
    const cols = list.filter((c) => available.has(c));
    cols.forEach((c) => seen.add(c));
    if (cols.length) groups.push({ title, cols });
  }
  const other = state.spotColumns.map((c) => c.name).filter((c) => !seen.has(c));
  if (other.length) groups.push({ title: "Other", cols: other });
  return groups;
}

function orderedSelectedSpotCols() {
  return spotColumnGroups().flatMap((g) => g.cols).filter((c) => state.selectedSpotCols.has(c));
}

function spotColType(col) {
  return state.spotColumns.find((c) => c.name === col)?.type || "";
}

function isNumericSpotCol(col) {
  const t = spotColType(col).toUpperCase();
  if (t) return /INT|DOUBLE|FLOAT|DECIMAL|REAL|NUMERIC/.test(t);
  return !["spot_key", "feature_id", "time", "feature", "obs_type", "quantity", "unit", "area_method", "quality_flags"].includes(col);
}

function renderFeatureSelector() {
  const host = $("feature-groups");
  const groups = spotColumnGroups();
  if (!groups.length) {
    host.innerHTML = `<p class="feature-empty">No spot shard columns available.</p>`;
    $("feature-count").textContent = "-";
    return;
  }
  host.innerHTML = groups
    .map((g, i) => {
      const chips = g.cols
        .map((c) => {
          const on = state.selectedSpotCols.has(c);
          const locked = c === "spot_id";
          const unit = spotColUnit(c);
          const type = spotColType(c);
          return `<label class="feature-chip${on ? " is-on" : ""}${locked ? " is-locked" : ""}" data-col="${escapeHtml(c)}" title="${escapeHtml(c)}${type ? ` · ${escapeHtml(type)}` : ""}${locked ? " · always shown" : ""}">
            <input type="checkbox" value="${escapeHtml(c)}"${on ? " checked" : ""}${locked ? " disabled" : ""} />
            <span class="mono">${escapeHtml(c)}</span>${unit ? `<span class="unit">${escapeHtml(unit)}</span>` : ""}
          </label>`;
        })
        .join("");
      return `<details class="feature-group" data-group="${escapeHtml(g.title)}"${i < SPOT_COL_OPEN_GROUPS ? " open" : ""}>
        <summary>
          <span class="feature-group-title">${escapeHtml(g.title)}</span>
          <span class="feature-group-count mono"></span>
          <button type="button" class="feature-group-toggle" data-action="toggle-group">All</button>
        </summary>
        <div class="feature-chips">${chips}</div>
      </details>`;
    })
    .join("");
  updateFeatureCounts();
  applyFeatureSearch();
}

function updateFeatureCounts() {
  const host = $("feature-groups");
  host.querySelectorAll(".feature-chip").forEach((chip) => {
    const on = state.selectedSpotCols.has(chip.dataset.col);
    chip.classList.toggle("is-on", on);
    const input = chip.querySelector("input");
    if (input) input.checked = on;
  });
  host.querySelectorAll(".feature-group").forEach((grp) => {
    const cols = [...grp.querySelectorAll(".feature-chip")].map((c) => c.dataset.col);
    const n = cols.filter((c) => state.selectedSpotCols.has(c)).length;
    grp.querySelector(".feature-group-count").textContent = `${n}/${cols.length}`;
    const allOn = cols.filter((c) => c !== "spot_id").every((c) => state.selectedSpotCols.has(c));
    grp.querySelector(".feature-group-toggle").textContent = allOn ? "None" : "All";
  });
  $("feature-count").textContent = `${state.selectedSpotCols.size}/${state.spotColumns.length}`;
}

function applyFeatureSearch() {
  const q = ($("feature-search").value || "").trim().toLowerCase();
  $("feature-groups").querySelectorAll(".feature-group").forEach((grp) => {
    let visible = 0;
    grp.querySelectorAll(".feature-chip").forEach((chip) => {
      const match = !q || chip.dataset.col.toLowerCase().includes(q) || grp.dataset.group.toLowerCase().includes(q);
      chip.hidden = !match;
      if (match) visible++;
    });
    grp.hidden = visible === 0;
    if (q && visible) grp.open = true;
  });
}

function setSelectedSpotCols(cols) {
  const available = new Set(state.spotColumns.map((c) => c.name));
  state.selectedSpotCols = new Set(cols.filter((c) => available.has(c)));
  if (available.has("spot_id")) state.selectedSpotCols.add("spot_id");
  onSpotColsChanged();
}

function onSpotColsChanged() {
  try {
    localStorage.setItem(SPOT_COLS_STORAGE_KEY, JSON.stringify(orderedSelectedSpotCols()));
  } catch { /* storage may be unavailable */ }
  updateFeatureCounts();
  renderSpotTableHead();
  clearTimeout(state.spotColsTimer);
  state.spotColsTimer = setTimeout(() => {
    if (state.selectedRegion) loadSpotDrilldown();
    else renderSpotTableBody();
  }, 300);
}

function renderSpotTableHead() {
  const cols = orderedSelectedSpotCols();
  $("spots-thead").innerHTML = `<tr>${cols
    .map((c) => {
      const unit = spotColUnit(c);
      const exp = c.endsWith("_mx") || c.startsWith("field_") || c === "boundary_field_g" || c === "flux_imbalance" || c === "flux_valid_fraction" || c.startsWith("magnetic_") || c === "centroid_offset_px";
      return `<th class="${isNumericSpotCol(c) ? "num" : ""}" title="${escapeHtml(spotColType(c) || c)}${exp ? " · experimental magnetic quantity" : ""}"><span class="no-upper mono">${escapeHtml(c)}${exp ? "*" : ""}</span>${unit ? `<span class="col-unit">${escapeHtml(unit)}</span>` : ""}</th>`;
    })
    .join("")}</tr>`;
}

function fmtSpotNumber(n) {
  if (n === 0) return "0";
  const a = Math.abs(n);
  if (a >= 1e5 || a < 1e-3) return n.toExponential(2);
  if (Number.isInteger(n) && a < 1e5) return String(n);
  return Number(n.toPrecision(4)).toString();
}

function fmtSpotCell(col, v) {
  if (col === "quality_flags") return v === null || v === undefined ? "-" : renderFlagChips(v);
  if (v === null || v === undefined || (typeof v === "number" && !Number.isFinite(v))) return "-";
  if (col === "time" || /TIMESTAMP|DATE/i.test(spotColType(col))) {
    const d = v instanceof Date ? v : new Date(typeof v === "number" ? v : String(v));
    return Number.isNaN(d.getTime()) ? escapeHtml(v) : d.toISOString().replace(".000Z", "Z");
  }
  if (typeof v === "boolean" || SPOT_BOOL_COLS.has(col)) {
    return v === true || v === 1 || v === "true" ? "yes" : "no";
  }
  if (typeof v === "string") return escapeHtml(v);
  const n = num(v);
  if (n === null) return escapeHtml(v);
  if (SPOT_INT_COLS.has(col) || /INT/i.test(spotColType(col))) return String(Math.round(n));
  return fmtSpotNumber(n);
}

function spotCellCsv(col, v) {
  if (v === null || v === undefined) return "";
  let s;
  if (col === "time" || /TIMESTAMP|DATE/i.test(spotColType(col))) {
    const d = v instanceof Date ? v : new Date(typeof v === "number" ? v : String(v));
    s = Number.isNaN(d.getTime()) ? String(v) : d.toISOString();
  } else {
    s = String(v);
  }
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function setSpotTableMessage(text) {
  const span = Math.max(1, orderedSelectedSpotCols().length);
  $("spots-tbody").innerHTML = `<tr><td colspan="${span}" class="table-empty">${escapeHtml(text)}</td></tr>`;
}

function renderSpotTableBody() {
  const tbody = $("spots-tbody");
  const rows = state.spotRows;
  $("btn-export-spots").disabled = !rows.length;
  if (!rows.length) return;
  const cols = orderedSelectedSpotCols();
  tbody.innerHTML = rows
    .map(
      (sp) => `<tr data-spot-id="${escapeHtml(sp.spot_id)}">${cols
        .map((c) => `<td class="${isNumericSpotCol(c) ? "num" : ""}">${fmtSpotCell(c, sp[c])}</td>`)
        .join("")}</tr>`
    )
    .join("");
  tbody.querySelectorAll("tr[data-spot-id]").forEach((tr) => {
    const spotId = tr.dataset.spotId;
    tr.addEventListener("mouseenter", () => {
      tr.classList.add("is-hot");
      setSpotPinHot(spotId, true);
    });
    tr.addEventListener("mouseleave", () => {
      tr.classList.remove("is-hot");
      setSpotPinHot(spotId, false);
    });
  });
}

function exportSpotsCsv() {
  const rows = state.spotRows;
  const r = state.selectedRegion;
  if (!rows.length || !r) return;
  const cols = orderedSelectedSpotCols();
  const lines = [cols.join(",")];
  for (const sp of rows) lines.push(cols.map((c) => spotCellCsv(c, sp[c])).join(","));
  const stamp = String(r.time_iso || "").replace(/[:]/g, "").replace(/\.\d+Z?$|Z$/, "");
  triggerDownload(
    new Blob([lines.join("\n") + "\n"], { type: "text/csv;charset=utf-8" }),
    `ssc_spots_noaa${r.noaa}_${stamp}.csv`
  );
}

async function loadSpotDrilldown() {
  const r = state.selectedRegion;
  if (!r) return;
  state.spotRows = [];
  $("spots-count").textContent = "";
  $("btn-export-spots").disabled = true;
  renderCutoutSpotLabels();
  renderSpotTableHead();

  const matching = findMatchingSpotShards(r.time_iso);
  if (!matching.length) {
    setSpotTableMessage(`No matching spot shard declared in manifest.json for ${r.time_iso}.`);
    return;
  }

  const reqId = (state.spotRequestId = (state.spotRequestId || 0) + 1);
  const shardNames = matching.map((s) => s.name).join(", ");
  setSpotTableMessage(`Querying ${shardNames} via HTTP Range…`);
  try {
    const available = new Set(state.spotColumns.map((c) => c.name));
    const hasCol = (c) => !available.size || available.has(c);
    const quoteIdent = (c) => `"${c.replace(/"/g, '""')}"`;
    const queryCols = [...new Set([...REQUIRED_SPOT_COLS, ...orderedSelectedSpotCols()])].filter(hasCol);
    const canJoinMag = hasCol("feature_id") && hasCol("obs_type");
    const wantFlags = queryCols.includes("quality_flags");

    let sql;
    if (canJoinMag) {
      const baseCols = [...new Set([...queryCols, "feature_id", "obs_type"])];
      const baseColsSql = baseCols.map(quoteIdent).join(", ");
      const whereSql = `
        feature = 'whole_spot'
        AND obs_type IN ('continuum', 'magnetogram')
        AND ${slotSecondRangeSql("time", r.time_iso)}
        AND noaa = ${Number(r.noaa)}
        AND harpnum = ${Number(r.harpnum)}
      `;
      const unionSql = matching
        .map((s) => `SELECT ${baseColsSql} FROM ${sqlString(s.name)} WHERE ${whereSql}`)
        .join(" UNION ALL ");
      const selectExprs = queryCols.map((c) => {
        const q = quoteIdent(c);
        if (SPOT_MAG_COLS.has(c)) return `COALESCE(m.${q}, c.${q}) AS ${q}`;
        return `c.${q} AS ${q}`;
      });
      if (wantFlags) selectExprs.push(`m."quality_flags" AS "__mag_quality_flags"`);
      selectExprs.push(`CASE WHEN m."feature_id" IS NOT NULL THEN 1 ELSE 0 END AS "__has_mag"`);
      sql = `
        WITH base AS (${unionSql})
        SELECT ${selectExprs.join(", ")}
        FROM base c
        LEFT JOIN base m
          ON c."feature_id" = m."feature_id" AND m."obs_type" = 'magnetogram'
        WHERE c."obs_type" = 'continuum'
        ORDER BY c.area_msh DESC NULLS LAST, c.spot_id ASC
      `;
    } else {
      const whereSql = `
        feature = 'whole_spot'
        AND obs_type = 'continuum'
        AND ${slotSecondRangeSql("time", r.time_iso)}
        AND noaa = ${Number(r.noaa)}
        AND harpnum = ${Number(r.harpnum)}
      `;
      const colsSql = queryCols.map(quoteIdent).join(", ");
      const unionSql = matching
        .map((s) => `SELECT ${colsSql} FROM ${sqlString(s.name)} WHERE ${whereSql}`)
        .join(" UNION ALL ");
      sql = matching.length === 1
        ? `${unionSql} ORDER BY area_msh DESC NULLS LAST, spot_id ASC`
        : `SELECT * FROM (${unionSql}) ORDER BY area_msh DESC NULLS LAST, spot_id ASC`;
    }

    let rows;
    try {
      rows = await runQuery(sql);
    } catch (firstErr) {
      // If DuckDB-Wasm's VFS dropped/failed to open an HTTP Range handle (e.g. strict host),
      // re-register matching shard(s) and retry once cleanly.
      const msg = String(firstErr?.message || firstErr);
      if (/Opening file|No files found|Failed to open/i.test(msg)) {
        for (const s of matching) {
          try { await state.db.dropFile(s.name); } catch { /* ignore */ }
          await state.db.registerFileURL(
            s.name,
            s.url,
            state.duckdb.DuckDBDataProtocol.HTTP,
            false
          );
        }
        rows = await runQuery(sql);
      } else {
        throw firstErr;
      }
    }
    if (reqId !== state.spotRequestId) return;
    let magMatched = 0;
    for (const row of rows) {
      if (row.__has_mag === 1 || row.__has_mag === 1n || row.__has_mag === true) magMatched++;
      delete row.__has_mag;
      if (Object.prototype.hasOwnProperty.call(row, "__mag_quality_flags")) {
        row.quality_flags = combineQualityFlags(row.quality_flags, row.__mag_quality_flags);
        delete row.__mag_quality_flags;
      }
    }
    state.spotRows = rows;
    $("spots-count").textContent = rows.length ? String(rows.length) : "";
    renderCutoutSpotLabels();
    const joinNote = canJoinMag && magMatched > 0
      ? `left-joined with ${magMatched} magnetogram row(s) on feature_id`
      : "continuum only; no matching magnetogram rows";
    $("drilldown-note").textContent = `Pruned to ${shardNames} · ${rows.length} whole_spot row(s) returned in ${state.lastQueryMs.toFixed(1)} ms (${joinNote}).`;

    if (!rows.length) {
      setSpotTableMessage("No whole_spot rows recorded for this region at this exposure.");
      return;
    }

    renderSpotTableBody();
  } catch (err) {
    if (reqId !== state.spotRequestId) return;
    state.spotRows = [];
    renderCutoutSpotLabels();
    console.error("Spot drill-down query failed:", err);
    setSpotTableMessage(`Drill-down query failed: ${err.message || String(err)}`);
    $("drilldown-note").textContent = `Failed querying ${shardNames}: ${err.message || String(err)}`;
  }
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportCsv() {
  if (!state.tableRows.length) return;
  const cols = EXPORT_COLUMNS;
  const lines = [cols.join(",")];
  for (const r of state.tableRows) {
    const vals = cols.map((c) => {
      const v = c === "time" ? r.time_iso : r[c];
      if (v === null || v === undefined) return "";
      const s = String(v);
      return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    });
    lines.push(vals.join(","));
  }
  const stamp = (state.selectedSlotIso || "filtered").slice(0, 10);
  triggerDownload(new Blob([lines.join("\n") + "\n"], { type: "text/csv;charset=utf-8" }), `ssc_regions_${stamp}.csv`);
}

async function exportParquet() {
  if (!state.conn || !state.lastRegionSql) return;
  const btn = $("btn-export-parquet");
  const prev = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Exporting…";
  try {
    const outName = "ssc_regions_export.parquet";
    await state.conn.query(`COPY (${state.lastRegionSql}) TO '${outName}' (FORMAT PARQUET, COMPRESSION ZSTD);`);
    const buf = await state.db.copyFileToBuffer(outName);
    await state.db.dropFile(outName);
    const stamp = (state.selectedSlotIso || "filtered").slice(0, 10);
    triggerDownload(new Blob([buf], { type: "application/octet-stream" }), `ssc_regions_${stamp}.parquet`);
  } catch (err) {
    showError(`Parquet export failed: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = prev;
  }
}

function buildReproSnippet(tab) {
  const url = state.files.regions?.url || "./data/regions_enriched.parquet";
  const doi = state.manifest?.zenodo_doi || "PENDING_FULL_RUN_DOI";
  const whereSql = state.lastWhereSql || "1 = 1";
  const sql = `SELECT\n  time, noaa, harpnum, spots, umbrae, unsplit_spots,\n  area_msh, lat_deg, lon_deg, mu_aw,\n  unsigned_flux_mx, signed_flux_mx, quality_flags\nFROM read_parquet('${url}')\nWHERE ${whereSql}\nORDER BY ${state.sort.col} ${state.sort.dir.toUpperCase()} NULLS LAST;`;

  if (tab === "sql") {
    return `-- Sheffield Solar Catalog (Schema ${state.manifest?.schema_version || "2.5"})\n-- Zenodo DOI: ${doi}\n-- Manifest:   ${state.manifestUrl}\n\n${sql}`;
  }
  if (tab === "duckdb-py") {
    return `# pip install duckdb\n# SSC Schema ${state.manifest?.schema_version || "2.5"} · Zenodo DOI: ${doi}\nimport duckdb\n\ncon = duckdb.connect()\ndf = con.execute("""\n${sql}\n""").fetchdf()\nprint(df.head())`;
  }
  return `# pip install pyarrow fsspec aiohttp\n# SSC Schema ${state.manifest?.schema_version || "2.5"} · Zenodo DOI: ${doi}\nimport pyarrow.parquet as pq\nimport fsspec\n\nurl = "${url}"\nwith fsspec.open(url, mode="rb") as f:\n    table = pq.read_table(f)\nprint(f"{table.num_rows} rows, {table.num_columns} columns")\n# Filter locally with DuckDB or PyArrow compute (full WHERE clause):\n# ${whereSql}`;
}

function openSqlModal() {
  $("sql-code").textContent = buildReproSnippet(state.activeSqlTab);
  $("copy-feedback").textContent = "";
  $("sql-modal").showModal();
}

function wireEvents() {
  // Theme toggle (persists in localStorage)
  const savedTheme = localStorage.getItem("ssc-explorer-theme");
  if (savedTheme === "dark" || savedTheme === "light") {
    document.documentElement.dataset.theme = savedTheme;
    $("theme-icon").textContent = savedTheme === "dark" ? "☀" : "☾";
  }
  $("btn-theme").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    $("theme-icon").textContent = next === "dark" ? "☀" : "☾";
    localStorage.setItem("ssc-explorer-theme", next);
  });

  // Slot navigation
  $("select-day").addEventListener("change", (ev) => {
    const day = ev.target.value;
    state.selectedDay = day;
    populateTimeSelectForDay(day);
    const entry = state.days.find((d) => d.day === day);
    if (entry?.list?.length) {
      // Land on the richest slot in that day (so clicking a day with detections shows them immediately).
      const score = (s) => (num(s.spots) || 0) * 1000 + (num(s.area_msh) || 0) + (num(s.regions) || 0);
      const best = entry.list.reduce((b, cur) => (score(cur) > score(b) ? cur : b), entry.list[0]);
      state.selectedSlotIso = best.time_iso;
      syncSlotControls();
      refreshDataAndView({ reloadImage: true });
    }
  });

  $("toggle-detections-only").addEventListener("change", (ev) => {
    state.detectionsOnly = ev.target.checked;
    rebuildSlotPickers();
    const activeList = state.navSlots.length ? state.navSlots : state.slots;
    if (!activeList.some((s) => s.time_iso === state.selectedSlotIso) && activeList.length) {
      const score = (s) => (num(s.spots) || 0) * 1000 + (num(s.area_msh) || 0) + (num(s.regions) || 0);
      const best = activeList.reduce((b, cur) => (score(cur) > score(b) ? cur : b), activeList[0]);
      state.selectedSlotIso = best.time_iso;
    }
    syncSlotControls();
    refreshDataAndView({ reloadImage: true });
  });

  $("select-slot").addEventListener("change", (ev) => {
    state.selectedSlotIso = ev.target.value;
    syncSlotControls();
    refreshDataAndView({ reloadImage: true });
  });

  $("btn-prev-slot").addEventListener("click", () => {
    const activeList = state.navSlots.length ? state.navSlots : state.slots;
    const idx = activeList.findIndex((s) => s.time_iso === state.selectedSlotIso);
    if (idx > 0) {
      state.selectedSlotIso = activeList[idx - 1].time_iso;
      syncSlotControls();
      refreshDataAndView({ reloadImage: true });
    }
  });

  $("btn-next-slot").addEventListener("click", () => {
    const activeList = state.navSlots.length ? state.navSlots : state.slots;
    const idx = activeList.findIndex((s) => s.time_iso === state.selectedSlotIso);
    if (idx >= 0 && idx < activeList.length - 1) {
      state.selectedSlotIso = activeList[idx + 1].time_iso;
      syncSlotControls();
      refreshDataAndView({ reloadImage: true });
    }
  });

  $("input-utc-snap").addEventListener("change", (ev) => {
    if (!ev.target.value) return;
    const targetMs = Date.parse(`${ev.target.value}:00Z`);
    const nearest = findNearestSlot(targetMs);
    if (nearest) {
      state.selectedSlotIso = nearest.time_iso;
      syncSlotControls();
      refreshDataAndView({ reloadImage: true });
    }
  });

  // Debounced scrubber (rate-limit etiquette: do not fire takeScreenshot on every tick!)
  $("slot-scrubber").addEventListener("input", (ev) => {
    const activeList = state.navSlots.length ? state.navSlots : state.slots;
    const idx = Number(ev.target.value);
    const slot = activeList[idx];
    if (!slot) return;
    $("scrubber-readout").textContent = `${idx + 1} / ${activeList.length}`;
    if (state.useDayPicker) {
      const day = slotDayKey(slot);
      if (day !== state.selectedDay && state.days.some((d) => d.day === day)) {
        state.selectedDay = day;
        $("select-day").value = day;
        populateTimeSelectForDay(day);
      }
    }
    $("select-slot").value = slot.time_iso;
    $("meta-utc").textContent = fmtShortUtc(slot.time_iso);
    clearTimeout(state.scrubTimer);
    state.scrubTimer = setTimeout(() => {
      state.selectedSlotIso = slot.time_iso;
      syncSlotControls();
      refreshDataAndView({ reloadImage: true });
    }, SCRUB_DEBOUNCE_MS);
  });

  // Layer segmented toggle
  ["layer-continuum", "layer-magnetogram"].forEach((id) => {
    $(id).addEventListener("click", (ev) => {
      const sourceId = Number(ev.currentTarget.dataset.sourceId);
      if (state.layerSourceId === sourceId) return;
      state.layerSourceId = sourceId;
      $("layer-continuum").classList.toggle("active", sourceId === 18);
      $("layer-continuum").setAttribute("aria-pressed", String(sourceId === 18));
      $("layer-magnetogram").classList.toggle("active", sourceId === 19);
      $("layer-magnetogram").setAttribute("aria-pressed", String(sourceId === 19));
      applyDisplayPrefs();
      loadHelioviewerImage();
      maybeCheckClosestImage();
    });
  });

  // Overlay toggles
  ["pins", "boxes", "labels", "reticle"].forEach((key) => {
    $(`toggle-${key}`).addEventListener("change", (ev) => {
      state.overlay[key] = ev.target.checked;
      renderOverlay();
    });
  });

  // Display options (visual only)
  loadDisplayPrefs();
  applyDisplayPrefs();
  $("toggle-crop").addEventListener("change", (ev) => {
    state.display.crop = ev.target.checked;
    applyDisplayPrefs();
  });
  $("toggle-tint").addEventListener("change", (ev) => {
    state.display.tint = ev.target.checked;
    applyDisplayPrefs();
  });

  $("btn-retry-image").addEventListener("click", loadHelioviewerImage);

  // Filters
  $("filter-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    refreshDataAndView({ reloadImage: false });
  });
  ["filter-scope", "filter-hide-unsplit", "filter-hide-limb"].forEach((id) => {
    $(id).addEventListener("change", () => refreshDataAndView({ reloadImage: false }));
  });
  $("btn-clear-filters").addEventListener("click", () => {
    $("filter-noaa").value = "";
    $("filter-harp").value = "";
    $("filter-min-area").value = "";
    $("filter-date-from").value = "";
    $("filter-date-to").value = "";
    $("filter-hide-unsplit").checked = false;
    $("filter-hide-limb").checked = false;
    $("filter-scope").value = "slot";
    refreshDataAndView({ reloadImage: false });
  });

  // Table sort headers (delegated so dynamically selected columns stay sortable)
  $("regions-thead").addEventListener("click", (ev) => {
    const th = ev.target.closest("th[data-sort]");
    if (!th) return;
    const col = th.dataset.sort;
    if (!SORTABLE_COLS.has(col)) return;
    if (state.sort.col === col) {
      state.sort.dir = state.sort.dir === "asc" ? "desc" : "asc";
    } else {
      state.sort.col = col;
      state.sort.dir = col === "noaa" || col === "harpnum" || col === "time" ? "asc" : "desc";
    }
    refreshDataAndView({ reloadImage: false });
  });

  // Active-region parameter selector
  const regionFeatureGroups = $("region-feature-groups");
  regionFeatureGroups.addEventListener("change", (ev) => {
    const input = ev.target.closest("input[type=checkbox]");
    if (!input || input.value === "noaa") return;
    if (input.checked) state.selectedRegionCols.add(input.value);
    else state.selectedRegionCols.delete(input.value);
    onRegionColsChanged();
  });
  regionFeatureGroups.addEventListener("click", (ev) => {
    const btn = ev.target.closest("[data-action=toggle-region-group]");
    if (!btn) return;
    ev.preventDefault(); // don't toggle the <details>
    const grp = btn.closest(".feature-group");
    const cols = [...grp.querySelectorAll(".feature-chip")].map((c) => c.dataset.col).filter((c) => c !== "noaa");
    const allOn = cols.every((c) => state.selectedRegionCols.has(c));
    cols.forEach((c) => (allOn ? state.selectedRegionCols.delete(c) : state.selectedRegionCols.add(c)));
    onRegionColsChanged();
  });
  $("region-feature-search").addEventListener("input", applyRegionFeatureSearch);
  $("btn-region-features-default").addEventListener("click", () => setSelectedRegionCols(DEFAULT_REGION_COLS));
  $("btn-region-features-all").addEventListener("click", () => setSelectedRegionCols(state.regionColumns.map((c) => c.name)));
  $("btn-region-features-none").addEventListener("click", () => setSelectedRegionCols(["noaa"]));

  // Spots CSV
  $("btn-export-spots").addEventListener("click", exportSpotsCsv);

  // Spot-parameter selector
  const featureGroups = $("feature-groups");
  featureGroups.addEventListener("change", (ev) => {
    const input = ev.target.closest("input[type=checkbox]");
    if (!input || input.value === "spot_id") return;
    if (input.checked) state.selectedSpotCols.add(input.value);
    else state.selectedSpotCols.delete(input.value);
    onSpotColsChanged();
  });
  featureGroups.addEventListener("click", (ev) => {
    const btn = ev.target.closest("[data-action=toggle-group]");
    if (!btn) return;
    ev.preventDefault(); // don't toggle the <details>
    const grp = btn.closest(".feature-group");
    const cols = [...grp.querySelectorAll(".feature-chip")].map((c) => c.dataset.col).filter((c) => c !== "spot_id");
    const allOn = cols.every((c) => state.selectedSpotCols.has(c));
    cols.forEach((c) => (allOn ? state.selectedSpotCols.delete(c) : state.selectedSpotCols.add(c)));
    onSpotColsChanged();
  });
  $("feature-search").addEventListener("input", applyFeatureSearch);
  $("btn-features-default").addEventListener("click", () => setSelectedSpotCols(DEFAULT_SPOT_COLS));
  $("btn-features-all").addEventListener("click", () => setSelectedSpotCols(state.spotColumns.map((c) => c.name)));
  $("btn-features-none").addEventListener("click", () => setSelectedSpotCols(["spot_id"]));

  // Exports
  $("btn-export-csv").addEventListener("click", () => { closePopovers(); exportCsv(); });
  $("btn-export-parquet").addEventListener("click", () => { closePopovers(); exportParquet(); });

  // Popovers (Layers, Filter, Download, Columns): one open at a time; outside click or Esc closes.
  const popovers = [...document.querySelectorAll("details.popover")];
  popovers.forEach((d) => {
    d.addEventListener("toggle", () => {
      if (d.open) popovers.forEach((o) => { if (o !== d) o.open = false; });
      if (d.open && d.id === "columns-popover") $("feature-search").focus({ preventScroll: true });
      if (d.open && d.id === "region-columns-popover") $("region-feature-search").focus({ preventScroll: true });
    });
  });
  document.addEventListener("click", (ev) => {
    popovers.forEach((d) => { if (d.open && !d.contains(ev.target)) d.open = false; });
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") closePopovers();
  });
  $("filter-form").addEventListener("submit", () => { $("filters-details").open = false; });

  // SQL / Python modal
  $("btn-open-sql").addEventListener("click", openSqlModal);
  $("btn-close-sql").addEventListener("click", () => $("sql-modal").close());
  $("sql-modal").addEventListener("click", (ev) => {
    if (ev.target === $("sql-modal")) $("sql-modal").close();
  });
  document.querySelectorAll("#sql-modal [data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSqlTab = btn.dataset.tab;
      document.querySelectorAll("#sql-modal [data-tab]").forEach((b) => {
        const active = b.dataset.tab === state.activeSqlTab;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", String(active));
      });
      $("sql-code").textContent = buildReproSnippet(state.activeSqlTab);
      $("copy-feedback").textContent = "";
    });
  });
  $("btn-copy-code").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText($("sql-code").textContent);
      $("copy-feedback").textContent = "Copied to clipboard";
    } catch {
      $("copy-feedback").textContent = "Select text and copy manually";
    }
  });
}

function loadDisplayPrefs() {
  try {
    const saved = JSON.parse(localStorage.getItem("ssc-explorer-display") || "null");
    if (saved && typeof saved === "object") {
      if (typeof saved.crop === "boolean") state.display.crop = saved.crop;
      if (typeof saved.tint === "boolean") state.display.tint = saved.tint;
    }
  } catch { /* ignore */ }
  $("toggle-crop").checked = state.display.crop;
  $("toggle-tint").checked = state.display.tint;
}

function applyDisplayPrefs() {
  // Cropping uses object-fit: cover on the PNG and preserveAspectRatio "slice" on the SVG overlay,
  // so both are trimmed identically about the disc centre and the overlay stays aligned.
  const stage = $("solar-stage");
  const crop = state.display.crop && !state.schematicDisk;
  stage.classList.toggle("is-schematic", state.schematicDisk);
  stage.classList.toggle("crop-poles", crop);
  $("overlay-svg").setAttribute("preserveAspectRatio", crop ? "xMidYMid slice" : "xMidYMid meet");
  stage.classList.toggle("solar-tint", state.display.tint && state.layerSourceId === 18 && !state.schematicDisk);
  document.querySelector("#cutout-cont .cutout-stage").classList.toggle("solar-tint", state.display.tint);
  for (const [id, wrapId] of [["toggle-crop", "wrap-toggle-crop"], ["toggle-tint", "wrap-toggle-tint"]]) {
    const input = $(id);
    const wrap = $(wrapId);
    if (input) input.disabled = state.schematicDisk;
    if (wrap) wrap.classList.toggle("is-disabled", state.schematicDisk);
  }
  try {
    localStorage.setItem("ssc-explorer-display", JSON.stringify(state.display));
  } catch { /* ignore */ }
}

function rewriteDocLinks() {
  const path = window.location.pathname || "";
  if (path === "/" || path === "/index.html") {
    const base = "https://gyengen.github.io/SheffieldSolarCatalog/";
    document.querySelectorAll("a[data-doc-path]").forEach((el) => {
      el.href = `${base}${el.dataset.docPath}`;
    });
  }
}

function openAboutFromHash({ scroll = true } = {}) {
  const about = $("about");
  if (!about) return;
  about.open = true;
  if (scroll) about.scrollIntoView({ behavior: "smooth", block: "start" });
}

function closePopovers() {
  document.querySelectorAll("details.popover[open]").forEach((d) => { d.open = false; });
}

async function boot() {
  rewriteDocLinks();
  const aboutLink = $("link-about");
  if (aboutLink) {
    aboutLink.addEventListener("click", (ev) => {
      ev.preventDefault();
      if (window.location.hash !== "#about") {
        window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}#about`);
      }
      openAboutFromHash({ scroll: true });
    });
  }
  window.addEventListener("hashchange", () => {
    if (window.location.hash === "#about") openAboutFromHash({ scroll: true });
  });
  if (window.location.hash === "#about") openAboutFromHash({ scroll: false });

  wireEvents();
  try {
    clearError();
    await initDuckDb();
    await loadManifestAndRegister();
    await discoverRegionColumns();
    renderRegionTableHead();
    await discoverSpotColumns();
    renderSpotTableHead();
    await loadSlots();
    setEngineStatus("Ready", "ready");
    await refreshDataAndView({ reloadImage: true });
  } catch (err) {
    console.error("SSC Explorer boot failed:", err);
    showError(err.message || String(err));
  }
}

boot();
