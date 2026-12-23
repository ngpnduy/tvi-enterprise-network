"""Real host checks. This does not pass Cisco switching or a teammate SSH test."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import configparser, hashlib, json, os, socket, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
from prepare_lan_lab import api

REPO=Path(__file__).resolve().parents[2]
EVIDENCE=REPO/'tests/evidence/host/wsl-gns3-host-2026-12-04.json'
IP=f'{GNS3_HOST}'

def console(port,command='',seconds=3):
    with socket.create_connection((IP,port),timeout=8) as stream:
        stream.settimeout(.3)
        stream.sendall(b'\r')
        time.sleep(.7)
        try: stream.recv(65536)
        except socket.timeout: pass
        stream.sendall(command.encode()+b'\r')
        data=bytearray(); end=time.monotonic()+seconds
        while time.monotonic()<end:
            try:
                part=stream.recv(65536)
                if not part: break
                data.extend(part)
            except socket.timeout: pass
        return data.decode(errors='replace')[-6000:]

def main():
    record={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'scope':'HOST_SELF_TEST; NOT_MEMBER2_REMOTE_CONSOLE_OR_MEMBER5_MAC_SSH','endpoint':f'http://{IP}:80','version':api('GET','/version'),'backend':'Ubuntu WSL2; VirtualBox old host powered off'}
    import base64, urllib.request, urllib.error
    cfg=configparser.RawConfigParser(); cfg.read('/etc/tvi-gns3/server.conf')
    token=base64.b64encode((cfg['Server']['user']+':'+cfg['Server']['password']).encode()).decode()
    try: urllib.request.urlopen(f'http://{IP}/v2/projects',timeout=5); unauth=200
    except urllib.error.HTTPError as exc: unauth=exc.code
    request=urllib.request.Request(f'http://{IP}/v2/projects',headers={'Authorization':'Basic '+token})
    with urllib.request.urlopen(request,timeout=5) as response: auth_status=response.status
    assert unauth==401 and auth_status==200
    record['api_authentication']={'unauthenticated':unauth,'authenticated':auth_status,'result':'PASS'}
    projects=api('GET','/projects')
    smoke=next(p for p in projects if p['name']=='M4-WSL-KVM-canary')
    sid=smoke['project_id']
    if smoke['status']=='closed': api('POST',f'/projects/{sid}/open')
    qemu=api('GET',f'/projects/{sid}/nodes')[0]
    qid=qemu['node_id']
    if qemu['properties'].get('options')=='-accel kvm':
        # GNS3 already adds -enable-kvm; QEMU rejects both spellings together.
        qemu=api('PUT',f'/projects/{sid}/nodes/{qid}',{'properties':{'options':''}})
    try:
        if qemu['status']!='started': api('POST',f'/projects/{sid}/nodes/{qid}/start')
        time.sleep(3)
        qemu=api('GET',f'/projects/{sid}/nodes/{qid}')
        text=console(qemu['console'],seconds=3)
        assert 'TVI_KVM_QEMU_READY' in text,text
        processes=[]
        for entry in Path('/proc').iterdir():
            if not entry.name.isdigit(): continue
            try:
                cmd=(entry/'cmdline').read_bytes().replace(b'\0',b' ').decode()
                if qid not in cmd or 'qemu-system-x86_64' not in cmd: continue
                fds=[os.readlink(fd) for fd in (entry/'fd').iterdir()]
                if not any('kvm-vm' in fd for fd in fds): continue
                status=(entry/'status').read_text()
                processes.append({'pid':int(entry.name),'command':cmd,'kvm_fds':[f for f in fds if 'kvm' in f],'resource_status':[line for line in status.splitlines() if line.startswith(('Uid:','VmRSS:','VmSize:','Threads:'))]})
            except (OSError,PermissionError): pass
        assert processes,'No real QEMU KVM VM found'
        record['qemu_kvm']={'result':'PASS','node_name':qemu['name'],'adapters':qemu['properties']['adapters'],'adapter_type':qemu['properties']['adapter_type'],'ram_mib':qemu['properties']['ram'],'console_port':qemu['console'],'console_contains_marker':True,'console_excerpt':text[:350],'processes':processes,'actual_cisco_switch':'NOT_TESTED_BY_THIS_BOOTSECTOR_CHECK; separate IOSvL2 evidence applies'}
    finally:
        api('POST',f'/projects/{sid}/nodes/{qid}/stop')
        api('POST',f'/projects/{sid}/close')
    n2=next(p for p in api('GET','/projects') if p['name']=='N2-dev')
    pid=n2['project_id']
    if n2['status']=='closed': api('POST',f'/projects/{pid}/open')
    nodes=api('GET',f'/projects/{pid}/nodes')
    consoles=[]
    for node in nodes:
        if node['node_type']!='vpcs': continue
        if node['status']!='started': api('POST',f"/projects/{pid}/nodes/{node['node_id']}/start")
    time.sleep(6)
    for node in api('GET',f'/projects/{pid}/nodes'):
        if node['node_type']!='vpcs': continue
        console(node['console'],'set pcname '+node['name'],1)
        console(node['console'],'save',1)
        text=console(node['console'],'show ip',2)
        assert 'NAME' in text and node['name'] in text,text
        consoles.append({'name':node['name'],'console':node['console'],'address':f"{IP}:{node['console']}",'result':'PASS','output':text})
    current_nodes=api('GET',f'/projects/{pid}/nodes')
    missing=[name for name in ['LAB-DIST01','LAB-DIST02','LAB-ACC01'] if not any(n['name']==name for n in current_nodes)]
    record['n2_dev']={'project_id':pid,'vpcs_console_checks':consoles,'missing_nodes':missing,'nodes_left_running_for_console_check':True}
    ts=json.loads(subprocess.check_output(['tailscale','status','--json']))
    record['tailscale']={k:ts[k] for k in ['BackendState','TailscaleIPs']}
    prefs=json.loads(subprocess.check_output(['tailscale','debug','prefs']))
    record['tailscale']['advertised_routes']=prefs.get('AdvertiseRoutes')
    record['services']=subprocess.check_output(['systemctl','is-active','tvi-gns3','tailscaled','tvi-gns3-access','tvi-gns3-management'],text=True).splitlines()
    record['memory']=subprocess.check_output(['free','-m'],text=True)
    record['bridge']=subprocess.check_output(['ip','-j','addr','show','tvi-mgmt0'],text=True)
    record['result']='PASS_WITH_IMAGE_AND_PEER_ACCEPTANCE_PENDING'
    EVIDENCE.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record,indent=2))

if __name__=='__main__': main()
