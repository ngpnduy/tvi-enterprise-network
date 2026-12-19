"""Isolated IOSvL2 packet checks and portable-project recovery; run in WSL as root.

Uses three UDP-only Cloud peers on loopback, never a host NIC/management bridge.
Only projects created by this script may be changed or stopped. Raw archives stay
in ignored lab/runtime; the public JSON contains no credentials or disk content.
"""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import select
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import threading
import time
import uuid

from prepare_member2_lab import api

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'lab/runtime/l2-acceptance-2026-12-19'
PUBLIC = ROOT / 'tests/evidence/host/l2-acceptance-2026-12-19.json'
PROJECT = 'M4-L2-acceptance-20261219'
RESTORED = PROJECT + '-restored'
TEMPLATE = '5523e930-b867-4a27-b016-cd834123aeb2'
CLIENT = bytes.fromhex('020000000010')
RECEIVER = bytes.fromhex('020000000020')
ROUTER = bytes.fromhex('020000000001')
ROGUE = bytes.fromhex('020000000066')
PROMPT = re.compile(r'(?m)^[\w.-]+(?:\([^\r\n]*\))?[>#]\s*$')


def utc():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def resources():
    cg = Path('/sys/fs/cgroup/system.slice/tvi-gns3.service')
    mem = {x.split(':')[0]: int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines()}
    return {'at_utc': utc(), 'service_bytes': int((cg/'memory.current').read_text()),
            'limit_bytes': int((cg/'memory.max').read_text()),
            'available_kib': mem['MemAvailable'],
            'memory_events': (cg/'memory.events').read_text().strip()}


class Console:
    def __init__(self, port, log):
        self.sock = socket.create_connection(('127.0.0.1', port), timeout=5)
        self.sock.settimeout(.4)
        self.data = ''
        self.log = log

    def send(self, value):
        self.sock.sendall(value.encode()+b'\r')

    def read(self):
        try:
            b = self.sock.recv(65536)
            if not b:
                raise RuntimeError('Console disconnected')
            for verb, opt in re.findall(b'\xff([\xfb-\xfe])(.)', b, flags=re.S):
                self.sock.sendall(bytes([255, 254 if verb == 251 else 252, opt[0]]))
            b = re.sub(b'\xff[\xfb-\xfe].', b'', b, flags=re.S)
            s = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', b.decode(errors='replace')).replace('\r','')
            self.data += s
            self.log.write_text(self.data)
            return s
        except socket.timeout:
            return ''

    def boot(self, timeout=480):
        deadline = time.monotonic()+timeout
        handled = set()
        last = 0
        while time.monotonic() < deadline:
            self.read()
            tail = self.data[-5000:]
            if PROMPT.search(tail):
                return
            for marker, answer in [('initial configuration dialog? [yes/no]', 'no'),
                                   ('terminate autoinstall?', 'yes'),
                                   ('press return to get started', '')]:
                if marker in tail.lower() and marker not in handled:
                    self.send(answer)
                    handled.add(marker)
            if time.monotonic()-last > 20:
                self.send('')
                print(json.dumps({'state':'BOOTING','tail':tail.strip().splitlines()[-1:]}),flush=True)
                last = time.monotonic()
        raise TimeoutError('Canary console boot deadline')

    def command(self, command, timeout=90):
        for _ in range(5):
            if not self.read():
                break
        start = len(self.data)
        self.send(command)
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            self.read()
            result = self.data[start:]
            if PROMPT.search(result):
                return result
        raise TimeoutError('Console command deadline: '+command)

    def commands(self, commands):
        output = []
        for command in commands:
            s = self.command(command)
            output.append(s)
            if any(x in s for x in ['% Invalid input', '% Incomplete command', '% Ambiguous command']):
                raise RuntimeError('CLI rejected: '+command)
        return '\n'.join(output)

    def close(self):
        self.log.write_text(self.data)
        self.sock.close()


