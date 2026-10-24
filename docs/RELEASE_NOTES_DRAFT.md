# CoordMaster — next Windows portable release

**Draft only. Version, download URL, final SHA-256 and release approval are
pending. Do not publish this text as a GitHub Release yet.**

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

- Select and synchronize the next version in Python metadata, the Windows
  executable resource, changelog, ZIP name and these notes.
- Finish native-library license/provenance and LGPL corresponding-source
  delivery; see `THIRD_PARTY_NOTICES.txt` and
  `licenses/SOURCE_ACCESS.md` inside the candidate package.
- Complete independent **real Windows** acceptance for maximized/half-screen
  layouts and 100%/125%/150% system scale, CRS selection, batch and settings.
- Build the final ZIP and publish its **new** SHA-256 only after these checks.

No package has been pushed or published by this preparation work.
