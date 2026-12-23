"""Prepare isolated host-readiness modules. Run as WSL root; no routing policy applied."""
import argparse,hashlib,json,os,secrets,shutil,subprocess
from datetime import datetime,timezone
from pathlib import Path
from prepare_lan_lab import api,project,node
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'lab/runtime/host-prep-2026-12-10'
ASSETS=WORK/'assets'
IMAGES=Path('/var/lib/tvi-gns3/images/QEMU')
EVIDENCE=ROOT/'tests/evidence/host'

def install(source,name,expected_sha=None):
 digest=hashlib.file_digest(source.open('rb'),'sha256').hexdigest()
 if expected_sha:assert digest==expected_sha,'Source digest differs: '+name
 info=None
 if source.suffix!='.iso':
  info=json.loads(subprocess.check_output(['qemu-img','info','--output=json',str(source)]))
  assert info['format']=='qcow2' and not info.get('backing-filename'),'Unexpected backing disk'
 target=IMAGES/name
 if target.exists():assert hashlib.file_digest(target.open('rb'),'sha256').hexdigest()==digest,'Preserve existing differing image'
 else:shutil.copyfile(source,target)
 shutil.chown(target,user='tvi-gns3',group='tvi-gns3');target.chmod(0o440)
 return {'filename':name,'sha256':digest,'bytes':target.stat().st_size,'qemu_img_info':info}

def template(name,properties,category,symbol):
 existing=next((t for t in api('GET','/templates') if t['name']==name),None)
 if existing:return existing
 return api('POST','/templates',{'name':name,'template_type':'qemu','compute_id':'local','category':category,'symbol':symbol,'default_name_format':'LAB-{0}',**properties})

def from_template(pid,t,name,x,y):
 existing=next((n for n in api('GET',f'/projects/{pid}/nodes') if n['name']==name),None)
 return existing or api('POST',f"/projects/{pid}/templates/{t['template_id']}",{'name':name,'x':x,'y':y})

def link(pid,a,aport,b,bport):
 endpoints=[{'node_id':a['node_id'],'adapter_number':aport,'port_number':0},{'node_id':b['node_id'],'adapter_number':bport,'port_number':0}]
 for old in api('GET',f'/projects/{pid}/links'):
  if {(n['node_id'],n['adapter_number'],n['port_number']) for n in old['nodes']}=={(n['node_id'],n['adapter_number'],n['port_number']) for n in endpoints}:return
 api('POST',f'/projects/{pid}/links',{'nodes':endpoints})

