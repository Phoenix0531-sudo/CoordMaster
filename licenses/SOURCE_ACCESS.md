# CoordMaster portable build: source access and binary provenance

This file describes the **observed Windows x64 portable artifact**, not all of
the project's possible dependencies. It is a retrieval and review record, **not
a promise that corresponding-source redistribution obligations have already
been fulfilled**. The pre-release artifact remains internal.

## Binary-to-source identification

The historical `CoordMaster-Windows-x64.zip` v0.4.1 baseline contains 318
entries. The v0.5.0 internal candidate contains 54 DLL paths and 25 `.pyd`
extension paths, with per-DLL SHA-256 values in the embedded
`licenses/native-libraries.json`. Eight pairs are byte-identical copies
under `_internal/` and `_internal/pyproj.libs/`; these are eight components,
not sixteen independently licensed works. Revalidate the manifest after
every rebuild, including the DLL origin checks below.

| Actual bundled work | Evidence in this build | Source retrieval |
| --- | --- | --- |
| Qt Core, Gui, Network, Svg, Widgets, Windows platform/image/network plugins | Qt `6.12.0`; `Qt6*.dll` and Qt plugin DLLs under `_internal/PySide6` | Qt 6.12.0 upstream source archive below |
| PySide6-Essentials and Shiboken Python bindings | `6.12.0`; `pyside6.abi3.dll`, `shiboken6.abi3.dll`, `PySide6/*.pyd`, `shiboken6/*.pyd` | Qt for Python/Shiboken 6.12.0 source archive below |
| pyproj extension modules | `3.8.0`; `_internal/pyproj/*.pyd` | pyproj 3.8.0 sdist below |
| PROJ native library | Runtime reports PROJ `9.8.1`; `proj_9-*.dll` (two identical copies) | Official PROJ 9.8.1 source archive below |
| Python runtime and standard extensions | Python `3.13.13`; `python313.dll`, `python3.dll`, standard-library `.pyd` files; byte-for-byte match of packaged `python313.dll` against the uv-managed CPython installation | CPython 3.13.13 source **plus the build recipe and patches** for Astral `python-build-standalone` build `20260510`; bundled `Python-LICENSE.txt` |
| PyInstaller bootloader inside `CoordMaster.exe` | `build/pyinstaller/CoordMaster/EXE-00.toc` identifies the `runw.exe` bootloader in the cached **PyInstaller 6.22.3** installation; built EXE and archived EXE match | PyInstaller source tag `v6.22.3` and its bootloader distribution exception; reproduce against recorded bootloader before public release |
| Other non-Qt native DLLs | OpenSSL, curl, libffi, liblzma, JPEG, TIFF, SQLite, zlib, Mesa software renderer and Microsoft runtime DLLs are present | OpenSSL DLLs are pinned to the managed CPython distribution in the v0.5.0 build script; license texts staged in `licenses/native-deps/`; other binary build/patch provenance **still requires verification** |

### Additional local binary provenance (not an upstream source audit)

The bundled `python313.dll` and uv-managed
`cpython-3.13.13-windows-x86_64-none/python313.dll` both have SHA-256
`a049780ec6abb5de96b89819b3d0ec94a2ce373508d2c2c3510eab6c02895265`.
The uv-managed Python installation contains a `BUILD` marker `20260510`.
Astral's `python-build-standalone` supplies uv's managed Python distributions;
the official CPython tarball alone does not document that specific compiled
distribution's build settings, patches or native dependencies.
The packaged `_internal/libffi-8.dll` also matches that managed Python
installation's `DLLs/libffi-8.dll` byte-for-byte (SHA-256
`fa39a2083b10d3742c545eaeb1d84c85351d90a5de8aec552cc80c1be8879914`).
The packaged `_internal/PySide6/opengl32sw.dll` matches the installed
PySide6-Essentials wheel copy byte-for-byte (SHA-256
`18aedc7a4b610f53bcc7b7a5c5ed9293c7e86f030e3273ad54ed3bb1ebd36702`).
Thus these two DLLs have identified distribution owners, but their precise
upstream third-party license/patch notices still need confirmation.

