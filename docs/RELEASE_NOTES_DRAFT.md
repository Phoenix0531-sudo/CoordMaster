# CoordMaster v0.5.0 — Windows x64 portable release candidate

**Draft only. The local v0.5.0 version and internal release-candidate packaging
are complete. Native Windows acceptance is partial; third-party source access,
LGPL review and publication approval are pending. Do not publish this text as
a GitHub Release yet.**

Current internal Windows x64 candidate:
`CoordMaster-v0.5.0-internal-rc2-20261024-Windows-x64.zip`

SHA-256:
`ea0bb07da356977330d7021f7f228e341e4effed36a0bee0bce6fb350dc4fcee`

This archive passed ZIP integrity, native DLL manifest validation, executable
file/product version checks and the project's 223 automated tests. Real
Windows 10 desktop inspection passed packaged maximize/half-screen layout and
single ECEF conversion at **100% display scale**. Native Windows source-app
testing also passed targeted CRS selection, mapped CSV success/error handling,
and English/Dark setting persistence. This is **not** a substitute for packaged
modal acceptance or **125%/150% actual Windows scaling**; see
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

- Version metadata, the new ZIP and checksum: **verified for internal RC2**.
- Finish native-library license/provenance and LGPL corresponding-source
  delivery; see `THIRD_PARTY_NOTICES.txt` and
  `licenses/SOURCE_ACCESS.md` inside the candidate package.
- Complete outstanding independent real-Windows **125%/150% OS scaling**,
  packaged modal CRS/batch/settings scenarios, cancellation and relevant
  projection/Helmert settings behavior.
- Keep this candidate and release notes internal until source-access and GUI
  gates are closed and public publication is separately authorized.

No package has been pushed or published by this preparation work.
