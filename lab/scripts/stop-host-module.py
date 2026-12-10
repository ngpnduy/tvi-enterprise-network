"""Stop only the isolated host-preparation project explicitly named on the CLI."""
import argparse
from prepare_member2_lab import api
parser=argparse.ArgumentParser();parser.add_argument('module',choices=['OSPF','WAN','services','DC-2leaf']);args=parser.parse_args()
name='M4-'+args.module+'-ready'
p=next(p for p in api('GET','/projects') if p['name']==name)
if p['status']=='opened':
 for n in api('GET',f"/projects/{p['project_id']}/nodes"):
  if n['status']=='started':api('POST',f"/projects/{p['project_id']}/nodes/{n['node_id']}/stop")
 api('POST',f"/projects/{p['project_id']}/close")
print('Stopped '+name+'; other projects untouched')
