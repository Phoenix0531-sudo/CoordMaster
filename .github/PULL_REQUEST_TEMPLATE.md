<!-- Thanks for the PR. Keep the diff focused — one concern per PR is easiest to review. -->

## What & why

<!-- One-paragraph summary of what this changes and the motivation. -->

## Conversion path affected

<!-- Tick the paths your change touches; leave unchecked if non-conversion. -->
- [ ] Geodetic → ECEF
- [ ] ECEF → Geodetic
- [ ] Geodetic → Plane
- [ ] Plane → Geodetic
- [ ] ECEF → Plane
- [ ] Plane → ECEF
- [ ] Decimal degrees ↔ DMS
- [ ] N/A (docs / CI / tooling)

## Verification

- [ ] `uv run ruff check .` passes
- [ ] `uv run ruff format --check .` passes
- [ ] `uv run pytest -q tests` passes (add the run count)
- [ ] New transform, if any, is checked against a pyproj `Transformer` oracle, not hand-computed intuition
- [ ] If `ui.py` was touched: justified — it is Qt Designer generated and the next `pyside6-uic ui.ui -o ui.py` will overwrite edits

## Notes for the reviewer

<!-- Anything non-obvious about the diff, edge cases avoided, or follow-ups you deliberately did NOT do here. -->
