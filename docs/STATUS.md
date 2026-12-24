# Project Status

## Branches and latest commits (verified from origin)
- `wip/baseline-2026-12-19` — `6d7975082e6d3ff7d09bfbfdfc6056ce5b7a7037`
- `wip/refactor-on-baseline` — `6d7975082e6d3ff7d09bfbfdfc6056ce5b7a7037`
- `wip/ui-chain-layout` — `0286d5d2cbd4d6df227434cf066fc5bc3e005aa5`
- `wip/refactor-config-literals` — `881c79e9c508d8c3fc2a35711dcdbd1ae55aa946`

## Base for next step
Base for next step: wip/skills-v1 (until the Owner merges it)

## Roadmap checklist (section 8)
### Phase 1: Board UX + Trust Gate slice
- [ ] 1.1 Symbol columns: full symbol visible at 1920px and 1440px, no overlap with strike.
- [ ] 1.2 Scroll: Base mode no horizontal scroll at 1920px; Greeks mode minimal; headers and strike stay visible.
- [x] 1.3 Gamma scaled (x10^-6) with a header note.
- [x] 1.4 Trust Gate slice: price-basis experiment complete; configurable `iv_max_spread` guard implemented with 0.50 provisional default and edge tests.
- [ ] 1.5 Hierarchy: traded and valid contracts prominent, dead ones dimmed; stale/empty/error states; short legend.
- [ ] 1.6 Scanning: jump to ATM, remember last underlying and expiry.

### Phase 2: Strategy Lab foundations
- [ ] 2.1 Risk Engine v1: payoff, breakevens, max gain/loss, aggregated Greeks, scenario table (underlying +-5/10/20% x days); margin unknown until verified.
- [ ] 2.2 History audit: dates/tables, gaps, growth per day, retention proposal.
- [ ] 2.3 Backtest Engine v1: end-of-day snapshots, configured fees/slippage, trades/P&L/max drawdown, refuse insufficient samples.
- [ ] 2.4 Swing Signal Engine v1: 2-3 explainable rules using available data; spec first.
- [ ] 2.5 Intraday Signal Engine v1: same, on replay data.
- [ ] 2.6 Paper Trading ledger v1: simulated worse-side fills, fees, positions, P&L; flag untrusted mark-to-market prices.

### Phase 3: Competitor parity for one trader
- [ ] Theoretical price and "bubble" column.
- [ ] Saved filters and watchlist.
- [ ] Multi-leg payoff upgrade.
- [ ] IV history chart and IV Rank (requires months of stored data).
- [ ] Alerts.

### Phase 4: Full IV/data trust
- [ ] OTM-side IV, per-underlying weighted IV, per-underlying rate override, historical volatility, parity tool, replay/symbols wiring.

## Completed step: Phase 1.3 (Gamma display scale)
- Goal: display Gamma in millionths with an explicit scale note, avoiding tiny unreadable decimals.
- Hats: CEO, Program Manager, User Advocate, Quant, UI/UX Designer, QA & Release Reviewer.
- Files: `frontend/components/OptionChainTable.tsx`, this status file.
- Acceptance: displayed value equals backend Gamma multiplied by 1,000,000; header and tooltip explain the scale; no pricing formula changes.
- Checks: `npm run typecheck`, `npm run build`, and `git diff --check` passed.
- Risk: visual interpretation of the scale note still benefits from the Owner's screenshot.

## Completed step: Phase 1.2 implementation (visual acceptance pending)
- Goal: compact column widths and fixed table layout to control horizontal overflow; headers and strike retain sticky positioning.
- Hats: CEO, Program Manager, User Advocate, UI/UX Designer, QA & Release Reviewer.
- Files: `frontend/components/OptionChainTable.tsx`, this status file.
- Checks: `npm run typecheck` passed; `npm run build` passed; `git diff --check` passed.
- Visual acceptance is not confirmed; check Base and Greeks modes at 1920px, vertical scroll, and horizontal scroll at 1440px in the Owner's browser.
- Risk: fixed widths may cause number or symbol overflow if actual market strings exceed expected lengths.

## Completed step: Phase 1.1 implementation (visual acceptance pending)
- Goal: show both option symbols in Base and Greeks modes, giving each symbol cell a 12rem minimum width while keeping strike separate.
- Hats: CEO, Program Manager, User Advocate, UI/UX Designer, QA & Release Reviewer.
- Files: `frontend/components/OptionChainTable.tsx`, this status file.
- Checks: `npm run typecheck` passed; `npm run build` passed; `git diff --check` passed.
- Visual acceptance is not confirmed in the Owner's browser; use the live preview at 1920px and 1440px and check both modes.
- Risk: wider cells may increase horizontal scrolling, especially in Greeks mode.

