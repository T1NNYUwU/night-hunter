# Research Logging, Simulator and Report Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Log every hunter decision and players at 10 Hz in one schema shared by the game and a Lune-run simulator, store it in the existing backend, and show it on replay / compare / report web pages.

**Architecture:** A shared Luau module (`RunLog`) builds schema-v2 logs from `HunterBrain.trace()` and samples; the game posts them gzipped, the simulator (same Luau code under Lune) posts summaries plus sample logs. FastAPI stores them in Postgres, computes truth mass and statistics in `analysis.py`, and serves plain HTML/JS pages.

**Tech Stack:** Luau, Roblox HttpService, Lune 0.9.x (via Rokit), Python 3.11, FastAPI, SQLAlchemy 2, SciPy, statsmodels, matplotlib, pytest.

**Spec:** `docs/superpowers/specs/2026-11-30-research-logging-design.md`

## Global Constraints

- Log `schema = 2`; v1 records stay accepted and listed.
- Hunter rows every hunter tick (0.5 s); player rows every 0.1 s; belief top-5 + entropy per hunter row.
- Coordinates relative to the house origin, 1 decimal; yaw integer degrees.
- `truthMass` computed by the backend after the night, never sent by the game.
- Simulator POMCP: fixed 200 simulations, no time budget. Game: 4 ms budget, `sims` logged.
- Experiment: brains `rule, belief, pomcp, pomcp+model, random, oracle` × bots `hider, collector, decoy, wanderer` × maps `mansion-16, mansion-25` × seeds 1..200; 10 full logs per condition.
- Every run records `gitCommit`, `configHash`, `dirty`.
- `source ∈ {closed, public, sim}`; closed = experiment mode + consent + 6-char survey code; public = story mode + short notice.
- Logging cost ≤ 0.5 ms per server tick.
- No user ids or names leave the server (players are `p1`..`p4`).
- Read pages are public; writes need the existing game/admin keys.

## Review Focus

- Server shuts down mid-night (last player leaves): the night is posted from `BindToClose` with `outcome.result = "aborted"` and the backend accepts it.
- Same night posted twice (retry after a timeout): stored once (unique `run_id + night`), second post returns 200.
- A player joins late or leaves mid-night: their `players[]` rows start/stop; replay draws nothing for missing ticks and does not crash.
- Oversized night (4 players, long night) beyond 1.5 MB JSON: player rows are thinned to 0.2 s and `run.playerHz = 5` is set, instead of failing.
- v1 night opened in replay/compare: page shows "no detailed log (schema 1)" and report still counts its outcome.

---

### Task 1: Lune harness for shared modules

**Files:**
- Modify: `rokit.toml` (add `lune = "lune-org/lune@0.9.4"`, and `darklua` only if Step 3 needs it)
- Create: `sim/shim.luau`, `sim/run.luau`, `tests/run.luau`, `tests/sim_determinism.luau`

**Interfaces:**
- Produces: `lune run tests/run` (runs every `tests/*.luau`, non-zero exit on failure); `sim/shim.luau` installs globals `Vector3`, `Random` before shared modules load.

- [ ] **Step 1: Write the failing test** `tests/sim_determinism.luau`: run `Sim.runEpisode({ seed = 1, brain = "pomcp", bots = {"hider","hider"} })` twice; `assert(a.caught == b.caught and a.firstCatch == b.firstCatch)`.
- [ ] **Step 2: Run** `lune run tests/run` → Expected: FAIL (module not loadable: `script` is nil).
- [ ] **Step 3: Make shared modules load under Lune.** First try require-by-string: change `require(script.Parent.X)` to `require("./X")` in `src/shared/*.luau`, then confirm in Studio that the game still starts (Play, no require errors). If Roblox rejects it, revert and add a darklua `convert_require` (rojo → path) build into `build/shared/` used only by Lune. `sim/shim.luau`: `Vector3` from `@lune/roblox`; `Random` = xorshift PRNG with `new(seed)`, `NextNumber(a,b)`, `NextInteger(a,b)` matching Roblox signatures.
- [ ] **Step 4: Run** `lune run tests/run` → PASS.
- [ ] **Step 5: Commit** `feat(sim): run shared Luau modules under Lune`.

