# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Build the pinned CyInstaller CLI/UI without changing the dependency checkout."""
import argparse
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[1]


def build(checkout=None):
    checkout=Path(checkout or ROOT.parent/'CyInstaller').resolve()
    lock=json.loads((ROOT/'.cyinstaller/engine.lock.json').read_text(encoding='utf-8'))
    revision=lock['revision']
    git=['git','-c','safe.directory='+checkout.as_posix(),'-C',str(checkout)]
    subprocess.run([*git,'cat-file','-e',revision+'^{commit}'],check=True)
    source=ROOT/'.cache/cyinstaller'/('source-'+revision)
    if not source.exists():
        archive=subprocess.check_output([*git,'archive','--format=tar',revision])
        source.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(archive)) as package:
            for member in package.getmembers():
                if not (source/member.name).resolve().is_relative_to(source.resolve()) or member.issym() or member.islnk():
                    raise RuntimeError('Invalid CyInstaller source archive path')
            package.extractall(source,filter='data')
    cmake=shutil.which('cmake')
    if not cmake:
        candidates=Path(r'C:\Program Files\Microsoft Visual Studio\2022').glob('*/Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe')
        cmake=str(next(candidates))
    output=ROOT/'build/cyinstaller'
    command=[cmake,'-S',str(source),'-B',str(output),'-G','Visual Studio 17 2022','-A','x64','-DCYI_BUILD_TESTS=OFF','-DCYI_BUILD_UI=ON']
    # Optional reuse of already downloaded, pinned dependency source directories.
    for name in ('nlohmann_json','miniz','cli11','monocypher','cyui'):
        dependency=checkout/'build/_deps'/(name+'-src')
        if dependency.is_dir():command.append('-DFETCHCONTENT_SOURCE_DIR_'+name.upper()+'='+dependency.as_posix())
    trim='/d1trimfile:'+str(ROOT.parent)+chr(92)
    command+=['-DCMAKE_C_FLAGS='+trim,'-DCMAKE_CXX_FLAGS='+trim]
    subprocess.run(command,check=True)
    subprocess.run([cmake,'--build',str(output),'--config','Release','--target','cyinstall','cyinstall-ui','--parallel','4'],check=True)
    print('CyInstaller',lock['version'],revision,output/'bin/Release/cyinstall.exe',flush=True)
    return output/'bin/Release/cyinstall.exe'


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path)
    build(parser.parse_args().source)
