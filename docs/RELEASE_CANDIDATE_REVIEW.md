# CoordMaster Windows release candidate review

This is an **internal review checklist**, not a public release approval. Do not
publish, push, or create a GitHub Release merely because a ZIP and checksum exist.

Current **v0.5.0 internal Windows x64 release candidate**, rebuilt and inspected
on 2026-10-24:

- Archive: `dist/CoordMaster-v0.5.0-internal-rc2-20261024-Windows-x64.zip`
- SHA-256: `ea0bb07da356977330d7021f7f228e341e4effed36a0bee0bce6fb350dc4fcee`
  (also recorded in the adjacent `.zip.sha256` sidecar).
- ZIP integrity passed for **328 entries**. It includes 54 DLLs, 25 `.pyd`
  extensions, the two READMEs, third-party notices, source-access instructions
  and relevant license texts. All 54 DLL digests agree with the embedded
  `licenses/native-libraries.json` manifest.
- `CoordMaster.exe` file and product versions are both **0.5.0**. Python
  project metadata, Windows version resource, changelog and archive name agree.
- Compared with the retained v0.4.1 licensing-review archive, 77 of 79
  native DLL and extension-module files are byte-identical; only OpenSSL
  `libcrypto-3-x64.dll` and `libssl-3-x64.dll` differ. Both now match the
  managed CPython 3.13.13 distribution's **OpenSSL 3.5.6** DLLs exactly.
- `uv lock --check --offline`, Ruff and all **223 tests** passed. The ZIP,
  SHA sidecar and this review are **internal artifacts only**.

The first v0.5.0 candidate (RC1) was **rejected** after inspection found
unintended OpenSSL 3.5.5 DLLs resolved from a Hermes Git tool on `PATH`.
The build now explicitly pins OpenSSL DLL collection to managed CPython and
verifies their hashes. The rejected RC1 archive and checksum have been moved
recoverably to `dist/rejected/`. Do **not** distribute RC1.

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

- **PASS for internal review:** v0.5.0 metadata, changelog, executable
  resources, archive name, manifest and checksum have been reconciled above.
  The historical v0.4.1 releases and archives remain unchanged.
- The separate **public redistribution gate is still blocked**; passing ZIP
  integrity and version checks alone does not authorize publication.
- `scripts/build_windows.ps1` now refuses to overwrite any existing ZIP or
  sidecar, accepts a versioned `-ArchiveName`, checks the Python and Windows
  resource version strings and fixed numeric tuples (plus any version in the
  filename), and generates a SHA-256 sidecar. It additionally tolerates
  transient antivirus locks while creating a unique temporary ZIP and pins
  the OpenSSL DLLs to the managed Python environment.
  The script still rebuilds the working `dist/CoordMaster/` staging directory,
  so do not treat that directory as a protected reference artifact.
- Third-party source access must be matched to the **actual packaged files**;
  a version-matched upstream URL by itself is not proof of a complete
  corresponding-source offer. Review this gate separately before redistribution.

## Real Windows GUI acceptance — partial native evidence

The offscreen Qt tests and simulated Qt scaling checks are valuable regressions,
but they are not evidence of native Windows display scaling or visual quality.
This review additionally exercised a **real Windows 10.0.19045 interactive
desktop** on 2026-10-24, with **1920×1080 resolution, actual 100% OS scale
(Qt logical DPI 96, device pixel ratio 1), and the native Qt `windows`
platform**. Native grabs were visually inspected during testing; they have
not been archived as a complete repeatable 125%/150% screenshot series.
All interactive application tests used an **isolated temporary configuration**
instead of the user's normal settings.

The packaged v0.5.0 RC2 executable was launched, maximized and inspected,
then separately displayed at approximately 960px half-screen width. At both
sizes its workspace and footer controls were visible without observed
horizontal clipping. Windows UI Automation populated latitude `0`,
longitude `117`, height `42` and invoked conversion in the **packaged
EXE** with source `EPSG:4326`, target `EPSG:4978`; it returned
X=`-2895632.6716`, Y=`5682999.1014`, Z=`0.0000`.

Native Windows Qt tests against the **same project source** (rather than the
frozen EXE) also covered:

- At 680×900, horizontal scrollbar maximum `0`; fixed action footer visible.
- The actual main-window CRS picker searching for `EPSG:32650` and applying
  that target. Conversion of latitude `0`, longitude `117`, height `42`
  produced Easting `500000.0000`, Northing `0.0000`, height `42.0000`.
- The batch dialog opened a temporary `id,lon,h,lat` CSV. Automatic column
  mapping `[3,1,2]` converted the valid row, retained original fields and
  wrote `ok` status; an invalid numeric row remained with `error` status
  and `invalid_numeric_coordinate` detail.
- The settings dialog switched to **English + Dark**, stored those choices
  in the isolated config and correctly restored them in a fresh app instance.

These demonstrate functioning native controls but do **not** establish that
every modal path was separately driven through the packaged executable. Actual
OS scaling at 125% and 150% is **not yet tested**; altering the user's
system-wide scaling was deliberately avoided.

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

The offscreen checks above ran against the **source application**, not the
packaged EXE. They remain separate from native Windows evidence.

| Scenario | Action and expected behavior | Native result |
| --- | --- | --- |
| Maximize | At 100%, 125% and 150% Windows display scale, maximize the app; title, toolbar, CRS fields, results and bottom actions are visible or reachable without overlap. | **PASS at 100% packaged EXE**; 125%/150% PENDING |
| Half-screen | Snap to half the display (approximately 960 px wide on a 1920 px display); navigation reflows, no horizontal clipping, scrolling works, and dialogs remain on-screen. | **PASS at 100% packaged EXE for main window**; modal layouts at other scales PENDING |
| Font and language | Check Chinese and English labels at each scale; long CRS names, operation details, dropdown lists and buttons do not overlap or truncate essential meaning. | **PARTIAL**: packaged Chinese main UI and native Qt English/Dark settings visually checked at 100%; 125%/150% PENDING |
| CRS picker | Search `EPSG:4326` and `EPSG:32650` by code and name, apply selections, inspect the operation information, and swap source/target. | **PARTIAL**: `EPSG:32650` search/apply PASS in native Windows source app; packaged modal and full search/swap matrix PENDING |
| Single conversion | With source `EPSG:4326`, target `EPSG:32650`, enter latitude `0`, longitude `117`, height `42`; expected Easting `500000`, Northing `0`, retained height `42` to the displayed precision. | **PASS**: source app target 32650; packaged EXE separately PASS for target 4978 |
| Batch CSV | Import `id,lon,h,lat` with `A,117,42,0`; verify mapped columns, preview, progress, successful appended output fields, error-row handling, cancellation and no overwrite on invalid input. | **PARTIAL**: native Windows source app mapping, preview, success and invalid-row retention PASS; packaged modal, cancellation and no-overwrite checks PENDING |
| Settings | Change theme and language, save relevant projection/Helmert choices, close and reopen, and confirm values persist without affecting conversion correctness. | **PARTIAL**: native Windows source app English/Dark persistence PASS; projection/Helmert paths and packaged dialog PENDING |

Record the Windows version, display resolution, actual OS scaling percentages,
application build ZIP SHA-256, date, screenshots/recording, tester, and any
failure reproduction steps. Do not convert `PENDING` to `PASS` from test-suite
results alone.

**Public release remains BLOCKED** pending exact remaining native-library
provenance and a compliant corresponding-source / LGPL replacement route,
125%/150% real OS-DPI acceptance, and completion of the partially exercised
modal scenarios. A release publisher must review these gates and separately
authorize publication; the internal version choice alone is not that approval.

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
