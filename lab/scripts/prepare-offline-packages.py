"""Download signed Ubuntu Noble packages into an isolated APT cache; no host install."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'lab/runtime/host-prep-2026-12-10'
APT=WORK/'noble-apt';DEBS=WORK/'offline-repo';DEBS.mkdir(exist_ok=True)
for sub in ['etc/apt/sources.list.d','etc/apt/apt.conf.d','var/lib/apt/lists/partial','var/lib/dpkg','var/cache/apt/archives/partial','var/log/apt']:(APT/sub).mkdir(parents=True,exist_ok=True)
(APT/'var/lib/dpkg/status').touch()
(APT/'etc/apt/sources.list').write_text('deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://archive.ubuntu.com/ubuntu noble main universe\ndeb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://archive.ubuntu.com/ubuntu noble-updates main universe\ndeb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://security.ubuntu.com/ubuntu noble-security main universe\n')
args=['apt-get','-o','Dir='+str(APT),'-o','APT::Architecture=amd64','-o','APT::Architectures::=amd64','-o','APT::Get::List-Cleanup=0','-o','APT::Sandbox::User=root']
subprocess.run(args+['update','-qq'],check=True)
packages=['dnsutils','isc-dhcp-client','curl','openssh-server','jq','kea-dhcp4-server','kea-ctrl-agent','bind9','chrony','rsyslog']
subprocess.run(args+['install','--download-only','--no-install-recommends','-y',*packages],check=True)
for source in (APT/'var/cache/apt/archives').glob('*.deb'):
 target=DEBS/source.name
 if target.exists():assert hashlib.file_digest(target.open('rb'),'sha256').digest()==hashlib.file_digest(source.open('rb'),'sha256').digest()
 else:source.rename(target)
index=subprocess.check_output(['dpkg-scanpackages','--multiversion','.','/dev/null'],cwd=DEBS,stderr=subprocess.DEVNULL)
(DEBS/'Packages').write_bytes(index)
record={'source':'Ubuntu Noble archive/update/security InRelease signatures verified by APT','requested_packages':packages,'packages':[{'filename':p.name,'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in sorted(DEBS.glob('*.deb'))]}
(ROOT/'tests/evidence/host/offline-packages-2026-12-10.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'result':'OFFLINE_REPOSITORY_READY','packages':len(record['packages']),'bytes':sum(p['bytes'] for p in record['packages'])}),flush=True)