## Completed step: Phase 1.6 implementation (visual acceptance pending)
- Goal: add a one-click jump to the nearest-to-spot strike and remember the last valid underlying/expiry across visits.
- Hats: CEO, Program Manager, User Advocate, UI/UX Designer, QA & Release Reviewer.
- Files: `frontend/components/OptionChainTable.tsx`, `frontend/components/OptionChainView.tsx`, this status file.
- URL selections remain explicit/shareable; absent URL selection restores saved browser choice, falling back to the first available underlying/expiry if stale.
- ATM button scrolls to and focuses the marked strike row; it is disabled if no ATM row exists.
- Checks: `npm run typecheck` and `npm run build` passed; demo API health returned `ok`, `demo`, 198 contracts; `/option-chain` and `/api/underlyings` returned HTTP 200; `git diff --check` passed.
- Browser measurement: not measured; Playwright is absent and no dependency was added. Visual acceptance pending screenshot at 1920px and checks at 1440px.

## Completed step: Phase 1.5 implementation (visual acceptance pending)
- Goal: emphasize traded/valid legs; dim untraded or backend-flagged legs; show reasons in tooltips and accessible symbol text; extend the short legend.
- Hats: CEO, Program Manager, User Advocate, UI/UX Designer, QA & Release Reviewer, Risk & Compliance.
- Files: `frontend/components/OptionChainTable.tsx`, `frontend/lib/api.ts`, `frontend/hooks/useOptionChain.ts`, `frontend/next.config.mjs`, this status file.
- Quality state uses only backend-provided flags; no thresholds or quality rules were added to the frontend.
- Checks: `npm run typecheck` and `npm run build` passed; demo API returned `/api/health` with source `demo` and `/api/underlyings` with 3 underlyings; `git diff --check` passed.
- Browser measurement: not measured; Playwright was absent and no dependency was added. The demo preview is running.
- Visual acceptance remains pending at 1920x1080 and 1440x900, Base and Greeks modes.

## Completed step: Phase 1.4(ii) configurable IV spread guard
- Goal: apply the Owner-approved provisional 50% relative-spread cap before IV calculation.
- Hats: CEO, Program Manager, Quant, Data Engineer, QA & Release Reviewer, Risk & Compliance.
- Files: `backend/config.py`, `backend/.env.example`, `backend/chain_builder.py`, `backend/service.py`, `backend/tests/test_spread.py`, this status file.
- Acceptance: bid 1 / ask 299 yields no IV; bid 130834 / ask 135000 uses mid; supplied real wide-book rows are rejected; environment override and response parameter are tested.
- Checks: full backend suite 229 passed; exact edge cases passed; real Faraz wide-book fixture rejected.
- No price-basis default or pricing formula changed. Provisional cap can be tuned later through `IV_MAX_SPREAD`.
- Quant diagnostic: strict 1e-6 solver round-trip grid had 100/120 cases pass; 20 low-vega/extreme-moneyness cases failed or returned None. Solver math was not changed; track separately before relying on extreme-tail IV.

## Completed step: Phase 1.4(i) read-only price-basis experiment
- Hats: CEO, Program Manager, Quant, Data Engineer, QA & Release Reviewer, Risk & Compliance.
- Files: `backend/tools/audit/compare_iv_price_bases.py`, `backend/tests/test_iv_price_basis_audit.py`, `backend/tests/fixtures/tsetmc_rows_20261220.json`, this status file.
- Sample: Owner-provided TSETMC snapshot, 1,246 raw rows / 2,492 legs, 2026-12-20 20:34 Tehran time (after market hours); fixture contains 5 unmodified raw rows.
- Results (r=30%, q=0, 365-day basis, spot=last): mid 541/2,492 IVs; last-if-traded-else-ask 677/2,492; ask 650/2,492.
- Traded/untraded IV counts: mid 416/125; last-if-traded-else-ask 518/159; ask 491/159. Matched-strike call-minus-put gaps: mid +17.10 pp (75 traded, +112.90 pp across 5 untraded); last-if-traded-else-ask +30.27 pp (102, +96.92 pp across 7); ask +18.01 pp (90, +96.92 pp across 7).
- Checks: full backend suite 224 passed; read-only audit ran; `git diff --check` passed. No production pricing default or formula changed.
- Risk: sample is after-hours; untraded call-put gaps use only 5-7 matched strikes and are not decision-grade.
- Owner approved the provisional `iv_max_spread=0.50` default for initial use; no price-basis default was changed.

## Open items
- Visual acceptance of symbol visibility, hierarchy, ATM jump, and remembered selection remains pending Owner checks at 1920px and 1440px.
- Price-basis experiment is complete; Owner review is required before any price-basis default change.
- The exact bid/ask examples (1/299 and 130834/135000) were not present in the supplied snapshot; they are covered by explicit synthetic edge tests. A real wide untraded example (bid 1 / ask 172000) is covered by the fixture.
- Strict 1e-6 IV round-trip check is unresolved for 20/120 low-vega/extreme-moneyness cases; do not change the solver as part of this guard step.
- App run command is unconfirmed by the Owner.

## Decisions
- 2026-12-20 — Owner approved provisional `iv_max_spread=0.50` as the initial configurable cap; he will tune it after the app is running and he observes market conditions.

