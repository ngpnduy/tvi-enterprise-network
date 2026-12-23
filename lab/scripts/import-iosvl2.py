"""Run as WSL root after downloading a registry-matching image. No IOS config applied."""
import hashlib
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from prepare_lan_lab import api, project

REPO=Path(__file__).resolve().parents[2]
NAME='vios_l2-adventerprisek9-m.ssa.high_iron_20200929.qcow2'
SOURCE=REPO/'lab/runtime/image-acquisition'/NAME
DEST=Path('/var/lib/tvi-gns3/images/QEMU')/NAME

def main():
    registry=json.loads((REPO/'lab/gns3/templates/cisco-iosvl2.gns3a').read_text())
    expected=next(i for i in registry['images'] if i['filename']==NAME)
    data=SOURCE.read_bytes()
    assert len(data)==expected['filesize'] and hashlib.md5(data).hexdigest()==expected['md5sum'],'Image integrity mismatch'
    disk=json.loads(subprocess.check_output(['qemu-img','info','--output=json',str(SOURCE)]))
    assert disk['format']=='qcow2' and not disk.get('backing-filename'),'Unexpected disk format or external backing file'
    if DEST.exists():
        assert hashlib.sha256(DEST.read_bytes()).digest()==hashlib.sha256(data).digest(),'Existing base image differs; preserve it'
    else: shutil.copyfile(SOURCE,DEST)
    shutil.chown(DEST,user='tvi-gns3',group='tvi-gns3')
    DEST.chmod(0o440)
    pid=project('N2-dev')
    nodes=api('GET',f'/projects/{pid}/nodes')
    allowed={'PC1','PC2','MGMT-CLOUD','LAB-DIST01','LAB-DIST02','LAB-ACC01'}
    assert all(n['name'] in allowed for n in nodes),'Unexpected nodes; inspect teammate changes first'
    template_name='Cisco IOSvL2 2020 - 16 ports - 1 GiB'
    template=next((t for t in api('GET','/templates') if t['name']==template_name),None)
    if template is None:
        previous=REPO/'tests/evidence/host/iosvl2-image-2026-12-04.json'
        identity={'template_id':json.loads(previous.read_text())['template_id']} if previous.exists() else {}
        template=api('POST','/templates',{
            **identity,
            'name':template_name,'template_type':'qemu','compute_id':'local','category':'switch',
            'symbol':':/symbols/multilayer_switch.svg','default_name_format':'LAB-SW{0}',
            'qemu_path':'/usr/bin/qemu-system-x86_64','platform':'x86_64','ram':1024,'cpus':1,
            'adapters':16,'adapter_type':'e1000','hda_disk_image':NAME,'hda_disk_interface':'virtio',
            'linked_clone':True,'boot_priority':'c','console_type':'telnet','options':'',
            'port_name_format':'Gi{1}/{0}','port_segment_size':4,
            'custom_adapters':[{'adapter_number':i,'port_name':f'Gi{i//4}/{i%4}'} for i in range(16)]})
    for name,x,y in [('LAB-DIST01',-180,-180),('LAB-DIST02',180,-180),('LAB-ACC01',0,0)]:
        if not any(n['name']==name for n in nodes):
            api('POST',f"/projects/{pid}/templates/{template['template_id']}",{'name':name,'x':x,'y':y})
    nodes=api('GET',f'/projects/{pid}/nodes')
    switches=[n for n in nodes if n['name'].startswith('LAB-')]
    for n in switches:
        assert n['properties']['adapters']==16 and n['properties']['hda_disk_image']==NAME
    for drawing in api('GET',f'/projects/{pid}/drawings'):
        if 'IOSvL2 IMAGE REQUIRED' in drawing.get('svg',''):
            api('PUT',f"/projects/{pid}/drawings/{drawing['drawing_id']}",{'svg':'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="60"><text x="0" y="20" font-size="12">IOSvL2 2020 imported. Switching links/config by Campus switching; AUTO01 .20 reserved, unassigned.</text></svg>'})
    record={'recorded_at_utc':datetime.now(timezone.utc).isoformat(),'version':expected['version'],
            'filename':NAME,'bytes':len(data),'md5':hashlib.md5(data).hexdigest(),'sha256':hashlib.sha256(data).hexdigest(),
            'source_repository':'https://github.com/hegdepavankumar/cisco-images-for-gns3-and-eve-ng',
            'source_type':'COMMUNITY_MIRROR; registry hash verifies file identity, not distribution license',
            'source_download':'https://drive.google.com/uc?export=download&id=1lgdL0muj12c0zr4p6ZAQXRq9OZh49sPc',
            'registry':'https://github.com/GNS3/gns3-registry/blob/master/appliances/cisco-iosvl2.gns3a',
            'qemu_img_info':disk,'installed_base_image':str(DEST),'base_image_mode':'0440',
            'template_id':template['template_id'],'template_name':template_name,'ram_mib_per_switch':1024,'cpus_per_switch':1,
            'adapter_type':'e1000','adapters_per_switch':16,'project_id':pid,
            'nodes':[{k:n.get(k) for k in ['name','node_id','status','console','console_host']} for n in switches],
            'boot_test':'NOT_RUN_BY_IMPORT','feature_tests':'NOT_RUN_MEMBER2'}
    (REPO/'tests/evidence/host/iosvl2-image-2026-12-04.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record,indent=2))

if __name__=='__main__':main()
