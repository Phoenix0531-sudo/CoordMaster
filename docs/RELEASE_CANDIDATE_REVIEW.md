# CoordMaster Windows release candidate review

This is an **internal review checklist**, not a public release approval. Do not
publish, push, or create a GitHub Release merely because a ZIP and checksum exist.

Current **v0.5.0 internal Windows x64 release candidate**, rebuilt and inspected
on 2026-10-24:

- Archive: `dist/CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip`
- SHA-256: `d221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757`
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
- `scripts/verify_windows_archive.py` checked the complete CRCs, sidecar,
  version, current README/notices/source-access texts, eight native notice
  files, and the hashes of all 54 bundled DLLs. `uv lock --check --offline`
  and Ruff passed; `uv run --offline pytest -q` reported **223 passed,
  2 deprecation warnings** on 2026-10-24.
  The ZIP, sidecar and this review are **internal artifacts only**.

RC2 remains a previously verified but **superseded internal** build; RC3 adds
the original release-tag license files for the actual libjpeg-turbo **3.1.4.1**
and libffi **3.4.6** bundled binaries and the more exact source-access mapping.
The separate official Qt and PySide/Shiboken 6.12.0 source archives were
downloaded to `dist/source-offer-v0.5.0/` (not in the application ZIP), then
reverified by `scripts/prepare_lgpl_source_bundle.ps1 -VerifyOnly`; both
files matched their pinned sizes and SHA-256 values. That prepares local
source retention, **not yet public corresponding-source delivery**.

On 2026-10-25, the original RC3 ZIP, checksum sidecar, both LGPL source
archives, source checksums, replacement instructions and native build
provenance audit were collected in an **internal** handoff at
`dist/handoff-v0.5.0-rc3-20261025/`. The immutable handoff is checked with
`scripts/stage_release_handoff.ps1 -VerifyOnly` and needs no RC3 rebuild.
See `docs/LGPL_SOURCE_DELIVERY_AND_REPLACEMENT.md` and
`docs/DEPENDENCY_PROVENANCE_V050.md`. On 2026-10-25 the **independently
compiled** Qt 6.12.0 and PySide/Shiboken 6.12.0 were substituted
successfully in an isolated RC3 copy: **11 actual different-hash binaries**,
including the matched qwindows platform plugin, passed native Windows
GUI, CRS and batch tests. All replacement Qt and binding module paths
were checked within the isolated executable directory. See
`docs/INDEPENDENT_QT_PYSIDE_REBUILD_RC3.md`. **Exact upstream wheel
producer CI inputs/patch attestation, license review and public
publication approval remain separate open points.**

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

The new repeatable `scripts/uat_windows_packaged.ps1` additionally drove the
**actual v0.5.0 RC3 frozen EXE** under isolated temporary settings, using
native Windows UI Automation and window-relative input directed only at its
own PID:

- In a **960×950px** native window with per-process `QT_SCALE_FACTOR=1.5`,
  all required main action/navigation buttons stayed inside the main-window
  bounds. The same bound check passed with Qt scale **1.25**. This changes
  **only the app process's Qt scaling**; it is **not a Windows OS 125%/150%
  display scale test**.
- The packaged CRS selector searched and selected `EPSG:32650`, and the main
  source-CRS button updated as expected.
- The packaged batch dialog converted `id,lon,h,lat` with one valid and one
  invalid row; the output CSV preserved input fields and appended result,
  status and error fields. An invalid input file did not overwrite a sentinel
  existing output file.
- The packaged settings dialog selected English and Dark and wrote valid
  `language.json` / `display.json` values in an isolated config folder.
- Its nested projection dialog accepted the default UTM zone 50 and changed
  the application's target CRS to `EPSG:32650`; the nested manual Helmert
  dialog opened with Save/Cancel actions and was canceled without changing
  any transformation parameters. Subsequently the **RC3 ZIP-extracted**
  executable saved all seven manually edited Helmert parameters, verified
  `manual_operation.json`, and restored them both on dialog reopen and after
  a **fresh executable process**. Manual enable is deliberately off on a
  fresh launch, even when the parameters themselves were saved.
