# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Local CyInstaller release tooling. No GitHub API or workflow calls."""
import argparse
import base64
from datetime import datetime,timezone
import json
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from runtime_provenance import stage_package
from check_package_paths import check_package_paths

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'.cyinstaller/cyinstaller.json'


def version():
    return re.search(r'project\(CyUrium VERSION ([0-9]+\.[0-9]+\.[0-9]+)',(ROOT/'CMakeLists.txt').read_text(encoding='utf-8'))[1]


def engine_path(explicit=None):
    platform='win-x64' if sys.platform=='win32' else 'linux-x64'
    name='cyinstall.exe' if sys.platform=='win32' else 'cyinstall'
    path=Path(explicit) if explicit else ROOT/'.cache/cyinstaller/engines'/platform/name
    if not path.is_file() or not path.with_name(name.replace('cyinstall','cyinstall-ui')).is_file():
        raise ValueError('Fetch the verified CyInstaller CLI/UI first: python tools/fetch_cyinstaller.py')
    if not explicit:
        lock=json.loads((ROOT/'.cyinstaller/engine.lock.json').read_text(encoding='utf-8'))
        for binary,digest in lock['assets'][platform]['binaries'].items():
            if hashlib.sha256((path.parent/binary).read_bytes()).hexdigest()!=digest:raise ValueError('CyInstaller binary digest mismatch')
    return path.resolve()


def validate_package(source, expected, platform='win-x64'):
    import configparser
    source=Path(source)
    if platform=='win-x64':
        ini=configparser.ConfigParser();ini.read(source/'engine/app/application.ini',encoding='utf-8')
        if ini.get('App','Version',fallback='')!=expected:raise ValueError('The built browser and requested version differ')
    elif json.loads((source/'application.json').read_text(encoding='utf-8'))['version']!=expected:
        raise ValueError('The built interface and requested version differ')
    suffix='.exe' if platform=='win-x64' else ''
    required=('CyUrium'+suffix,'CyUriumCLI'+suffix,'LICENSE','NOTICE','THIRD_PARTY_NOTICES.md',
              'sdk/cymcpsdk.lock.json','sdk/operations.json','assets/branding/urium.ico')
    if any(not (source/name).is_file() for name in required):raise ValueError('Incomplete application package or license notices')
    for path in source.rglob('*'):
        relative=path.relative_to(source).as_posix().lower()
        if any(p.lower() in ('profile','profiles','.runtime','private','__pycache__','.git','_cyinstall','_hooks') for p in path.relative_to(source).parts):
            raise ValueError('Profile, local-state directory or reserved CyInstaller directory in payload')
        if path.is_symlink():raise ValueError('Link in application payload')
        if relative=='assets/update-channel.json':raise ValueError('Retired updater configuration in payload')
        if relative.startswith(('sdk/python','sdk/vendor','sdk/packages')):raise ValueError('Retired SDK runtime in package')
        if relative.startswith('sdk/') and path.is_file() and relative not in ('sdk/cymcpsdk.lock.json','sdk/operations.json'):
            raise ValueError('Unexpected SDK data in package')
        if path.is_file() and path.suffix.lower() in ('.log','.dmp','.pdb','.pem','.key','.pfx','.p12','.sqlite','.db'):
            raise ValueError('Local-state or private-key file in package')
    check_package_paths(source)


def stage(source, destination, expected, platform='win-x64'):
    source=Path(source);destination=Path(destination)
    validate_package(source,expected,platform)
    if platform=='win-x64':
        lock=json.loads((ROOT/'engine/runtime.lock.json').read_text(encoding='utf-8'))
        result=stage_package(source,destination,lock['sha512'])
    else:
        if destination.exists() or destination.resolve().is_relative_to(source.resolve()):raise ValueError('Staging needs a new separate directory')
        shutil.copytree(source,destination);result=destination
    notices=result/'LICENCES/CyInstaller';notices.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT/'LICENCES/CyInstaller',notices,dirs_exist_ok=True)
    return result