### Task 2: `HunterBrain.trace()`

**Files:**
- Modify: `src/shared/HunterBrain.luau` (all three brain kinds), `src/shared/Pomcp.luau` (expose `lastStats.sims`)
- Test: `tests/hunter_trace.luau`

**Interfaces:**
- Produces: `brain.trace(): Trace` where `Trace = { obs = { noises: {number}, quiet: {number}, checked: {number} }, belief = { top = {{node, p}} (≤5, p desc), entropy: number }?, decision = { target: number, reason: "chase"|"search"|"sweep"|"plan"|"wander", sims: number?, bestQ: number?, ms: number } }`. `belief` is nil for `rule`. Entropy is Shannon (nats) over `brain.belief` normalised.

- [ ] **Step 1: Write the failing test**: for each kind, feed one observation with a noise in room 3, call `decide`, then `trace()`; assert `decision.target` equals the returned target, `#belief.top <= 5`, `top[1][2] >= top[2][2]`, `entropy >= 0`, pomcp has `sims == 200`.
- [ ] **Step 2: Run** `lune run tests/run` → FAIL (`trace` nil).
- [ ] **Step 3: Implement** `trace()`; each `decide` records its reason where it already branches.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(brain): trace() records what the hunter heard, believed and chose`.

### Task 3: `RunLog` builder (schema v2)

**Files:**
- Create: `src/shared/RunLog.luau`
- Test: `tests/runlog.luau`

**Interfaces:**
- Consumes: `Trace` (Task 2).
- Produces: `RunLog.new(header: RunHeader): Log`; `log:hunter(t: number, node: number, trace: Trace)`; `log:player(t, slot: string, x, z, floor: number, yaw: number, node: number, state: string, light: boolean)`; `log:event(t, kind: string, who: string?, node: number?, extra: {[string]: any}?)`; `log:finish(outcome): {[string]: any}` (the schema-2 table, `run.schema = 2`); `RunLog.thin(tbl, maxBytes: number, encode: (any) -> string)` halves player rows until under `maxBytes` and sets `run.playerHz`.

- [ ] **Step 1: Write the failing test**: build a log with 2 hunter rows, 20 player rows, 1 event; assert the finished table has keys `run, hunter, players, events, outcome`, x rounded to 1 decimal, yaw integer; `thin` with a tiny limit sets `playerHz = 5` and halves rows.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** with flat arrays per section (no per-row metatables).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(log): RunLog schema v2 builder`.

### Task 4: Simulator emits RunLog, baselines, experiment runner

**Files:**
- Modify: `src/shared/Sim.luau` (log via RunLog; add `random`, `oracle` brains local to Sim; `mapId` option)
- Create: `sim/experiment.luau`, `experiments/main.json`, `experiments/smoke.json`
- Test: `tests/sim_experiment.luau`

**Interfaces:**
- Consumes: `RunLog` (Task 3), `trace` (Task 2).
- Produces: `Sim.runEpisode(opts)` returns existing fields plus `log` (schema 2, `source = "sim"`, `seed`) when `opts.keepLog`; summary row `{ experiment, gitCommit, dirty, brain, bot, mapId, seed, catch, firstCatchT, meanTruthMass, meanEntropy, meanMs, meanSims }`. CLI: `lune run sim/experiment experiments/<name>.json [--post URL]` writes `out/<name>/summary.csv` and `out/<name>/logs.jsonl`.
- `gitCommit`/`dirty` come from `git rev-parse HEAD` and `git status --porcelain` via `@lune/process`.

