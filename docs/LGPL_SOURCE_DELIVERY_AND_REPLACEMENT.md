# CoordMaster v0.5.0 RC3 — LGPL source handoff and replacement instructions

**Internal distribution preparation, 2026-10-25. Not a public source offer or
permission to publish.** Keep the application ZIP, source files and this
document together if a distributor later authorizes an external delivery.

## Exact artifact set

The reproducible folder is made by `scripts/stage_release_handoff.ps1` from the
unchanged, already-tested RC3 archive and the separately retained official
sources. Run `-VerifyOnly` to check an existing folder without copying files.

| Artifact | SHA-256 |
| --- | --- |
| `CoordMaster-v0.5.0-internal-rc3-20261024-Windows-x64.zip` | `d221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757` |
| `source/qt-everywhere-src-6.12.0.tar.xz` | `98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165` |
| `source/pyside-setup-everywhere-src-6.12.0.tar.xz` | `099c1a597cf33c1b000e11cf68a0b82d216fb802bf81726efc720394f10c7751` |

The application ZIP contains the Qt/PySide LGPL/GPL texts, the project's
third-party notices, Qt module attribution pages, and `licenses/SOURCE_ACCESS.md`.
The latter identifies the matching source archives and other bundled native
dependencies. The source tarballs are not part of the 48 MB application ZIP;
**the entire handoff folder must be provided**, not only that ZIP or a list of
upstream URLs. A checksum list travels alongside the files. The source records
the upstream Qt 6.12.0 and PySide/Shiboken 6.12.0 releases; any wheel-specific
modifications, if identified, must also be delivered as source/patches with
build instructions before claiming corresponding-source completeness.

The project uses dynamic Qt libraries and ships without a Qt lockout, digital
signature enforcement, or activation check. End users may study, modify,
replace and debug the LGPL components, including reverse engineering needed
for debugging modifications. These rights cannot be restricted by a future
distributor's license terms. Do not treat the permission to link dynamically
as a waiver of source or replacement obligations.

The internal handoff also includes `DEPENDENCY_PROVENANCE_V050.md`,
`INDEPENDENT_QT_PYSIDE_REBUILD_RC3.md`, `RELEASE_CANDIDATE_REVIEW.md` and
`RELEASE_NOTES_DRAFT.md`, so the receiving
reviewer can see both the completed GUI acceptance and the unresolved
redistribution requirements. This set must not be treated as a public release.
The attached `replacement-proof/qt-pyside-candidate/` directory holds
eleven independently built binaries plus their build provenance. **Those
candidate libraries are test evidence, not replacements to apply to the
original pristine RC3 archive.**

## Library replacement procedure (Windows x64)

1. Retain a pristine copy of the RC3 ZIP. Extract it into a **new, isolated**
   directory; do not modify the user's original installation or the archived
   reference build. Close all CoordMaster processes before replacing anything.
2. Build compatible **Qt 6.12.0** and, when replacing Python binding code,
   **PySide6/Shiboken 6.12.0** from the supplied source archives. Use a Windows
   x64 MSVC toolchain compatible with the packaged ABI and Python 3.13 ABI;
   the official Qt and Qt for Python Windows building guides describe toolchain
   and `qtpaths.exe` / `setup.py build` requirements. Preserve needed features
   and dependencies. An arbitrary same-named DLL or another Qt minor version
   is **not** an acceptable substitute.
3. Replace the selected matching files under `CoordMaster/_internal/`: e.g.
   `Qt6Core.dll`, `Qt6Gui.dll`, `Qt6Widgets.dll`, `Qt6Network.dll`, `Qt6Svg.dll`,
   `pyside6.abi3.dll`, `shiboken6.abi3.dll`. Keep the needed matching plugins
   under `_internal/PySide6/plugins/`, including `platforms/qwindows.dll`.
   For a PySide/Shiboken rebuild, replace the compatible `.pyd` extension
   modules under `_internal/PySide6/` and `_internal/shiboken6/` as a set.
4. Record each replacement's source checkout/tag, build commands, compiler,
   flags, patches, **before/after SHA-256**, and runtime module paths. Run
   `scripts/uat_windows_packaged.ps1 -ExePath <isolated\CoordMaster.exe>
   -Scenario crs` and similarly `-Scenario batch`; also check normal GUI
   startup, a CRS selection and a conversion on the modified build.
5. Successful startup with an identical copy of the original DLLs is only
   a layout smoke test. For a genuine replacement acceptance result, a library
   built **independently** from the corresponding source, with a different
   verified hash, must load and pass the application checks. Do not alter
   shipped DLLs merely to force a different hash.

Official references:

- https://www.qt.io/development/open-source-lgpl-obligations
- https://www.gnu.org/licenses/lgpl-3.0.html
- https://doc.qt.io/qt-6.12/windows-building.html
- https://doc.qt.io/qtforpython-6/building_from_source/windows.html

## Acceptance and handoff boundary

Source archives and their SHA-256 values have been verified. On
2026-10-25, MSVC independently compiled Qt 6.12.0 and PySide/Shiboken
6.12.0 components from these original upstream archives, with **no source
patches**. Eleven files, including the matched Windows platform plugin,
were swapped into a temporary RC3 extraction; actual Windows native-GUI
inspect, CRS selection and CSV batch scenarios **all passed**. Runtime
module-path inspection also confirmed the replaced Qt and Python-binding
libraries were actually loaded. See
`docs/INDEPENDENT_QT_PYSIDE_REBUILD_RC3.md` for commands, hashes and the
important partial-wheel-packaging limitation.

The published PySide COIN source recipe now identifies major official build
flags and Windows Python 3.14.3. However, **the specific released wheel's
fully resolved Qt configure arguments, external patch history and producer
attestation remain unavailable**. Successful independent ABI-compatible
substitution does not prove binary-identical reproducibility or that every
upstream build-time change is known. See
`docs/DEPENDENCY_PROVENANCE_V050.md` for the remaining audit.

Internal handoff is ready; **external/public release remains a separate
decision**, contingent on corresponding-source and license review and
explicit distributor authorization. This document is an engineering
delivery procedure, not legal advice.
