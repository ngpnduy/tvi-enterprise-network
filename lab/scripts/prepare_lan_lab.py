"""Run as WSL root. Prepare available nodes; never fake missing Cisco nodes."""
import base64
import configparser
import json
import urllib.error
import urllib.request
from pathlib import Path

config=configparser.RawConfigParser()
config.read('/etc/tvi-gns3/server.conf')
token=base64.b64encode((config['Server']['user']+':'+config['Server']['password']).encode()).decode()

def api(method,path,data=None,binary=False,raw=False):
    body=data if binary else json.dumps(data).encode() if data is not None else None
    headers={'Authorization':'Basic '+token}
    if body is not None: headers['Content-Type']='application/octet-stream' if binary else 'application/json'
    request=urllib.request.Request('http://127.0.0.1:80/v2'+path,data=body,headers=headers,method=method)
    try:
        with urllib.request.urlopen(request,timeout=30) as response:
            payload=response.read()
            return payload if raw else json.loads(payload) if payload else None
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'{method} {path}: {exc.code} '+exc.read().decode()) from None

def project(name):
    item=next((p for p in api('GET','/projects') if p['name']==name),None)
    if item is None: item=api('POST','/projects',{'name':name,'auto_start':False,'auto_open':False,'auto_close':False})
    if item['status']=='closed': api('POST',f"/projects/{item['project_id']}/open")
    return item['project_id']

def node(project_id,name,node_type,properties,x,y,**extra):
    nodes=api('GET',f'/projects/{project_id}/nodes')
    existing=next((n for n in nodes if n['name']==name),None)
    if existing: return existing
    return api('POST',f'/projects/{project_id}/nodes',{'name':name,'node_type':node_type,'compute_id':'local','properties':properties,'x':x,'y':y,**extra})

def prepare():
    pid=project('N2-dev')
    pcs=[node(pid,name,'vpcs',{},x,150) for name,x in [('PC1',-170),('PC2',170)]]
    cloud=node(pid,'MGMT-CLOUD','cloud',{'ports_mapping':[{'name':'tvi-mgmt0','port_number':0,'type':'ethernet','interface':'tvi-mgmt0'}]},-350,0)
    all_nodes=api('GET',f'/projects/{pid}/nodes')
    missing=[name for name in ['LAB-DIST01','LAB-DIST02','LAB-ACC01'] if not any(n['name']==name for n in all_nodes)]
    existing=api('GET',f'/projects/{pid}/drawings')
    marker='IOSvL2 IMAGE REQUIRED'
    if missing and not any(marker in d.get('svg','') for d in existing):
        text='IOSvL2 IMAGE REQUIRED: LAB-DIST01 / LAB-DIST02 / LAB-ACC01 pending. 16 e1000; Gi2/0 to MGMT-CLOUD after image boot. AUTO01 .20 reserved, unassigned.'
        api('POST',f'/projects/{pid}/drawings',{'x':-390,'y':-140,'rotation':0,'svg':f'<svg xmlns="http://www.w3.org/2000/svg" width="950" height="55"><text x="0" y="20" font-size="12" fill="#c0392b">{text}</text></svg>'})
    # A different project holds the non-Cisco host test.
    smoke=project('M4-WSL-KVM-canary')
    qemu=node(smoke,'KVM-SMOKE-NOT-IOSVL2','qemu',{'qemu_path':'/usr/bin/qemu-system-x86_64','platform':'x86_64','ram':768,'cpus':1,'adapters':16,'adapter_type':'e1000','hda_disk_image':'tvi-kvm-smoke.img','hda_disk_interface':'ide','linked_clone':True,'boot_priority':'c','options':''},0,0,console_type='telnet')
    summary={'project':'N2-dev','project_id':pid,'available_nodes':[{k:n.get(k) for k in ['name','node_id','console','console_host','status','node_type']} for n in all_nodes],'missing_nodes':missing,'blocker':'IOSvL2 nodes pending' if missing else None,'management_bridge':'tvi-mgmt0, no lab IP assigned; no routes advertised','smoke_project_id':smoke,'smoke_node_id':qemu['node_id']}
    print(json.dumps(summary,indent=2))

if __name__=='__main__': prepare()
