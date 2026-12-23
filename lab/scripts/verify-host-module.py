"""Boot and measure one prepared module; Linux package test, optional base ZTP setup."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import argparse,json,os,re,socket,subprocess,sys,threading,time
from datetime import datetime,timezone
from pathlib import Path
from prepare_lan_lab import api
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'lab/runtime/host-prep-2026-12-10'
OUT=ROOT/'tests/evidence/host'
PROMPT=r'(?:^|[\r\n])(?:(?:Router|Switch|localhost|veos|LAB-[\w-]+|TVI-[\w-]+)(?:\([^\r\n]*\))?[>#]|labadmin@[^ \r\n]+:[^\r\n]*\$)\s*$'
def clean(data):return re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',data.decode(errors='replace'))
class Console:
 def __init__(self,port,name):
  self.name=name;self.data=bytearray();self.lastsave=0;self.stream=socket.create_connection((f'{GNS3_HOST}',port),timeout=5);self.stream.settimeout(.4)
 def send(self,s):self.stream.sendall(s.encode()+b'\r')
 def receive(self):
  try:
   data=self.stream.recv(65536)
   if not data:raise RuntimeError('Console disconnected: '+self.name)
   for verb,opt in re.findall(b'\xff([\xfb-\xfe])(.)',data,flags=re.S):self.stream.sendall(bytes([255,254 if verb==251 else 252,opt[0]]))
   data=re.sub(b'\xff[\xfb-\xfe].',b'',data,flags=re.S);self.data.extend(data)
   if time.monotonic()-self.lastsave>5:(WORK/(self.name+'-console.log')).write_bytes(self.data);self.lastsave=time.monotonic()
   return data.decode(errors='replace')
  except socket.timeout:return ''
 def wait_prompt(self,kind,timeout=480):
  deadline=time.monotonic()+timeout;handled=set();last_progress=0;last_return=0
  while time.monotonic()<deadline:
   self.receive();tail=clean(self.data[-8000:]);low=tail.lower()
   if re.search(PROMPT,tail):return
   if kind=='iosv':
    for marker,response in [('initial configuration dialog? [yes/no]','no'),('terminate autoinstall?','yes'),('press return to get started','')]:
     if marker in low and marker not in handled:self.send(response);handled.add(marker)
   if time.monotonic()-last_return>8:self.send('');last_return=time.monotonic()
   if time.monotonic()-last_progress>25:
    print(json.dumps({'node':self.name,'state':'BOOTING','tail':tail.strip().splitlines()[-1:]},ensure_ascii=True),flush=True);last_progress=time.monotonic()
  raise RuntimeError('Prompt timeout: '+self.name)
 def command(self,value,timeout=30):
  for _ in range(4):
   if not self.receive():break
  start=len(self.data);self.send(value);deadline=time.monotonic()+timeout;progress=time.monotonic()
  while time.monotonic()<deadline:
   self.receive();tail=clean(self.data[start:])
   if value in tail and re.search(PROMPT,tail):return tail
   if time.monotonic()-progress>25:print(json.dumps({'node':self.name,'state':'COMMAND_RUNNING','command':value,'tail':tail.strip().splitlines()[-1:]},ensure_ascii=True),flush=True);progress=time.monotonic()
  raise RuntimeError('Command timeout: '+value)
 def login(self,kind,timeout=480):
  end=time.monotonic()+timeout;last=0;progress=0;sent=False;password_sent=False;handled=False
  while time.monotonic()<end:
   self.receive();tail=clean(self.data[-6000:])
   if re.search(PROMPT,tail):return
   if re.search(r'login:\s*$',tail) and not sent:self.send('admin' if kind=='eos' else 'labadmin');sent=True;last=time.monotonic()
   if kind=='linux' and re.search(r'Password:\s*$',tail) and not password_sent:
    creds=json.loads((WORK/'linux-access-private.json').read_text())[self.name];self.send(creds['password']);password_sent=True
   if time.monotonic()-last>10 and not sent:self.send('');last=time.monotonic()
   if time.monotonic()-progress>25:
    print(json.dumps({'node':self.name,'state':'BOOTING','tail':tail.strip().splitlines()[-1:]},ensure_ascii=True),flush=True);progress=time.monotonic()
  raise RuntimeError('Login timeout: '+self.name)
 def close(self):
  self.stream.close();(WORK/(self.name+'-console.log')).write_bytes(self.data)

def resources():
 mem={l.split(':')[0]:int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines()}
 cgroup=Path('/sys/fs/cgroup/system.slice/tvi-gns3.service')
 stat={l.split()[0]:int(l.split()[1]) for l in (cgroup/'memory.stat').read_text().splitlines()}
 result={'at_utc':datetime.now(timezone.utc).isoformat(),'service_bytes':int((cgroup/'memory.current').read_text()),'service_anon_bytes':stat['anon'],'service_file_cache_bytes':stat['file'],'wsl_available_kib':mem['MemAvailable'],'swap_used_kib':mem['SwapTotal']-mem['SwapFree'],'qemu':[]}
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   cmd=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode()
   if '/usr/bin/qemu-system-x86_64' not in cmd or not cmd.startswith('/usr/bin/qemu'):continue
   rss=next(int(l.split()[1]) for l in (p/'status').read_text().splitlines() if l.startswith('VmRSS:'))
   fds=[os.readlink(fd) for fd in (p/'fd').iterdir()]
   result['qemu'].append({'pid':int(p.name),'rss_kib':rss,'kvm':any('kvm-vm' in f for f in fds)})
  except (OSError,StopIteration):pass
 return result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('module',choices=['OSPF','WAN','services','DC-2leaf']);parser.add_argument('--keep-running',action='store_true');parser.add_argument('--reclaim-file-cache',action='store_true');parser.add_argument('--initialize-ztp',action='store_true',help='First boot only: cancel EOS ZeroTouch and allow its reboot');parser.add_argument('--node');args=parser.parse_args()
 assert not args.node or args.module=='DC-2leaf','Single-node selection is for DC only'
 name='M4-'+args.module+'-ready';p=next(p for p in api('GET','/projects') if p['name']==name);pid=p['project_id']
 # Never stop someone else's project, or add another heavy module alongside it.
 for other in api('GET','/projects'):
  if other['status']!='opened' or other['project_id']==pid:continue
  active=[n['name'] for n in api('GET',f"/projects/{other['project_id']}/nodes") if n['status']=='started']
  assert not active,'Another project is active: '+other['name']+' '+str(active)
 if p['status']=='closed':api('POST',f'/projects/{pid}/open')
 nodes=api('GET',f'/projects/{pid}/nodes')
 if args.node:
  assert any(n['name']==args.node for n in nodes),'Unknown node';nodes=[n for n in nodes if n['name']==args.node]
 record={'project':name,'project_id':pid,'started_at_utc':datetime.now(timezone.utc).isoformat(),'scope':'Host boot, Linux package test, optional first-boot ZTP setup; no protocol/service acceptance','result':'IN_PROGRESS','cache_reclaim_enabled':args.reclaim_file_cache,'nodes':[],'resources':[]};done=threading.Event()
 def monitor():
  while not done.is_set():
   try:
    sample=resources();record['resources'].append(sample)
    if args.reclaim_file_cache and sample['service_file_cache_bytes']>512*1024**2:
     amount=min(512*1024**2,sample['service_file_cache_bytes']-256*1024**2)
     try:Path('/sys/fs/cgroup/system.slice/tvi-gns3.service/memory.reclaim').write_text(str(amount)+' swappiness=0');sample['file_cache_reclaim_requested_bytes']=amount
     except OSError as e:sample['file_cache_reclaim_note']=str(e)
   except Exception as e:record.setdefault('monitor_errors',[]).append(str(e))
   done.wait(1 if args.reclaim_file_cache else 5)
 thread=threading.Thread(target=monitor,daemon=True);thread.start()
 try:
  if args.module!='DC-2leaf':
   for n in nodes:
    if n['status']!='started':api('POST',f"/projects/{pid}/nodes/{n['node_id']}/start")
   nodes=api('GET',f'/projects/{pid}/nodes')
  for n in nodes:
   if n['status']!='started':api('POST',f"/projects/{pid}/nodes/{n['node_id']}/start")
   if n['node_type']=='vpcs':record['nodes'].append({'name':n['name'],'console':n['console'],'result':'STARTED_VPCS'});continue
   kind='linux' if args.module=='services' else 'eos' if args.module=='DC-2leaf' else 'iosv';c=Console(n['console'],n['name'])
   item={'name':n['name'],'console':n['console'],'console_endpoint':f"{GNS3_HOST}:{n['console']}",'kind':kind}
   record['nodes'].append(item)
   try:
    if kind=='iosv':
     c.wait_prompt(kind);c.command('enable');c.command('terminal length 0');item['show_version']=c.command('show version');item['show_ip_interface_brief']=c.command('show ip interface brief');assert '15.9(3)M6' in item['show_version'];ports=set(re.findall(r'GigabitEthernet(\d+/\d+)',item['show_ip_interface_brief']));assert len(ports)==6 and '0/5' in ports;item['interfaces']=sorted(ports)
    elif kind=='linux':
     c.login(kind);c.command('stty cols 400');item['cloud_init']=c.command('sudo cloud-init status --wait',timeout=420);item['system']=c.command('hostname; id; cat /etc/os-release; ip -br address');item['packages']=c.command('cat /var/log/tvi-host-prep-ready; dpkg-query -W dnsutils isc-dhcp-client curl openssh-server; dig -v; dhclient --version 2>&1');assert 'TVI_BASE_READY' in item['packages'] and '9.' in item['packages'];c.command('mountpoint -q /mnt/tvi-media || sudo mount -o ro /dev/sr0 /mnt/tvi-media');item['package_install_test']=c.command('sudo apt-get -o Dir::Etc::sourcelist=/etc/apt/tvi-offline.list -o Dir::Etc::sourceparts=- install -y --no-install-recommends jq && jq --version',timeout=240);assert 'jq-1.' in item['package_install_test']
    else:
     c.login(kind);c.command('enable');c.command('terminal length 0');item['show_version_before']=c.command('show version');item['ztp_state']=c.command('show zerotouch')
     if args.initialize_ztp and 'disabled' not in item['ztp_state'].lower():
      c.send('zerotouch cancel');time.sleep(2)
      for _ in range(6):c.receive()
      item['ztp_cancel_response']=c.data[-2500:].decode(errors='replace');c.data.clear();c.login(kind,timeout=480);c.command('enable');c.command('terminal length 0')
     item['show_version']=c.command('show version');item['show_interfaces']=c.command('show interfaces status');assert '4.29.2F' in item['show_version'];assert 'Et5' in item['show_interfaces'] or 'Ethernet5' in item['show_interfaces']
    item['result']='PASS_BOOT_AND_CONSOLE';print(json.dumps({'node':n['name'],'result':item['result'],'console':n['console']}),flush=True)
   finally:c.close()
  time.sleep(12);record['result']='PASS_SINGLE_NODE_HOST_READINESS' if args.node else 'PASS_HOST_READINESS'
 except BaseException as e:
  record['result']='FAILED';record['error']=str(e);raise
 finally:
  done.set();thread.join(timeout=8);record['finished_at_utc']=datetime.now(timezone.utc).isoformat()
  if record['resources']:
   record['peak_service_mib']=round(max(s['service_bytes'] for s in record['resources'])/1024**2,1);record['last_sample']=record['resources'][-1]
  stem=args.node.lower() if args.node else args.module.lower()
  (OUT/(stem+'-host-readiness-2026-12-10.json')).write_text(json.dumps(record,indent=2)+'\n')
  if not args.keep_running or not record.get('result','').startswith('PASS_'):
   for n in api('GET',f'/projects/{pid}/nodes'):
    if n['status']=='started':api('POST',f"/projects/{pid}/nodes/{n['node_id']}/stop")
   api('POST',f'/projects/{pid}/close')
 print(json.dumps({'project':name,'result':record['result'],'peak_service_mib':record.get('peak_service_mib'),'left_running':args.keep_running}),flush=True)
if __name__=='__main__':main()
