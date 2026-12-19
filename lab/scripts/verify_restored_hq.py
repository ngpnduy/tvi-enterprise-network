"""Boot only the HQ subset of the private N2 restore, verify, then close it.

Run as WSL root. Never runs while original N2-dev is open; a guard closes only
the restored project if the original is reopened or memory pressure increases.
No device configuration is changed. Optional hold window allows a real Mac test.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import threading
import time

from prepare_member2_lab import api
from l2_acceptance_canary import Console, resources

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'lab/runtime/l2-acceptance-2026-12-19'
OUT=ROOT/'tests/evidence/host/N2-restored-HQ-2026-12-19.json'
SOURCE='N2-dev'
TARGET='N2-T14-restore-20261219'
SELECTED={'MGMT-CLOUD','TVI-HQ-DIST01','TVI-HQ-ACC01','TVI-HQ-SRV01','TVI-HQ-PC10'}


def now():return datetime.now(timezone.utc).isoformat()


def banner(ip):
    try:
        with socket.create_connection((ip,22),timeout=2) as s:
            s.settimeout(2)
            return s.recv(256).decode(errors='replace').strip()
    except (OSError,socket.timeout):return None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hold-for-peer-seconds',type=int,default=0)
    parser.add_argument('--include-dist02',action='store_true',help='Restore the two-distribution HQ baseline; requires more memory headroom')
    args=parser.parse_args()
    if not 0<=args.hold_for_peer_seconds<=600:parser.error('Hold window must be 0..600 seconds')
    projects=api('GET','/projects')
    source=next(p for p in projects if p['name']==SOURCE)
    target=next(p for p in projects if p['name']==TARGET)
    assert source['status']=='closed','Original N2-dev is in use; do not create duplicate IP/MAC activity'
    assert source['project_id']!=target['project_id']
    assert target['status']=='closed','Restored project already open; coordinate its owner first'
    r=resources()
    needed=4300 if args.include_dist02 else 3300
    assert r['limit_bytes']-r['service_bytes']>needed*1024**2,'Insufficient service headroom for the selected HQ VMs'
    done=threading.Event();guard=[];record={'started_at_utc':now(),'source_project':SOURCE,'restored_project':TARGET,'project_id':target['project_id'],'scope':'Restored HQ IPv4 module: DIST01, ACC01, SRV01, PC10, management Cloud. No IPv6 failover, all-site recovery or Mac SSH/Netmiko claim.','status':'IN_PROGRESS','resources':[]}
    if OUT.exists():
        prior=json.loads(OUT.read_text())
        record['previous_attempt']={k:prior.get(k) for k in ['started_at_utc','status','checks','error','pc10_dns_ping']}
    pid=target['project_id']
    selected=SELECTED|({'TVI-HQ-DIST02'} if args.include_dist02 else set())
    record['includes_dist02']=args.include_dist02
    if args.include_dist02:record['scope']='Restored HQ IPv4 baseline: DIST01 + DIST02, ACC01, SRV01, PC10, management Cloud. No IPv6 failover, other-site recovery or authenticated Mac SSH/Netmiko claim.'
    def watch():
        while not done.wait(3):
            try:
                r=resources();record['resources'].append(r)
                original=next(p for p in api('GET','/projects') if p['project_id']==source['project_id'])
                reason=None
                if original['status']!='closed':reason='SOURCE_REOPENED'
                elif r['service_bytes']>r['limit_bytes']-256*1024**2 or r['available_kib']<512*1024:reason='CAP_RAM'
                if reason:
                    guard.append(reason);api('POST',f'/projects/{pid}/close');break
            except Exception as e:guard.append(type(e).__name__+': '+str(e));break
    t=threading.Thread(target=watch,daemon=True);t.start()
    try:
        api('POST',f'/projects/{pid}/open')
        nodes=api('GET',f'/projects/{pid}/nodes')
        picked=[n for n in nodes if n['name'] in selected]
        assert len(picked)==len(selected) and sum(n['node_type']=='qemu' for n in picked)==(4 if args.include_dist02 else 3)
        assert not any(n.get('status')=='started' and n['node_type']=='qemu' for n in nodes)
        record['selected_nodes']=[{'name':n['name'],'console':n.get('console')} for n in picked]
        for n in picked:
            if n['status']!='started':api('POST',f"/projects/{pid}/nodes/{n['node_id']}/start")
        deadline=time.monotonic()+420;last=0
        while time.monotonic()<deadline:
            if guard:raise RuntimeError('Restore window aborted: '+str(guard))
            b=banner('10.10.1.2')
            if b and b.startswith('SSH-2.0-'):
                record['dist01_ssh_banner']=b;break
            if time.monotonic()-last>25:
                print(json.dumps({'state':'WAITING_RESTORED_HQ','service_mib':round(resources()['service_bytes']/1024**2,1)}),flush=True);last=time.monotonic()
            done.wait(3)
        else:raise TimeoutError('Restored HQ management SSH banner was not reachable within boot deadline')
        record['acc01_ssh_banner']=banner('10.10.1.11')
        pc=next(n for n in picked if n['name']=='TVI-HQ-PC10')
        c=Console(pc['console'],WORK/'restored-hq-pc10-private.log')
        try:
            c.send('');c.boot(timeout=30)
            record['pc10_dhcp']=c.command('ip dhcp',timeout=90)
            record['pc10_ip']=c.command('show ip')
            record['switch_diagnostics']={}
            for name,commands in [('TVI-HQ-DIST01',['show standby brief','show ip interface brief']),('TVI-HQ-ACC01',['show ip dhcp snooping binding','show ip arp inspection statistics vlan 10','show port-security interface GigabitEthernet1/0'])]:
                sn=next(n for n in picked if n['name']==name)
                sc=Console(sn['console'],WORK/(name+'-restore-readonly-private.log'))
                try:
                    sc.send('');sc.boot(timeout=30);sc.command('terminal length 0')
                    record['switch_diagnostics'][name]={x:sc.command(x) for x in commands}
                except Exception as e:record['switch_diagnostics'][name]={'error':str(e)}
                finally:sc.close()
            record['pc10_ip_ping']=c.command('ping 10.10.2.11',timeout=60)
            record['pc10_dns_attempts']=[]
            for _ in range(3):
                answer=c.command('ping tvi-hq-srv01.lab.tvi.test',timeout=60)
                record['pc10_dns_attempts'].append(answer)
                if 'bytes from 10.10.2.11' in answer:break
                done.wait(3)
            record['pc10_dns_ping']=record['pc10_dns_attempts'][-1]
        finally:c.close()
        record['checks']={'dist01_ssh_listener':record['dist01_ssh_banner'].startswith('SSH-2.0-'),'pc10_dhcp_ack':'ACK' in record['pc10_dhcp'] or 'DORA' in record['pc10_dhcp'],'dns_server_option':'10.10.2.11' in record['pc10_ip'],'gateway_option':'10.10.20.1' in record['pc10_ip'],'server_name_resolved':'10.10.2.11' in record['pc10_dns_ping'],'dns_ping_reply':'bytes from 10.10.2.11' in record['pc10_dns_ping']}
        if not all(record['checks'].values()):raise RuntimeError('Restored HQ verification failed: '+str(record['checks']))
        record['status']='PASS_HOST_HQ_IPV4_ONLY'
        if args.hold_for_peer_seconds:
            print(json.dumps({'state':'PEER_WINDOW','seconds':args.hold_for_peer_seconds,'targets':['10.10.1.2:22','10.10.1.11:22']}),flush=True)
            end=time.monotonic()+args.hold_for_peer_seconds
            while time.monotonic()<end and not guard:done.wait(3)
        if guard:raise RuntimeError('Restore window guard: '+str(guard))
    except BaseException as e:
        record['status']='BLOCKED' if guard else 'FAIL'
        record['error']=str(e)
        raise
    finally:
        done.set();t.join(timeout=10)
        try:
            api('POST',f'/projects/{pid}/close')
            record['left_closed']=True
        except Exception as e:
            record['left_closed']=False;record['cleanup_error']=str(e);record['status']='BLOCKED'
        record['finished_at_utc']=now()
        record['guards']=guard;record['after']=resources()
        OUT.write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps({k:record.get(k) for k in ['status','checks','error','guards','left_closed']}),flush=True)


if __name__=='__main__':main()