def prepare():
    WORK.mkdir(parents=True, exist_ok=True)
    projects = api('GET','/projects')
    inventory = []
    active = set()
    for p in projects:
        if p['status']=='opened':
            ns=api('GET',f"/projects/{p['project_id']}/nodes")
            if any(n['status']=='started' for n in ns):
                active.add(p['project_id'])
            inventory.append({'project':p['name'],'nodes':[{k:n.get(k) for k in ['name','status','console']} for n in ns]})
    snapshot={'at_utc':utc(),'resources':resources(),'active':inventory,'backup_scope':'Topology and persisted non-disk config files. Running guest disks are excluded; this is not a consistent full-VM snapshot.'}
    archive=WORK/'preflight-topology-configs.tar.gz'
    if not archive.exists():
        with tarfile.open(archive,'x:gz') as tf:
            for p in Path('/var/lib/tvi-gns3/projects').rglob('*'):
                if not p.is_file() or p.is_symlink():continue
                if p.suffix.lower() in ['.qcow2','.img','.vmdk','.iso','.pcap','.pcapng','.log']:continue
                if p.stat().st_size>8*1024**2:continue
                tf.add(p,arcname=p.relative_to('/var/lib/tvi-gns3/projects'))
        archive.chmod(0o600)
    snapshot['backup']={'bytes':archive.stat().st_size,'sha256':hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()}
    (WORK/'preflight.json').write_text(json.dumps(snapshot,indent=2)+'\n')
    if not any(p['name']==PROJECT for p in projects):
        p=api('POST','/projects',{'name':PROJECT,'auto_open':False,'auto_start':False,'auto_close':False})
        pid=p['project_id']
        api('POST',f'/projects/{pid}/open')
        sw=api('POST',f'/projects/{pid}/templates/{TEMPLATE}',{'name':'LAB-L2-CANARY01','x':0,'y':0})
        for i,name in enumerate(['CLIENT-ROGUE','RECEIVER','TRUSTED-ROUTER']):
            peer=api('POST',f'/projects/{pid}/nodes',{'name':name,'node_type':'cloud','compute_id':'local','x':(i-1)*160,'y':150,'properties':{'ports_mapping':[{'name':'loopback-udp','port_number':0,'type':'udp','lport':31001+i,'rhost':'127.0.0.1','rport':31101+i}]}})
            api('POST',f'/projects/{pid}/links',{'nodes':[{'node_id':sw['node_id'],'adapter_number':i,'port_number':0},{'node_id':peer['node_id'],'adapter_number':0,'port_number':0}]})
    print(json.dumps({'prepared':PROJECT,'backup':snapshot['backup'],'resources':snapshot['resources']},indent=2),flush=True)


