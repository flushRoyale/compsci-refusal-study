# Task: story page data, round 2 (Codex, Dec 14, 2026)

Same rules and write limits as `report/decisions/2026-12-14_story_page_data_brief.md` (read it first): write only `story/build_data.py`, `story/data.json`, `story/check_story.py`, `story/DATA_REPORT.md`, your row in `report/process_log_codex.csv`, and `.agent-scratch/`. Do not edit `story/index.html`, `story/make_datajs.py` or `story/data.js` (Claude Code owns them). No `private/`, no `chatgpt/`, git read-only.

## Add to `story/build_data.py` → `story/data.json`
1. `prices.<sf|nyc>.daily`: one entry per **local** calendar date in the five months, in date order: `{"date": "YYYY-MM-DD", "min": .., "mean": .., "max": ..}` in $/kWh (5 decimals), from the same cleaned files and local-time conversion you already use. Check: the count of dates equals the days in Apr + Jun + Jul + Aug + Oct 2026 (153), and the largest `max` equals `prices.<mkt>.max_price`.
2. `prices.<sf|nyc>.hours_above_20c`: number of hours with price > $0.20/kWh, and `prices.<sf|nyc>.share_negative`: negative hours ÷ all hours (4 decimals).
3. Keep every existing key unchanged.

## Then
- Rerun the builder, update DATA_REPORT.md (new keys, sources, checks), append your C-row with real `date` times.
- Do not run the checker on the page yet; Claude Code will ask for that after editing the page.
