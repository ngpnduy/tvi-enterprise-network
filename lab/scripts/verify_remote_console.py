"""Run on the teammate's Mac/PC; authenticate API, verify real console, save proof.

Does not open projects, start nodes, change device configuration, or store secrets.
Choose an idle node: the console is shared with other GNS3 users.
"""
import os
GNS3_HOST = os.environ.get("TVI_GNS3_HOST", "127.0.0.1")
import argparse
import base64
from datetime import datetime, timezone
from getpass import getpass
import json
import os
from pathlib import Path
import platform
import re
import socket
import subprocess
import time
from urllib.request import Request, urlopen


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server',default=f'http://{GNS3_HOST}:80')
    parser.add_argument('--project',default='N2-dev')
    parser.add_argument('--node',required=True)
    parser.add_argument('--operator',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error('Choose a new output filename; existing evidence is preserved.')
    user=os.environ.get('GNS3_API_USER') or input('GNS3 API username: ')
    password=os.environ.get('GNS3_API_PASSWORD') or getpass('GNS3 API password: ')
    token=base64.b64encode((user+':'+password).encode()).decode()
    def get(path):
        req=Request(args.server.rstrip('/')+'/v2'+path,headers={'Authorization':'Basic '+token})
        with urlopen(req,timeout=20) as r:return json.load(r)
    result={'operator':args.operator,'checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'client_os':platform.system(),'server':args.server,'project':args.project,'node':args.node,'status':'BLOCKED'}
    try:
        try:
            result['source_tailscale_ipv4']=subprocess.check_output(['tailscale','ip','-4'],text=True,timeout=5).strip()
        except (OSError,subprocess.SubprocessError):result['source_tailscale_ipv4']=None
        result['server_version']=get('/version')['version']
        p=next(p for p in get('/projects') if p['name']==args.project)
        if p['status']!='opened':raise RuntimeError('Project is closed; host owner must prepare the chosen node first.')
        n=next(n for n in get('/projects/'+p['project_id']+'/nodes') if n['name']==args.node)
        if n['status']!='started' or not n.get('console'):raise RuntimeError('Chosen console node is not running.')
        host=args.server.split('://',1)[-1].split(':',1)[0]
        result['console_endpoint']=f"{host}:{n['console']}"
        text=''
        with socket.create_connection((host,n['console']),timeout=10) as s:
            s.settimeout(.5)
            def read_until_prompt(deadline):
                nonlocal text
                start=len(text)
                while time.monotonic()<deadline:
                    try:b=s.recv(65536)
                    except socket.timeout:continue
                    if not b:raise RuntimeError('Console disconnected')
                    for verb,opt in re.findall(b'\xff([\xfb-\xfe])(.)',b,flags=re.S):s.sendall(bytes([255,254 if verb==251 else 252,opt[0]]))
                    b=re.sub(b'\xff[\xfb-\xfe].',b'',b,flags=re.S)
                    text+=b.decode(errors='replace').replace('\r','')
                    if re.search(r'(?m)^[\w.-]+(?:\([^\n]*\))?[>#]\s*$',text[start:]):return
                raise TimeoutError('Console prompt deadline; no credentials were sent to the device.')
            s.sendall(b'\r');read_until_prompt(time.monotonic()+20)
            s.sendall(b'terminal length 0\r');read_until_prompt(time.monotonic()+20)
            before=len(text);s.sendall(b'show version\r');read_until_prompt(time.monotonic()+150)
            version=text[before:]
            if 'Cisco IOS Software' not in version:raise RuntimeError('No Cisco version output; evidence is not a completed switch test.')
            # Save only the requested read-only response, never an arbitrary console history.
            result['show_version']=version
        result['status']='PASS'
    except Exception as e:
        result['error']=str(e)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ['status','operator','server_version','console_endpoint','error']},ensure_ascii=False))
    return 0 if result['status']=='PASS' else 2


if __name__=='__main__':raise SystemExit(main())
