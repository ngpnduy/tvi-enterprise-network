"""WSL host-owner wrapper: temporary RAM budget, guarded HQ restore, then revert.

--check-only is read-only. A real run requires at least 5 GiB Windows free RAM
before raising a smaller service cap to 6 GiB. It never lowers a larger cap.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
PROFILE=Path('/run/systemd/system/tvi-gns3.service.d/zz-m4-restore-window.conf')


def limits():
    return subprocess.check_output(['systemctl','show','tvi-gns3','-p','EffectiveMemoryMax','-p','MemoryHigh','-p','MemorySwapMax'],text=True).strip()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check-only',action='store_true')
    p.add_argument('--hold-for-peer-seconds',type=int,default=0)
    args=p.parse_args()
    if not 0<=args.hold_for_peer_seconds<=600:p.error('Hold window must be 0..600 seconds')
    from prepare_member2_lab import api
    source=next(x for x in api('GET','/projects') if x['name']=='N2-dev')
    if source['status']!='closed':raise RuntimeError('Original N2-dev is in use; coordinate a restore window first')
    before=limits()
    value=next(x.split('=',1)[1] for x in before.splitlines() if x.startswith('EffectiveMemoryMax='))
    raise_cap=value.isdigit() and int(value)<6*1024**3
    free=None
    if raise_cap:
        free=int(subprocess.check_output(['powershell.exe','-NoProfile','-Command','[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],text=True,timeout=15).strip())
        if free<5*1024**2:raise RuntimeError('CAP-RAM: need at least 5 GiB Windows free before the four-VM restore window')
    if args.check_only:
        print(json.dumps({'before':before,'would_raise_to_6GiB':raise_cap,'windows_free_kib':free}));return 0
    original=PROFILE.read_bytes() if PROFILE.exists() else None
    evidence=ROOT/'tests/evidence/host/N2-restored-HQ-2026-12-19.json'
    previous_mtime=evidence.stat().st_mtime_ns if evidence.exists() else None
    try:
        if raise_cap:
            PROFILE.parent.mkdir(parents=True,exist_ok=True)
            PROFILE.write_text('[Service]\nMemoryMax=6G\nMemoryHigh=5G\nMemorySwapMax=1536M\n')
            subprocess.run(['systemctl','daemon-reload'],check=True)
            assert 'EffectiveMemoryMax=6442450944' in limits(),'Temporary cap did not take effect'
        rc=subprocess.run([sys.executable,str(ROOT/'lab/scripts/verify_restored_hq.py'),'--include-dist02','--hold-for-peer-seconds',str(args.hold_for_peer_seconds)]).returncode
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