- [ ] **Step 1: Write the failing test**: run `experiments/smoke.json` (2 brains × 1 bot × 1 map × 3 seeds); assert 6 summary rows; `oracle` catch ≥ `random` catch summed over seeds; rerun gives identical CSV bytes.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** `random`: picks a uniform neighbour each decision. `oracle`: target = node of the nearest uncaught bot. `mansion-16`: keep the old 16-room graph data as a second `HouseGraph` map selectable by `mapId` (recover from git history at commit before the 25-room house).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(sim): experiment runner with random/oracle baselines`.

### Task 5: Backend storage for v2 and sim

**Files:**
- Modify: `backend/app/db.py`, `backend/app/schemas.py`, `backend/app/main.py`
- Create: `backend/app/logs.py` (decode gzip, validate v2, `truth_mass(log) -> float`)
- Test: `backend/tests/test_logs.py`, extend `backend/tests/test_api.py`

**Interfaces:**
- Produces: tables `nights` (+ `schema, source, map_id, git_commit, mean_truth_mass`), `night_logs(night_id, gz: bytes)`, `sim_results(...)` (columns = Task 4 summary row). `POST /v1/nights` accepts v1 JSON and v2 gzip (`Content-Encoding: gzip`); `POST /v1/sim` (admin) body `{ rows: [...], logs: [...] }`. Schema change by `Base.metadata.create_all` plus `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` in a `migrate()` called at start-up.

- [ ] **Step 1: Write failing tests**: `test_truth_mass_hand_computed` (2 hunter rows with top `[[5,0.5],[6,0.5]]`, player at 5 then 7 → 0.25); `test_post_v2_gzip_roundtrip`; `test_v1_still_accepted`; `test_duplicate_night_is_idempotent`; `test_aborted_night_accepted`; `test_sim_rows_stored`.
- [ ] **Step 2: Run** `uv run pytest -q` → new tests FAIL, 23 old tests PASS.
- [ ] **Step 3: Implement.** Truth mass per hunter row = sum of `p` over top-5 nodes that a living player occupies at that `t` (nearest player row in time), averaged over rows.
- [ ] **Step 4: Run** → all PASS.
- [ ] **Step 5: Commit** `feat(api): store schema-2 logs and simulator results`.

### Task 6: Read APIs and CSV export

**Files:**
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_read_api.py`

**Interfaces:**
- Produces: `GET /v1/runs?source=&condition=&night=&limit=` → `[{id, runId, night, source, condition, result, duration, players, schema, meanTruthMass}]`; `GET /v1/runs/{id}/log` → schema-2 JSON or `404 {"detail":"no detailed log (schema 1)"}`; `GET /v1/export/{nights|sim_results}.csv`.

- [ ] **Step 1: Failing tests**: filter by `source=sim`; v1 log returns the 404 detail above; CSV header row matches column names.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(api): run list, log fetch, CSV export`.

### Task 7: `analysis.py` and `/v1/report`

**Files:**
- Create: `backend/app/analysis.py`, `backend/tests/test_analysis.py`
- Modify: `backend/pyproject.toml` (add `scipy`, `statsmodels`, `matplotlib`), `backend/app/main.py`

**Interfaces:**
- Produces: `mcnemar_paired(a: list[bool], b: list[bool]) -> tuple[float, float]` (stat, p; exact binomial when discordant < 25); `gap_closed(x: float, random: float, oracle: float) -> float`; `kaplan_meier(times: list[float], events: list[bool]) -> list[tuple[float, float]]`; `logrank(...) -> float` (p); `mixed_logit(rows) -> dict` (statsmodels `BinomialBayesMixedGLM`, player as random effect); `sim_to_real(sim_rows, human_rows) -> dict` (per-brain catch rate both sides, Spearman rank correlation). `GET /v1/report` → JSON of all of the above; `GET /v1/report/figures/{catch|survival|truthmass|ladder}.png`.

- [ ] **Step 1: Failing tests** with hand values: `mcnemar_paired([1,1,0,0],[1,0,0,0])` p = 1.0; `gap_closed(50,10,90) == 0.5`; KM on `[1,2,3]`, all events → `[(1,0.667),(2,0.333),(3,0.0)]`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(report): statistics module and report endpoint`.

### Task 8: Web pages (list, replay, compare, report)

**Files:**
- Create: `backend/app/static/{runs,replay,compare,report}.html`, `backend/app/static/app.js`, `backend/app/static/app.css`
- Modify: `backend/app/main.py` (mount `/static`, link from the existing dashboard `/`)

**Interfaces:**
- Consumes: Task 6 and Task 7 endpoints; node positions from `house_graph.json` (`/v1/graph` added here, returns the file).

