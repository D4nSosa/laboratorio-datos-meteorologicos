const test = require("node:test");
const assert = require("node:assert/strict");
const {
  parseDateTime,
  canonicalObservations,
  parseArgentinaLocalTimestamp
} = require("../backend/api/agroclima/station.js");

test("AgroClima local timestamps are converted to UTC with Argentina offset", () => {
  const parsed = parseDateTime("20-12-2026 12:00");
  assert.equal(parsed.utc, "2026-12-20T15:00:00.000Z");
});

test("invalid calendar dates and impossible local timestamps are rejected", () => {
  assert.equal(parseDateTime("31-02-2026 12:00"), null);
  assert.equal(parseArgentinaLocalTimestamp("2026-02-31T12:00:00"), null);
  assert.equal(parseArgentinaLocalTimestamp("2026-12-20T25:00:00"), null);
});

test("station readings map to canonical records without promoting quality", () => {
  const rows = [{
    observed_at_local: "2026-12-20T12:00:00",
    temperature_c: 28.5,
    humidity_pct: null,
    wind_speed_kmh: 10,
    rain_mm: 0,
    pressure_hpa: 1008,
    dew_point_c: 20,
    feels_like_c: 30
  }];
  const records = canonicalObservations(
    rows,
    42,
    "https://agroclima.com/public/estacion.php?id=42",
    "2026-12-20T15:05:00.000Z"
  );
  assert.equal(records.length, 7);
  assert.equal(records[0].time_start, "2026-12-20T15:00:00.000Z");
  assert.equal(records[0].quality.flag, "unchecked");
  assert.equal(records[1].value, null);
  assert.equal(records[1].missing_reason, "not_reported");
  assert.equal(records[3].value, 0);
  assert.equal(records[3].unit, "mm");
});

test("canonical observations skip malformed local timestamps rather than normalizing them", () => {
  const rows = [{ observed_at_local: "2026-02-31T12:00:00", temperature_c: 25 }];
  assert.deepEqual(canonicalObservations(rows, 42, "https://agroclima.com/station", "2026-12-20T15:05:00Z"), []);
});
