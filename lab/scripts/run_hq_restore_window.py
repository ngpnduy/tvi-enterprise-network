"""WSL host-owner wrapper: temporary RAM budget, guarded HQ restore, then revert.

--check-only is read-only. A real run requires 5 GiB Windows free RAM (6 GiB
for full HQ) before raising a smaller service cap to 6 GiB. Never lowers a larger cap.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import signal
import time
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[2]
PROFILE=Path('/run/systemd/system/tvi-gns3.service.d/zz-m4-restore-window.conf')


def limits():
    return subprocess.check_output(['systemctl','show','tvi-gns3','-p','EffectiveMemoryMax','-p','MemoryHigh','-p','MemorySwapMax'],text=True).strip()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check-only',action='store_true')
    p.add_argument('--hold-for-peer-seconds',type=int,default=0)
    p.add_argument('--full-hq',action='store_true')
    p.add_argument('--until',help='ISO-8601 deadline including UTC offset')
    p.add_argument('--wait-for-source',action='store_true',help='Wait for original project to close and sufficient RAM; requires --until')
    args=p.parse_args()
    if not 0<=args.hold_for_peer_seconds<=1200:p.error('Hold window must be 0..1200 seconds')
    deadline=None
    if args.until:
        try:
            dt=datetime.fromisoformat(args.until)
            if dt.tzinfo is None:raise ValueError('UTC offset required')
            deadline=dt.timestamp()
            if deadline-time.time()>86400:raise ValueError('Deadline exceeds 24 hours')
        except ValueError as e:p.error(str(e))
        if args.hold_for_peer_seconds:p.error('Use only one deadline mode')
    if args.wait_for_source and deadline is None:p.error('--wait-for-source requires --until')
    from prepare_member2_lab import api
    work=ROOT/'lab/runtime/l2-acceptance-2026-12-19';work.mkdir(parents=True,exist_ok=True)
    progress=work/'hq-peer-window-state-private.json'
    while True:
        if deadline is not None and deadline-time.time()<300:
            state={'phase':'EXPIRED_NOT_STARTED','deadline_utc':datetime.fromtimestamp(deadline,timezone.utc).isoformat()}
            if not args.check_only:progress.write_text(json.dumps(state,indent=2)+'\n')
            print(json.dumps(state));return 0
        source=next(x for x in api('GET','/projects') if x['name']=='N2-dev')
        before=limits()
        value=next(x.split('=',1)[1] for x in before.splitlines() if x.startswith('EffectiveMemoryMax='))
        raise_cap=value.isdigit() and int(value)<6*1024**3
        free=None;reason='WAIT_SOURCE' if source['status']!='closed' else None
        if reason is None and raise_cap:
            free=int(subprocess.check_output(['powershell.exe','-NoProfile','-Command','[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],text=True,timeout=15).strip())
            required_gib=6 if args.full_hq else 5
            if free<required_gib*1024**2:reason='WAIT_WINDOWS_RAM'
        cg=Path('/sys/fs/cgroup/system.slice/tvi-gns3.service')
        stat=dict(x.split() for x in (cg/'memory.stat').read_text().splitlines())
        if reason=='WAIT_WINDOWS_RAM' and int(stat['anon'])<256*1024**2 and int(stat['file'])>512*1024**2:
            try:(cg/'memory.reclaim').write_text(str(min(1024**3,int(stat['file'])-256*1024**2))+' swappiness=0')
            except OSError:pass
        budget=max(6*1024**3,int(value)) if value.isdigit() else 6*1024**3
        needed=(5300 if args.full_hq else 4300)*1024**2
        if reason is None and int(stat['anon'])>=256*1024**2 and budget-int((cg/'memory.current').read_text())<needed:reason='WAIT_OTHER_MODULE_RAM'
        state={'updated_at_utc':datetime.now(timezone.utc).isoformat(),'phase':reason or 'PREFLIGHT_READY','source_status':source['status'],'before':before,'would_raise_to_6GiB':raise_cap,'windows_free_kib':free,'deadline_utc':datetime.fromtimestamp(deadline,timezone.utc).isoformat() if deadline else None,'project':'N2-T14-restore-20261219'}
        if args.check_only:print(json.dumps(state));return 0 if reason is None else 2
        progress.write_text(json.dumps(state,indent=2)+'\n')
        if reason is None:break
        if not args.wait_for_source:raise RuntimeError(reason+': coordinate a restore window before starting')
        time.sleep(15)
    original=PROFILE.read_bytes() if PROFILE.exists() else None
    evidence=ROOT/('lab/runtime/l2-acceptance-2026-12-19/hq-peer-window-result-private.json' if args.until else 'tests/evidence/host/N2-restored-HQ-2026-12-19.json')
    previous_mtime=evidence.stat().st_mtime_ns if evidence.exists() else None
    try:
        if raise_cap:
            PROFILE.parent.mkdir(parents=True,exist_ok=True)
            PROFILE.write_text('[Service]\nMemoryMax=6G\nMemoryHigh=5G\nMemorySwapMax=1536M\n')
            subprocess.run(['systemctl','daemon-reload'],check=True)
            assert 'EffectiveMemoryMax=6442450944' in limits(),'Temporary cap did not take effect'
        cg=Path('/sys/fs/cgroup/system.slice/tvi-gns3.service')
        needed=(5300 if args.full_hq else 4300)*1024**2
        stat=dict(x.split() for x in (cg/'memory.stat').read_text().splitlines())
        limit=int((cg/'memory.max').read_text());current=int((cg/'memory.current').read_text())
        if limit-current<needed and int(stat['anon'])<256*1024**2:
            try:(cg/'memory.reclaim').write_text(str(min(2*1024**3,needed-(limit-current)+128*1024**2))+' swappiness=0')
            except OSError:pass
        command=[sys.executable,str(ROOT/'lab/scripts/verify_restored_hq.py'),'--include-dist02','--hold-for-peer-seconds',str(args.hold_for_peer_seconds)]
        if args.full_hq:command.append('--full-hq')
        if args.until:command+=['--until',args.until]
        child=subprocess.Popen(command)
        try:rc=child.wait()
        except KeyboardInterrupt:
            if child.poll() is None:child.send_signal(signal.SIGINT)
            try:rc=child.wait(timeout=90)
            except subprocess.TimeoutExpired:
                api('POST','/projects/'+next(x['project_id'] for x in api('GET','/projects') if x['name']=='N2-T14-restore-20261219')+'/close')
                child.kill();child.wait();rc=130
    finally:
        if raise_cap:
            if original is None:PROFILE.unlink(missing_ok=True)
            else:PROFILE.write_bytes(original)
            subprocess.run(['systemctl','daemon-reload'],check=True)
        after=limits()
        if evidence.exists() and evidence.stat().st_mtime_ns!=previous_mtime:
            d=json.loads(evidence.read_text());d['temporary_service_profile']={'before':before,'during_effective_max_bytes':6442450944 if raise_cap else value,'after':after,'restored_to_original':before==after};evidence.write_text(json.dumps(d,indent=2)+'\n')
        print('Service limits restored: '+str(before==after),flush=True)
    return rc or (0 if before==after else 2)


if __name__=='__main__':raise SystemExit(main())
