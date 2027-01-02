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
const TABLE_PAGE_SIZE = 200;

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

const GAP_COVERAGE_STATUSES = new Set([
  "missing_continuum", "missing_magnetogram", "missing_harp",
  "rejected_quality", "failed", "pending",
]);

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
  ["Magnetic (experimental)", ["unsigned_flux_mx", "signed_flux_mx", "positive_flux_mx", "negative_flux_mx", "flux_imbalance", "flux_valid_fraction", "mag_mean_g", "boundary_field_g", "field_skewness", "field_excess_kurtosis", "magnetic_x_px", "magnetic_y_px", "centroid_offset_px"]],
  ["Model & quality", ["quality_flags", "nn_mean_probability", "nn_boundary_probability"]],
];
const SPOT_COL_OPEN_GROUPS = 3; // first N categories expanded by default
const SPOT_INT_COLS = new Set([
  "spot_id", "parent_spot_id", "noaa", "harpnum", "umbra_count", "n_pixels", "n_valid",
]);
const SPOT_BOOL_COLS = new Set(["has_umbra", "touches_boundary"]);
const SPOT_MAG_COLS = new Set([
  "unsigned_flux_mx", "signed_flux_mx", "positive_flux_mx", "negative_flux_mx",
  "flux_imbalance", "flux_valid_fraction", "mag_mean_g", "boundary_field_g", "field_skewness",
  "field_excess_kurtosis", "magnetic_x_px", "magnetic_y_px", "centroid_offset_px",
]);

function defaultFilterState() {
  return {
    noaa: null,
    harpnum: null,
    minArea: null,
    dateFrom: null,
    dateTo: null,
    hideUnsplit: false,
    hideLimb: false,
    scope: "slot",
  };
}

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
  days: [], // [{ day, list }]
  schematicDisk: false,
  placeholdersSet: false,
  layerSourceId: 18, // 18 = HMI Continuum, 19 = HMI Magnetogram
  view: { ...FULL_DISK_VIEW },
  actualView: { ...FULL_DISK_VIEW },
  overlay: { pins: true, boxes: true, labels: true, reticle: false },
  sort: { col: "area_msh", dir: "desc" },
  appliedFilters: defaultFilterState(),
  slotRows: [], // regions for the currently selected UTC slot (always used for SVG overlay)
  tableRows: [], // filtered regions matching table scope + filters (current page in "all" mode)
  tableTotalRows: 0,
  tableDistinctNoaa: 0,
  tableDistinctSlots: 0,
  tableMaxArea: null,
  tableOffset: 0,
  selectedRegionKey: null, // `${time_iso}|${noaa}|${harpnum}`
  selectedRegion: null,
  cutoutView: null,
  cutoutActual: { cont: null, mag: null },
  spotRows: [],
  pinnedSpotId: null,
  cutoutRequestKey: null,
  autoSelectedSlot: null,
  activeSqlTab: "sql",
  imageCache: new Map(), // url -> { w, h }
  activeImageUrl: null,
  scrubTimer: null,
  lastQueryMs: null,
  lastWhereSql: "1 = 1",
  lastRegionSql: "",
  lastExportRegionSql: "",
  lastSpotSql: "",
  hasMagnetogramMean: false,
  regionColumns: [], // [{ name, type }] discovered from regions_enriched.parquet
  selectedRegionCols: new Set(DEFAULT_REGION_COLS),
  spotColumns: [], // [{ name, type }] discovered from the spot shard schema
  selectedSpotCols: new Set(DEFAULT_SPOT_COLS),
  spotColsTimer: null,
  display: { crop: true, tint: true }, // display-only: trim polar caps, solar colour map
  initialNoaaParam: null,
  bootComplete: false,
  slotRowsCache: new Map(), // slotIso|filterKey -> rows[] (capped LRU for instant prev/next)
  prefetchTimer: null,
  prefetchedImages: new Set(),
  cutoutsVisible: false,
  cutoutObserver: null,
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

const DEFAULT_MANIFEST_URL = "https://zenodo.org/api/records/25895431/files/manifest.json/content";

function zenodoRecordFromUrl(url) {
  try {
    const u = new URL(url);
    const m = u.pathname.match(/^\/api\/records\/(\d+)\/files\/.+\/content$/);
    if (m && (u.hostname === "zenodo.org" || u.hostname === "sandbox.zenodo.org")) {
      return { origin: u.origin, host: u.hostname, id: m[1] };
    }
  } catch { /* ignore invalid URL */ }
  return null;
}

function resolveFileUrl(manifestUrl, dataBaseUrl, name) {
  if (/^https?:\/\//i.test(name)) return name;
  const zenodo = zenodoRecordFromUrl(manifestUrl);
  const relBase = !dataBaseUrl || dataBaseUrl === "." || dataBaseUrl === "./";
  if (zenodo && relBase) {
    return `${zenodo.origin}/api/records/${zenodo.id}/files/${encodeURIComponent(name)}/content`;
  }
  const base = new URL(dataBaseUrl || "./", manifestUrl);
  return new URL(name, base).toString();
}

function effectiveZenodoDoi(manifest, manifestUrl) {
  const raw = manifest?.zenodo_doi ? String(manifest.zenodo_doi).trim() : "";
  if (raw && !raw.startsWith("PENDING")) return raw;
  const zenodo = zenodoRecordFromUrl(manifestUrl);
  if (zenodo && zenodo.host === "zenodo.org") {
    return `10.5281/zenodo.${zenodo.id}`;
  }
  return "";
}

function parseUtcInput(raw) {
  if (!raw) return NaN;
  let s = String(raw).trim().replace(" ", "T");
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
    s = `${s}T00:00:00Z`;
  } else if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(s)) {
    s = `${s}:00Z`;
  } else if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?$/.test(s)) {
    s = `${s}Z`;
  }
  return Date.parse(s);
}

function parseManifestUrl() {
  const params = new URLSearchParams(window.location.search);
  const custom = params.get("manifest");
  const resolved = new URL(custom || DEFAULT_MANIFEST_URL, window.location.href);
  if (custom) {
    const isLocalHost = resolved.hostname === "localhost" || resolved.hostname === "127.0.0.1" || resolved.hostname === "[::1]";
    const sameOrigin = resolved.origin === window.location.origin;
    if (resolved.protocol !== "https:" && !(resolved.protocol === "http:" && (sameOrigin || isLocalHost))) {
      throw new Error("Unsupported manifest URL protocol or insecure cross-origin HTTP URL. Use https:// or a same-origin path.");
    }
  }
  return resolved.toString();
}