def seed(name,kind):
 private=WORK/'linux-access-private.json'
 access=json.loads(private.read_text()) if private.exists() else {}
 if name not in access:
  password=secrets.token_urlsafe(18)
  hashed=subprocess.check_output(['openssl','passwd','-6','-stdin'],input=password.encode()).decode().strip()
  access[name]={'username':'labadmin','password':password,'hash':hashed}
  private.write_text(json.dumps(access,indent=2));private.chmod(0o600)
 creds=access[name];seed_dir=WORK/('seed-'+name);seed_dir.mkdir(exist_ok=True)
 labmac='52:54:00:12:'+('34' if kind=='server' else '35')+':00'
 data=f'''#cloud-config
hostname: {name.lower()}
manage_etc_hosts: true
users:
  - name: labadmin
    groups: [sudo]
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    lock_passwd: false
    passwd: {creds['hash']}
ssh_pwauth: true
disable_root: true
package_update: false
write_files:
  - path: /etc/apt/tvi-offline.list
    content: "deb [trusted=yes] file:/mnt/tvi-media/offline-repo ./\\n"
runcmd:
  - [mkdir, -p, /mnt/tvi-media]
  - [mount, -o, ro, /dev/sr0, /mnt/tvi-media]
  - [apt-get, -o, Dir::Etc::sourcelist=/etc/apt/tvi-offline.list, -o, Dir::Etc::sourceparts=-, update]
  - [env, DEBIAN_FRONTEND=noninteractive, apt-get, -o, Dir::Etc::sourcelist=/etc/apt/tvi-offline.list, -o, Dir::Etc::sourceparts=-, install, -y, dnsutils, isc-dhcp-client, curl, openssh-server]
  - [sh, -c, "dpkg-query -W dnsutils isc-dhcp-client curl openssh-server > /var/log/tvi-host-prep-packages.txt"]
  - [sh, -c, "echo TVI_BASE_READY > /var/log/tvi-host-prep-ready"]
'''
 (seed_dir/'user-data').write_text(data);(seed_dir/'user-data').chmod(0o600)
 (seed_dir/'meta-data').write_text(f'instance-id: tvi-{name}-20261210\nlocal-hostname: {name.lower()}\n')
 # Leave the simulated NIC unaddressed for the configuration owner.
 network=f'''version: 2
ethernets:
  lab0:
    match:
      macaddress: "{labmac}"
    set-name: lab0
    dhcp4: false
    dhcp6: false
    optional: true
'''
 (seed_dir/'network-config').write_text(network)
 seed_name=name+'-offline-seed.iso'
 if (IMAGES/seed_name).exists():return labmac
 iso=WORK/seed_name
 assert (WORK/'offline-repo/Packages').exists(),'Download offline package repository first'
 subprocess.run(['genisoimage','-quiet','-output',str(iso),'-volid','cidata','-joliet','-rock','-graft-points','user-data='+str(seed_dir/'user-data'),'meta-data='+str(seed_dir/'meta-data'),'network-config='+str(seed_dir/'network-config'),'offline-repo='+str(WORK/'offline-repo')],check=True)
 install(iso,seed_name)
 return labmac

