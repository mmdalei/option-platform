# Project Status

## Branches and latest commits (verified from origin)
- `wip/baseline-2026-12-19` — `6d7975082e6d3ff7d09bfbfdfc6056ce5b7a7037`
- `wip/refactor-on-baseline` — `6d7975082e6d3ff7d09bfbfdfc6056ce5b7a7037`
- `wip/ui-chain-layout` — `0286d5d2cbd4d6df227434cf066fc5bc3e005aa5`
- `wip/refactor-config-literals` — `881c79e9c508d8c3fc2a35711dcdbd1ae55aa946`

## Base for next step
Base for next step: wip/agents-md-v3 (until the Owner merges it into wip/baseline-2026-12-19, then that branch)

## Roadmap checklist (section 8)
### Phase 1: Board UX + Trust Gate slice
- [ ] 1.1 Symbol columns: full symbol visible at 1920px and 1440px, no overlap with strike.
- [ ] 1.2 Scroll: Base mode no horizontal scroll at 1920px; Greeks mode minimal; headers and strike stay visible.
- [x] 1.3 Gamma scaled (x10^-6) with a header note.
- [ ] 1.4 Trust Gate: read-only comparison of IV using mid / last-if-traded-else-ask / ask by underlying and expiry, call-put gap, traded vs untraded; then `iv_max_spread` guard with real-row tests (bid 1 / ask 299 gives no IV; bid 130834 / ask 135000 uses mid).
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

## Open items
- Horizontal scroll remains unfixed; visual confirmation of symbol visibility and no overlap is pending Owner screenshot.
- Spread guard is not built.
- Price-basis experiment is not run.
- App run command is unconfirmed by the Owner.

## Decisions

