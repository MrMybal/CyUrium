"""Real setup, installed update and autonomous portable acceptance tests."""
# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
import argparse,hashlib,json,os,shutil,subprocess,time,zipfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-release',type=Path,required=True)
    parser.add_argument('--candidate-release',type=Path,required=True)
    parser.add_argument('--baseline-version',default='0.4.1');parser.add_argument('--version',default='0.5.0')
    parser.add_argument('--platform',default='win-x64' if os.name=='nt' else 'linux-x64')
    parser.add_argument('--probe',type=Path,required=True);parser.add_argument('--work-dir',type=Path,required=True)
    args=parser.parse_args();work=args.work_dir.resolve();work.mkdir(parents=True,exist_ok=False)
    old=args.baseline_version;new=args.version;platform=args.platform;suffix='.exe' if platform=='win-x64' else ''
    env=dict(os.environ,CYI_SANDBOX=str(work/'sandbox'),CYI_RELEASES_DIR=str(work/'releases'),CYI_TEST_NO_ELEVATION='1')
    before=work/'releases/MrMybal/CyUrium'/('v'+old);after=before.with_name('v'+new)
    shutil.copytree(args.baseline_release.resolve(),before);shutil.copytree(args.candidate_release.resolve(),after)
    checks=[]
    def passed(text):checks.append(text);print('PASS:',text,flush=True)
    def wait(predicate,seconds=180):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            if predicate():return
            time.sleep(.15)
        raise AssertionError('Timed out waiting for CyInstaller/browser state')
    def move_closed(source,destination):
        assert source.resolve().is_relative_to(work) and destination.resolve().is_relative_to(work)
        assert not destination.exists()
        deadline=time.monotonic()+30
        while True:
            try:source.rename(destination);return
            except PermissionError as error:
                # Metrics precede process teardown. Windows keeps the directory
                # locked until the browser and its children have actually exited.
                if os.name!='nt' or getattr(error,'winerror',None)!=32 or time.monotonic()>=deadline:raise
                time.sleep(.1)
    def run(executable,*arguments,expected=0,timeout=900):
        executable=Path(executable)
        if not suffix:executable.chmod(executable.stat().st_mode|0o111)
        result=subprocess.run([str(executable),*map(str,arguments)],cwd=work,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
        assert result.returncode==expected,(result.returncode,result.stdout[-3500:],result.stderr[-2000:])
        value={}
        for line in result.stdout.splitlines():
            try:item=json.loads(line)
            except ValueError:continue
            if isinstance(item,dict) and item.get('type')=='result':value=item
        return value
    def call(root,*arguments,expected=0):return run(root/('_cyinstall/cyinstall'+suffix),'--json',*arguments,expected=expected)
    def inspect(root,profile):
        result=subprocess.run([str(args.probe.resolve()),str(root),str(profile),'check'],env=env,cwd=work,capture_output=True,text=True,encoding='utf-8',timeout=140)
        assert result.returncode==0,result.stderr
        return json.loads(result.stdout)
    def write_private(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if suffix:
            from session_codec import write_session
            write_session(path,value)
        else:path.write_text(json.dumps(value),encoding='utf-8');path.chmod(0o600)
    def read_private(path):
        if suffix:
            from session_codec import read_session
            return read_session(path)
        return json.loads(path.read_text(encoding='utf-8'))
    options={'compact_tools':False,'external_assistant':False,'context_recent_turns':11}
    history={'format':'cyurium-conversations-2','settings':{'connector':'ollama','model':'fixture'},'conversations':[
        {'id':'installer-fixture','owner':'assistant:ui','title':'Retained fixture','settings':{'connector':'ollama','model':'fixture'},
         'messages':[{'role':'user','text':'Keep this fixture'},{'role':'assistant','text':'Retained across update and rollback'}],
         'busy':False,'partial':'','error':''}]}
    def seed(profile):
        profile.mkdir(parents=True,exist_ok=True)
        (profile/'settings.txt').write_text('CYURIUM 1\n1 1 1\nS 1 1\nP 0\nM 1 0\nB "Installer fixture" "https://example.org/installer"\n',encoding='utf-8')
        (profile/'document.txt').write_text('Personal fixture',encoding='utf-8')
        write_private(profile/'sdk/options.bin',options);write_private(profile/'sdk/private/assistant/conversations.bin',history)
    def retained(profile):
        settings=(profile/'settings.txt').read_text(encoding='utf-8');assert 'M 1 0' in settings and 'Installer fixture' in settings
        assert (profile/'document.txt').read_text(encoding='utf-8')=='Personal fixture'
        assert read_private(profile/'sdk/options.bin')==options
        assert read_private(profile/'sdk/private/assistant/conversations.bin')['conversations'][0]['messages']==history['conversations'][0]['messages']
    def version(receipt):return json.loads(receipt.read_text(encoding='utf-8'))['version']
    def updated(root,profile,receipt,name,portable=False):
        metrics=work/(name+'-metrics.json');arguments=[str(root/('CyUrium'+suffix)),'--background-test','--idle-seconds','8']
        if not portable:arguments+=['--profile',str(profile)]
        with (work/(name+'-baseline.log')).open('wb') as log:
            browser=subprocess.Popen(arguments,cwd=work,env=env,stdout=log,stderr=log)
            try:
                wait(lambda:(profile/'sdk/connection.bin').is_file())
                relaunch='--background-test --idle-seconds 75 --metrics "'+str(metrics)+'"'
                if not portable:relaunch+=' --profile "'+str(profile)+'"'
                call(root,'update','--apply','--wait-pid',browser.pid,'--relaunch','--relaunch-args',relaunch)
                browser.wait(timeout=35);wait(metrics.is_file)
            finally:
                if browser.poll() is None:browser.terminate();browser.wait(timeout=15)
        info=json.loads(metrics.read_text(encoding='utf-8'))
        assert version(receipt)==new and info['rendered_frames']>=5,info
        assert info['cyinstaller_managed'] and info['cyinstaller_exit_code']==0,info
        assert not (receipt.parent/'startup.json').exists(),info
        if suffix:assert info['gecko_ready'] and info['gecko_services_ready'],info
        retained(profile)
    extension='.exe' if suffix else '.run';setup=before/('CyUrium-'+old+'-'+platform+'-setup'+extension)
    occupied=work/'occupied';occupied.mkdir();(occupied/'keep.txt').write_text('Keep',encoding='utf-8')
    if not suffix:setup.chmod(0o755)
    refused=subprocess.run([str(setup),'--silent','--dir',str(occupied)],cwd=work,env=env,capture_output=True,timeout=180)
    assert refused.returncode!=0 and (occupied/'keep.txt').read_text(encoding='utf-8')=='Keep'
    passed('Occupied setup destination refused without cleanup')
    installed=work/'installed';run(setup,'--silent','--dir',installed)
    receipts=list((work/'sandbox').rglob('receipt.json'));assert len(receipts)==1,receipts
    receipt=receipts[0];assert version(receipt)==old
    assert json.loads(receipt.read_text(encoding='utf-8'))['signing']['mode']=='github'
    passed('Real offline setup created managed GitHub-mode installation')
    profile=work/'installed-profile';seed(profile)
    state=inspect(installed,profile);assert state['exitCode']==100 and state['status']=='available',state
    call(installed,'config','set','auto_check','false');call(installed,'config','set','channel','beta');call(installed,'config','set','channel','stable')
    passed('Native application adapter discovered update; engine preferences retained')
    metadata=after/'update.json';original=metadata.read_bytes();value=json.loads(original);value['app_id']='another.application';metadata.write_text(json.dumps(value),encoding='utf-8')
    try:
        state=inspect(installed,profile);assert state['status']=='error' and state['exitCode']!=0,state
    finally:metadata.write_bytes(original)
    passed('Foreign application metadata refused without modifying installation')
    payload=after/('CyUrium-'+new+'-'+platform+'.zip');size=payload.stat().st_size
    with payload.open('ab') as output:output.write(b'altered-fixture')
    try:
        result=subprocess.run([str(installed/('_cyinstall/cyinstall'+suffix)),'--json','update','--download-only'],cwd=work,env=env,capture_output=True,timeout=180)
        assert result.returncode!=102 and version(receipt)==old
    finally:
        with payload.open('r+b') as output:output.truncate(size)
    passed('Altered payload rejected before application')
    call(installed,'update','--download-only',expected=102);assert inspect(installed,profile)['exitCode']==102
    passed('Verified download and native ready code 102')
    updated(installed,profile,receipt,'installed')
    passed('Real browser update, PID wait, relaunch and startup confirmation; data and SDK rights retained')
    call(installed,'rollback');assert version(receipt)==old;retained(profile)
    passed('Installed rollback retained profile and conversations')
    call(installed,'update','--apply')
    for _ in range(2):call(installed,'startup')
    call(installed,'startup',expected=103);call(installed,'rollback')
    passed('Unconfirmed update produced startup rollback code 103')
    def extract(archive,destination):
        destination.mkdir()
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():assert (destination/entry.filename).resolve().is_relative_to(destination.resolve())
            z.extractall(destination)
            if not suffix:
                for entry in z.infolist():
                    target=destination/entry.filename
                    if target.is_file() and entry.external_attr>>16&0o111:target.chmod(0o755)
    portable_zip=before/('CyUrium-'+old+'-'+platform+'-portable.zip')
    copy_a=work/'copy A';copy_b=work/'copy B';extract(portable_zip,copy_a);extract(portable_zip,copy_b)
    a_profile=copy_a/'UserData/profile';seed(a_profile)
    (copy_a/'profiles').mkdir(exist_ok=True);(copy_a/'profiles/retained.txt').write_text('Portable fixture',encoding='utf-8')
    b_receipt=copy_b/'_cyinstall/state/receipt.json';b_hash=hashlib.sha256(b_receipt.read_bytes()).hexdigest()
    moved=work/'moved portable A';move_closed(copy_a,moved);copy_a=moved;a_profile=copy_a/'UserData/profile'
    state=inspect(copy_a,a_profile);assert state['portable'] and state['exitCode']==100,state
    a_receipt=copy_a/'_cyinstall/state/receipt.json';updated(copy_a,a_profile,a_receipt,'portable',True)
    cli=subprocess.run([str(copy_a/('CyUriumCLI'+suffix)),'--offline','invoke','bookmarks_list'],cwd=work,env=env,capture_output=True,text=True,encoding='utf-8',timeout=45)
    assert cli.returncode==0 and 'Installer fixture' in cli.stdout,(cli.returncode,cli.stderr)
    passed('Moved portable copy used its own engine/profile and confirmed a real browser update')
    moved_again=work/'moved again A';move_closed(copy_a,moved_again);copy_a=moved_again;a_profile=copy_a/'UserData/profile'
    call(copy_a,'rollback');assert version(copy_a/'_cyinstall/state/receipt.json')==old;retained(a_profile)
    assert (copy_a/'profiles/retained.txt').read_text(encoding='utf-8')=='Portable fixture'
    assert hashlib.sha256(b_receipt.read_bytes()).hexdigest()==b_hash and version(receipt)==old
    passed('Portable rollback after a second move preserved data and left another copy and installed edition untouched')
    call(installed,'uninstall','--clean','--keep','config,data','--yes');wait(lambda:not receipt.exists());retained(profile)
    passed('Managed uninstall retained configuration and personal documents')
    current_setup=after/('CyUrium-'+new+'-'+platform+'-setup'+extension)
    final_install=work/'production setup';run(current_setup,'--silent','--dir',final_install)
    assert version(receipt)==new
    call(final_install,'verify');call(final_install,'uninstall','--clean','--keep','config,data','--yes')
    passed('Production-version offline setup installed and verified successfully')
    report={'passed':True,'platform':platform,'baseline':old,'version':new,'signingMode':'github','keysGenerated':False,'checks':checks,'manualMenuLaterTested':False,'sandbox':True}
    (work/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
