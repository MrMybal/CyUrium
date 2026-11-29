"""Fetch the pinned release engine and verify archive and executable SHA-256."""
# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile
from github_api import GitHub

ROOT=Path(__file__).resolve().parents[1]


def fetch(platform,archive=None):
    lock=json.loads((ROOT/'.cyinstaller/engine.lock.json').read_text(encoding='utf-8'))
    expected=lock['assets'][platform]
    if archive is None:
        client=GitHub()
        release=client.json('/repos/MrMybal/CyInstaller/releases/tags/v'+lock['version'])
        asset=next(a for a in release['assets'] if a['name']==expected['name'])
        if asset.get('digest')!='sha256:'+expected['sha256']:raise RuntimeError('Engine release digest differs from lock')
        with client.open(asset['url'],headers={'Accept':'application/octet-stream'}) as response:data=response.read()
    else:data=Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected['sha256']:raise RuntimeError('Engine archive SHA-256 mismatch')
    import io
    destination=ROOT/'.cache/cyinstaller/engines'/platform
    destination.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        for name,digest in expected['binaries'].items():
            if '/' in name or '\\' in name:raise RuntimeError('Invalid locked engine filename')
            content=package.read(name)
            if hashlib.sha256(content).hexdigest()!=digest:raise RuntimeError('Engine executable SHA-256 mismatch')
            path=destination/name
            if path.is_symlink():raise RuntimeError('Engine destination must not be a link')
            path.write_bytes(content)
            if platform.startswith('linux'):path.chmod(0o755)
    print('Verified CyInstaller',lock['version'],lock['revision'],platform,flush=True)
    return destination


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform',choices=('win-x64','linux-x64'),default='win-x64' if sys.platform=='win32' else 'linux-x64')
    parser.add_argument('--archive',type=Path,help='Already downloaded official archive, still verified against the lock')
    args=parser.parse_args();fetch(args.platform,args.archive)
