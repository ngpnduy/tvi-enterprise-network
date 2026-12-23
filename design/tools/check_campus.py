"""Offline T01. Optionally compare private post-T09 running captures, never print configs."""
import argparse
import csv
import json
import re
from ipaddress import ip_address, ip_interface, ip_network
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Directory, capture, internal user target in 2030, additional role VLANs.
SITES = {
    'HQ': ('hq', '20261219T151137_307530Z', 5000, [10,20,20,30,60,60,60]),
    'HN': ('hanoi', '20261219T161043_714524Z', 3750, [10,20,30,60,60,60]),
    'DN': ('danang', '20261219T162751_717299Z', 1250, [30,60]),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(row, path):
    dev, svi, vid = row['device'], row['interface'], row['vlan_id']
    config = path.read_text().lower()
    block = re.search(rf'^interface {svi.lower()} *\n((?:[ \t].*\n)+)', config, re.M)
    require(block, f'{dev} missing {svi}')
    commands = {line.strip() for line in block[1].splitlines()}
    ip = ip_interface(row['device_ipv4'])
    vip = ip_network(row['ipv6_prefix'])[1]
    expected = {f'ip address {ip.ip} {ip.netmask}', 'ipv6 address '+row['device_ipv6'],
                f"standby {vid} ip {row['gateway_ipv4']}", f'vrrp {vid} address-family ipv6',
                f"address {row['gateway_ipv6']} primary", f'address {vip}/64'}
    require(expected <= commands, f'{dev} {svi} missing {expected - commands}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--captures', action='store_true')
    parser.add_argument('--write', action='store_true', help='refresh capacity-plan.csv')
    args = parser.parse_args()
    with (ROOT/'design/addressing/ip-plan.csv').open() as f:
        rows = list(csv.DictReader(f))
    used = {ip_network(r[k]) for r in rows for k in ('ipv4_subnet','ipv6_prefix') if '/' in r[k]}
    kea = json.loads((ROOT/'configurations/services/srv01/etc/kea/kea-dhcp4.conf').read_text())
    pools = {s['subnet']: [p['pool'] for p in s['pools']] for s in kea['Dhcp4']['subnet4']}
    checked, extensions = set(), []
    for site, (folder, run, target, roles) in SITES.items():
        sizes = {}
        for row in rows:
            dev, vid = row['device'], row['vlan_id']
            if row['site'] != site or not dev.endswith(('-DIST01','-DIST02')) or not row['interface'].startswith('Vlan'):
                continue
            verify(row, ROOT/f'configurations/devices/{folder}/{dev}_startup.cfg')
            if args.captures:
                verify(row, ROOT/f'automation/backups/{run}/fleet_before/{dev}/{dev}_{run}_backup.cfg')
            require((dev,vid) not in checked, f'duplicate {dev} {vid}')
            checked.add((dev,vid))
            net = ip_network(row['ipv4_subnet'])
            if row['dhcp_start']:
                a,b = ip_address(row['dhcp_start']), ip_address(row['dhcp_end'])
                require(a == net[21] and b == net[-2], str(net))
                require(pools.get(str(net)) == [f'{a} - {b}'], f'Kea {net}')
                sizes[int(vid)] = int(b)-int(a)+1
            else:
                require(str(net) not in pools, f'unexpected pool {net}')
        octet = {'HQ':10,'HN':20,'DN':30}[site]
        corp = sum(sizes[i] for i in (10,20,30))
        voice = sizes[60]
        print(site, 'current users/voice', corp, voice, 'target', target)
        for index, role in enumerate(roles + [98,50]):
            vid = {98:98,50:153}.get(role,210+index)
            subnet = {98:'3.0/24',50:'96.0/21'}.get(role,f'{32+4*index}.0/22')
            net = ip_network(f'10.{octet}.{subnet}')
            v6 = ip_network(f'2001:db8:{octet}:{vid}::/64')
            for prefix in (net,v6):
                require(not any(prefix.overlaps(n) for n in used if n.version == prefix.version), str(prefix))
                used.add(prefix)
            count = net.num_addresses-22
            if role in (10,20,30):
                corp += count
            if role == 60:
                voice += count
            extensions.append([site,vid,role,net,v6,net[1],net[21],net[-2],count,'DESIGN_ONLY'])
        print(site, 'planned users/voice', corp, voice)
        require(min(corp,voice) >= target, site)
    require(len(checked) == 58 and len(pools) == 25, 'scope drift')
    for dev, vid in checked:
        require((dev[:-1]+'1',vid) in checked and (dev[:-1]+'2',vid) in checked, dev)
    path = ROOT/'design/capacity/capacity-plan.csv'
    data = [['site','vlan','policy_vlan','ipv4','ipv6','vip4','first','last','leases','status'], *extensions]
    if args.write:
        with path.open('w', newline='') as f:
            csv.writer(f,lineterminator='\n').writerows(data)
    with path.open() as f:
        require(list(csv.reader(f)) == [list(map(str,r)) for r in data], 'stale capacity plan')
    print('58 startup SVIs, 25 Kea pools,',len(extensions),'reserved subnets OK')
    if args.captures:
        print('58 captured running SVIs OK')


if __name__ == '__main__':
    main()
