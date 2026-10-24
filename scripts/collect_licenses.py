# SPDX-License-Identifier: MIT
"""Collect installed runtime notices without guessing installed versions."""
import importlib.metadata as metadata
import json
import shutil
import sys
from pathlib import Path

import pyproj
from PySide6.QtCore import qVersion


def collect(destination):
    destination.mkdir(parents=True, exist_ok=True)
    versions = {'Python': sys.version, 'Qt': qVersion(), 'PROJ': pyproj.proj_version_str}
    for name in ('PySide6-Essentials', 'shiboken6', 'pyproj'):
        distribution = metadata.distribution(name)
        versions[name] = distribution.version
        for file in distribution.files or ():
            if '/licenses/' in str(file).replace('\\', '/'):
                target = destination / name / Path(str(file)).name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(distribution.locate_file(file), target)
    python_license = Path(sys.base_prefix) / 'LICENSE.txt'
    if not python_license.is_file():
        raise RuntimeError(f'Missing Python license: {python_license}')
    shutil.copyfile(python_license, destination / 'Python-LICENSE.txt')
    source = Path(__file__).resolve().parents[1] / 'licenses'
    attributions = source / 'qt-attributions'
    if not attributions.is_dir() or not any(attributions.glob('*.html')):
        raise RuntimeError('Missing Qt third-party attribution originals')
    shutil.copytree(attributions, destination / 'qt-attributions', dirs_exist_ok=True)
    for name in ('LGPL-3.0.txt', 'GPL-3.0.txt'):
        text = (source / name).read_text(encoding='utf-8')
        if 'GNU' not in text or len(text) < 7000:
            raise RuntimeError(f'Incomplete upstream license: {name}')
        shutil.copyfile(source / name, destination / name)
    source_access = source / 'SOURCE_ACCESS.md'
    if not source_access.is_file():
        raise RuntimeError('Missing bundled source-access instructions')
    shutil.copyfile(source_access, destination / 'SOURCE_ACCESS.md')
    bootloader = source / 'pyinstaller-bootloader' / 'COPYING.txt'
    if not bootloader.is_file():
        raise RuntimeError('Missing PyInstaller bootloader license: ' + str(bootloader))
    text = bootloader.read_text(encoding='utf-8')
    if 'Bootloader Exception' not in text or 'GNU General Public License' not in text:
        raise RuntimeError('Incomplete PyInstaller bootloader license')
    shutil.copyfile(bootloader, destination / 'PyInstaller-Bootloader-COPYING.txt')
    native_deps = source / 'native-deps'
    if not native_deps.is_dir():
        raise RuntimeError('Missing native dependency license texts: ' + str(native_deps))
    for item in sorted(native_deps.glob('*')):
        if not item.is_file() or item.stat().st_size < 200:
            raise RuntimeError('Incomplete native dependency text: ' + item.name)
    shutil.copytree(native_deps, destination / 'native-deps', dirs_exist_ok=True)
    (destination / 'versions.json').write_text(json.dumps(versions, indent=2), encoding='utf-8')
    runtime = destination.parent / '_internal'
    if runtime.is_dir():
        import hashlib

        libraries = [
            {'path': str(file.relative_to(runtime)).replace('\\', '/'),
             'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}
            for file in sorted(runtime.rglob('*.dll'))
        ]
        (destination / 'native-libraries.json').write_text(
            json.dumps(libraries, indent=2), encoding='utf-8',
        )


if __name__ == '__main__':
    collect(Path(sys.argv[1]))
