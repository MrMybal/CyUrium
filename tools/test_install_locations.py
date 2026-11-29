"""Exercise repackaged, same-version installers without changing real installations."""
# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--work-dir', type=Path, required=True)
    args = parser.parse_args()
    release, baseline, work = (p.resolve() for p in (args.release, args.baseline, args.work_dir))
    work.mkdir(parents=True, exist_ok=False)
    windows = os.name == 'nt'
    platform = 'win-x64' if windows else 'linux-x64'
    suffix, extension = ('.exe', '.exe') if windows else ('', '.run')
    name = 'CyUrium-0.5.0-' + platform
    env = dict(os.environ, CYI_SANDBOX=str(work/'sandbox'),
               CYI_RELEASES_DIR=str(work/'releases'), CYI_TEST_NO_ELEVATION='1')
    # Point the official test release source at the actual generated assets.
    repo = work/'releases/MrMybal/CyUrium/v0.5.0'
    repo.mkdir(parents=True)
    for asset in release.iterdir():
        if asset.is_file():
            try:
                os.link(asset, repo/asset.name)
            except OSError:
                shutil.copy2(asset, repo/asset.name)
    checks = []

    def passed(message):
        checks.append(message)
        print('PASS:', message, flush=True)

    def run(executable, *arguments, expected=0, timeout=900):
        executable = Path(executable)
        if not windows:
            executable.chmod(executable.stat().st_mode | 0o111)
        result = subprocess.run([str(executable), *map(str, arguments)], cwd=work, env=env,
                                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        (work/'commands.log').open('a', encoding='utf-8').write(result.stdout + result.stderr)
        assert result.returncode == expected, (result.returncode, result.stdout[-3000:], result.stderr[-1500:])
        return result

    def call(root, *arguments, **kw):
        return run(root/('_cyinstall/cyinstall'+suffix), '--json', *arguments, **kw)

    def receipt():
        files = list((work/'sandbox').rglob('receipt.json'))
        assert len(files) == 1, files
        return json.loads(files[0].read_text(encoding='utf-8'))

    default = (work/'sandbox/LocalAppData/Programs/CyUrium' if windows
               else work/'sandbox/home/.local/opt/CyUrium')
    setup = release/(name+'-setup'+extension)
    payload = release/(name+'.zip')
    payload_sha = hashlib.sha256(payload.read_bytes()).hexdigest()
    spec = json.loads((release/'cyinstaller.json').read_text(encoding='utf-8'))
    assert spec['app']['id'] == 'mrmybal.cyurium' and spec['app']['name'] == 'CyUrium'
    assert spec['install']['default_dir']['user'] == '{programs}/CyUrium'
    assert spec['install']['allow_custom_dir'] is True and spec['signing'] == {'mode':'github'}
    passed('Canonical default, custom-folder option, identity and GitHub trust preserved')

    def inspect(root):
        r = receipt()
        assert Path(r['install_dir']).resolve() == root.resolve() and r['version'] == '0.5.0', r
        assert r['name'] == 'CyUrium' and r['signing']['mode'] == 'github'
        call(root, 'verify')
        if windows:
            import winreg
            key = r'Software\CyInstaller-Sandbox\HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\mrmybal.cyurium'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                assert winreg.QueryValueEx(handle, 'DisplayName')[0] == 'CyUrium'
                assert Path(winreg.QueryValueEx(handle, 'InstallLocation')[0]).resolve() == root.resolve()
            link = work/'sandbox/StartMenu/CyUrium.lnk'
            assert link.is_file()
            script = "$s=New-Object -ComObject WScript.Shell;($s.CreateShortcut($env:CYURIUM_QA_LINK)).TargetPath"
            # The path is supplied as data; no script execution-policy change is needed.
            output = subprocess.check_output(['powershell.exe','-NoProfile','-Command',script], text=True,
                                             env=dict(os.environ, CYURIUM_QA_LINK=str(link)))
            assert Path(output.strip()).resolve() == (root/'CyUrium.exe').resolve(), output
        else:
            links = list((work/'sandbox').rglob('CyUrium.desktop'))
            assert links and any(str(root/'CyUrium') in p.read_text() for p in links)
        return r

    def seed(profile):
        profile.mkdir(parents=True, exist_ok=True)
        (profile/'settings.txt').write_text('CYURIUM 1\n1 1 1\nS 1 1\nP 0\nM 1 0\nB "Location retained" "https://example.org/kept"\n', encoding='utf-8')
        (profile/'document.txt').write_text('Retain this document', encoding='utf-8')
        options = profile/'sdk/options.bin'
        options.parent.mkdir(exist_ok=True)
        value = {'compact_tools':False,'external_assistant':False,'context_recent_turns':11}
        if windows:
            from session_codec import write_session
            write_session(options,value)
        else:
            options.write_text(json.dumps(value),encoding='utf-8')
            options.chmod(0o600)

    def retained(profile):
        settings = (profile/'settings.txt').read_text(encoding='utf-8')
        assert 'Location retained' in settings and 'M 1 0' in settings
        assert (profile/'document.txt').read_text(encoding='utf-8') == 'Retain this document'
        if windows:
            from session_codec import read_session
            value = read_session(profile/'sdk/options.bin')
        else:
            value = json.loads((profile/'sdk/options.bin').read_text())
        assert value['context_recent_turns'] == 11 and value['external_assistant'] is False

    def launch(root, profile, label, portable=False):
        metrics = work/(label+'-metrics.json')
        arguments = ['--background-test','--idle-seconds','75' if windows else '12','--metrics',metrics]
        if not portable:
            arguments += ['--profile',profile]
        run(root/('CyUrium'+suffix), *arguments, timeout=200)
        data = json.loads(metrics.read_text(encoding='utf-8'))
        assert data['rendered_frames'] >= 5 and data['cyinstaller_managed'], data
        if windows:
            assert data['gecko_ready'] and data['gecko_services_ready'], data
        retained(profile)
        cli = run(root/('CyUriumCLI'+suffix), '--profile',profile,'--offline','invoke','bookmarks_list')
        assert 'Location retained' in cli.stdout, cli.stdout

    def uninstall(root, profile):
        call(root,'uninstall','--clean','--keep','config,data','--yes')
        assert not list((work/'sandbox').rglob('receipt.json'))
        assert not (root/('CyUrium'+suffix)).exists()
        retained(profile)

    # Do not supply --dir here: this exercises the actual default expansion.
    run(setup,'--silent')
    r = inspect(default)
    profile = Path(r['paths']['config'])
    seed(profile)
    launch(default,profile,'default')
    call(default,'check')  # Same application version remains up to date.
    call(default,'repair','--full','--payload',payload,'--sha256',payload_sha)
    assert Path(receipt()['install_dir']).resolve() == default.resolve()
    uninstall(default,profile)
    passed('Default setup, shortcut/uninstall name, native startup, same-version repair and data-preserving uninstall')

    custom = work/'custom location with spaces/CyUrium'
    run(setup,'--silent','--dir',custom)
    assert Path(inspect(custom)['paths']['config']) == profile
    retained(profile)
    launch(custom,profile,'custom')
    call(custom,'check')
    call(custom,'repair','--full','--payload',payload,'--sha256',payload_sha)
    assert Path(receipt()['install_dir']).resolve() == custom.resolve()
    uninstall(custom,profile)
    passed('Custom location outside Programs accepted; startup, repair, preserved settings and uninstall')

    occupied = work/'occupied/CyUrium'
    occupied.mkdir(parents=True)
    (occupied/'keep.txt').write_text('Keep')
    refused = subprocess.run([str(setup),'--silent','--dir',str(occupied)],env=env,cwd=work,capture_output=True,timeout=900)
    assert refused.returncode != 0 and (occupied/'keep.txt').read_text() == 'Keep'
    passed('Occupied target refused without deleting files or adding a suffix')

    old_setup = baseline/(name+'-setup'+extension)
    run(old_setup,'--silent')
    old_root = default.with_name('CyUrium-CyInstaller')
    inspect(old_root)
    call(old_root,'config','set','auto_check','false')
    call(old_root,'check')
    call(old_root,'repair','--full','--payload',payload,'--sha256',payload_sha)
    assert Path(receipt()['install_dir']).resolve() == old_root.resolve()
    retained(profile)
    passed('Existing suffixed installation stays at its recorded location after same-version repair')
    backup = work/'profile-backup.json'
    backup.write_text(json.dumps({'settings':(profile/'settings.txt').read_text(),'document':(profile/'document.txt').read_text()}))
    uninstall(old_root,profile)
    run(setup,'--silent')
    inspect(default)
    retained(profile)
    uninstall(default,profile)
    passed('Controlled uninstall/reinstall adopts canonical folder while retaining external profile and SDK choices')

    portable = work/'portable'
    with zipfile.ZipFile(release/(name+'-portable.zip')) as archive:
        assert all((portable/p.filename).resolve().is_relative_to(portable.resolve()) for p in archive.infolist())
        archive.extractall(portable)
        if not windows:
            for entry in archive.infolist():
                path = portable/entry.filename
                if path.is_file() and entry.external_attr >> 16 & 0o111:
                    path.chmod(0o755)
    embedded = json.loads((portable/'_cyinstall/cyinstaller.json').read_text(encoding='utf-8'))
    assert embedded == spec
    portable_profile = portable/'UserData/profile'
    seed(portable_profile)
    launch(portable,portable_profile,'portable',True)
    call(portable,'check')
    passed('Regenerated portable embeds corrected manifest and starts with its own retained profile')
    report = {'passed':True,'platform':platform,'version':'0.5.0','applicationRebuilt':False,
              'sandbox':True,'sameVersionMaintenance':'repair --full; check remains up to date','checks':checks}
    (work/'report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