The v0.5.0 packaging check also pins both OpenSSL DLLs to the **same managed
CPython 3.13.13 distribution**, rather than accepting a same-named DLL from
an unrelated Git or other executable directory on `PATH`:

- `_internal/libcrypto-3-x64.dll`: OpenSSL `3.5.6`, SHA-256
  `dc62f57d7f00f02d37d3fcb96c847be59ddbac4914e6db9389757d3eacee3b7a`.
- `_internal/libssl-3-x64.dll`: OpenSSL `3.5.6`, SHA-256
  `6abd6cb59b82bed9e2b54e0b1fa636e5b302d49f669b40cee7779fdd5c76a296`.

The internal v0.5.0 build script verifies both byte-for-byte against the
managed CPython `DLLs/` directory after PyInstaller collection. The earlier
v0.4.1 licensing-review RC2 ZIP instead contains OpenSSL `3.5.7` binaries;
it remains an unchanged historical artifact, not the provenance for v0.5.0.

The retained PyInstaller build trace identifies
`PyInstaller/bootloader/Windows-64bit-intel/runw.exe` in a cache containing
`pyinstaller-6.22.3.dist-info`. The cached bootloader SHA-256 is
`2291f269c3a3804fde1079462239e09a8b32ffbeeaa8f628a531faf5be77d41`.
The build trace and the current EXE have matching file timestamps and sizes;
this is a stronger version identification than examining the EXE's strings,
but a new release must re-record the bootloader version and hash.

Windows PE version resources in the **v0.5.0 candidate build** report:

| Bundled library family | Observed file/product version |
| --- | --- |
| OpenSSL `libcrypto-3-x64` / `libssl-3-x64` | `3.5.6` (managed CPython; v0.4.1 RC2 contained `3.5.7`) |
| curl `libcurl` | `8.19.0` |
| XZ `liblzma` | `5.8.3` |
| SQLite `sqlite3` | `3.53.0` |
| TIFF `tiff` | `4.7.1` |
| zlib `zlib1` | `1.3.1` |
| JPEG `jpeg62` | `62,4,0,0` (ABI/file version, **not** a verified libjpeg-turbo release) |
| MSVC runtime `msvcp140` | `14.51.36247.0`; other packaged runtime files report `14.44.35211.0` |

Several files (including `libffi-8`, `proj_9` and `opengl32sw`) do not carry
usable PE version resources. These observations do not identify the wheel's
upstream build recipe, exact third-party source revisions or patch status.

### Versioned upstream source records

1. **Qt 6.12.0**:
   `https://download.qt.io/official_releases/qt/6.12/6.12.0/single/qt-everywhere-src-6.12.0.tar.xz`
   — 443,394,020 bytes; SHA-256
   `98ff4f44bac6ec3e1e62ee2a4316ae0e3d15badb015d753cc0268a20db52f165`.
   The official `.mirrorlist` URL formed by appending `.mirrorlist`
   independently lists both values.
2. **PySide/Shiboken 6.12.0**:
   `https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.0-src/pyside-setup-everywhere-src-6.12.0.tar.xz`
   — 18,211,772 bytes; SHA-256
   `099c1a597cf33c1b000e11cf68a0b82d216fb802bf81726efc720394f10c7751`.
   The corresponding Qt mirror-detail page provides these values.
3. **pyproj 3.8.0**:
   `https://files.pythonhosted.org/packages/c8/29/6598570c90cbfc84ddefc3ccac4aa412bf51a527d72c74cc4fe64a5e6f24/pyproj-3.8.0.tar.gz`
   — 242,018 bytes; SHA-256
   `efa59725bba68bf97fa808b61302df32934acdceb6a5c92a8dd0e71dc266a876`
   (recorded in `uv.lock`).
