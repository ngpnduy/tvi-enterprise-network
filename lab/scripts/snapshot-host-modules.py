"""Write a public host snapshot without configuration passwords or raw device configs."""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import hashlib,json,subprocess,tarfile,urllib.error,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from prepare_lan_lab import api,token
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'tests/evidence/host';WORK=ROOT/'lab/runtime/host-prep-2026-12-10'
def main():
 projects=api('GET','/projects');templates=api('GET','/templates')
 tail=json.loads(subprocess.check_output(['tailscale','status','--json']));prefs=json.loads(subprocess.check_output(['tailscale','debug','prefs']))
 record={'at_utc':datetime.now(timezone.utc).isoformat(),'host_schedule':'24/7 confirmed by owner; AC sleep disabled; power, login and network required','gns3':api('GET','/version'),'tailscale':{'backend_state':tail['BackendState'],'ips':tail['Self']['TailscaleIPs'],'hostname':tail['Self']['HostName'],'health':tail.get('Health'),'advertised_routes':prefs.get('AdvertiseRoutes',[])},'templates':[{k:t.get(k) for k in ['name','template_id','template_type']} for t in templates],'projects':[]}
 for p in projects:
  item={k:p[k] for k in ['name','project_id','status','auto_start','auto_open']}
  if p['name'].startswith('M4-') and p['name'].endswith('-ready'):
   files=list((Path('/var/lib/tvi-gns3/projects')/p['project_id']).glob('*.gns3'));assert len(files)==1
   topology=json.loads(files[0].read_text())['topology'];item['nodes']=[{k:n.get(k) for k in ['name','node_id','node_type','console','console_type']} for n in topology['nodes']]
  record['projects'].append(item)
 url=f'http://{GNS3_HOST}:80/v2/version'
 try:urllib.request.urlopen(url,timeout=10);record['unauthenticated_api']='UNEXPECTED_ACCESS'
 except urllib.error.HTTPError as e:record['unauthenticated_api_status']=e.code
 request=urllib.request.Request(url,headers={'Authorization':'Basic '+token})
 with urllib.request.urlopen(request,timeout=10) as response:record['authenticated_tailnet_api_status']=response.status
 record['service_resources']=subprocess.check_output(['systemctl','show','tvi-gns3','-p','MemoryCurrent','-p','MemoryMax','-p','MemorySwapMax','-p','CPUQuotaPerSecUSec'],text=True)
 record['memory_events']=Path('/sys/fs/cgroup/system.slice/tvi-gns3.service/memory.events').read_text()
 record['management_addresses']=json.loads(subprocess.check_output(['ip','-j','address','show','dev','tvi-mgmt0']))
 backup=WORK/'gns3-projects-before-modules.tar.gz';expected=json.loads((WORK/'lab-backup.json').read_text());digest=hashlib.file_digest(backup.open('rb'),'sha256').hexdigest();assert digest==expected['sha256']
 with tarfile.open(backup) as archive:members=archive.getmembers()
 record['pre_module_backup']={'path_relative_to_repo':str(backup.relative_to(ROOT)),'sha256':digest,'members':len(members),'bytes':backup.stat().st_size,'validation':'HASH_AND_ARCHIVE_MEMBERS_PASS; private archive, no base images'}
 record['api_credentials_rotated']='2026-12-10; private file updated, no credentials in public handoff'
 (OUT/'host-modules-final-2026-12-10.json').write_text(json.dumps(record,indent=2)+'\n')
 print(json.dumps({'api_unauthenticated':record.get('unauthenticated_api_status'),'api_authenticated':record['authenticated_tailnet_api_status'],'tailscale':record['tailscale'],'projects':[{k:p[k] for k in ['name','status']} for p in record['projects']],'backup':record['pre_module_backup']['validation']},indent=2))
if __name__=='__main__':main()