def package(engine, manifest, source, output, key=None, previous=None, changelog=None, release_version=None, platform='win-x64'):
    manifest=Path(manifest).resolve();source=Path(source).resolve();output=Path(output).resolve()
    spec=json.loads(manifest.read_text(encoding='utf-8'))
    github=spec.get('signing',{}).get('mode')=='github'
    if github:
        if key is not None:raise ValueError('GitHub mode must not receive a signing key')
    else:
        if not spec.get('signing',{}).get('publisher_key'):raise ValueError('Publisher public key pending. Configure publisher.pub before producing production packages.')
        if key is None:raise ValueError('This protected signing policy requires its private signing key')
        key=Path(key).resolve()
        if key.is_relative_to(ROOT):raise ValueError('Keep the private publisher key outside the repository')
        if not key.is_file():raise ValueError('Private signing key not found')
    if output.is_relative_to(source) or source.is_relative_to(output):raise ValueError('Keep release output separate from the payload')
    expected=release_version or version()
    validate_package(source,expected,platform)
    with tempfile.TemporaryDirectory(prefix='cyurium-cyi-') as temp:
        temp=Path(temp);prepared=temp/'manifest';prepared.mkdir()
        shutil.copyfile(manifest,prepared/'cyinstaller.json')
        (prepared/'assets/branding').mkdir(parents=True)
        shutil.copyfile(ROOT/'assets/branding/urium.ico',prepared/'assets/branding/urium.ico')
        shutil.copyfile(ROOT/'assets/branding/urium-logo.png',prepared/'assets/branding/urium-logo.png')
        shutil.copyfile(ROOT/'LICENSE',prepared/'LICENSE')
        payload=stage(source,temp/'payload',expected,platform)
        env=dict(__import__('os').environ)
        if github:
            for name in ('CYINSTALLER_SIGNING_KEY','CYINSTALLER_ROTATE_FROM_KEY'):env.pop(name,None)
        subprocess.run([str(engine),'manifest','validate',str(prepared/'cyinstaller.json')],check=True,env=env)
        args=[str(engine),'release','--manifest',str(prepared/'cyinstaller.json'),'--changelog',str(changelog or ROOT/'CHANGELOG.md'),
              '--app-dir',str(payload),'--version',expected,'--out',str(output),'--platform',platform]
        if not github:args+=['--key',str(key)]
        if previous:args+=['--previous',str(Path(previous).resolve())]
        subprocess.run(args,check=True,env=env)
    # Never print private key paths or material.
    print('CyInstaller release created:',output)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    configure=commands.add_parser('configure');configure.add_argument('--public-key-file',type=Path);configure.add_argument('--repository');configure.add_argument('--version')
    configure.add_argument('--signing-mode',choices=('github','ed25519'))
    keygen=commands.add_parser('keygen');keygen.add_argument('--engine',type=Path);keygen.add_argument('--out',type=Path,required=True)
    staging=commands.add_parser('stage');staging.add_argument('--source',type=Path,default=ROOT/'dist/windows/CyUrium');staging.add_argument('--output',type=Path,required=True)
    staging.add_argument('--platform',default='win-x64',choices=('win-x64','linux-x64'))
    release=commands.add_parser('package');release.add_argument('--engine',type=Path);release.add_argument('--manifest',type=Path,default=MANIFEST)
    release.add_argument('--source',type=Path,default=ROOT/'dist/windows/CyUrium');release.add_argument('--output',type=Path,required=True)
    release.add_argument('--key',type=Path);release.add_argument('--previous',type=Path)
    release.add_argument('--platform',default='win-x64',choices=('win-x64','linux-x64'))
    args=parser.parse_args(argv)
    try:
        if args.action=='configure':
            spec=json.loads(MANIFEST.read_text(encoding='utf-8'))
            if args.signing_mode:
                if args.signing_mode=='github' and spec.get('signing',{}).get('publisher_key'):raise ValueError('An established signing identity requires a compatible trust migration')
                if args.signing_mode=='github':spec['signing']={'mode':'github'}
                else:spec['signing']['mode']='ed25519'
            if args.public_key_file:
                public=args.public_key_file.read_text(encoding='utf-8').strip()
                if not re.fullmatch(r'ed25519:[A-Za-z0-9+/]{43}=',public) or len(base64.b64decode(public[8:],validate=True))!=32:
                    raise ValueError('Expected the public publisher.pub Ed25519 key')
                spec['signing']['publisher_key']=public
            if args.repository:
                if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',args.repository):raise ValueError('Expected owner/repository')
                spec['source']['github']=args.repository
            if args.version:
                if not re.fullmatch(r'\d+\.\d+\.\d+',args.version):raise ValueError('Expected major.minor.patch')
                replacements=[]
                for name,pattern in [('CMakeLists.txt',r'(?<=project\(CyUrium VERSION )[0-9.]+'),('engine/host/application.ini',r'(?m)^Version=[0-9.]+')]:
                    target=ROOT/name;data=target.read_text(encoding='utf-8')
                    updated,count=re.subn(pattern,('Version=' if name.endswith('.ini') else '')+args.version,data)
                    if count!=1:raise ValueError('Application version declaration not found: '+name)
                    if name.endswith('.ini'):
                        updated,count=re.subn(r'(?m)^BuildID=\d+', 'BuildID='+datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S'),updated)
                        if count!=1:raise ValueError('Gecko BuildID declaration not found')
                    replacements.append((target,updated))
                for target,updated in replacements:target.write_text(updated,encoding='utf-8',newline='\n')
            MANIFEST.write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
            print('CyInstaller configuration updated; app.id preserved. Verification mode:',spec['signing'].get('mode','ed25519'))
        elif args.action=='keygen':
            if args.out.resolve().is_relative_to(ROOT):raise ValueError('Generate private keys outside the repository')
            subprocess.run([str(engine_path(args.engine)),'keygen','--out',str(args.out.resolve())],check=True)
        elif args.action=='stage':print(stage(args.source,args.output,version(),args.platform))
        else:package(engine_path(args.engine),args.manifest,args.source,args.output,args.key,args.previous,platform=args.platform)
    except (ValueError,OSError,subprocess.CalledProcessError) as error:parser.exit(1,str(error)+'\n')


if __name__=='__main__':main()
