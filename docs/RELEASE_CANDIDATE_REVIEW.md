# CoordMaster Windows release candidate review

This is an **internal review checklist**, not a public release approval. Do not
publish, push, or create a GitHub Release merely because a ZIP and checksum exist.

Internal review artifact prepared on 2026-10-24:
`dist/CoordMaster-0.4.1-internal-review-20261024-Windows-x64.zip` with
SHA-256 `20aa96b0e25259078cdedeab033c74e0f55d0a351b13a564a6201a1c5dd9c675`.
It contains 319 entries, passes ZIP integrity testing, embeds the updated
license/source-access material, and retains the identical original 0.4.1 EXE.
This **does not** close the new-version or public redistribution gates below.

Licensing refresh candidate prepared on 2026-10-24:
`dist/CoordMaster-0.4.1-internal-review-licensing-rc2-20261024-Windows-x64.zip`
with SHA-256
`4e47389217377736b643f8e6eeb9d6277e45db76b885f6c7ca9f625f8109003e`
(sidecar `.sha256` alongside). It contains 328 entries (325 files plus the
same three stored directory entries as the original ZIP), passes ZIP
integrity testing, and reuses the already-reviewed 0.4.1 EXE and all 54
native DLLs byte-for-byte — no rebuild, no source change. Compared with the
previous internal-review ZIP (319 entries), it adds `licenses/native-deps/`
(eight upstream license originals: OpenSSL 3.5.7, curl 8.19.0, libtiff 4.7.1, zlib 1.3.1,
liblzma 5.8.3, plus version-unresolved libjpeg-turbo, libffi and Mesa texts),
adds `licenses/PyInstaller-Bootloader-COPYING.txt`, and refreshes only
`THIRD_PARTY_NOTICES.txt` and `licenses/SOURCE_ACCESS.md` to their repository
versions at the time RC2 was packaged. The original 0.4.1 ZIP (318 entries)
is an earlier baseline: it also predates the README updates and addition of
`licenses/SOURCE_ACCESS.md`; the nine-added/two-updated comparison here
is specifically against the previous internal-review ZIP. This remains an
internal review artifact: it keeps version 0.4.1, does not turn the
`[Unreleased]` changelog entries into a
release, and does not close the real-GUI or redistribution gates below.

## Version and artifact gate

- Existing baseline: `pyproject.toml` declares `0.4.1`, and the existing
  `CoordMaster.exe` Windows file/product version is `0.4.1`. The current
  `CHANGELOG.md` lists the newer CRS-first interface under `Unreleased`.
- Before naming a final candidate, select a **new release version** and make
  `pyproject.toml`, `scripts/windows_version.txt`, changelog, release notes,
  executable version resource, and the ZIP filename agree. Do not retroactively
  describe new changes as the historical `0.4.1` release.
- Keep the previous `dist/CoordMaster-Windows-x64.zip` unchanged. Verify the
  candidate's full ZIP inventory, embedded README and licensing material,
  executable version resource, and a separately recorded SHA-256 digest.
- `scripts/build_windows.ps1` now refuses to overwrite any existing ZIP or
  sidecar, accepts a versioned `-ArchiveName`, checks the Python and Windows
  resource version strings and fixed numeric tuples (plus any version in the
  filename), and generates a SHA-256 sidecar. Use a **new versioned archive
  name** for the final candidate; the original ZIP must remain available
  for comparison.
  The script still rebuilds the working `dist/CoordMaster/` staging directory,
  so do not treat that directory as a protected reference artifact.
- Third-party source access must be matched to the **actual packaged files**;
  a version-matched upstream URL by itself is not proof of a complete
  corresponding-source offer. Review this gate separately before redistribution.

## Real Windows GUI acceptance — awaiting authorized evidence

The offscreen Qt tests and simulated Qt scaling checks are valuable regressions,
but they are not evidence of native Windows display scaling or visual quality.
Use a real Windows desktop, **restart the application after each OS scale
change**, and capture labelled screenshots or one continuous screen recording.

### Qt offscreen visual and interaction regression (2026-10-24)

- Rendered the current source application's main window at 1280×800 and 680×800
  logical pixels, plus simulated 100%, 125% and 150% Qt scaling. The narrow
  layout reflowed and retained fixed bottom actions; horizontal scroll maximum
  was zero in the measured cases.
- Visually inspected the CRS picker, batch CSV dialog (including a populated
  preview and automatically mapped columns), and settings dialog. At simulated
  150% scale, dialogs remained operable; the CRS definition expanded without
  moving its confirmation controls outside the window.
- Exercised the source-CRS button through selection of `EPSG:32650`: the main
  window switched to its projected-coordinate input page. Exercised language
  and theme controls with preference writes mocked to avoid changing user data.
- Imported a temporary `latitude,longitude,height` CSV in the batch dialog,
  mapped all three columns, and converted one row from `EPSG:4326` to
  `EPSG:4978`. The output retained original columns, appended result/status
  columns, and reported one success with zero failures.
- The offscreen Qt platform exposed no default fonts; the screenshot harness
  registered Microsoft YaHei UI to render Chinese correctly. This is a test
  environment condition, not evidence of missing glyphs on a native desktop.

These checks ran against the **source application**, not the packaged EXE,
and do not change any `PENDING` native-Windows scenario below to `PASS`.

| Scenario | Action and expected behavior | Native result |
| --- | --- | --- |
| Maximize | At 100%, 125% and 150% Windows display scale, maximize the app; title, toolbar, CRS fields, results and bottom actions are visible or reachable without overlap. | PENDING |
| Half-screen | Snap to half the display (approximately 960 px wide on a 1920 px display); navigation reflows, no horizontal clipping, scrolling works, and dialogs remain on-screen. | PENDING |
| Font and language | Check Chinese and English labels at each scale; long CRS names, operation details, dropdown lists and buttons do not overlap or truncate essential meaning. | PENDING |
| CRS picker | Search `EPSG:4326` and `EPSG:32650` by code and name, apply selections, inspect the operation information, and swap source/target. | PENDING |
| Single conversion | With source `EPSG:4326`, target `EPSG:32650`, enter latitude `0`, longitude `117`, height `42`; expected Easting `500000`, Northing `0`, retained height `42` to the displayed precision. | PENDING |
| Batch CSV | Import `id,lon,h,lat` with `A,117,42,0`; verify mapped columns, preview, progress, successful appended output fields, error-row handling, cancellation and no overwrite on invalid input. | PENDING |
| Settings | Change theme and language, save relevant projection/Helmert choices, close and reopen, and confirm values persist without affecting conversion correctness. | PENDING |

Record the Windows version, display resolution, actual OS scaling percentages,
application build ZIP SHA-256, date, screenshots/recording, tester, and any
failure reproduction steps. Do not convert `PENDING` to `PASS` from test-suite
results alone.

## Draft release note outline (hold publication)

- CRS-first offline desktop workflow: searchable source and target coordinate
  reference systems, conversion operation details, and explicit manual datum
  transformation controls.
- More robust CSV batches: header detection, arbitrary column mapping,
  cancellation, status/error columns and preservation of source data by default;
  the old coordinates-only export remains selectable.
- Responsive navigation, light/dark appearance, Chinese/English UI, offline
  map preview, and a portable Windows directory with a CLI for scripted work.
- Professional limitation: users must verify the CRS, area of use, datum
  transformation and accuracy required for their engineering application.
- Delivery limitations until closed: complete native-library notices/source
  access, real Windows visual acceptance, and final artifact/version/hash gate.