- `scripts/uat_windows_rc3_archive.ps1` hash-checked and extracted the
  **unchanged original RC3 ZIP** into an isolated temporary directory. The
  native GUI canceled a **250,000-row CSV** during progress; a preexisting
  output sentinel stayed byte-identical and no temporary output remained.
  All three scenarios (cancel, Helmert save, fresh-process readback) passed,
  with Qt6Core/Gui/Widgets loaded from this executable's `_internal` folder.
- Original native-window PNG evidence was captured by
  `scripts/capture_windows_packaged.ps1` under
  `dist/uat-evidence-v0.5.0/` for 1440×900 Qt-process 100% and 960×900
  Qt-process 125%/150%. At the narrow simulated 150% scale, the middle
  content scrolls vertically while the bottom Convert/Copy actions remain
  visible. These captures are **not** actual OS-DPI 125%/150% evidence.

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

These demonstrate functioning native controls in both source and packaged
processes, but do **not** establish a complete modal/window matrix. Actual
OS scaling at 125% and 150% was **not tested**; altering the user's
system-wide scaling was deliberately avoided. On **2026-10-25**, the project
owner explicitly removed system-level 125%/150% scaling from the required
release acceptance scope, retaining the completed packaged GUI and per-process
Qt scaling checks. This is a **scope waiver**, not a PASS or a conclusion that
all OS scaling issues are outside application responsibility.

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
| Maximize | At the reviewed actual Windows 100% scale, maximize the app; verify toolbar, CRS fields, results and bottom actions. | **PASS at actual OS 100% packaged EXE**; 125%/150% OS-level tests **WAIVED by owner**, not PASS |
| Half-screen | Snap to approximately 960px on the reviewed desktop; navigation reflows and actions remain reachable. | **PASS at OS 100% packaged EXE main window**; Qt-process 125%/150% 960px button bounds PASS; OS-level tests **WAIVED** |
| Font and language | Check Chinese and English labels, dropdown lists and action controls at the reviewed scale and simulated Qt scaling. | **PARTIAL**: packaged settings successfully select/persist English/Dark at Qt-process 150%; OS-level 125%/150% **WAIVED** |
| CRS picker | Search `EPSG:4326` and `EPSG:32650` by code and name, apply selections, inspect the operation information, and swap source/target. | **PARTIAL**: `EPSG:32650` search/apply PASS through packaged RC3 dialog at Qt-process 150%; full code/name/swap matrix PENDING |
| Single conversion | With source `EPSG:4326`, target `EPSG:32650`, enter latitude `0`, longitude `117`, height `42`; expected Easting `500000`, Northing `0`, retained height `42` to the displayed precision. | **PASS**: source app target 32650; packaged EXE separately PASS for target 4978 |
| Batch CSV | Import `id,lon,h,lat` with `A,117,42,0`; verify mapped columns, preview, progress, successful appended output fields, error-row handling, cancellation and no overwrite on invalid input. | **PASS for exercised operations**: packaged RC3 mapped valid/error rows; invalid input preserved output; real extracted RC3 GUI canceled an in-flight 250,000-row batch without changing existing output or leaving temporary output. |
| Settings | Change theme and language, save relevant projection/Helmert choices, close and reopen, and confirm values persist without affecting conversion correctness. | **PASS for exercised operations**: packaged RC3 English/Dark files and UTM 50 apply; real extracted RC3 GUI saved all seven Helmert values and restored them same-process and fresh-process, with manual enable deliberately off after restart. |

Record the Windows version, display resolution, actually tested OS scale,
application build ZIP SHA-256, date, screenshots/recording, tester, and any
failure reproduction steps. Do not convert untested scenarios to `PASS` from
Qt-process scaling or test-suite results alone.

**Public release remains BLOCKED** pending original producer's unverified
full native wheel/compiler/patch provenance, review of corresponding-source
distribution completeness, and completion or explicit disposition of the
remaining CRS code/name/swap modal matrix. The **11-library independently
built Qt/PySide replacement and native runtime test are now PASS**, as are
the original RC3 batch-cancel and Helmert save/reopen tests. OS-level
125%/150% DPI testing is not a blocking gate per the owner's 2026-10-25
decision; the scope limitation remains disclosed above. A release
publisher must review these gates and separately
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
- Delivery limitations until closed: remaining original native wheel build
  attestation, LGPL external source-distribution/legal approval,
  outstanding edge-case decisions and
  separate authorization to publish. The internal artifact/version/hash gate
  has already passed.
