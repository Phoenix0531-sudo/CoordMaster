# CoordMaster v0.5.0 — Windows x64 portable release candidate

**Draft only. The local v0.5.0 version and internal release-candidate packaging
are complete. Native Windows acceptance is scoped; final third-party source
delivery/relinking and publication approval are pending. Do not publish this text as
a GitHub Release yet.**

Current internal Windows x64 candidate:
`CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip`

SHA-256:
`d221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757`

This archive passed ZIP integrity, native DLL manifest validation, executable
file/product version checks and the project's automated regressions. Real
Windows 10 desktop inspection passed packaged maximize/half-screen layout and
single ECEF conversion at **actual 100% OS display scale**. Packaged RC3 GUI
automation additionally passed `EPSG:32650` CRS selection, mapped CSV
success/error handling, no overwrite on an invalid input file, and persisted
English/Dark settings in a 960px window under simulated **Qt-process 150%**
scaling. Projection UTM zone 50 apply and the Helmert settings open/cancel
path were also exercised. The full source regression suite passed
**223 tests** (2 deprecation warnings). Native-window screenshots are retained
locally in `dist/uat-evidence-v0.5.0/`. This is **not** a substitute for
**125%/150% actual Windows scaling**: the owner removed those OS-level tests
from the release acceptance scope on 2026-10-25; they were not passed. See
`docs/RELEASE_CANDIDATE_REVIEW.md`.

## Highlights

- **CRS-first conversions:** Choose source and target coordinate reference
  systems by EPSG code or name, inspect available operation metadata, and use
  an explicit manual datum-operation path when needed.
- **Batch CSV workflow:** Preview source rows, map coordinate columns in any
  order, track progress and cancel a run. By default, preserve original fields
  and append transformed coordinates plus row status/error information; the
  legacy coordinates-only export remains available.
- **Refined desktop UI:** Responsive navigation for wide and narrow windows,
  Chinese/English labels, configurable appearance and an optional offline
  geographic preview.
- **Portable Windows app:** Extract the entire ZIP and run
  `CoordMaster/CoordMaster.exe`; keep the `_internal` directory with it.
  The CLI remains available when running from Python source.

## Accuracy and compatibility

Confirm the CRS, axis order, units, area of use, transformation operation and
datum assumptions against the intended survey/engineering application.
Carrying an input height through a conversion does not perform a vertical
datum transformation. The application is an aid to professional checking,
not a survey-grade accuracy certification.

The package is a Windows x64 portable directory, not an installer, and it is
currently unsigned. Initial launch may trigger a Windows reputation warning.

## Before public publication

- Version metadata, the new ZIP and checksum: **verified for internal RC3**.
- Official matching Qt/PySide source archives are already held locally with
  verified hashes, separately from the EXE ZIP. Finish distributor-controlled
  LGPL source delivery and independent library-replacement testing, plus
  outstanding wheel build/patch provenance. See `THIRD_PARTY_NOTICES.txt` and
  `licenses/SOURCE_ACCESS.md` inside the candidate package.
- OS-level **125%/150% scaling** is explicitly **out of this release's test
  scope by owner decision** (not a PASS). Complete the remaining full modal
  CRS/code/name/swap matrix, batch cancellation and Helmert value-edit/reopen
  behavior, or document their explicit release disposition.
- Keep this candidate and release notes internal until source-access and GUI
  gates are closed and public publication is separately authorized.

No package has been pushed or published by this preparation work.