- [ ] **Step 1:** Replay: canvas per floor, rooms as rectangles shaded by belief `p`, players dots, hunter skull, side panel "ได้ยิน / คิด / ตัดสินใจ", timeline slider with event flags, play/pause; missing player ticks are skipped.
- [ ] **Step 2:** Compare: two group selectors (source × condition × bot), catch rate with Wilson CI, survival curve, truth-mass-over-time, ladder bar.
- [ ] **Step 3:** Report: renders `/v1/report` tables and the four PNGs with download links.
- [ ] **Step 4: Verify** in the browser pane against a local server with fixtures from Task 5 (v1 and v2) and the smoke experiment: each page loads, replay plays to the end, v1 shows the schema-1 notice, no console errors.
- [ ] **Step 5: Commit** `feat(web): replay, compare and report pages`.

### Task 9: Game telemetry v2

**Files:**
- Modify: `src/server/Telemetry.luau`, `src/server/NightCycle.luau`, `src/server/HunterService.luau`, `src/server/HideService.luau`, `src/server/Config.luau`

**Interfaces:**
- Consumes: `RunLog` (Task 3), `brain.trace()` (Task 2).
- Produces: per night one schema-2 log posted with `HttpService:PostAsync(url, json, Enum.HttpContentType.ApplicationJson, Enum.HttpCompression.Gzip, headers)`; `RunLog.thin` at 1.5 MB; `game:BindToClose` posts the open night as `aborted`.

- [ ] **Step 1:** HunterService `onTick` passes `brain.trace()`; Telemetry writes hunter rows.
- [ ] **Step 2:** Heartbeat sampler at 0.1 s reads `HumanoidRootPart` (server side) and state (hidden / sprint / crouch / down / light).
- [ ] **Step 3:** Add `noise` (with loudness) where Acoustics emits, `catch_try` where the hunter lunges.
- [ ] **Step 4:** Measure logging cost with `os.clock()` per tick, store `run.logMsMax`; must be ≤ 0.5.
- [ ] **Step 5: Verify** in Studio against a local backend: play one night, it appears in `/v1/runs`, replay plays it, `logMsMax ≤ 0.5`; stop the server mid-night → `aborted` row appears.
- [ ] **Step 6: Commit** `feat(telemetry): schema-2 logs from the game`.

### Task 10: Closed/public modes, consent, survey code

**Files:**
- Modify: `src/server/Config.luau` (`source` from ServerStorage attribute `DataSource`, default `public`), `src/server/Telemetry.luau`
- Create: `src/client/Consent.luau`, `src/client/SurveyCode.luau`

**Interfaces:**
- Produces: closed: consent screen before the first night; declining sets player attribute `NoLog = true` and Telemetry drops that slot's rows/events; run end shows a 6-char code (`[A-Z2-9]`, stored as `run.surveyCode`). Public: one-line notice on the title screen, no code.

- [ ] **Step 1:** Implement both UIs (Thai text, readable on phone).
- [ ] **Step 2: Verify** in Studio with Device Emulator (phone): accept → logged; decline → plays, no rows for that slot; code shown at run end matches `run.surveyCode` in `/v1/runs/{id}/log`.
- [ ] **Step 3: Commit** `feat(playtest): consent screen and survey code`.

### Task 11: Studio ↔ Lune parity

**Files:**
- Create: `tests/fixtures/parity_seed1.json` (hunter rows from Studio), `tests/parity.luau`

- [ ] **Step 1:** In Studio command bar, run `Sim.runEpisode({ seed = 1, brain = "pomcp", keepLog = true })` and save `log.hunter` to the fixture.
- [ ] **Step 2:** `tests/parity.luau` runs the same under Lune and asserts every row's `node`, `decision.target`, `belief.top` equal the fixture.
- [ ] **Step 3: Run** `lune run tests/run` → PASS.
- [ ] **Step 4: Commit** `test(sim): Studio and Lune give identical hunter logs`.

### Task 12: Main experiment run and docs

**Files:**
- Modify: `docs/m4-research.md` (new results section), `docs/proposal/build-proposal.js` (section 8.3 numbers), `README` of backend (how to run sim and pages)

- [ ] **Step 1:** Commit everything, then `lune run sim/experiment experiments/main.json --post https://night-hunter-api.onrender.com` (admin key from env).
- [ ] **Step 2:** Open `/report`; copy the catch table, ladder and p-values into `docs/m4-research.md` with the commit hash.
- [ ] **Step 3:** Commit `docs: results on the 25-room house`.
