"""Back up a closed GNS3 project and Cisco NVRAM, import a separate closed copy.

Defaults to N2-dev; use --source-project for the integrated project.

Run in WSL as root; needs qemu-img, mtools and gzip. Source disks are read-only.
Raw configs/native overlays/portable archives stay in ignored lab/runtime.
The public manifest contains names, checksums and verification results only.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import urllib.request
import uuid
import zipfile

import yaml
import prepare_lan_lab as gns3

ROOT=Path(__file__).resolve().parents[2]
SOURCE='N2-dev'


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def immutable_bytes(p,data):
    if p.exists():assert p.read_bytes()==data,'Preserve differing existing backup: '+str(p)
    else:p.write_bytes(data);p.chmod(0o600)


def stopped(project_id):
    p=gns3.api('GET','/projects/'+project_id)
    assert p['status']=='closed','Project was opened during backup; abort rather than read a live disk'
    return p


def extract_nvram(disk,node_name,dest,require_hostname):
    with tempfile.TemporaryDirectory(prefix='tvi-startup-backup-',dir='/tmp') as td:
        raw=Path(td)/'disk.raw'
        subprocess.run(['qemu-img','convert','-O','raw',str(disk),str(raw)],check=True,capture_output=True)
        with raw.open('rb') as f:mbr=f.read(512)
        offsets=[0]
        for i in range(4):
            e=mbr[446+i*16:462+i*16]
            if e[4] in [1,4,6,0xb,0xc,0xe]:offsets.append(struct.unpack_from('<I',e,8)[0]*512)
        nvram=Path(td)/'nvram.bin'
        for offset in offsets:
            image=str(raw)+('@@'+str(offset) if offset else '')
            r=subprocess.run(['mcopy','-n','-i',image,'::/nvram',str(nvram)],capture_output=True)
            if r.returncode==0 and nvram.exists():break
        else:raise RuntimeError('No readable FAT nvram file for '+node_name)
        native=nvram.read_bytes()
        native_dir=dest/'startup-native';native_dir.mkdir(parents=True,exist_ok=True)
        immutable_bytes(native_dir/(node_name+'.nvram'),native)
        marker=native.find(b'\x1f\x9d',0,128)
        if marker>=0:
            length=struct.unpack_from('>I',native,16)[0]
            assert 0<length<=len(native)-marker,'Invalid NVRAM compressed length'
            r=subprocess.run(['gzip','--decompress','--stdout'],input=native[marker:marker+length],capture_output=True)
            assert r.returncode==0,'NVRAM decompression failed for '+node_name
            config=r.stdout
            encoding='IOS LZW-compressed saved NVRAM'
        else:
            # Plain IOS NVRAM uses the header length; only accept a complete config.
            length=struct.unpack_from('>I',native,16)[0]
            config=None
            for offset in [32,36,24]:
                candidate=native[offset:offset+length].rstrip(b'\0')
                if re.search(rb'(?m)^hostname\s+\S+',candidate) and candidate.rstrip().endswith(b'end'):
                    config=candidate;break
            assert config is not None,'Unsupported plain NVRAM encoding for '+node_name
            encoding='IOS plain saved NVRAM'
        assert len(config)<1024**2 and b'\0' not in config,'Unexpected config size/content'
        hostname=re.search(rb'(?m)^hostname\s+(\S+)',config)
        assert hostname and config.rstrip().endswith(b'end'),'Incomplete saved config for '+node_name
        observed=hostname.group(1).decode('ascii')
        if require_hostname:assert observed==node_name,'Saved hostname mismatch for '+node_name
        target=dest/'startup-configs'/(node_name+'_startup.cfg');target.parent.mkdir(exist_ok=True)
        immutable_bytes(target,config)
        return {'name':node_name,'saved_hostname':observed,'encoding':encoding,'bytes':len(config),'sha256':hashlib.sha256(config).hexdigest(),'nvram_sha256':hashlib.sha256(native).hexdigest()}


def normalized_graph(graph):
    names={n['node_id']:n['name'] for n in graph['nodes']}
    return {'nodes':sorted(names.values()),'links':sorted(tuple(sorted((names[e['node_id']],e['adapter_number'],e['port_number']) for e in link['nodes'])) for link in graph['links'])}


def baseline_checks(config,baseline):
    lines=set(config.splitlines())
    checks={}
    for field,prefix in [('ntp_servers','ntp server'),('syslog_servers','logging host')]:
        for addr in baseline[field]:
            command=prefix+' '+addr
            checks[command]=command in lines or (prefix=='logging host' and 'logging '+addr in lines)
    match=re.search(r'^banner motd (\^C|.)\s*\n?(.*?)\1\s*$',config,re.M|re.S)
    checks['motd_banner']=bool(match and match[2].strip()==baseline['banner'])
    return checks


def t09_projection(config):
    """Compare only saved L2 security statements, excluding secrets and CLI headers."""
    found=[]
    section=''
    for line in config.splitlines():
        if not line.strip() or line.startswith('!'):
            section=''
            continue
        normalized=' '.join(line.split())
        if not line[0].isspace():
            section=normalized
            if normalized.startswith(('ip dhcp snooping','no ip dhcp snooping information option','ip arp inspection')):
                found.append('global: '+normalized)
        elif section.startswith('interface ') and normalized.startswith(('ip dhcp snooping','ip arp inspection','switchport port-security')):
            found.append(section+': '+normalized)
        elif section=='arp access-list TVI-STATIC':
            found.append(section+': '+normalized)
    return sorted(set(found))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--restore-name',required=True)
    parser.add_argument('--source-project',default=SOURCE,help='Closed source project; default preserves the historical N2-dev workflow')
    parser.add_argument('--require-baseline',action='store_true',help='Require all saved campus NTP/syslog/MOTD settings before export; does not approve or deploy N4 configs')
    parser.add_argument('--require-hn-t09',action='store_true',help='Require both saved Hanoi ACC T09 projections to match the current repository before export')
    parser.add_argument('--source-revision',help='Git checkout revision recorded by the operator; device state is identified separately by hashes')
    args=parser.parse_args()
    assert re.fullmatch(r'[A-Za-z0-9_-]+',args.run_id)
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,120}',args.restore_name),'Invalid restore name'
    assert args.restore_name!=args.source_project,'Restore must use a separate project name'
    if args.source_revision:assert re.fullmatch(r'[0-9a-f]{40}',args.source_revision)
    projects=gns3.api('GET','/projects')
    source=next(p for p in projects if p['name']==args.source_project)
    stopped(source['project_id'])
    assert not any(p['name']==args.restore_name for p in projects),'Keep existing restore; choose a new name'
    assert not source['auto_start'],'Source must not auto-start guests on import'
    work=ROOT/'lab/runtime'/args.run_id;work.mkdir(parents=True,exist_ok=True)
    assert shutil.disk_usage(work).free>2*1024**3
    source_dir=Path(source['path'])
    topology=json.loads((source_dir/source['filename']).read_text())
    immutable_bytes(work/'source-topology-private.json',json.dumps(topology,indent=2).encode())
    cisco=[n for n in topology['topology']['nodes'] if n['node_type']=='qemu' and str(n['properties'].get('hda_disk_image','')).startswith('vios')]
    campus=[n for n in cisco if re.fullmatch(r'TVI-(HQ|HN|DN)-(DIST|ACC)0[12]',n['name'])]
    assert len(campus)==12,'Expected all 12 campus switches'
    disks={n['name']:source_dir/'project-files/qemu'/n['node_id']/'hda_disk.qcow2' for n in cisco}
    originals={name:digest(path) for name,path in disks.items()}
    record={'started_at_utc':datetime.now(timezone.utc).isoformat(),'source_project':args.source_project,'source_project_id':source['project_id'],'operator_report':'Operator selected a closed project. This manifest validates saved configurations and offline import only; it does not mark live T12/T14 acceptance PASS.','source_kept_closed':True,'startup_backups':[],'status':'IN_PROGRESS'}
    baseline_path=ROOT/'automation/payloads/baseline.yaml'
    baseline=yaml.safe_load(baseline_path.read_text()) if args.require_baseline else None
    record['require_saved_baseline']=args.require_baseline
    record['require_hn_t09']=args.require_hn_t09
    record['source_checkout_revision']=args.source_revision
    if baseline is not None:record['baseline_input_sha256']=digest(baseline_path)
    manifest=ROOT/'tests/evidence/host'/('T14-'+args.run_id+'.json')
    try:
        native_disks=work/'saved-device-disks';native_disks.mkdir(exist_ok=True)
        for n in cisco:
            stopped(source['project_id'])
            disk=disks[n['name']];copy=native_disks/(n['name']+'_hda_disk.qcow2')
            if not copy.exists():shutil.copy2(disk,copy);copy.chmod(0o600)
            assert digest(copy)==originals[n['name']]
            item=extract_nvram(copy,n['name'],work,n['name'].startswith('TVI-'))
            item['node_id']=n['node_id'];item['overlay_sha256']=originals[n['name']]
            record['startup_backups'].append(item)
            if baseline is not None and n in campus:
                config=(work/'startup-configs'/(n['name']+'_startup.cfg')).read_text()
                item['baseline_checks']=baseline_checks(config,baseline)
                assert all(item['baseline_checks'].values()),'Saved baseline incomplete: '+n['name']
            if args.require_hn_t09 and n['name'] in ['TVI-HN-ACC01','TVI-HN-ACC02']:
                expected_path=ROOT/'configurations/devices/hanoi'/(n['name']+'_startup.cfg')
                config=(work/'startup-configs'/(n['name']+'_startup.cfg')).read_text()
                expected=t09_projection(expected_path.read_text())
                observed=t09_projection(config)
                assert expected and any('arp access-list TVI-STATIC:' in line for line in expected)
                item['hn_t09']={'matches_repository':observed==expected,'expected_file':str(expected_path.relative_to(ROOT)),'expected_file_sha256':digest(expected_path),'projection_sha256':hashlib.sha256(json.dumps(observed).encode()).hexdigest(),'statements':len(observed)}
                assert observed==expected,'Saved HN T09 differs from repository: '+n['name']
            print(json.dumps({'saved_startup':n['name'],'bytes':item['bytes'],'hostname_verified':item['saved_hostname']==n['name']}),flush=True)
        archive=work/('N2-dev-post-T12-private.gns3project' if args.source_project==SOURCE else 'source-saved-private.gns3project')
        assert not archive.exists(),'Do not replace an existing portable backup'
        stopped(source['project_id'])
        req=urllib.request.Request('http://127.0.0.1:80/v2/projects/'+source['project_id']+'/export?include_images=no&include_snapshots=no',headers={'Authorization':'Basic '+gns3.token})
        with urllib.request.urlopen(req,timeout=300) as response,archive.open('xb') as f:
            while chunk:=response.read(1024*1024):f.write(chunk)
        archive.chmod(0o600)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None,'Portable archive CRC failed'
            name=next(n for n in z.namelist() if n.endswith('.gns3') and '/' not in n)
            exported=json.loads(z.read(name))
            assert normalized_graph(exported['topology'])==normalized_graph(topology['topology'])
        record['archive']={'private_path':str(archive.relative_to(ROOT)),'bytes':archive.stat().st_size,'sha256':digest(archive),'crc_verified':True,'base_images_included':False}
        stopped(source['project_id'])
        fresh=gns3.api('POST',f'/projects/{uuid.uuid4()}/import',archive.read_bytes(),binary=True)
        pid=fresh['project_id']
        gns3.api('PUT',f'/projects/{pid}',{'name':args.restore_name,'auto_open':False,'auto_start':False,'auto_close':False})
        gns3.api('POST',f'/projects/{pid}/close')
        fresh=gns3.api('GET',f'/projects/{pid}')
        restored_dir=Path(fresh['path']);restored=json.loads((restored_dir/fresh['filename']).read_text())
        assert normalized_graph(restored['topology'])==normalized_graph(topology['topology'])
        record['restore']={'name':fresh['name'],'project_id':pid,'nodes':len(restored['topology']['nodes']),'links':len(restored['topology']['links']),'left_closed':fresh['status']=='closed','startup_text_matches':[],'runtime_and_peer_ssh':'NOT_RUN'}
        for item in record['startup_backups']:
            n=next(n for n in restored['topology']['nodes'] if n['name']==item['name'])
            disk=restored_dir/'project-files/qemu'/n['node_id']/'hda_disk.qcow2'
            restored_item=extract_nvram(disk,n['name'],work/'restored-check',n['name'].startswith('TVI-'))
            assert restored_item['sha256']==item['sha256'],'Restored startup differs: '+n['name']
            record['restore']['startup_text_matches'].append(n['name'])
            print(json.dumps({'restored_startup_match':n['name']}),flush=True)
        stopped(source['project_id'])
        assert all(digest(path)==originals[name] for name,path in disks.items()),'Original source disk changed during backup'
        current=json.loads((source_dir/source['filename']).read_text())
        assert normalized_graph(current['topology'])==normalized_graph(topology['topology'])
        record.update(status='PASS_SAVED_STARTUP_AND_OFFLINE_RESTORE',original_disk_hashes_unchanged=True,original_topology_unchanged=True,campus_startup_count=12,cisco_startup_count=len(cisco),private_backup_directory=str(work.relative_to(ROOT)))
    except BaseException as e:
        record['status']='ERROR';record['error']=str(e);raise
    finally:
        record['finished_at_utc']=datetime.now(timezone.utc).isoformat()
        manifest.write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps({k:record.get(k) for k in ['status','error','campus_startup_count','cisco_startup_count','restore']},ensure_ascii=True),flush=True)


if __name__=='__main__':main()