def prepare_services(linux):
 pid=project('M4-services-ready');nodes=[]
 for name,kind,x in [('TVI-HQ-SRV01','server',-160),('LAB-DHCP-DNS-CLIENT','client',160)]:
  labmac=seed(name,kind);n=from_template(pid,linux,name,x,0)
  assert n['status']=='stopped','Do not modify running Linux node'
  api('PUT',f"/projects/{pid}/nodes/{n['node_id']}",{'properties':{'adapters':1,'mac_address':labmac,'cdrom_image':name+'-offline-seed.iso','options':''}})
  nodes.append(n)
 link(pid,nodes[0],0,nodes[1],0)
 return pid

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--linux-only',action='store_true');args=parser.parse_args()
 images=[]
 ios=ASSETS/'virtioa.qcow2'; reg=json.loads((ROOT/'lab/gns3/templates/cisco-iosv.gns3a').read_text())
 match=next(i for i in reg['images'] if i['md5sum']==hashlib.file_digest(ios.open('rb'),'md5').hexdigest() and i['filesize']==ios.stat().st_size)
 images.append(install(ios,match['filename']))
 ubuntu=json.loads((ASSETS/'ubuntu-result.json').read_text());assert ubuntu['status']=='SHA256_MATCH'
 images.append(install(ASSETS/'noble-server-cloudimg-amd64.qcow2','ubuntu-noble-20261017.qcow2',ubuntu['sha256']))
 veos=json.loads((ASSETS/'veos-result.json').read_text());assert veos['status']=='DOWNLOADED'
 for source,name in [('hda.qcow2','veos-4.29.2F-community.qcow2'),('cdrom.iso','Aboot-veos-community.iso')]:
  expected=next(i['sha256'] for i in veos['members'] if Path(i['path'].replace('\\','/')).name==source)
  images.append(install(ASSETS/source,name,expected))
 common={'qemu_path':'/usr/bin/qemu-system-x86_64','platform':'x86_64','linked_clone':True,'boot_priority':'c','console_type':'telnet'}
 router=template('Cisco IOSv 15.9(3)M6 - 6 ports - 768 MiB',{**common,'ram':768,'cpus':1,'adapters':6,'adapter_type':'e1000','hda_disk_image':match['filename'],'hda_disk_interface':'virtio','options':'','port_name_format':'Gi0/{0}'},'router',':/symbols/router.svg')
 linux=template('Ubuntu 24.04 LTS - console - 1 GiB',{**common,'ram':1024,'cpus':1,'adapters':1,'adapter_type':'virtio-net-pci','hda_disk_image':'ubuntu-noble-20261017.qcow2','hda_disk_interface':'virtio','options':''},'guest',':/symbols/computer.svg')
 if args.linux_only:
  print(json.dumps({'result':'LINUX_OFFLINE_PREPARED','project_id':prepare_services(linux)}));return
 eos=template('Arista vEOS 4.29.2F - 6 ports - 2 GiB',{**common,'ram':2048,'cpus':2,'adapters':6,'adapter_type':'e1000','hda_disk_image':'veos-4.29.2F-community.qcow2','hda_disk_interface':'ide','cdrom_image':'Aboot-veos-community.iso','boot_priority':'d','options':'-cpu host','port_name_format':'Ethernet{0}','custom_adapters':[{'adapter_number':i,'port_name':'Management1' if i==0 else f'Ethernet{i}'} for i in range(6)]},'switch',':/symbols/multilayer_switch.svg')
 results=[]
 pid=project('M4-OSPF-ready');r1=from_template(pid,router,'LAB-OSPF-R01',-160,0);r2=from_template(pid,router,'LAB-OSPF-R02',160,0);link(pid,r1,0,r2,0);results.append(pid)
 pid=project('M4-WAN-ready');isp=from_template(pid,router,'TVI-ISPA-R01',0,-160);hq=from_template(pid,router,'TVI-HQ-EDGE01',-160,100);hn=from_template(pid,router,'TVI-HN-EDGE01',160,100);link(pid,isp,0,hq,0);link(pid,isp,1,hn,0);results.append(pid)
 results.append(prepare_services(linux))
 pid=project('M4-DC-2leaf-ready');l1=from_template(pid,eos,'TVI-HQ-LEAF01',-160,-100);l2=from_template(pid,eos,'TVI-HQ-LEAF02',160,-100)
 h1=node(pid,'TVI-HQ-DCHOST01','vpcs',{},-160,130);h2=node(pid,'TVI-HQ-DCHOST02','vpcs',{},160,130)
 link(pid,l1,1,l2,1);link(pid,l1,4,h1,0);link(pid,l2,4,h2,0);results.append(pid)
 # Keep new module consoles away from the campus ports 5000..5051.
 ports={'LAB-OSPF-R01':5060,'LAB-OSPF-R02':5062,'TVI-ISPA-R01':5064,'TVI-HQ-EDGE01':5066,'TVI-HN-EDGE01':5068,'TVI-HQ-SRV01':5070,'LAB-DHCP-DNS-CLIENT':5072,'TVI-HQ-LEAF01':5074,'TVI-HQ-LEAF02':5076,'TVI-HQ-DCHOST01':5078,'TVI-HQ-DCHOST02':5080}
 for module_id in results:
  for n in api('GET',f'/projects/{module_id}/nodes'):
   assert n['status']=='stopped','Stop module before changing console assignments'
   if n['console']!=ports[n['name']]:api('PUT',f"/projects/{module_id}/nodes/{n['node_id']}",{'console':ports[n['name']]})
 record={'at_utc':datetime.now(timezone.utc).isoformat(),'scope':'Host preparation only; no routing/service/EVPN policies applied','images':images,'templates':[{'name':t['name'],'template_id':t['template_id']} for t in [router,linux,eos]],'projects':[]}
 for p in api('GET','/projects'):
  if p['project_id'] not in results:continue
  record['projects'].append({'name':p['name'],'project_id':p['project_id'],'nodes':[{k:n.get(k) for k in ['name','node_id','status','console','console_host','node_type']} for n in api('GET',f"/projects/{p['project_id']}/nodes")]})
 (EVIDENCE/'host-modules-prepared-2026-12-10.json').write_text(json.dumps(record,indent=2)+'\n')
 print(json.dumps(record,indent=2))
if __name__=='__main__':main()
