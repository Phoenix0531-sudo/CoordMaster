# CoordMaster v0.5.0 RC3 — remaining native build provenance

Internal audit update, 2026-10-25. The exact shipped-DLL SHA-256 inventory is
inside the RC3 ZIP at `licenses/native-libraries.json`. Further file-level
source URLs, licenses and hashes are in `licenses/SOURCE_ACCESS.md`. This page
records upstream release/build identities **without claiming reproducible
binary compilation or undisclosed patches are absent**.

| Family | Verified provenance | Open point |
| --- | --- | --- |
| Qt 6.12.0 | Official `qt-everywhere-src-6.12.0.tar.xz`, checksum pinned, official PySide6-Essentials wheel SHA `c9a95102aa23c1f86516a30d5a9be37552d324eee7e567eb7508973f1218cb42`; frozen Qt DLL hashes match the wheel inventory recorded in the ZIP | Wheel's complete Windows Qt build flags, patch set, compiler and independent library substitution |
| PySide6/Shiboken 6.12.0 | Official `pyside-setup-everywhere-src-6.12.0.tar.xz`; upstream public tag `v6.12.0` dereferences to `f50facb83fc3dc5f3240c854668c7a6dd93871b2`; Shiboken wheel SHA `a1906cb8116869178c64b6bab52623bbc8b4ceed7b30bfc3c9aa0f6e67f6438e` | Official distribution's precise compiler settings and any downstream patches; independent rebuild and swap test |
| pyproj 3.8.0 / PROJ 9.8.1 | Official pyproj tag `3.8.0` commit `a7a12db5d325c1389fe460f4dabbaeca23fa131e`; release explicitly lists PROJ 9.8.1 in wheels; Windows cp313 x64 wheel SHA `d7b542e249eb593c1af737b7124648868383b69744ab6a1a0a2ffd0113c997f4`; local DELVEWHEEL indicates vcpkg. Official `release.yaml` builds Windows x64 on `windows-2022` / triplet `x64-windows` using cibuildwheel v4.2.0 and delvewheel | CI build-run ID, exact compiler flags and whether wheel-specific changes diverge from the tagged recipe |
| CPython 3.13.13 + libffi 3.4.6 | Runtime DLL matches uv-managed Python; `BUILD=20260510` corresponds to Astral `python-build-standalone` tag `20260510`, commit `f0ae464f527498d6c4b13f19977447d603cd5edd`; source dependency manifest pins libffi 3.4.6 | Build matrix/options/patches for the exact Windows standalone distribution; no assertion that CPython official tarball alone reproduces it |
| PyInstaller bootloader | Build `.toc` and `runw.exe` cache identify PyInstaller 6.22.3; bootloader distribution exception documented in bundled notice | No rebuild is required solely to repeat this evidence; recheck only if EXE rebuilt |
| libjpeg-turbo 3.1.4.1 / other pyproj native DLLs | Bundled PE ProductVersion, upstream texts and checksums have been reconciled in `SOURCE_ACCESS.md`; the **tagged pyproj vcpkg manifest** pins baseline `50515af4d522e4153e501a1c1417e15744baa88d`, whose default ports agree with the bundled PROJ, curl, TIFF, JPEG, SQLite, zlib and XZ versions listed below | Wheel's exact CI run/log, chosen features, compiler flags, port patch application and reproducible binary hashes are still unverified |
| Mesa llvmpipe `opengl32sw.dll` | SHA matches official installed PySide6-Essentials wheel; embedded strings identify Mesa 11.2.2; Qt 6.12 upstream attribution describes **MIT and Boost Software License 1.0** | Exact Qt wheel renderer/LLVM build options and any modifications; don't infer all files are MIT-only |
| MSVC runtime | Actual runtime DLL version resources recorded in `SOURCE_ACCESS.md`; Microsoft redistributable guidance identified | Distributor must confirm entitlement and REDIST terms for its build environment |

The three upstream Git tag object references above were read using
`git ls-remote` from official GitHub repositories on 2026-10-25, not inferred
from file names. An upstream release tag and a wheel checksum together are
strong origin evidence but **do not verify custom build options**. A build
attestation, wheel producer manifest or reproducible build comparison would
be needed to close the remaining provenance gaps.

## Official pyproj vcpkg release recipe cross-check

At the **pyproj `3.8.0` tag**, `.github/workflows/release.yaml` specifies
`PROJ_VERSION=9.8.1`, a Windows Server 2022 GitHub Actions build, and an
`x64-windows` vcpkg installation using the manifest in `ci/`. That manifest
contains `builtin-baseline=50515af4d522e4153e501a1c1417e15744baa88d`.
The baseline's default port versions (queried directly from the official
Microsoft vcpkg repository at that commit) are:

| vcpkg port | Baseline version | Bundled PE/runtime observation |
| --- | --- | --- |
| `proj` | 9.8.1 + port 0 | PROJ 9.8.1 — matches |
| `curl` | 8.19.0 + port 0 | libcurl 8.19.0 — matches |
| `tiff` | 4.7.1 + port 0 | TIFF 4.7.1 — matches |
| `libjpeg-turbo` | 3.1.4.1 + port 0 | jpeg62 PE ProductVersion 3.1.4.1 — matches |
| `liblzma` | 5.8.3 + port 0 | liblzma 5.8.3 — matches |
| `sqlite3` | 3.53.0 + port 0 | SQLite 3.53.0 — matches |
| `zlib` | 1.3.1 + port 0 | zlib 1.3.1 — matches |

The vcpkg record for PROJ 9.8.1 points to port git-tree
`1de15a0f14e29efa397eb6f1445c7658f42e459b`. This explains previously
unresolved source **version** origins far more precisely than binary PE
metadata alone. However the workflow runs `git pull` on its vcpkg checkout,
and this audit did not obtain the exact release CI job logs or inspect the
fully resolved transitive installation tree. The baseline also lists OpenSSL
3.6.1 and libffi 3.5.2; **do not attribute these to the packaged OpenSSL
3.5.6 and libffi 3.4.6 DLLs**, which were separately pinned to the managed
CPython runtime. Port version agreement is not a byte-for-byte build proof.

Authoritative reference entry points:

- https://github.com/astral-sh/python-build-standalone/tree/20260510
- https://github.com/pyproj4/pyproj/releases/tag/3.8.0
- https://github.com/pyproj4/pyproj/blob/3.8.0/.github/workflows/release.yaml
- https://github.com/pyproj4/pyproj/blob/3.8.0/ci/vcpkg.json
- https://github.com/microsoft/vcpkg/blob/50515af4d522e4153e501a1c1417e15744baa88d/versions/baseline.json
- https://github.com/qtproject/pyside-pyside-setup/releases/tag/v6.12.0
- https://doc.qt.io/qt-6/licenses-used-in-qt.html
- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files

The dependency/source handoff and packaged native GUI acceptance are distinct.
Completing GUI tests does not resolve these provenance or license questions.
