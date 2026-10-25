# CoordMaster RC3 — independently built Qt/PySide replacement acceptance

2026-10-25. **Internal technical evidence, not a vendor reproducible-build
certificate or a public redistribution authorization.**

## Source and build

The frozen 48 MB RC3 archive has SHA-256
d221c5172ce32235fe9d9a5f1fd7d58746471e050eb10e6b02fd377bab507757.
It was **not rebuilt or modified**.

- Official Qt 6.12.0 source archive SHA-256:
  98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165.
- Official PySide/Shiboken 6.12.0 source archive SHA-256:
  099c1a597cf33c1b000e11cf68a0b82d216fb802bf81726efc720394f10c7751.
- Qt-provided libclang 20.1.3 Windows build tool archive SHA-256:
  979a59e3ac64f2fd2722462fdec0b404788acb8b145cc8de1d123ab50192747f.
- MSVC 2022 x64 (cl 19.44.35228), CMake 4.3.3, Ninja 1.13.2; dynamic,
  Release-mode QtBase 6.12.0 built and installed independently in the
  ignored dist/lgpl-rebuild-v0.5.0/ tree. Full QtBase Ninja build: 1,506
  steps, exit code 0.
- Qt CMake options: Release; tests, examples and docs disabled;
  QT_INSTALL_CONFIG_INFO_FILES enabled. FEATURE_cxx17_filesystem was
  enabled after a successful separately compiled/executed MSVC C++17 probe:
  an earlier CMake capability check had failed on a transient Windows
  executable file lock (LNK1104). No Qt source patch was made.
- Isolated Python 3.13.13 virtual environment with the upstream PySide
  build requirements and the Qt-provided libclang 20.1.3.

PySide/Shiboken source build command:

    python setup.py build --qtpaths=<local Qt 6.12.0>/bin/qtpaths.exe
      --module-subset=Core,Gui,Widgets --ignore-git --parallel=4
      --limited-api=yes --disable-pyi --skip-mypy-test
      --qt-src-dir=<official Qt 6.12.0>/qtbase

Shiboken generator, Shiboken module, PySide Core/Gui/Widgets extensions and
both runtime DLLs **compiled successfully from official unmodified sources**.
The optional full-wheel packaging stage subsequently failed because this
minimal QtBase installation lacks the Qt Designer plugin directory.
The independent candidate uses the genuinely compiled DLL/.pyd artifacts
from the build/install/package staging folders, **not** a completed new wheel.

## Eleven real library replacements

Each candidate has a different SHA-256 from its same-named file inside the
immutable RC3 ZIP. Below are the **independently compiled** digests:

| Path relative to the frozen application's _internal folder | SHA-256 |
| --- | --- |
| Qt6Core.dll | c71a86491bb20b42d6d9a50ea2283c0559b932507bf2c7d32430e0234a3a51e3 |
| Qt6Gui.dll | 25080235edfd41fe04476ec5e6edafef1386e9b2085bcdd81895660a12327005 |
| Qt6Widgets.dll | 9c9233df378a4dea34fcf387024d8dac7c58450fb72db780575527275fdcd6ca |
| Qt6Network.dll | da6d9e35ccd0e69aa3a42233dcdaf7b2b926b791f2b272651776a50d9962fc82 |
| PySide6/plugins/platforms/qwindows.dll | fdcacd78ab8919eec98dcbf506acd2d933e2987bfcfa2fb8b2be810164541c36 |
| pyside6.abi3.dll | 36a1fe7e9dbec9280ecde370f7f56b0742c212129ff9d539cdb8baf2be3bd158 |
| shiboken6.abi3.dll | c0828fbcb5c7493ff95977c40adbdfea2ef5904e3af418c46c1269a33312664a |
| PySide6/QtCore.pyd | 456ffb0c862a0ed4138d6e9595cf539c5301b1d50020a5d73cfd620965aecb9c |
| PySide6/QtGui.pyd | 6c9f6de9edab9de1f34fab65e82447bdb9c88d4b0d99b8d2c9ea7e14a933bb93 |
| PySide6/QtWidgets.pyd | 0c516a9914638b7f17b346dca94f8256c9200065405211ac1a1a3a04bcfbe58b |
| shiboken6/Shiboken.pyd | 60ce1e4b86ced0dbb275d8d95a92e17a2c4f3786ed9779a0c0d128bdadedb775 |

Execution command:

    powershell -File scripts/verify_lgpl_replacement.ps1
      -ReplacementRoot dist/lgpl-rebuild-v0.5.0/qt-pyside-candidate -RunGui

The harness validated the original and replacement hashes, extracted the
**original** RC3 ZIP into a new temporary directory, replaced only these
files, launched its actual EXE, and verified loaded module paths. Qt's
Core/Gui/Widgets DLLs and **all six** PySide/Shiboken runtime modules
were verified loaded from that temporary EXE's _internal folder.

Three Windows native-GUI scenarios **PASS**:

1. Inspect: startup, required navigation buttons and window bounds.
2. CRS: search, select and confirm EPSG:32650.
3. Batch: mapped CSV, valid and invalid rows, output/status/error fields.

**Platform-plugin compatibility finding:** the four independent QtBase
DLLs alone booted but Windows UI Automation detected no buttons with the
original qwindows.dll. Including the matching independently built Qt
Windows platform plugin resolved this, and all three scenarios passed.

Earlier **original-RC3** tests also passed batch cancellation on 250,000
rows and Helmert 7-parameter save/relaunch. These are **not claimed as
rerun against the independent binding candidate**.

## Verifiable official CI recipe, and what cannot be certified

The PySide 6.12.0 source contains coin_build_instructions.py and
coin/instructions_utils.py. Its Windows CI recipe selects Python **3.14.3**
(consistent with the observed official wheel build metadata), and runs
setup.py build with **--standalone, --unity, --build-tests,
--log-level=verbose, --limited-api=yes, --qtpaths, --shorter-paths,
--package-timestamp**, plus optional compiler launcher and conditional
snapshot options. The independent test instead used Python 3.13.13, relying
on the supported Python Limited API (abi3). These are **source-verified
upstream recipe options**, not an attested actual per-wheel command line.

The official QtBase sources contain COIN instructions for CMake configure,
build and install. However, Qt's COIN_CONFIGURE_ARGS, CMAKE_ARGS,
COMMON_CMAKE_ARGS, per-run environment, feature switches and possible
external patch inputs are variables furnished by the producer's CI job.
Their **final resolved values and the original binary's complete
patch/feature provenance are not independently attested** by public
release archives or wheel metadata. No source patches were made in *our*
independent builds; that does not prove none existed upstream.

## LGPL distribution obligations and handoff boundary

The internal handoff includes the original RC3 ZIP, relevant upstream
source archives, license texts and notices, source-access mapping,
build instructions, independent replacement candidate and checksum
evidence. For an LGPLv3 combined work, a distributor must preserve
required copyright/license notices and library modification/debugging
rights, provide applicable minimal corresponding library sources and
its actual patches, allow a suitable interface-compatible shared-library
replacement, and provide installation information if GPLv3 section 6
requires it. Other native dependency licenses require their own review.
The original one-folder DLL layout and this genuine runtime replacement
demonstrate the **technical shared-library mechanism**, not conclusive
legal compliance.

**Internal user handoff: ready after integrity checks. Public/external
distribution: NOT authorized or certified.** Before public publication,
obtain missing distributor/vendor patch/build attestation where required,
complete license review, and obtain explicit publication approval.
This is an engineering record, not legal advice.