def checksum(b):
    if len(b)%2:b+=b'\0'
    s=sum(struct.unpack('!%dH'%(len(b)//2),b))
    while s>>16:s=(s&65535)+(s>>16)
    return (~s)&65535


def eth(source,etype,payload,dest=b'\xff'*6):
    return (dest+source+struct.pack('!H',etype)+payload).ljust(60,b'\0')


def ra(source,sourceip,prefix):
    src=ipaddress.IPv6Address(sourceip).packed
    dst=ipaddress.IPv6Address('ff02::1').packed
    body=struct.pack('!BBHBBHII',134,0,0,64,0,1800,0,0)
    body+=struct.pack('!BBBBIII16s',3,4,64,0xc0,3600,1800,0,ipaddress.IPv6Address(prefix).packed)
    cs=checksum(src+dst+struct.pack('!I3xB',len(body),58)+body)
    body=body[:2]+struct.pack('!H',cs)+body[4:]
    ipv6=struct.pack('!IHBB16s16s',6<<28,len(body),58,255,src,dst)
    return eth(source,0x86dd,ipv6+body,bytes.fromhex('333300000001'))


def arp(source,ip):
    p=struct.pack('!HHBBH6s4s6s4s',1,0x800,6,4,1,source,socket.inet_aton(ip),b'\0'*6,socket.inet_aton('192.0.2.1'))
    return eth(source,0x806,p)


def nd_solicitation():
    src=ipaddress.IPv6Address('fe80::10').packed
    dst=ipaddress.IPv6Address('ff02::1:ff00:20').packed
    body=struct.pack('!BBHI16sBB6s',135,0,0,0,ipaddress.IPv6Address('fe80::20').packed,1,1,CLIENT)
    cs=checksum(src+dst+struct.pack('!I3xB',len(body),58)+body)
    body=body[:2]+struct.pack('!H',cs)+body[4:]
    return eth(CLIENT,0x86dd,struct.pack('!IHBB16s16s',6<<28,len(body),58,255,src,dst)+body,bytes.fromhex('3333ff000020'))


def dhcp(kind,mac,srcmac,xid=0x18440001,server=False):
    src='192.0.2.1' if server else '0.0.0.0'
    yi='192.0.2.10' if server else '0.0.0.0'
    bootp=struct.pack('!BBBBIHH4s4s4s4s16s64s128s',2 if server else 1,1,6,0,xid,0,0x8000,b'\0'*4,socket.inet_aton(yi),socket.inet_aton('192.0.2.1') if server else b'\0'*4,b'\0'*4,mac.ljust(16,b'\0'),b'\0'*64,b'\0'*128)
    opts=b'\x63\x82\x53\x63'+bytes([53,1,kind])
    if server:opts+=bytes([54,4])+socket.inet_aton('192.0.2.1')+bytes([51,4])+struct.pack('!I',600)+bytes([1,4,255,255,255,0,3,4])+socket.inet_aton('192.0.2.1')
    elif kind==3:opts+=bytes([50,4])+socket.inet_aton('192.0.2.10')+bytes([54,4])+socket.inet_aton('192.0.2.1')
    opts+=b'\xff'
    payload=(bootp+opts).ljust(300,b'\0')
    udp=struct.pack('!HHHH',67 if server else 68,68 if server else 67,len(payload)+8,0)+payload
    iph=struct.pack('!BBHHHBBH4s4s',0x45,0,20+len(udp),xid&65535,0,64,17,0,socket.inet_aton(src),b'\xff'*4)
    iph=iph[:10]+struct.pack('!H',checksum(iph))+iph[12:]
    return eth(srcmac,0x800,iph+udp)


class Peers:
    def __init__(self):
        self.s=[]
        for i in range(3):
            s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            s.bind(('127.0.0.1',31101+i));s.setblocking(False);self.s.append(s)
        self.observations=[]

    def drain(self):
        for s in self.s:
            while select.select([s],[],[],0)[0]:s.recv(65535)

    def probe(self,frame,source=0,receiver=1,timeout=2):
        self.drain()
        for _ in range(2):self.s[source].sendto(frame,('127.0.0.1',31001+source));time.sleep(.05)
        end=time.monotonic()+timeout
        expected=dhcp_signature(frame)
        observed=[]
        while time.monotonic()<end:
            if select.select([self.s[receiver]],[],[],max(0,end-time.monotonic()))[0]:
                b=self.s[receiver].recv(65535)
                if b[:len(frame)]==frame:return True
                if expected:
                    actual=dhcp_signature(b)
                    if actual:observed.append({'signature':str(actual),'frame_hex':b.hex()})
                    # Snooping may rewrite L2 delivery or relay options; compare
                    # transaction, client, type, server and source MAC instead.
                    if actual==expected:return True
        if expected:self.observations.append({'expected':str(expected),'receiver':receiver,'observed':observed})
        return False

    def close(self):
        (WORK/'udp-control-debug-private.json').write_text(json.dumps(self.observations,indent=2))
        for s in self.s:s.close()


def dhcp_signature(frame):
    if len(frame)<282 or frame[12:14]!=b'\x08\x00' or frame[23]!=17:return None
    udp=14+(frame[14]&15)*4
    if len(frame)<udp+248:return None
    ports=struct.unpack('!HH',frame[udp:udp+4])
    if ports not in [(67,68),(68,67)]:return None
    bootp=udp+8
    if frame[bootp+236:bootp+240]!=b'\x63\x82\x53\x63':return None
    pos=bootp+240;kind=None
    while pos<len(frame):
        code=frame[pos];pos+=1
        if code==255:break
        if code==0:continue
        if pos>=len(frame):break
        length=frame[pos];pos+=1
        if code==53 and length==1 and pos<len(frame):kind=frame[pos]
        pos+=length
    return (ports,frame[bootp+4:bootp+8].hex(),frame[bootp+28:bootp+34].hex(),kind,frame[26:30].hex(),frame[6:12].hex())


def topology(name):
    p=next(p for p in api('GET','/projects') if p['name']==name)
    if p['status']=='closed':api('POST',f"/projects/{p['project_id']}/open")
    pid=p['project_id'];ns=api('GET',f'/projects/{pid}/nodes')
    assert len(ns)==4 and {n['name'] for n in ns}=={'LAB-L2-CANARY01','CLIENT-ROGUE','RECEIVER','TRUSTED-ROUTER'},'Refuse unexpected topology'
    for n in ns:
        if n['node_type']=='cloud':
            assert all(x['type']=='udp' and x['rhost']=='127.0.0.1' for x in n['properties']['ports_mapping'])
    assert len(api('GET',f'/projects/{pid}/links'))==3
    return p,ns


def run_checks(name,record,recovered=False):
    p,ns=topology(name);pid=p['project_id'];sw=next(n for n in ns if n['node_type']=='qemu')
    before=resources()
    if before['service_bytes']+1400*1024**2>before['limit_bytes']:
        raise RuntimeError('CAP-RAM: require 1400 MiB service headroom before adding the canary')
    stop_monitor=threading.Event();guard=[]
    def monitor():
        while not stop_monitor.wait(3):
            r=resources();record.setdefault('resource_samples',[]).append(r)
            if r['service_bytes']>r['limit_bytes']-256*1024**2 or r['available_kib']<512*1024:
                guard.append(r)
                try:api('POST',f"/projects/{pid}/nodes/{sw['node_id']}/stop")
                except Exception:pass
                break
    t=threading.Thread(target=monitor,daemon=True);t.start()
    c=None;peers=None
    record.update({'project':name,'project_id':pid,'console':sw['console'],'started_at_utc':utc(),'checks':{},'before':before})
    try:
        peers=Peers()
        for n in sorted(ns,key=lambda n:n['node_type']=='qemu'):
            if n['status']!='started':api('POST',f"/projects/{pid}/nodes/{n['node_id']}/start")
        c=Console(sw['console'],WORK/(('restored' if recovered else 'original')+'-console-private.log'))
        c.boot();c.command('enable');c.command('terminal length 0')
        record['show_version']=c.command('show version',timeout=150)
        if recovered:
            running=c.command('show running-config',timeout=150)
            record['restored_config_checks']={x:x in running for x in ['hostname M4-L2-CANARY01','ip dhcp snooping vlan 10','ip arp inspection vlan 10','arp access-list M4-STATIC','switchport port-security']}
            (WORK/'restored-running-private.cfg').write_text(running)
            assert all(record['restored_config_checks'].values()),'Restored saved configuration missing expected features'
        else:
            c.commands(['configure terminal','hostname M4-L2-CANARY01','default interface range GigabitEthernet0/0 - 2','no ip arp inspection vlan 10','no ip dhcp snooping vlan 10','no ip dhcp snooping','vlan 10','name M4-CANARY','exit','interface range GigabitEthernet0/0 - 2','switchport mode access','switchport access vlan 10','spanning-tree portfast','no shutdown','exit','end'])
            time.sleep(3)
            f=ra(ROGUE,'fe80::66','2001:db8:dead::')
            record['checks']['ra_baseline_forwarded']=peers.probe(f)
            assert record['checks']['ra_baseline_forwarded'],'No baseline RA delivery; do not claim RA guard drop'
            s=c.command('configure terminal')+c.command('ipv6 nd raguard policy M4-HOST')
            if '% Invalid input' in s:
                record['ra_guard']={'status':'UNSUPPORTED_CLI','probe':s}
                c.command('end')
            else:
                c.commands(['device-role host','exit','ipv6 nd raguard policy M4-ROUTER','device-role router','exit','interface GigabitEthernet0/0'])
                attach=c.command('ipv6 nd raguard attach-policy M4-HOST')
                if '% Invalid input' not in attach:
                    mode='attach-policy'
                    c.commands(['exit','interface GigabitEthernet0/1','ipv6 nd raguard attach-policy M4-HOST','exit','interface GigabitEthernet0/2','ipv6 nd raguard attach-policy M4-ROUTER','exit','end'])
                else:
                    # Some IOS releases expose a legacy per-port command only.
                    legacy=c.command('ipv6 nd raguard')
                    mode='legacy' if not any(x in legacy for x in ['% Invalid input','% Incomplete command']) else None
                    c.command('end')
                    record['ra_guard_probes']={'individual_port_attach':attach,'legacy_port_command':legacy}
                if mode:
                    rogue=peers.probe(f)
                    legitimate=peers.probe(ra(ROUTER,'fe80::1','2001:db8:beef::'),source=2)
                    record['ra_guard']={'status':'PASS' if not rogue and legitimate else 'FAIL_DATAPLANE','mode':mode,'rogue_forwarded':rogue,'legitimate_forwarded':legitimate,'show_policy':c.command('show ipv6 nd raguard policy')}
                else:
                    record['ra_guard']={'status':'UNSUPPORTED_PORT_CLI','global_policy_creation':True,'individual_attach_rejected':True,'legacy_port_command_rejected':True}
            print(json.dumps({'feature':'ra_guard','result':record['ra_guard']},ensure_ascii=True),flush=True)
            if record['ra_guard']['status'].startswith('UNSUPPORTED'):
                # A separately labelled candidate fallback, never a claim of RA Guard.
                ns_frame=nd_solicitation()
                ns_baseline=peers.probe(ns_frame)
                c.commands(['configure terminal','ipv6 access-list M4-RA-FILTER','deny icmp any any router-advertisement','permit ipv6 any any','exit','interface GigabitEthernet0/0'])
                acl_attach=c.command('ipv6 traffic-filter M4-RA-FILTER in')
                acl_supported=not any(x in acl_attach for x in ['% Invalid input','% Incomplete command'])
                c.command('end')
                if acl_supported:
                    rejected=not peers.probe(f)
                    legitimate=peers.probe(ra(ROUTER,'fe80::1','2001:db8:beef::'),source=2)
                    ns_passed=peers.probe(ns_frame)
                    record['ipv6_ra_acl_fallback']={'status':'PASS_CANARY_ONLY' if rejected and legitimate and ns_baseline and ns_passed else 'FAIL_DATAPLANE','rogue_ra_blocked':rejected,'legitimate_ra_forwarded':legitimate,'ns_baseline_forwarded':ns_baseline,'ns_forwarded':ns_passed,'campus_rollout':'REQUIRES_OWNER_REVIEW'}
                else:
                    record['ipv6_ra_acl_fallback']={'status':'UNSUPPORTED_PORT_CLI','probe':acl_attach}
                print(json.dumps({'feature':'ipv6_ra_acl_fallback','result':record['ipv6_ra_acl_fallback']},ensure_ascii=True),flush=True)
            record['dhcpv6_probe']=c.commands(['configure terminal'])+c.command('ipv6 dhcp guard policy M4-PROBE')
            if '% Invalid input' not in record['dhcpv6_probe']:c.command('exit');c.command('no ipv6 dhcp guard policy M4-PROBE')
            c.command('end')
        # On restore port-security is already active: use its allowed source MAC
        # for the rogue server, so a drop tests snooping rather than MAC filtering.
        offer=dhcp(2,RECEIVER,CLIENT if recovered else ROGUE,0x18440066,True)
        if not recovered:
            record['checks']['rogue_offer_baseline_forwarded']=peers.probe(offer)
            assert record['checks']['rogue_offer_baseline_forwarded'],'No baseline rogue-offer delivery'
            c.commands(['configure terminal','ip dhcp snooping vlan 10','no ip dhcp snooping information option','ip dhcp snooping','interface GigabitEthernet0/2','ip dhcp snooping trust','ip arp inspection trust','exit','end'])
        # Establish a pending request on the actual receiving port. Unsolicited
        # server replies are not a valid positive control for DHCP snooping.
        peers.probe(dhcp(1,RECEIVER,RECEIVER,0x18440066),source=1,receiver=2,timeout=.5)
        record['checks']['rogue_offer_blocked']=not peers.probe(offer)
        peers.probe(dhcp(1,RECEIVER,RECEIVER,0x18440067),source=1,receiver=2,timeout=.5)
        record['checks']['trusted_offer_forwarded']=peers.probe(dhcp(2,RECEIVER,ROUTER,0x18440067,True),source=2,timeout=5)
        # A fresh DORA exchange is required after restoration: bindings are dynamic.
        for kind,src,mac,smac in [(1,0,CLIENT,CLIENT),(2,2,CLIENT,ROUTER),(3,0,CLIENT,CLIENT),(5,2,CLIENT,ROUTER)]:
            peers.probe(dhcp(kind,mac,smac,server=src==2),source=src,receiver=1,timeout=.7)
        binding=c.command('show ip dhcp snooping binding')
        record['binding']=binding
        record['checks']['dhcp_binding_learned']='192.0.2.10' in binding and any(x in binding for x in ['Gi0/0','GigabitEthernet0/0'])
        if not recovered:
            record['checks']['spoof_arp_baseline_forwarded']=peers.probe(arp(CLIENT,'192.0.2.66'))
            c.commands(['configure terminal','ip arp inspection vlan 10','end'])
        record['checks']['valid_dhcp_arp_forwarded']=peers.probe(arp(CLIENT,'192.0.2.10'))
        record['checks']['spoof_arp_blocked']=not peers.probe(arp(CLIENT,'192.0.2.66'))
        if not recovered:
            c.commands(['configure terminal','arp access-list M4-STATIC','permit ip host 192.0.2.20 mac host 0200.0000.0010','exit','ip arp inspection filter M4-STATIC vlan 10','end'])
        record['checks']['static_arp_exception_forwarded']=peers.probe(arp(CLIENT,'192.0.2.20'))
        record['checks']['dhcp_arp_still_forwarded']=peers.probe(arp(CLIENT,'192.0.2.10'))
        allowed=eth(CLIENT,0x88b5,b'M4-PORT-ALLOWED-20261218')
        other=eth(ROGUE,0x88b5,b'M4-PORT-DENIED-20261218')
        if not recovered:
            record['checks']['other_mac_baseline_forwarded']=peers.probe(other)
            c.commands(['configure terminal','interface GigabitEthernet0/0','switchport port-security maximum 1','switchport port-security mac-address 0200.0000.0010','switchport port-security violation restrict','switchport port-security','exit','end'])
        record['checks']['allowed_mac_forwarded']=peers.probe(allowed)
        record['checks']['other_mac_blocked']=not peers.probe(other)
        record['dai_statistics']=c.command('show ip arp inspection statistics vlan 10')
        record['port_security']=c.command('show port-security interface GigabitEthernet0/0')
        if recovered:
            record['restored_ra_policy_present']='ipv6 nd raguard attach-policy' in c.command('show running-config',timeout=150)
        else:
            c.command('write memory',timeout=40)
            (WORK/'original-running-private.cfg').write_text(c.command('show running-config',timeout=150))
        record['status']='PASS' if all(record['checks'].values()) else 'FAIL'
        if guard:raise RuntimeError('CAP-RAM guard stopped only the canary')
    finally:
        stop_monitor.set();t.join(timeout=5)
        if c:c.close()
        if peers:peers.close()
        for n in api('GET',f'/projects/{pid}/nodes'):
            if n['status']=='started':api('POST',f"/projects/{pid}/nodes/{n['node_id']}/stop")
        api('POST',f'/projects/{pid}/close')
        record['finished_at_utc']=utc();record['after']=resources()
        if guard:record['resource_guard']=guard


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','test','recover'])
    args=parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    if args.action=='prepare':prepare();return
    record=json.loads(PUBLIC.read_text()) if PUBLIC.exists() else {'scope':'One isolated IOSvL2 switch, loopback UDP peers; not campus-wide rollout or peer/Mac acceptance','created_at_utc':utc()}
    key='recovered' if args.action=='recover' else 'original'
    item={};record[key]=item
    try:
        if args.action=='recover':
            p,ns=topology(PROJECT)
            assert all(n['status']!='started' for n in ns if n['node_type']=='qemu'),'Stop original VM before export'
            # Cloud nodes can report started whenever the project is open.
            api('POST',f"/projects/{p['project_id']}/close")
            blob=api('GET',f"/projects/{p['project_id']}/export?include_images=no&include_snapshots=no",raw=True)
            archive=WORK/'l2-canary-private.gns3project';archive.write_bytes(blob);archive.chmod(0o600)
            item['archive']={'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'images_included':False}
            api('POST',f"/projects/{p['project_id']}/close")
            existing=next((x for x in api('GET','/projects') if x['name']==RESTORED),None)
            if existing is None:
                new=api('POST',f'/projects/{uuid.uuid4()}/import',blob,binary=True)
                api('PUT',f"/projects/{new['project_id']}",{'name':RESTORED,'auto_open':False,'auto_start':False,'auto_close':False})
            run_checks(RESTORED,item,True)
        else:run_checks(PROJECT,item)
    except BaseException as e:
        item['status']='BLOCKED' if 'CAP-RAM' in str(e) else 'ERROR'
        item['error']=str(e)
        raise
    finally:
        PUBLIC.parent.mkdir(parents=True,exist_ok=True)
        PUBLIC.write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps({'action':args.action,'status':item.get('status'),'error':item.get('error'),'checks':item.get('checks'),'ra_guard':item.get('ra_guard')},ensure_ascii=True),flush=True)
    if item.get('status')!='PASS':raise SystemExit(2)


if __name__=='__main__':main()
