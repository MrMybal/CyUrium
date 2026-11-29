"""Assemble locally built platforms using CyInstaller's metadata generator."""
# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from cyinstaller_release import ROOT,engine_path,version


def checksums(output):
    output=Path(output)
    lines=[]
    for file in sorted(output.iterdir(),key=lambda p:p.name):
        if file.is_file() and file.name!='SHA256SUMS.txt':
            lines.append(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+file.name)
    (output/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def assemble(inputs,output):
    output=Path(output).resolve()
    if output.exists():raise ValueError('Choose a new release output directory')
    output.mkdir(parents=True)
    for source in inputs:
        source=Path(source).resolve()
        metadata=json.loads((source/'update.json').read_text(encoding='utf-8'))
        if metadata['version']!=version() or metadata['app_id']!='mrmybal.cyurium':raise ValueError('Platform version/identity mismatch')
        for file in source.iterdir():
            if not file.is_file() or file.name in ('update.json','SHA256SUMS.txt'):continue
            if file.suffix=='.sig':raise ValueError('Unexpected signature in GitHub-mode assembly')
            target=output/file.name
            if target.exists():
                if target.read_bytes()!=file.read_bytes():raise ValueError('Conflicting platform metadata: '+file.name)
            else:shutil.copy2(file,target)
    manifest=json.loads((output/'cyinstaller.json').read_text(encoding='utf-8'))
    if manifest['signing']!={'mode':'github'}:raise ValueError('This distribution requires explicit GitHub mode')
    subprocess.run([str(engine_path()),'release-manifest','--manifest',str(output/'cyinstaller.json'),
        '--changelog',str(ROOT/'CHANGELOG.md'),'--version',version(),'--assets',str(output)],check=True)
    def verify(value):
        if isinstance(value,list):
            for item in value:verify(item)
        elif isinstance(value,dict):
            if value.get('file') and value.get('sha256'):
                file=output/value['file']
                if file.parent!=output or not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=value['sha256']:
                    raise ValueError('Final update asset hash mismatch')
                if 'size' in value and file.stat().st_size!=value['size']:raise ValueError('Final update asset size mismatch')
            for item in value.values():verify(item)
    verify(json.loads((output/'update.json').read_text(encoding='utf-8')))
    checksums(output)
    print('Coherent GitHub-mode release assembled:',output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,action='append',default=[])
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--checksums-only',action='store_true')
    args=parser.parse_args()
    if args.checksums_only:checksums(args.output)
    elif not args.input:parser.error('Provide at least one platform directory')
    else:assemble(args.input,args.output)