function syncUrlParams() {
  if (!state.bootComplete || !state.selectedSlotIso) return;
  const params = new URLSearchParams(window.location.search);
  params.set("date", state.selectedSlotIso);
  if (state.selectedRegion && state.selectedRegion.noaa !== null && state.selectedRegion.noaa !== undefined) {
    params.set("noaa", String(state.selectedRegion.noaa));
  } else {
    params.delete("noaa");
  }
  const qs = params.toString();
  const nextUrl = `${window.location.pathname}${qs ? `?${qs}` : ""}${window.location.hash}`;
  window.history.replaceState(null, "", nextUrl);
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

const RETRY_429_DELAYS_MS = [700, 1500, 3000];

function sleepMs(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchWith429Retry(url, opts) {
  for (let i = 0; ; i++) {
    const resp = await fetch(url, opts);
    if (resp.status !== 429 || i >= RETRY_429_DELAYS_MS.length) return resp;
    await sleepMs(RETRY_429_DELAYS_MS[i]);
  }
}

async function runQuery(sql) {
  for (let i = 0; ; i++) {
    try {
      const t0 = performance.now();
      const table = await state.conn.query(sql);
      state.lastQueryMs = performance.now() - t0;
      return rowsFromArrowTable(table);
    } catch (err) {
      const msg = String(err?.message || err);
      if (!/\b429\b|too many requests/i.test(msg) || i >= RETRY_429_DELAYS_MS.length) {
        throw err;
      }
      await sleepMs(RETRY_429_DELAYS_MS[i]);
    }
  }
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

  // Classic Blob wrapper avoids cross-origin Worker security errors on GitHub Pages,
  // and exposes manifest-verified byte sizes for Zenodo /content URLs whose CORS policy
  // omits Content-Length/Accept-Ranges and returns 200 on HEAD Range: bytes=0-.
  const workerPrelude = `
    const __sscFileSizes = new Map();
    const __sscHeadCache = new Set();
    const __sscRangeCache = new Map(); // url -> [{ start, end, buf }]
    let __sscCachedBytes = 0;
    const __SSC_MAX_CACHE_BYTES = 48 * 1024 * 1024;
    const __SSC_READ_AHEAD = 256 * 1024;
    const __SSC_FOOTER_WINDOW = 1024 * 1024;
    const __SSC_MAX_ENTRY_BYTES = 8 * 1024 * 1024;
    const __sscCacheLookup = (url, s, e) => {
      const list = __sscRangeCache.get(url);
      if (!list) return null;
      for (let i = list.length - 1; i >= 0; i--) {
        const item = list[i];
        if (item.start <= s && item.end >= e) {
          // Bump to MRU.
          list.splice(i, 1);
          list.push(item);
          return item.buf.slice(s - item.start, e - item.start + 1);
        }
      }
      return null;
    };
    const __sscCacheStore = (url, start, end, buf) => {
      const sz = buf && buf.byteLength ? buf.byteLength : 0;
      if (!sz || sz > __SSC_MAX_ENTRY_BYTES || sz !== (end - start + 1)) return;
      let list = __sscRangeCache.get(url);
      if (!list) { list = []; __sscRangeCache.set(url, list); }
      list.push({ start, end, buf });
      __sscCachedBytes += sz;
      while (__sscCachedBytes > __SSC_MAX_CACHE_BYTES) {
        let evicted = false;
        for (const [k, arr] of __sscRangeCache.entries()) {
          if (arr.length) {
            const old = arr.shift();
            __sscCachedBytes -= old.buf.byteLength;
            if (!arr.length) __sscRangeCache.delete(k);
            evicted = true;
            break;
          }
        }
        if (!evicted) break;
      }
    };
    self.addEventListener("message", (ev) => {
      if (ev.data && Array.isArray(ev.data.__sscFileSizes)) {
        ev.stopImmediatePropagation();
        for (const [u, sz] of ev.data.__sscFileSizes) {
          if (typeof u === "string" && Number.isFinite(sz) && sz > 0) __sscFileSizes.set(u, sz);
        }
      }
    });
    const __sscOrigOpen = XMLHttpRequest.prototype.open;
    const __sscOrigSetHdr = XMLHttpRequest.prototype.setRequestHeader;
    const __sscOrigGetHdr = XMLHttpRequest.prototype.getResponseHeader;
    const __sscOrigSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function(method, url, ...rest) {
      this.__sscMethod = String(method || "").toUpperCase();
      this.__sscUrl = String(url || "");
      this.__sscRange = null;
      this.__sscRangeDeferred = false;
      this.__sscFakeCL = null;
      this.__sscFakeStatus = null;
      this.__sscFakeResp = undefined;
      return __sscOrigOpen.call(this, method, url, ...rest);
    };
    XMLHttpRequest.prototype.setRequestHeader = function(name, value) {
      if (String(name || "").toLowerCase() === "range") {
        this.__sscRange = String(value || "");
        if (this.__sscMethod === "GET" && __sscFileSizes.has(this.__sscUrl)) {
          this.__sscRangeDeferred = true;
          return;
        }
      }
      return __sscOrigSetHdr.call(this, name, value);
    };
    XMLHttpRequest.prototype.getResponseHeader = function(name) {
      const key = String(name || "").toLowerCase();
      if (key === "content-length" && this.__sscFakeCL !== null) return this.__sscFakeCL;
      if (key === "accept-ranges" && this.__sscFakeStatus !== null) return "bytes";
      const val = __sscOrigGetHdr.call(this, name);
      if (val !== null) return val;
      const total = __sscFileSizes.get(this.__sscUrl);
      if (total !== undefined && (this.status === 200 || this.status === 206)) {
        if (key === "accept-ranges") return "bytes";
        if (key === "content-length") {
          if (this.__sscMethod === "HEAD") return String(total);
          if (this.__sscRange === "bytes=0-0") return "1";
          if (this.__sscRange) {
            const m = this.__sscRange.match(/^bytes=(\\d+)-(\\d*)$/);
            if (m) {
              const s = Number(m[1]);
              const e = m[2] ? Math.min(Number(m[2]), total - 1) : total - 1;
              return String(e - s + 1);
            }
          }
        }
      }
      return val;
    };
    XMLHttpRequest.prototype.send = function(...args) {
      const total = __sscFileSizes.get(this.__sscUrl);
      if (total !== undefined && this.__sscMethod === "HEAD" && this.__sscRange === "bytes=0-") {
        if (__sscHeadCache.has(this.__sscUrl)) {
          this.__sscFakeStatus = 206;
          this.__sscFakeCL = String(total);
          Object.defineProperty(this, "status", { get: () => 206, configurable: true });
          Object.defineProperty(this, "readyState", { get: () => 4, configurable: true });
          return;
        }
        const res = __sscOrigSend.apply(this, args);
        if (this.status === 200 || this.status === 206) {
          __sscHeadCache.add(this.__sscUrl);
          if (this.status === 200) {
            Object.defineProperty(this, "status", { get: () => 206, configurable: true });
          }
        }
        return res;
      }
      if (total !== undefined && this.__sscMethod === "GET" && this.__sscRangeDeferred && this.__sscRange) {
        const m = this.__sscRange.match(/^bytes=(\\d+)-(\\d*)$/);
        if (m) {
          const s = Number(m[1]);
          const e = m[2] ? Math.min(Number(m[2]), total - 1) : total - 1;
          const wantLen = e - s + 1;
          const cached = __sscCacheLookup(this.__sscUrl, s, e);
          if (cached) {
            this.__sscFakeStatus = 206;
            this.__sscFakeCL = String(wantLen);
            this.__sscFakeResp = cached;
            Object.defineProperty(this, "status", { get: () => 206, configurable: true });
            Object.defineProperty(this, "statusText", { get: () => "Partial Content", configurable: true });
            Object.defineProperty(this, "readyState", { get: () => 4, configurable: true });
            Object.defineProperty(this, "response", { get: () => cached, configurable: true });
            return;
          }
          let fetchStart = s;
          let fetchEnd = e;
          if (wantLen < __SSC_READ_AHEAD) {
            if (total - s <= __SSC_FOOTER_WINDOW) {
              fetchStart = Math.max(0, total - __SSC_FOOTER_WINDOW);
              fetchEnd = total - 1;
            } else {
              fetchEnd = Math.min(total - 1, s + __SSC_READ_AHEAD - 1);
            }
          }
          __sscOrigSetHdr.call(this, "Range", "bytes=" + fetchStart + "-" + fetchEnd);
          const res = __sscOrigSend.apply(this, args);
          if ((this.status === 206 || this.status === 200) && this.response && this.response.byteLength !== undefined) {
            const fullBuf = this.response;
            if (fullBuf.byteLength === fetchEnd - fetchStart + 1) {
              __sscCacheStore(this.__sscUrl, fetchStart, fetchEnd, fullBuf);
              if (fetchStart !== s || fetchEnd !== e) {
                const sliced = fullBuf.slice(s - fetchStart, e - fetchStart + 1);
                this.__sscFakeCL = String(wantLen);
                Object.defineProperty(this, "response", { get: () => sliced, configurable: true });
              }
            }
          }
          return res;
        }
        __sscOrigSetHdr.call(this, "Range", this.__sscRange);
      }
      return __sscOrigSend.apply(this, args);
    };
    importScripts(${JSON.stringify(bundle.mainWorker)});
  `;
  const workerBlob = new Blob([workerPrelude], {
    type: "text/javascript",
  });
  const workerUrl = URL.createObjectURL(workerBlob);
  const worker = new Worker(workerUrl);
  const logger = new duckdb.ConsoleLogger(duckdb.LogLevel.WARNING);
  const db = new duckdb.AsyncDuckDB(logger, worker);
  await db.instantiate(bundle.mainModule, bundle.pthreadWorker);
  URL.revokeObjectURL(workerUrl);

  // DuckDB-Wasm 1.32.0 defaults to full HTTP downloads unless explicitly disabled here.
  await db.open({
    filesystem: {
      reliableHeadRequests: true,
      allowFullHTTPReads: false,
      forceFullHTTPReads: false,
    },
  });

  const conn = await db.connect();
  state.duckdb = duckdb;
  state.db = db;
  state.conn = conn;
  state.worker = worker;
}

async function fetchManifestAndCoverage() {
  const manifestUrl = parseManifestUrl();
  const resp = await fetchWith429Retry(manifestUrl, { cache: "no-cache" });
  if (!resp.ok) {
    throw new Error(`Failed to fetch manifest (${resp.status}) from ${manifestUrl}`);
  }
  const manifest = await resp.json();
  const base = manifest.data_base_url || "./";
  const files = manifest.files || [];
  const coverage = files.find((f) => f.role === "coverage" || f.name === "coverage.parquet");
  let coverageBuf = null;
  if (coverage && (!coverage.bytes || coverage.bytes < 5 * 1024 * 1024)) {
    const covUrl = resolveFileUrl(manifestUrl, base, coverage.name);
    const covResp = await fetchWith429Retry(covUrl);
    if (!covResp.ok) {
      throw new Error(`Failed to fetch coverage.parquet (${covResp.status}) from ${covUrl}`);
    }
    coverageBuf = new Uint8Array(await covResp.arrayBuffer());
  }
  return { manifestUrl, manifest, coverageBuf };
}

async function loadManifestAndRegister(prefetched = null) {
  const { manifestUrl, manifest, coverageBuf } = prefetched || (await fetchManifestAndCoverage());
  state.manifestUrl = manifestUrl;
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
  const resolvedDoi = effectiveZenodoDoi(manifest, state.manifestUrl);
  const doi = resolvedDoi ? `DOI: ${resolvedDoi}` : "Zenodo DOI pending full 16.6-yr run";
  $("footer-doi").textContent = doi;

  const switcher = $("btn-switch-dataset");
  if (switcher) switcher.hidden = true;
  if (manifest.is_demo) {
    $("demo-banner-title").textContent = "Prototype dataset:";
    $("demo-banner-text").textContent = `${manifest.dataset_label}. ${manifest.pilot_note || ""} Use ?manifest=<url> to load another manifest.`;
    $("demo-banner").hidden = false;
    $("notice-dataset").textContent = " on a sample dataset (with solar imagery)";
  } else if (manifest.catalogue_version && /^catalog-v0\./.test(String(manifest.catalogue_version))) {
    $("demo-banner-title").textContent = `${manifest.catalogue_version} preview:`;
    const host = new URL(state.manifestUrl).host;
    $("demo-banner-text").textContent = `${manifest.dataset_label || ""} Served directly from ${host}.`;
    $("demo-banner").hidden = false;
    $("notice-dataset").textContent = ` on ${manifest.catalogue_version} preview`;
  } else {
    $("demo-banner").hidden = true;
    $("notice-dataset").textContent = "";
  }

  if (manifest.helioviewer_check_closest_image) {
    $("meta-closest").textContent = "Checking nearest HMI image…";
  } else {
    $("meta-closest").textContent = "Nearest HMI image";
  }

  // Show an explicit indicator when loading a cross-origin manifest URL.
  const manifestUrlObj = new URL(state.manifestUrl);
  const existingExt = document.querySelector("#dev-banner .notice-ext");
  if (existingExt) existingExt.remove();
  if (manifestUrlObj.origin !== window.location.origin) {
    const extBadge = document.createElement("span");
    extBadge.className = "notice-ext";
    extBadge.textContent = `External manifest: ${manifestUrlObj.host}`;
    const devBanner = $("dev-banner");
    if (devBanner) devBanner.insertBefore(extBadge, devBanner.querySelector(".notice-actions"));
  }

  // Provide manifest-verified byte sizes to the Worker shim for Zenodo /content URLs
  // (Zenodo omits Content-Length/Accept-Ranges from CORS expose headers and returns 200 on HEAD Range).
  const sizeEntries = [];
  for (const entry of [state.files.regions, ...state.files.spots, state.files.coverage]) {
    if (entry && entry.url && Number.isFinite(Number(entry.bytes)) && Number(entry.bytes) > 0 && zenodoRecordFromUrl(entry.url)) {
      sizeEntries.push([entry.url, Number(entry.bytes)]);
    }
  }
  if (sizeEntries.length && state.worker) {
    state.worker.postMessage({ __sscFileSizes: sizeEntries });
  }

  // Register large tables strictly for HTTP Range (allowFullHTTPReads=false in initDuckDb).
  // Register compact coverage.parquet (< 5 MiB) directly from the pre-fetched buffer.
  state.registeredShards = new Set();
  await state.db.registerFileURL(
    "regions_enriched.parquet",
    state.files.regions.url,
    state.duckdb.DuckDBDataProtocol.HTTP,
    true
  );
  if (state.files.coverage) {
    if (coverageBuf) {
      await state.db.registerFileBuffer("coverage.parquet", coverageBuf);
    } else {
      await state.db.registerFileURL(
        "coverage.parquet",
        state.files.coverage.url,
        state.duckdb.DuckDBDataProtocol.HTTP,
        true
      );
    }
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

  // Discovered lazily from loaded rows so boot never triggers a full-table scan on regions_enriched.parquet.
  state.hasMagnetogramMean = false;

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
  let rows = [];
  if (state.coverageSchema?.isSscSchema) {
    // Build the slot calendar strictly from compact coverage.parquet so boot never downloads
    // or scans the entire regions_enriched.parquet table (which grows to hundreds of MB on v1.0).
    const stageExpr = state.coverageSchema.hasStage ? "stage" : "NULL AS stage";
    const covRows = await runQuery(`
      SELECT
        requested_utc,
        time_utc,
        status,
        ${stageExpr},
        reason,
        flags,
        regions,
        ${state.coverageSchema.countCol} AS meas_count
      FROM 'coverage.parquet'
      ORDER BY requested_utc ASC
    `);
    for (const c of covRows) {
      const obsIso = normalizeCoverageIso(c.time_utc);
      const reqIso = normalizeCoverageIso(c.requested_utc);
      const timeIso = obsIso || reqIso;
      if (!timeIso) continue;
      rows.push({
        time_iso: timeIso,
        time_ms: Date.parse(timeIso),
        requested_iso: reqIso,
        has_obs_time: Boolean(obsIso),
        status: c.status ? String(c.status) : null,
        stage: c.stage ? String(c.stage) : null,
        reason: c.reason ? String(c.reason) : null,
        flags: c.flags ? String(c.flags) : null,
        regions: num(c.regions) || 0,
        meas_count: num(c.meas_count) || 0,
        spots: null,
        area_msh: null,
      });
    }
    rows.sort((a, b) => a.time_ms - b.time_ms);
  } else {
    rows = await runQuery(`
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
  }

  state.slots = rows;
  state.slotByIso = new Map(rows.map((s) => [s.time_iso, s]));
  state.useDayPicker = rows.length > 60;
  state.detectionsOnly = false;
  $("toggle-detections-only").checked = false;

  const hasNonDetection = rows.some((s) => !isDetectionSlot(s));
  $("select-day").hidden = !state.useDayPicker;
  $("wrap-detections-only").hidden = !(state.useDayPicker && hasNonDetection);
  $("select-slot").classList.toggle("is-time-only", state.useDayPicker);

  // Prefer URL ?date=..., else 2023-07-01, else curated catalog-v0.2 showcase slot with live Helioviewer HMI support
  // (2011-03-08T05:23:44Z: highest total area 1,717 MSH, bipolar NOAA 11166 near disc centre at mu=0.94),
  // else the richest slot inside Helioviewer HMI coverage (>= 2010-12-06T06:53:41Z), else any slot.
  const params = new URLSearchParams(window.location.search);
  const reqDate = params.get("date");
  const reqNoaa = params.get("noaa");
  state.initialNoaaParam = reqNoaa && /^\d+$/.test(reqNoaa.trim()) ? Number(reqNoaa.trim()) : null;
  let initial = null;
  if (reqDate && rows.length) {
    initial = findNearestSlot(parseUtcInput(reqDate), rows);
  }
  if (!initial) {
    initial = rows.find((s) => s.time_iso.startsWith("2023-07-01"));
  }
  if (!initial) {
    initial = rows.find((s) => s.time_iso.startsWith("2011-03-08T05:23:44"));
  }
  if (!initial && rows.length) {
    const hvRows = rows.filter((s) => Number.isFinite(s.time_ms) && s.time_ms >= HV_HMI_EARLIEST_MS && isDetectionSlot(s));
    const pool = hvRows.length ? hvRows : rows;
    initial = pool.reduce((best, cur) => (slotScore(cur) > slotScore(best) ? cur : best), pool[0]);
  }

  // Date bounds for date picker and filter inputs (include actual exposure date for prev-day 23:59:53 slots).
  if (rows.length) {
    const allDates = rows
      .flatMap((s) => [s.time_iso?.slice(0, 10), s.requested_iso?.slice(0, 10)])
      .filter((d) => typeof d === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d))
      .sort();
    const minDate = allDates[0] || rows[0].time_iso.slice(0, 10);
    const maxDate = allDates[allDates.length - 1] || rows[rows.length - 1].time_iso.slice(0, 10);
    $("select-day").min = minDate;
    $("select-day").max = maxDate;
    $("filter-date-from").min = minDate;
    $("filter-date-from").max = maxDate;
    $("filter-date-to").min = minDate;
    $("filter-date-to").max = maxDate;
  }

  state.selectedSlotIso = initial ? initial.time_iso : null;
  state.selectedDay = initial ? slotDayKey(initial) : null;

  // Give visitors immediate context when a high-cadence preview has mostly quiet/solar-minimum slots.
  if (state.useDayPicker && state.manifest?.catalogue_version && /^catalog-v0\./.test(String(state.manifest.catalogue_version))) {
    const detCount = rows.filter(isDetectionSlot).length;
    $("notice-dataset").textContent = ` on ${state.manifest.catalogue_version} preview (${detCount.toLocaleString("en-US")}/${rows.length.toLocaleString("en-US")} slots have spots)`;
  }

  rebuildSlotPickers();
  syncSlotControls();
  syncFilterFormControls();
}

function slotDayKey(s) {
  // Group by requested cadence day so 23:59:53 obs times stay with their 00:00 UTC day.
  return (s.requested_iso || s.time_iso || "").slice(0, 10);
}

function isDetectionSlot(s) {
  if (s.status === "detections") return true;
  if (s.status && s.status !== "detections") return false;
  return (num(s.spots) || 0) > 0;
}

function slotScore(s) {
  if (s.spots !== null && s.spots !== undefined) {
    return (num(s.spots) || 0) * 1000 + (num(s.area_msh) || 0) + (num(s.regions) || 0);
  }
  return (isDetectionSlot(s) ? 1e9 : 0) + (num(s.meas_count) || 0) * 10 + (num(s.regions) || 0);
}

function formatSlotOptionText(s, timeOnly) {
  const hasRegions = !s.status || s.status === "detections" || s.status === "no_spots";
  let suffix;
  if (!hasRegions) {
    suffix = `[${s.status}]`;
  } else if (s.spots !== null && s.spots !== undefined) {
    suffix = `(${s.regions} AR · ${s.spots} sp)`;
  } else if (s.status === "detections") {
    suffix = `(${s.regions} AR · det)`;
  } else {
    suffix = `(${s.regions} AR · quiet)`;
  }
  let ts;
  if (timeOnly) {
    const prevDay = s.time_iso.slice(0, 10) !== slotDayKey(s);
    ts = `${s.time_iso.slice(11, 16)} UTC${prevDay ? " (prev day)" : ""}`;
  } else {
    ts = fmtShortUtc(s.time_iso);
  }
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
  // Keep scrubber scoped to the active 1-day range when browsing multi-day archives.
  if (state.useDayPicker) {
    const scrubber = $("slot-scrubber");
    scrubber.min = "0";
    scrubber.max = String(Math.max(0, list.length - 1));
  }
}

function findNearestSlot(targetMs, list = state.slots) {
  if (!Number.isFinite(targetMs) || !list.length) return null;
  let best = list[0];
  let bestDiff = Math.abs(best.time_ms - targetMs);
  for (const s of list) {
    const diff = Math.abs(s.time_ms - targetMs);
    if (diff < bestDiff) {
      best = s;
      bestDiff = diff;
    }
  }
  return best;
}

function syncSlotControls() {
  let activeList = state.navSlots.length ? state.navSlots : state.slots;
  if (
    state.detectionsOnly
    && state.selectedSlotIso
    && !activeList.some((s) => s.time_iso === state.selectedSlotIso)
  ) {
    state.detectionsOnly = false;
    $("toggle-detections-only").checked = false;
    rebuildSlotPickers();
    activeList = state.navSlots.length ? state.navSlots : state.slots;
  }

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

  const dayList = state.useDayPicker
    ? (state.days.find((d) => d.day === state.selectedDay)?.list || [])
    : activeList;
  const idx = activeList.findIndex((s) => s.time_iso === state.selectedSlotIso);
  const scrubIdx = state.useDayPicker
    ? dayList.findIndex((s) => s.time_iso === state.selectedSlotIso)
    : idx;
  if (idx >= 0) {
    $("select-slot").value = state.selectedSlotIso;
    if (scrubIdx >= 0) {
      $("slot-scrubber").max = String(Math.max(0, dayList.length - 1));
      $("slot-scrubber").value = String(scrubIdx);
      $("scrubber-readout").textContent = `${scrubIdx + 1} / ${dayList.length}`;
    }
    $("input-utc-snap").value = state.selectedSlotIso.slice(0, 16);
    $("btn-prev-slot").disabled = idx === 0;
    $("btn-next-slot").disabled = idx === activeList.length - 1;
  } else {
    $("btn-prev-slot").disabled = true;
    $("btn-next-slot").disabled = true;
  }
  $("meta-utc").textContent = state.selectedSlotIso ? fmtShortUtc(state.selectedSlotIso) : "-";
  updateHelioviewerDeepLink();
  syncUrlParams();
}

function readFilterForm() {
  const noaaRaw = $("filter-noaa").value.trim();
  const harpRaw = $("filter-harp").value.trim();
  const minAreaRaw = $("filter-min-area").value.trim();
  const dateFrom = $("filter-date-from").value.trim();
  const dateTo = $("filter-date-to").value.trim();
  const hideUnsplit = $("filter-hide-unsplit").checked;
  const hideLimb = $("filter-hide-limb").checked;
  const scope = $("filter-scope").value === "all" ? "all" : "slot";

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

function writeFilterForm(f) {
  $("filter-noaa").value = f.noaa !== null ? String(f.noaa) : "";
  $("filter-harp").value = f.harpnum !== null ? String(f.harpnum) : "";
  $("filter-min-area").value = f.minArea !== null ? String(f.minArea) : "";
  $("filter-date-from").value = f.dateFrom || "";
  $("filter-date-to").value = f.dateTo || "";
  $("filter-hide-unsplit").checked = Boolean(f.hideUnsplit);
  $("filter-hide-limb").checked = Boolean(f.hideLimb);
  $("filter-scope").value = f.scope === "all" ? "all" : "slot";
  syncFilterFormControls();
}

function syncFilterFormControls() {
  const isSlot = $("filter-scope").value !== "all";
  $("filter-date-from").disabled = isSlot;
  $("filter-date-to").disabled = isSlot;
  const hint = $("filter-dates-hint");
  if (hint) hint.hidden = !isSlot;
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
  if (!forceSlotIso && f.scope === "all") {
    if (f.dateFrom) clauses.push(`time >= ${sqlTsExpr(`${f.dateFrom}T00:00:00Z`)}`);
    if (f.dateTo) clauses.push(`time <= ${sqlTsExpr(`${f.dateTo}T23:59:59.999999Z`)}`);
  }
  if (f.hideUnsplit) clauses.push(`COALESCE(unsplit_spots, 0) = 0`);
  if (f.hideLimb) clauses.push(`NOT contains(COALESCE(quality_flags, ''), 'near_limb')`);
  return clauses;
}

function countActiveFilters(f) {
  let n = 0;
  if (f.noaa !== null) n++;
  if (f.harpnum !== null) n++;
  if (f.minArea !== null && f.minArea > 0) n++;
  if (f.scope === "all") {
    if (f.dateFrom) n++;
    if (f.dateTo) n++;
  }
  if (f.hideUnsplit) n++;
  if (f.hideLimb) n++;
  return n;
}

function selectSqlForRegions(whereSql, { orderBy = true, includeTimeIso = true, limit = null, offset = 0 } = {}) {
  const orderCol = SORTABLE_COLS.has(state.sort.col) ? state.sort.col : "area_msh";
  const orderDir = state.sort.dir === "asc" ? "ASC" : "DESC";
  const orderClause = orderBy ? `ORDER BY ${orderCol} ${orderDir} NULLS LAST, noaa ASC` : "";
  const limitClause = limit !== null ? `LIMIT ${Math.max(1, Math.floor(limit))} OFFSET ${Math.max(0, Math.floor(offset))}` : "";
  const selectCols = includeTimeIso
    ? `strftime(CAST(time AS TIMESTAMP), '%Y-%m-%dT%H:%M:%SZ') AS time_iso,\n      ${EXPORT_COLUMNS.join(",\n      ")}`
    : EXPORT_COLUMNS.join(",\n      ");
  return `
    SELECT
      ${selectCols}
    FROM 'regions_enriched.parquet'
    WHERE ${whereSql}
    ${orderClause}
    ${limitClause}
  `.trim();
}

function renderRegionsPager() {
  const pager = $("regions-pager");
  if (!pager) return;
  const f = state.appliedFilters;
  const total = state.tableTotalRows;
  if (f.scope !== "all" || total <= TABLE_PAGE_SIZE) {
    pager.hidden = true;
    return;
  }
  const start = state.tableOffset + 1;
  const end = Math.min(total, state.tableOffset + state.tableRows.length);
  $("regions-pager-info").textContent = `Showing ${fmtInt(start)}-${fmtInt(end)} of ${fmtInt(total)}`;
  $("btn-regions-prev").disabled = state.tableOffset <= 0;
  $("btn-regions-next").disabled = state.tableOffset + TABLE_PAGE_SIZE >= total;
  pager.hidden = false;
}

async function refreshDataAndView({ reloadImage = true } = {}) {
  if (!state.conn) return;
  const reqId = (state.refreshRequestId = (state.refreshRequestId || 0) + 1);
  const f = state.appliedFilters;
  const nFilters = countActiveFilters(f);
  $("active-filter-count").textContent = String(nFilters);
  $("active-filter-count").hidden = nFilters === 0;
  $("regions-table").classList.toggle("scope-slot", f.scope === "slot");

  // Kick off the full-disc Helioviewer image and coverage banner immediately so imagery loads
  // in parallel with DuckDB queries instead of waiting seconds behind regions + spots.
  updateCoverageBanner();
  if (reloadImage) {
    state.slotRows = [];
    renderOverlay();
    loadHelioviewerImage();
    maybeCheckClosestImage();
  }

  // 1. Always fetch overlay rows for the currently selected UTC slot (date range does not apply to slot view).
  const slotClauses = buildWhereClauses(f, state.selectedSlotIso);
  const slotWhere = slotClauses.length ? slotClauses.join(" AND ") : "1 = 1";
  const slotSql = selectSqlForRegions(slotWhere);
  const cacheKey = `${state.selectedSlotIso}|${slotSql}`;
  const cachedSlotRows = state.slotRowsCache.get(cacheKey);
  let slotRows;
  if (cachedSlotRows) {
    slotRows = cachedSlotRows;
    state.slotRowsCache.delete(cacheKey);
    state.slotRowsCache.set(cacheKey, cachedSlotRows);
  } else {
    slotRows = await runQuery(slotSql);
    if (reqId !== state.refreshRequestId) return;
    state.slotRowsCache.set(cacheKey, slotRows);
    while (state.slotRowsCache.size > 24) {
      state.slotRowsCache.delete(state.slotRowsCache.keys().next().value);
    }
  }
  state.slotRows = slotRows;
  if (!state.hasMagnetogramMean && state.slotRows.some((r) => num(r.mean_field_g) !== null)) {
    state.hasMagnetogramMean = true;
  }

  // 2. Fetch table rows according to table scope (paginated in "all" mode to avoid freezing large releases).
  const tableClauses = buildWhereClauses(f, null);
  const tableWhere = tableClauses.length ? tableClauses.join(" AND ") : "1 = 1";
  state.lastWhereSql = tableWhere;
  state.lastExportRegionSql = selectSqlForRegions(tableWhere, { orderBy: true, includeTimeIso: false });
  if (f.scope === "slot") {
    state.lastRegionSql = selectSqlForRegions(tableWhere);
    state.tableRows = state.slotRows;
    state.tableTotalRows = state.slotRows.length;
    state.tableDistinctNoaa = new Set(state.slotRows.map((r) => r.noaa)).size;
    state.tableDistinctSlots = state.slotRows.length ? 1 : 0;
    state.tableMaxArea = null;
    state.tableOffset = 0;
  } else {
    const aggRows = await runQuery(`
      SELECT
        COUNT(*) AS total_rows,
        COUNT(DISTINCT noaa) AS distinct_noaa,
        COUNT(DISTINCT time) AS distinct_slots,
        MAX(area_msh) AS max_area
      FROM 'regions_enriched.parquet'
      WHERE ${tableWhere}
    `);
    if (reqId !== state.refreshRequestId) return;
    const agg = aggRows[0] || {};
    state.tableTotalRows = num(agg.total_rows) || 0;
    state.tableDistinctNoaa = num(agg.distinct_noaa) || 0;
    state.tableDistinctSlots = num(agg.distinct_slots) || 0;
    state.tableMaxArea = num(agg.max_area);
    if (state.tableOffset >= state.tableTotalRows) {
      state.tableOffset = state.tableTotalRows > 0
        ? Math.floor((state.tableTotalRows - 1) / TABLE_PAGE_SIZE) * TABLE_PAGE_SIZE
        : 0;
    }
    state.lastRegionSql = selectSqlForRegions(tableWhere, {
      orderBy: true,
      includeTimeIso: true,
      limit: TABLE_PAGE_SIZE,
      offset: state.tableOffset,
    });
    const tableRows = await runQuery(state.lastRegionSql);
    if (reqId !== state.refreshRequestId) return;
    state.tableRows = tableRows;
  }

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
  renderRegionsPager();
  renderOverlay();

  // Keep selected region in sync if still visible; otherwise default-select ?noaa= match or largest group in this slot.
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
    const urlMatch = state.initialNoaaParam !== null
      ? state.slotRows.find((r) => Number(r.noaa) === state.initialNoaaParam)
      : null;
    state.initialNoaaParam = null;
    if (urlMatch) {
      selectRegion(urlMatch, { scroll: false });
    } else {
      autoSelectLargest();
    }
  }

  scheduleNeighborPrefetch();
}

function scheduleNeighborPrefetch() {
  clearTimeout(state.prefetchTimer);
  if (!state.bootComplete || !state.selectedSlotIso) return;
  if (navigator.connection?.saveData) return;
  const activeSlot = state.selectedSlotIso;
  const activeFilter = state.appliedFilters;
  const activeLayer = state.layerSourceId;
  state.prefetchTimer = setTimeout(async () => {
    if (state.selectedSlotIso !== activeSlot) return;
    const list = state.navSlots.length ? state.navSlots : state.slots;
    const idx = list.findIndex((s) => s.time_iso === activeSlot);
    if (idx < 0) return;
    const neighbors = [list[idx + 1], list[idx - 1]].filter(Boolean);
    // Warm browser HTTP cache for full-disc Helioviewer PNGs on slot+1 and slot-1.
    for (const nb of neighbors) {
      if (isBeforeHelioviewerHmi(nb.time_iso)) continue;
      const url = buildHelioviewerUrl(nb.time_iso, activeLayer, state.view);
      if (state.imageCache.has(url) || state.prefetchedImages.has(url)) continue;
      state.prefetchedImages.add(url);
      if (state.prefetchedImages.size > 60) {
        state.prefetchedImages.delete(state.prefetchedImages.values().next().value);
      }
      const pre = new Image();
      pre.decoding = "async";
      pre.referrerPolicy = "no-referrer";
      pre.src = url;
    }
    // Prefetch 1-second regions_enriched rows for slot+1 only (gentle on Zenodo rate limits).
    const nextSlot = list[idx + 1];
    if (nextSlot && activeFilter.scope === "slot") {
      const nbClauses = buildWhereClauses(activeFilter, nextSlot.time_iso);
      const nbSql = selectSqlForRegions(nbClauses.length ? nbClauses.join(" AND ") : "1 = 1");
      const nbKey = `${nextSlot.time_iso}|${nbSql}`;
      if (!state.slotRowsCache.has(nbKey)) {
        try {
          const rows = await runQuery(nbSql);
          if (state.selectedSlotIso !== activeSlot) return;
          state.slotRowsCache.set(nbKey, rows);
          while (state.slotRowsCache.size > 24) {
            state.slotRowsCache.delete(state.slotRowsCache.keys().next().value);
          }
        } catch { /* best-effort background prefetch */ }
      }
    }
  }, 500);
}

function isUnmeasuredSlotStatus(status) {
  return Boolean(status) && status !== "detections" && status !== "no_spots";
}

function dedupeFlagsWithCounts(flags) {
  const counts = new Map();
  for (const raw of flags) {
    const label = String(raw ?? "").trim();
    if (!label) continue;
    counts.set(label, (counts.get(label) || 0) + 1);
  }
  return [...counts.entries()].map(([label, count]) => (count > 1 ? `${label} (×${count})` : label));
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
    const isGap = GAP_COVERAGE_STATUSES.has(previewStatus);
    banner.classList.toggle("banner-warn", isGap);
    banner.classList.toggle("banner-info", !isGap);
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
  const flagSummary = Array.isArray(flags) ? dedupeFlagsWithCounts(flags) : [];

  if (cov.status !== "detections" || flagSummary.length > 0) {
    const isGap = GAP_COVERAGE_STATUSES.has(cov.status);
    banner.classList.toggle("banner-warn", isGap);
    banner.classList.toggle("banner-info", !isGap);
    const label = COVERAGE_LABELS[cov.status] || cov.status;
    $("coverage-banner-title").textContent = `Coverage status: ${cov.status}`;
    const parts = [label];
    if (cov.stage) parts.push(`Stage: ${cov.stage}`);
    if (cov.reason) parts.push(`Reason: ${cov.reason}`);
    if (flagSummary.length) parts.push(`Flags: ${flagSummary.join(", ")}`);
    if (isGap) parts.push("Missing/failed slots are never shown as zero measurements.");
    $("coverage-banner-text").textContent = parts.join(" · ");
    banner.hidden = false;
  } else {
    banner.hidden = true;
  }
}

function updateSummaryStats() {
  const f = state.appliedFilters;
  const rowsLabel = $("stat-regions-label");
  const spotsLabel = $("stat-spots-label");

  if (f.scope === "all") {
    $("stat-regions").textContent = fmtInt(state.tableTotalRows);
    if (rowsLabel) rowsLabel.textContent = state.tableTotalRows === 1 ? "row" : "rows";
    $("stat-spots").textContent = fmtInt(state.tableDistinctNoaa);
    if (spotsLabel) spotsLabel.textContent = state.tableDistinctNoaa === 1 ? "NOAA AR" : "NOAA ARs";
    $("stat-area").textContent = state.tableMaxArea !== null
      ? `peak ${Math.round(state.tableMaxArea).toLocaleString("en-US")} MSH`
      : "-";
    $("stat-query").textContent = state.lastQueryMs !== null ? `${state.lastQueryMs.toFixed(1)} ms` : "-";
    return;
  }

  const rows = state.tableRows;
  const slotMeta = state.slotByIso.get(state.selectedSlotIso);
  const unmeasured = rows.length === 0 && isUnmeasuredSlotStatus(slotMeta?.status);

  if (unmeasured) {
    $("stat-regions").textContent = "-";
    if (rowsLabel) rowsLabel.textContent = "regions";
    $("stat-spots").textContent = "-";
    if (spotsLabel) spotsLabel.textContent = "spots";
    $("stat-area").textContent = "-";
    $("stat-query").textContent = state.lastQueryMs !== null ? `${state.lastQueryMs.toFixed(1)} ms` : "-";
    return;
  }

  const totalSpots = rows.reduce((s, r) => s + (num(r.spots) || 0), 0);
  const allAreasFinite = rows.every((r) => num(r.area_msh) !== null);
  const totalArea = allAreasFinite ? rows.reduce((s, r) => s + (num(r.area_msh) || 0), 0) : null;

  $("stat-regions").textContent = rows.length.toLocaleString("en-US");
  if (rowsLabel) rowsLabel.textContent = rows.length === 1 ? "region" : "regions";
  $("stat-spots").textContent = totalSpots.toLocaleString("en-US");
  if (spotsLabel) spotsLabel.textContent = totalSpots === 1 ? "spot" : "spots";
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
  if (!state.selectedSlotIso || isBeforeHelioviewerHmi(state.selectedSlotIso)) {
    link.href = "https://helioviewer.org/";
    link.title = state.selectedSlotIso
      ? "Helioviewer HMI archive starts 2010-12-06 06:53 UTC"
      : "";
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
  link.title = "Open this observation on Helioviewer.org";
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
    parts.push(`<text class="ov-schem-ring-label" x="${c.x.toFixed(1)}" y="${(c.y - rMu03 + 16).toFixed(1)}">μ = 0.3</text>`);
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
    let msg;
    if (slotMeta && isUnmeasuredSlotStatus(slotMeta.status)) {
      msg = `${slotMeta.status}${slotMeta.reason ? ` · ${slotMeta.reason}` : ""}`;
    } else if (slotMeta && (num(slotMeta.spots) || 0) > 0 && countActiveFilters(state.appliedFilters) > 0) {
      msg = "Regions at this slot are hidden by active filters";
    } else {
      msg = "No detected spots at this slot";
    }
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
    parts.push(`<g class="${cls}" data-key="${escapeHtml(key)}" tabindex="0" role="button" aria-label="NOAA ${escapeHtml(r.noaa)}, HARP ${escapeHtml(r.harpnum)}, ${escapeHtml(fmt(r.area_msh))} MSH">`);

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
    el.addEventListener("click", () => selectRegion(r, { scroll: false }));
    el.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        selectRegion(r, { scroll: false });
      }
    });
  });
}

function showTooltip(r, ev) {
  const tt = $("hv-tooltip");
  const unsplitNote = num(r.unsplit_spots) > 0
    ? `<div class="tt-note">⚠ ${escapeHtml(r.unsplit_spots)} of ${escapeHtml(r.spots)} spot(s) are <code>unsplit</code>; umbral absence is not physically proven.</div>`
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
  const isCanonical25 = String(state.manifest?.schema_version || "") === "2.5" && !state.manifest?.is_demo;
  let cols = [];
  if (!isCanonical25) {
    try {
      const rows = await runQuery(`DESCRIBE SELECT * FROM 'regions_enriched.parquet'`);
      cols = rows.map((r) => ({ name: String(r.column_name), type: String(r.column_type || "") }));
    } catch (err) {
      console.warn("Active-region schema discovery failed; falling back to default column list.", err);
    }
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
      const isSorted = sortable && state.sort.col === c;
      const sortCls = isSorted
        ? (state.sort.dir === "asc" ? " sort-asc" : " sort-desc")
        : "";
      const cls = [
        c === "time" ? "col-time" : "",
        isNumericRegionCol(c) && c !== "noaa" && c !== "harpnum" ? "num" : "",
      ].filter(Boolean).join(" ") + sortCls;
      const ariaSort = sortable
        ? ` aria-sort="${isSorted ? (state.sort.dir === "asc" ? "ascending" : "descending") : "none"}"`
        : "";
      const sortAttr = sortable ? ` data-sort="${escapeHtml(c)}" tabindex="0"${ariaSort}` : "";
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
    const f = state.appliedFilters;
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
            c === "quality_flags" ? "col-flags" : "",
            isNumericRegionCol(c) && c !== "noaa" && c !== "harpnum" ? "num" : "",
          ].filter(Boolean).join(" ");
          return `<td${cls ? ` class="${cls}"` : ""}>${fmtRegionCell(c, r)}</td>`;
        })
        .join("");
      return `<tr class="${selected}" data-key="${escapeHtml(k)}" tabindex="0" aria-selected="${selected ? "true" : "false"}" title="HARP ${escapeHtml(r.harpnum)} · ${fmtInt(r.umbrae)} umbrae">${cells}</tr>`;
    })
    .join("");

  tbody.querySelectorAll("tr[data-key]").forEach((tr) => {
    const open = () => {
      const r = byKey.get(tr.dataset.key);
      if (r) selectRegion(r, { scroll: window.innerWidth <= 1160 });
    };
    tr.addEventListener("click", open);
    tr.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        open();
      }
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
  const spotsSub = $("spots-subtitle");

  const view = computeCutoutView(r);
  if (!r || !view) {
    state.cutoutView = null;
    state.cutoutActual = { cont: null, mag: null };
    if (r) {
      state.cutoutRequestKey = regionKey(r);
      titleEl.textContent = `NOAA ${r.noaa}`;
      subEl.textContent = `HARP ${r.harpnum} · ${fmtShortUtc(r.time_iso)} · quiet patch (no spots)`;
      if (spotsSub) spotsSub.textContent = "No detected sunspots in this quiet region";
    } else {
      state.cutoutRequestKey = null;
      titleEl.textContent = "No region selected";
      subEl.textContent = "No active region at this date";
      if (spotsSub) spotsSub.textContent = "Individual sunspots of the selected region · hover a row to find it on the cutouts";
    }
    const msgText = r
      ? "No detected spots in this region (centroid coordinates are NULL)."
      : "No drawable active region at this slot";
    const metaText = r ? "quiet patch" : "-";
    for (const label of ["cont", "mag"]) {
      const img = $(`cutout-${label}-img`);
      const msg = $(`cutout-${label}-msg`);
      const meta = $(`cutout-${label}-meta`);
      img.removeAttribute("src");
      img.dataset.url = "";
      img.dataset.loaded = "false";
      msg.textContent = msgText;
      msg.hidden = false;
      meta.textContent = metaText;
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

  const shouldLoadNow = isCutoutsNearViewport();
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
    if (img.dataset.url === url && (img.getAttribute("src") || img.dataset.pendingUrl === url)) {
      if (shouldLoadNow && img.dataset.pendingUrl === url) {
        delete img.dataset.pendingUrl;
        img.src = url;
      }
      renderCutoutSpotLabels();
      continue;
    }

    state.cutoutActual[slotKey] = null;
    svg.innerHTML = "";
    img.dataset.url = url;
    img.dataset.loaded = "false";
    msg.textContent = shouldLoadNow ? "Loading…" : "Scroll down to load cutout";
    msg.hidden = false;
    meta.textContent = shouldLoadNow ? `${view.imageScale.toFixed(2)}″/px · loading…` : `${view.imageScale.toFixed(2)}″/px · deferred`;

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
    if (shouldLoadNow) {
      delete img.dataset.pendingUrl;
      img.src = url;
    } else {
      img.removeAttribute("src");
      img.dataset.pendingUrl = url;
    }
  }
}

function isCutoutsNearViewport() {
  if (state.cutoutsVisible || typeof IntersectionObserver === "undefined") return true;
  const panel = $("cutouts-panel");
  if (!panel) return true;
  const rect = panel.getBoundingClientRect();
  return rect.top < window.innerHeight && rect.bottom > 0;
}

function flushPendingCutouts() {
  state.cutoutsVisible = true;
  for (const domKey of ["cont", "mag"]) {
    const img = $(`cutout-${domKey}-img`);
    const msg = $(`cutout-${domKey}-msg`);
    if (img && img.dataset.pendingUrl) {
      const url = img.dataset.pendingUrl;
      delete img.dataset.pendingUrl;
      if (msg && msg.textContent === "Scroll down to load cutout") msg.textContent = "Loading…";
      img.src = url;
    }
  }
}

function setupCutoutObserver() {
  const panel = $("cutouts-panel");
  if (!panel || typeof IntersectionObserver === "undefined") {
    state.cutoutsVisible = true;
    return;
  }
  state.cutoutObserver = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        state.cutoutsVisible = true;
        flushPendingCutouts();
      } else {
        state.cutoutsVisible = false;
      }
    },
    { rootMargin: "0px" }
  );
  state.cutoutObserver.observe(panel);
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
      const fanAngles = [0, 22, -22, 44, -44, 68, -68, 96, -96, 128, -128, 165];
      for (let attempt = 0; attempt < fanAngles.length; attempt += 1) {
        const ang = (fanAngles[attempt] * Math.PI) / 180;
        const cosA = Math.cos(ang);
        const sinA = Math.sin(ang);
        const dx = baseDx * cosA - baseDy * sinA;
        const dy = baseDx * sinA + baseDy * cosA;
        const len = baseLen + Math.floor(attempt / 2) * 9;

        const qx = Math.max(8, Math.min(W - 8, p.x + dx * len));
        const qy = Math.max(10, Math.min(H - 36, p.y + dy * len));
        const alignRight = dx >= 0;
        const rawTx = qx + dx * 3;
        const tx = alignRight
          ? Math.max(4, Math.min(W - 4 - boxW, rawTx))
          : Math.max(4 + boxW, Math.min(W - 4, rawTx));
        const ty = Math.max(8 + boxH / 2, Math.min(H - 34 - boxH / 2, qy + dy * 3));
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
    syncUrlParams();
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
    syncUrlParams();
  }

  renderDetailCard(r);
  loadCutouts(r);
  if (scroll) {
    flushPendingCutouts();
    $("cutouts-panel").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  loadSpotDrilldown();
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
  const meanB = num(r.mean_field_g);
  const magNote = meanB !== null ? `${fmt(meanB, 1)} G` : "NULL";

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
  const isCanonical25 = String(state.manifest?.schema_version || "") === "2.5" && !state.manifest?.is_demo;
  let cols = [];
  if (first && !isCanonical25) {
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
  const colNames = new Set(cols.map((c) => c.name));
  if (
    colNames.has("feature_id")
    && colNames.has("obs_type")
    && colNames.has("mean")
    && colNames.has("unit")
    && !colNames.has("mag_mean_g")
  ) {
    cols.push({ name: "mag_mean_g", type: "DOUBLE" });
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
      const exp = SPOT_MAG_COLS.has(c);
      const isProv = c === "obs_type" || c === "quantity" || c === "unit";
      const note = isProv
        ? " · continuum row provenance (magnetic * columns are left-joined from obs_type = 'magnetogram' on feature_id)"
        : exp
          ? " · experimental magnetic quantity"
          : "";
      return `<th class="${isNumericSpotCol(c) ? "num" : ""}" title="${escapeHtml(spotColType(c) || c)}${escapeHtml(note)}"><span class="no-upper mono">${escapeHtml(c)}${exp ? "*" : ""}</span>${unit ? `<span class="col-unit">${escapeHtml(unit)}</span>` : ""}</th>`;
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
    .map((sp) => {
      const idStr = String(sp.spot_id);
      const hotCls = state.pinnedSpotId === idStr ? ` class="is-hot"` : "";
      return `<tr${hotCls} data-spot-id="${escapeHtml(idStr)}">${cols
        .map((c) => {
          const cls = [
            isNumericSpotCol(c) ? "num" : "",
            c === "quality_flags" ? "col-flags" : "",
          ].filter(Boolean).join(" ");
          return `<td${cls ? ` class="${cls}"` : ""}>${fmtSpotCell(c, sp[c])}</td>`;
        })
        .join("")}</tr>`;
    })
    .join("");
  tbody.querySelectorAll("tr[data-spot-id]").forEach((tr) => {
    const spotId = tr.dataset.spotId;
    tr.addEventListener("mouseenter", () => {
      tr.classList.add("is-hot");
      setSpotPinHot(spotId, true);
    });
    tr.addEventListener("mouseleave", () => {
      if (state.pinnedSpotId === spotId) return;
      tr.classList.remove("is-hot");
      setSpotPinHot(spotId, false);
    });
    tr.addEventListener("click", () => {
      const prev = state.pinnedSpotId;
      if (prev && prev !== spotId) {
        setSpotRowHot(prev, false);
        setSpotPinHot(prev, false);
      }
      if (prev === spotId) {
        state.pinnedSpotId = null;
        tr.classList.remove("is-hot");
        setSpotPinHot(spotId, false);
      } else {
        state.pinnedSpotId = spotId;
        tr.classList.add("is-hot");
        setSpotPinHot(spotId, true);
      }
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
  state.pinnedSpotId = null;
  state.lastSpotSql = "";
  $("spots-count").textContent = "";
  $("btn-export-spots").disabled = true;
  renderCutoutSpotLabels();
  renderSpotTableHead();

  if (num(r.spots) === 0 && num(r.x_arcsec) === null) {
    setSpotTableMessage("Quiet patch: no detected spots for this region at this exposure.");
    $("drilldown-note").textContent = "No whole_spot rows expected for a quiet patch (spots = 0).";
    return;
  }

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
    const queryCols = [...new Set([...REQUIRED_SPOT_COLS, ...orderedSelectedSpotCols()])].filter(
      (c) => c === "mag_mean_g" || hasCol(c)
    );
    const canJoinMag = hasCol("feature_id") && hasCol("obs_type");
    const wantFlags = queryCols.includes("quality_flags");
    const wantMagMean = queryCols.includes("mag_mean_g") && canJoinMag && hasCol("mean") && hasCol("unit");

    const buildQuery = (useUrls) => {
      const shardRef = (s) => (useUrls ? `read_parquet(${sqlString(s.url)})` : sqlString(s.name));
      if (canJoinMag) {
        const physicalCols = queryCols.filter((c) => c !== "mag_mean_g");
        const baseCols = [...new Set([...physicalCols, "feature_id", "obs_type", ...(wantMagMean ? ["mean", "unit"] : [])])];
        const baseColsSql = baseCols.map(quoteIdent).join(", ");
        const whereSql = [
          `feature = 'whole_spot'`,
          `obs_type IN ('continuum', 'magnetogram')`,
          slotSecondRangeSql("time", r.time_iso),
          `noaa = ${Number(r.noaa)}`,
          `harpnum = ${Number(r.harpnum)}`,
        ].join(" AND ");
        const unionSql = matching
          .map((s) => `SELECT ${baseColsSql} FROM ${shardRef(s)} WHERE ${whereSql}`)
          .join("\n  UNION ALL\n  ");
        const selectExprs = queryCols.map((c) => {
          if (c === "mag_mean_g") {
            return wantMagMean
              ? `CASE WHEN m."mean" IS NOT NULL AND (m."unit" IS NULL OR lower(trim(m."unit")) IN ('', 'g', 'gauss', 'mx/cm2', 'mx/cm^2')) THEN m."mean" ELSE NULL END AS "mag_mean_g"`
              : `NULL AS "mag_mean_g"`;
          }
          const q = quoteIdent(c);
          if (SPOT_MAG_COLS.has(c)) return `COALESCE(m.${q}, c.${q}) AS ${q}`;
          return `c.${q} AS ${q}`;
        });
        if (wantFlags) selectExprs.push(`m."quality_flags" AS "__mag_quality_flags"`);
        if (!useUrls) selectExprs.push(`CASE WHEN m."feature_id" IS NOT NULL THEN 1 ELSE 0 END AS "__has_mag"`);
        return `WITH base AS (\n  ${unionSql}\n)\nSELECT\n  ${selectExprs.join(",\n  ")}\nFROM base c\nLEFT JOIN base m\n  ON c."feature_id" = m."feature_id" AND m."obs_type" = 'magnetogram'\nWHERE c."obs_type" = 'continuum'\nORDER BY c.area_msh DESC NULLS LAST, c.spot_id ASC`;
      }
      const physicalCols = queryCols.filter((c) => c !== "mag_mean_g");
      const whereSql = [
        `feature = 'whole_spot'`,
        `obs_type = 'continuum'`,
        slotSecondRangeSql("time", r.time_iso),
        `noaa = ${Number(r.noaa)}`,
        `harpnum = ${Number(r.harpnum)}`,
      ].join(" AND ");
      const colsSql = physicalCols.map(quoteIdent).join(", ");
      const unionSql = matching
        .map((s) => `SELECT ${colsSql} FROM ${shardRef(s)} WHERE ${whereSql}`)
        .join("\nUNION ALL\n");
      return matching.length === 1
        ? `${unionSql}\nORDER BY area_msh DESC NULLS LAST, spot_id ASC`
        : `SELECT * FROM (\n${unionSql}\n)\nORDER BY area_msh DESC NULLS LAST, spot_id ASC`;
    };

    const sql = buildQuery(false);
    state.lastSpotSql = buildQuery(true);

    let rows;
    try {
      rows = await runQuery(sql);
    } catch (firstErr) {
      // If DuckDB-Wasm's VFS dropped/failed to open an HTTP Range handle (e.g. strict host),
      // re-register matching shard(s) and retry once cleanly.
      const msg = String(firstErr?.message || firstErr);
      if (/Opening file|No files found|Failed to open/i.test(msg) && matching.every((s) => s.bytes && s.bytes < 50 * 1024 * 1024)) {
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

async function exportCsv() {
  if (!state.conn || !state.lastWhereSql) return;
  const btn = $("btn-export-csv");
  const prev = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Exporting…";
  try {
    const orderCol = SORTABLE_COLS.has(state.sort.col) ? state.sort.col : "area_msh";
    const orderDir = state.sort.dir === "asc" ? "ASC" : "DESC";
    const otherCols = EXPORT_COLUMNS.filter((c) => c !== "time").join(", ");
    const sql = `SELECT strftime(CAST(time AS TIMESTAMP), '%Y-%m-%dT%H:%M:%SZ') AS time, ${otherCols} FROM 'regions_enriched.parquet' WHERE ${state.lastWhereSql} ORDER BY ${orderCol} ${orderDir} NULLS LAST, noaa ASC`;
    const stamp = (state.selectedSlotIso || "filtered").slice(0, 10);
    try {
      const outName = "ssc_regions_export.csv";
      await state.conn.query(`COPY (${sql}) TO '${outName}' (FORMAT CSV, HEADER);`);
      const buf = await state.db.copyFileToBuffer(outName);
      await state.db.dropFile(outName);
      triggerDownload(new Blob([buf], { type: "text/csv;charset=utf-8" }), `ssc_regions_${stamp}.csv`);
    } catch {
      const allRows = await runQuery(sql);
      if (!allRows.length) return;
      const lines = [EXPORT_COLUMNS.join(",")];
      for (const r of allRows) {
        const vals = EXPORT_COLUMNS.map((c) => {
          const v = r[c];
          if (v === null || v === undefined) return "";
          const s = String(v);
          return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
        });
        lines.push(vals.join(","));
      }
      triggerDownload(new Blob([lines.join("\n") + "\n"], { type: "text/csv;charset=utf-8" }), `ssc_regions_${stamp}.csv`);
    }
  } catch (err) {
    showError(`CSV export failed: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = prev;
  }
}

async function exportParquet() {
  if (!state.conn || !state.lastExportRegionSql) return;
  const btn = $("btn-export-parquet");
  const prev = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Exporting…";
  try {
    const outName = "ssc_regions_export.parquet";
    await state.conn.query(`COPY (${state.lastExportRegionSql}) TO '${outName}' (FORMAT PARQUET, COMPRESSION ZSTD);`);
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

function escapePyString(val) {
  return String(val ?? "").replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\n/g, "\\n");
}

function buildReproSnippet(tab) {
  const url = state.files.regions?.url || "./data/regions_enriched.parquet";
  const doi = effectiveZenodoDoi(state.manifest, state.manifestUrl) || "PENDING_FULL_RUN_DOI";
  const schemaVer = state.manifest?.schema_version || "2.5";
  const manifestUrl = state.manifestUrl || "";
  const whereSql = state.lastWhereSql || "1 = 1";
  const f = state.appliedFilters;
  const sortCol = SORTABLE_COLS.has(state.sort.col) ? state.sort.col : "area_msh";
  const sortDir = state.sort.dir === "asc" ? "ASC" : "DESC";

  const selCols = orderedSelectedRegionCols();
  const regionCols = [...new Set(["time", "noaa", ...selCols])];
  const orderColSelect = regionCols.includes(sortCol) ? regionCols : [...regionCols, sortCol];
  const colsIndented = orderColSelect.join(",\n  ");
  const sql = `SELECT\n  ${colsIndented}\nFROM read_parquet(${sqlString(url)})\nWHERE ${whereSql}\nORDER BY ${sortCol} ${sortDir} NULLS LAST;`;

  if (tab === "sql") {
    return `-- Sheffield Solar Catalog (Schema ${schemaVer})\n-- Zenodo DOI: ${doi}\n-- Manifest:   ${manifestUrl}\n\n${sql}`;
  }
  if (tab === "duckdb-py") {
    const pySql = sql.replace(/"""/g, '\\"\\"\\"');
    return `# pip install duckdb\n# SSC Schema ${schemaVer} · Zenodo DOI: ${doi}\nimport duckdb\n\ncon = duckdb.connect()\ndf = con.execute("""\n${pySql}\n""").fetchdf()\nprint(df.head())`;
  }
  if (tab === "spots-sql") {
    const spotSql = state.lastSpotSql
      ? state.lastSpotSql.trim()
      : `-- Select an active region to populate the shard-pruned spot query.\n-- Spot shards are stored in manifest.json with role="spots".`;
    return `-- Sheffield Solar Catalog spot shard query (Schema ${schemaVer})\n-- Zenodo DOI: ${doi}\n-- Tip: remove "feature = 'whole_spot'" to include 'umbra' and 'penumbra_only' rows.\n\n${spotSql}`;
  }

  // Python (pyarrow) with real predicate pushdown matching active filters
  const filters = [];
  if (f.scope === "slot" && state.selectedSlotIso) {
    const nextIso = new Date(Date.parse(state.selectedSlotIso) + 1000).toISOString().replace(".000Z", "Z");
    filters.push(`("time", ">=", datetime.fromisoformat("${escapePyString(state.selectedSlotIso.replace("Z", "+00:00"))}"))`);
    filters.push(`("time", "<", datetime.fromisoformat("${escapePyString(nextIso.replace("Z", "+00:00"))}"))`);
  } else if (f.scope === "all") {
    if (f.dateFrom) {
      filters.push(`("time", ">=", datetime.fromisoformat("${f.dateFrom}T00:00:00+00:00"))`);
    }
    if (f.dateTo) {
      filters.push(`("time", "<=", datetime.fromisoformat("${f.dateTo}T23:59:59.999999+00:00"))`);
    }
  }
  if (f.noaa !== null) filters.push(`("noaa", "=", ${f.noaa})`);
  if (f.harpnum !== null) filters.push(`("harpnum", "=", ${f.harpnum})`);
  if (f.minArea !== null && f.minArea > 0) filters.push(`("area_msh", ">=", ${f.minArea})`);
  if (f.hideUnsplit) filters.push(`("unsplit_spots", "=", 0)`);

  const pyCols = orderColSelect.includes("quality_flags") || !f.hideLimb
    ? orderColSelect
    : [...orderColSelect, "quality_flags"];
  const colsLiteral = JSON.stringify(pyCols);
  const filtersCode = filters.length
    ? `filters = [\n    ${filters.join(",\n    ")},\n]`
    : "filters = None";
  const limbBlock = f.hideLimb
    ? `\nmask = pc.invert(pc.match_substring(pc.fill_null(table["quality_flags"], ""), "near_limb"))\ntable = table.filter(mask)`
    : "";
  const pcImport = f.hideLimb ? "\nimport pyarrow.compute as pc" : "";
  const dtImport = filters.some((x) => x.includes("datetime.fromisoformat"))
    ? "from datetime import datetime\n"
    : "";

  return `# pip install pyarrow fsspec aiohttp\n# SSC Schema ${schemaVer} · Zenodo DOI: ${doi}\n${dtImport}import fsspec\nimport pyarrow.parquet as pq${pcImport}\n\nurl = "${escapePyString(url)}"\ncolumns = ${colsLiteral}\n${filtersCode}\nwith fsspec.open(url, mode="rb") as f:\n    table = pq.read_table(f, columns=columns, filters=filters)${limbBlock}\nprint(f"{table.num_rows} rows, {table.num_columns} columns")`;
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
    if (!day) return;
    let entry = state.days.find((d) => d.day === day);
    if (!entry && state.days.length) {
      // Snap to nearest available day if a user enters a date outside the current filter/coverage.
      const targetMs = parseUtcInput(day);
      const nearest = findNearestSlot(targetMs, state.navSlots.length ? state.navSlots : state.slots);
      if (nearest) {
        const nearestDay = slotDayKey(nearest);
        entry = state.days.find((d) => d.day === nearestDay);
        $("select-day").value = nearestDay;
      }
    }
    if (entry?.list?.length) {
      state.selectedDay = entry.day;
      populateTimeSelectForDay(entry.day);
      // Land on the richest slot in that day (so clicking a day with detections shows them immediately).
      const best = entry.list.reduce((b, cur) => (slotScore(cur) > slotScore(b) ? cur : b), entry.list[0]);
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
      const best = activeList.reduce((b, cur) => (slotScore(cur) > slotScore(b) ? cur : b), activeList[0]);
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
    const targetMs = parseUtcInput(ev.target.value);
    const activeList = state.navSlots.length ? state.navSlots : state.slots;
    const nearest = findNearestSlot(targetMs, activeList);
    if (nearest) {
      state.selectedSlotIso = nearest.time_iso;
      syncSlotControls();
      refreshDataAndView({ reloadImage: true });
    }
  });

  // Debounced scrubber scoped to the active 1-day range in multi-day archives.
  $("slot-scrubber").addEventListener("input", (ev) => {
    const dayList = state.useDayPicker
      ? (state.days.find((d) => d.day === state.selectedDay)?.list || [])
      : (state.navSlots.length ? state.navSlots : state.slots);
    const idx = Number(ev.target.value);
    const slot = dayList[idx];
    if (!slot) return;
    $("scrubber-readout").textContent = `${idx + 1} / ${dayList.length}`;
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
      if (state.schematicDisk) return;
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

  // Filters: commit only on Apply/Reset so multi-slot queries never fire prematurely.
  $("filter-scope").addEventListener("change", syncFilterFormControls);
  $("filter-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    state.appliedFilters = readFilterForm();
    state.tableOffset = 0;
    $("filters-details").open = false;
    refreshDataAndView({ reloadImage: false });
  });
  $("btn-clear-filters").addEventListener("click", () => {
    state.appliedFilters = defaultFilterState();
    state.tableOffset = 0;
    writeFilterForm(state.appliedFilters);
    $("filters-details").open = false;
    refreshDataAndView({ reloadImage: false });
  });

  // Table pagination ("All matching dates")
  $("btn-regions-prev").addEventListener("click", () => {
    if (state.tableOffset <= 0) return;
    state.tableOffset = Math.max(0, state.tableOffset - TABLE_PAGE_SIZE);
    refreshDataAndView({ reloadImage: false });
  });
  $("btn-regions-next").addEventListener("click", () => {
    if (state.tableOffset + TABLE_PAGE_SIZE >= state.tableTotalRows) return;
    state.tableOffset += TABLE_PAGE_SIZE;
    refreshDataAndView({ reloadImage: false });
  });

  // Table sort headers (delegated so dynamically selected columns stay sortable; mouse + keyboard)
  const handleRegionSort = (th) => {
    if (!th) return;
    const col = th.dataset.sort;
    if (!SORTABLE_COLS.has(col)) return;
    if (state.sort.col === col) {
      state.sort.dir = state.sort.dir === "asc" ? "desc" : "asc";
    } else {
      state.sort.col = col;
      state.sort.dir = col === "noaa" || col === "harpnum" || col === "time" ? "asc" : "desc";
    }
    state.tableOffset = 0;
    refreshDataAndView({ reloadImage: false });
  };
  $("regions-thead").addEventListener("click", (ev) => {
    handleRegionSort(ev.target.closest("th[data-sort]"));
  });
  $("regions-thead").addEventListener("keydown", (ev) => {
    if (ev.key === "Enter" || ev.key === " ") {
      const th = ev.target.closest("th[data-sort]");
      if (th) {
        ev.preventDefault();
        handleRegionSort(th);
      }
    }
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
      if (d.open && d.id === "filters-details") writeFilterForm(state.appliedFilters);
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
  const layerCont = $("layer-continuum");
  const layerMag = $("layer-magnetogram");
  const layerGroup = layerCont ? layerCont.closest(".segmented") : null;
  if (layerCont) layerCont.disabled = state.schematicDisk;
  if (layerMag) layerMag.disabled = state.schematicDisk;
  if (layerGroup) {
    layerGroup.classList.toggle("is-disabled", state.schematicDisk);
    layerGroup.title = state.schematicDisk
      ? "Helioviewer HMI continuum and magnetogram imagery start at 2010-12-06 06:53 UTC"
      : "";
  }
  const muLegend = $("legend-mu-ring");
  if (muLegend) muLegend.hidden = !state.schematicDisk;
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
  setupCutoutObserver();
  try {
    clearError();
    const [, prefetched] = await Promise.all([
      initDuckDb(),
      fetchManifestAndCoverage(),
    ]);
    await loadManifestAndRegister(prefetched);
    await discoverRegionColumns();
    renderRegionTableHead();
    await discoverSpotColumns();
    renderSpotTableHead();
    await loadSlots();
    setEngineStatus("Ready", "ready");
    state.bootComplete = true;
    await refreshDataAndView({ reloadImage: true });
  } catch (err) {
    console.error("SSC Explorer boot failed:", err);
    showError(err.message || String(err));
  }
}

boot();
