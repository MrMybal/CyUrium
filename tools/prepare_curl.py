# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Source-build the pinned Windows libcurl with Schannel and the app's static CRT."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = '8.23.0'
SHA256 = '85477fe11408471285f38a601e7c6f53470d13be9a5a316919b071ad02e68213'


def prepare(cmake, ninja, configuration, env):
    archive = ROOT / '.cache/downloads' / f'curl-{VERSION}.zip'
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        with urllib.request.urlopen(f'https://curl.se/download/curl-{VERSION}.zip', timeout=60) as response:
            archive.write_bytes(response.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError('Pinned curl source archive hash mismatch')
    sources = ROOT / '.cache/sources'
    source = sources / f'curl-{VERSION}'
    if not source.exists():
        sources.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as package:
            for item in package.infolist():
                if not (sources/item.filename).resolve().is_relative_to(sources.resolve()):
                    raise RuntimeError('Invalid path in curl archive')
            package.extractall(sources)
    build = ROOT / 'build' / f'curl-{VERSION}-{configuration.lower()}'
    install = build / 'install'
    options = {
        'CMAKE_BUILD_TYPE': configuration, 'CMAKE_INSTALL_PREFIX': install.as_posix(),
        'BUILD_SHARED_LIBS': 'OFF', 'BUILD_STATIC_LIBS': 'ON', 'CURL_STATIC_CRT': 'ON',
        'BUILD_CURL_EXE': 'OFF', 'BUILD_EXAMPLES': 'OFF', 'BUILD_TESTING': 'OFF',
        'BUILD_LIBCURL_DOCS': 'OFF', 'BUILD_MISC_DOCS': 'OFF', 'CURL_USE_SCHANNEL': 'ON',
        'CURL_USE_OPENSSL': 'OFF', 'CURL_USE_LIBPSL': 'OFF', 'CURL_USE_LIBSSH2': 'OFF',
        'CURL_USE_LIBSSH': 'OFF', 'USE_LIBIDN2': 'OFF', 'USE_NGHTTP2': 'OFF',
        'CURL_ZLIB': 'OFF', 'CURL_BROTLI': 'OFF', 'CURL_ZSTD': 'OFF', 'HTTP_ONLY': 'ON',
        'CMAKE_C_COMPILER_LAUNCHER': sys.executable+';'+(ROOT/'tools/msvc_launcher.py').as_posix(),
        'CMAKE_CL_SHOWINCLUDES_PREFIX': 'Note: including file:',
        'CMAKE_C_FLAGS': '/d1trimfile:'+str(ROOT)+'\\',
    }
    # The standalone dependency shares the compiler, configuration and /MT[d] runtime.
    subprocess.run([cmake, '-S', str(source), '-B', str(build), '-G', 'Ninja',
                    '-DCMAKE_MAKE_PROGRAM='+Path(ninja).as_posix(),
                    *('-D'+key+'='+value for key,value in options.items())], env=env, check=True)
    subprocess.run([cmake, '--build', str(build), '--parallel', '4'], env=env, check=True)
    subprocess.run([cmake, '--install', str(build)], env=env, check=True)
    shutil.copyfile(source/'COPYING', ROOT/'LICENCES/curl.txt')
    return install