4. **PROJ 9.8.1**:
   `https://download.osgeo.org/proj/proj-9.8.1.tar.gz`, linked by the
   official PROJ past-releases page — 5,981,846 bytes; SHA-256
   `af5b731c145c1d13c4e3b4eeb7d167e94e845e440f71e3496b4ed8dae0291960`.
   The downloaded upstream archive was hashed locally; the digest agrees with
   separately published release checksums. This identifies the source archive,
   not the full provenance of pyproj's prebuilt PROJ DLL.
5. **CPython 3.13.13**: official Python release source at
   `https://www.python.org/ftp/python/3.13.13/Python-3.13.13.tar.xz`,
   the shipped `Python-LICENSE.txt`, and the Astral
   `https://github.com/astral-sh/python-build-standalone` source/build recipe
   corresponding to the observed `20260510` distribution. The exact source
   revision, patches and build-dependency inventory **remain to be pinned**.
6. **PyInstaller 6.22.3**: source tag
   `https://github.com/pyinstaller/pyinstaller/releases/tag/v6.22.3` and
   `https://pyinstaller.org/en/stable/license.html` (GPLv2 with the
   executable/bootloader distribution exception; Apache-licensed files also
   exist in the build tool). PyInstaller's official guidance expressly says
   its license file and acknowledgement need **not** be included with the
   resulting application; the notice here is retained for transparency,
   not presented as a separate mandatory source bundle. The build allows
   `pyinstaller>=6.16,<7` rather than pinning a concrete version; the observed
   build's cache and build trace resolve that version **for this EXE only**.

The `uv.lock` also records the exact Windows x64 wheel SHA-256 values:

- `pyside6_essentials-6.12.0-cp310-abi3-win_amd64.whl`:
  `c9a95102aa23c1f86516a30d5a9be37552d324eee7e567eb7508973f1218cb42`.
- `shiboken6-6.12.0-cp310-abi3-win_amd64.whl`:
  `a1906cb8116869178c64b6bab52623bbc8b4ceed7b30bfc3c9aa0f6e67f6438e`.
- `pyproj-3.8.0-cp313-cp313-win_amd64.whl`:
  `d7b542e249eb593c1af737b7124648868383b69744ab6a1a0a2ffd0113c997f4`.

These hashes identify published inputs in the lockfile. They do **not**
prove the archived DLLs were built without additional patches or modified
linkage. A source review must reconcile the exact compiled binaries, their
build flags and any modifications; consult the upstream wheel's notices.

### Official license texts staged in `licenses/native-deps/`

Retrieved verbatim from the matching official upstream release tags where a
version is pinned; local SHA-256 recorded per file. Files without a pinned
version are current upstream project texts and must not be read as proof of
the exact bundled revision. The historical 0.4.1 licensing-review RC2 ZIP
dated 2026-10-24 contains the `3.5.7` OpenSSL text; the v0.5.0 candidate
stages the same officially verified Apache-2.0 text from the `3.5.6` source
tag (both tagged files have identical bytes and SHA-256). Including notice
texts does not resolve unknown binary build provenance or Qt source delivery.

| Component (PE-observed version) | License | Staged file | Upstream original | SHA-256 |
| --- | --- | --- | --- | --- |
| OpenSSL `3.5.6` | Apache-2.0 | `openssl-3.5.6-LICENSE.txt` | `raw.githubusercontent.com/openssl/openssl/openssl-3.5.6/LICENSE.txt` | `7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a` |
| curl `8.19.0` | curl license | `libcurl-8.19.0-COPYING.txt` | `raw.githubusercontent.com/curl/curl/curl-8_19_0/COPYING` | `82f2f4427d6545ee5aaac4f0b80428da6cc8ba41c2cf5da3a03680ec327b9681` |
| libtiff `4.7.1` | libtiff license | `libtiff-4.7.1-LICENSE.md` | `gitlab.com/libtiff/libtiff/-/raw/v4.7.1/LICENSE.md` | `0e27c2382d7b8147972bbb746e04059a1152c8d0fda9d03ef1399d1a433c4ade` |
| zlib `1.3.1` | zlib license | `zlib-1.3.1-LICENSE.txt` | `raw.githubusercontent.com/madler/zlib/v1.3.1/LICENSE` | `845efc77857d485d91fb3e0b884aaa929368c717ae8186b66fe1ed2495753243` |
| liblzma `5.8.3` | 0BSD | `liblzma-5.8.3-COPYING.0BSD.txt` | `raw.githubusercontent.com/tukaani-project/xz/v5.8.3/COPYING.0BSD` | `0b01625d853911cd0e2e088dcfb743261034a091bb379246cb25a14cc4c74bf1` |
| libjpeg-turbo (release **not pinned**; PE shows ABI `62,4,0,0`) | IJG/BSD-3-Clause/zlib per upstream | `libjpeg-turbo-LICENSE.md` | `raw.githubusercontent.com/libjpeg-turbo/libjpeg-turbo/main/LICENSE.md` | `ba6bceebcba0fdd35488477c2cca8c4632ce82c74dbfbc87d886ce6fc4433579` |
| libffi (release **not pinned**; DLL from the managed CPython build) | MIT | `libffi-LICENSE.txt` | `raw.githubusercontent.com/libffi/libffi/master/LICENSE` | `17b64dc60f3b6897a60f971e288b973f655c2edcdf08b25f3c3dd5549857881c` |
| Mesa software renderer `opengl32sw.dll` (build version **not pinned**) | MIT (core Mesa) | `mesa-llvmpipe-LICENSE.rst` | `gitlab.freedesktop.org/mesa/mesa/-/raw/main/docs/license.rst` | `0d1a0472ecc81830e75c20d59b0ea02841e3db21255e0ebad97ab682c54d6615` |

Recorded facts that need no staged text:

- **SQLite `3.53.0`** is public domain; no license text is required
  (`https://sqlite.org/copyright.html`).
- **Microsoft Visual C++ runtime** (`msvcp140`/`vcruntime140` families,
  14.44/14.51 series observed) is a proprietary Microsoft component with no
corresponding-source obligation. Redistribution of the runtime binaries with
an application is permitted for licensed Visual Studio users under the
Microsoft Software License Terms, "Distributable Code" section and its REDIST
list: `https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files`.
The build machine's Visual Studio licensing must be confirmed by the
distributor.
- **PyInstaller bootloader 6.22.3**: the official `COPYING.txt`
(GPL-2.0-or-later with bootloader exception) is staged verbatim at
`licenses/pyinstaller-bootloader/COPYING.txt`, SHA-256
`0598064c7d2718e38d7914a7d08343b2fa008e3bea9ebba2aa7a6ffa5900dd64`,
and is included as `licenses/PyInstaller-Bootloader-COPYING.txt` in the
internal licensing-review RC2 ZIP. Earlier ZIPs predate that addition.

## Retrieving and verifying sources

Download only the source archive(s) relevant to the actual binary under
review, via the upstream URLs above. On Windows, run
`Get-FileHash -Algorithm SHA256 <downloaded-archive>` and compare to the
recorded SHA-256 before unpacking. Keep a copy accessible to the distributor
along with its version, checksum and build/patch provenance. The 423 MiB Qt
source archive is deliberately **not duplicated inside the small portable
application ZIP**.

Before public redistribution, determine and implement a compliant
corresponding-source delivery route (including any required build and
installation information) or an actual enforceable written offer; merely
listing these URLs is insufficient. Validate that users can replace compatible
LGPL libraries and run the modified application. Official license texts for
the bundled native binaries are staged in `licenses/native-deps/`; the
remaining license work is reconciling each vendored binary's exact build
provenance (especially the unpinned libjpeg-turbo, libffi and Mesa
revisions). PyInstaller's output exception is a distinct case and does not
license the bundled dependencies. Until those checks are documented and the
real Windows GUI is accepted, **public release: BLOCKED**.
