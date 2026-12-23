"""Build additive, site-scoped IOS campus changes without contacting a device."""
import ipaddress
import re

SITES = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}
ROLES = {"access": "ACC", "distribution": "DIST"}


def validate(baseline, catalog):
    if set(baseline) != {"status", "ntp_servers", "syslog_servers", "banner", "aaa"}:
        raise ValueError("Invalid baseline schema")
    if baseline["aaa"] != {"approved": False, "commands": []} or baseline["aaa"]["approved"] is not False:
        raise ValueError("Shared baseline cannot contain AAA commands")
    for field in ("ntp_servers", "syslog_servers"):
        hosts = baseline[field]
        if not isinstance(hosts, list) or not hosts or len(set(hosts)) != len(hosts):
            raise ValueError("Expected distinct servers")
        for host in hosts:
            if str(ipaddress.IPv4Address(host)) != host:
                raise ValueError("Expected an IPv4 string")
    if not re.fullmatch(r"[a-zA-Z0-9 .,!?_-]{1,128}", baseline["banner"]):
        raise ValueError("Unsupported banner")
    if set(catalog) != {"status", "allowed_roles", "vlans"}:
        raise ValueError("Invalid VLAN schema")
    roles = catalog["allowed_roles"]
    if not isinstance(roles, list) or not roles or not set(roles) <= ROLES.keys():
        raise ValueError("Unsupported switch role")
    if not isinstance(catalog["vlans"], list) or not catalog["vlans"]:
        raise ValueError("Empty catalog")
    ids, names = set(), set()
    for vlan in catalog["vlans"]:
        if set(vlan) - {"id", "name", "sites"}:
            raise ValueError("Unknown VLAN property")
        vid, name = vlan["id"], vlan["name"]
        if type(vid) != int or not 2 <= vid <= 4094 or 1002 <= vid <= 1005 or vid in ids:
            raise ValueError("Invalid or duplicate VLAN ID")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name) or name.casefold() in names:
            raise ValueError("Invalid or duplicate VLAN name")
        sites = vlan.get("sites", list(SITES))
        if not isinstance(sites, list) or not sites or not set(sites) <= SITES.keys():
            raise ValueError("Unknown VLAN site")
        if (vid == 70 and set(sites) != {"HQ"}) or (vid in (151, 152) and "HQ" in sites):
            raise ValueError("VLAN outside campus design")
        ids.add(vid)
        names.add(name.casefold())


def eligible(device, catalog):
    site, role = device["site"], device["role"]
    if re.fullmatch(r"TVI-(HQ|HN|DN)-(DIST|ACC)0[12]", device["hostname"]):
        if role not in ROLES or device["device_type"] != "cisco_ios":
            raise ValueError("Invalid campus device classification")
    if device["device_type"] != "cisco_ios" or role not in catalog["allowed_roles"]:
        return False
    if site not in SITES or device["hostname"] not in {
        f"TVI-{site}-{ROLES[role]}01", f"TVI-{site}-{ROLES[role]}02"
    }:
        raise ValueError("Inventory role or site mismatch")
    return True


def plan(config, vlan_table, baseline, catalog, site="HQ"):
    validate(baseline, catalog)
    if site not in SITES:
        raise ValueError("Unknown site")
    commands = []
    lines = set(config.splitlines())
    for field, prefix in [("ntp_servers", "ntp server"), ("syslog_servers", "logging host")]:
        for addr in baseline[field]:
            command = f"{prefix} {addr}"
            if command not in lines and not (prefix == "logging host" and f"logging {addr}" in lines):
                commands.append(command)
    match = re.search(r"^banner motd (\^C|.)\s*\n?(.*?)\1\s*$", config, re.M | re.S)
    if not match or match[2].strip() != baseline["banner"]:
        commands.append(f"banner motd @{baseline['banner']}@")
    existing = {}
    for vid, name, state in re.findall(
        r"^[ \t]*(\d+)[ \t]+(\S+)[ \t]+(active|act/unsup|suspended|suspend)\b", vlan_table, re.M
    ):
        if int(vid) in existing:
            raise ValueError("Duplicate VLAN in device output")
        existing[int(vid)] = (name, state)
    # A malformed status must never turn a present VLAN into a create request.
    rows = re.findall(r"^[ \t]*([0-9]+)(?=[ \t]|$)", vlan_table, re.M)
    if len(rows) != len(existing) or 1 not in existing:
        raise ValueError("Unrecognized VLAN table")
    for vlan in catalog["vlans"]:
        if site not in vlan.get("sites", SITES):
            continue
        vid, name = vlan["id"], vlan["name"]
        if vid in existing and existing[vid][1] != "active":
            raise ValueError("Managed VLAN is inactive")
        if existing.get(vid) != (name, "active"):
            commands.extend([f"vlan {vid}", f"name {name}", "exit"])
    return commands


def offline_plan(device, root, baseline, catalog):
    """Read saved VLAN definitions. Operational state cannot be inferred offline."""
    site, name = device["site"], device["hostname"]
    folder = root / "configurations/devices" / SITES[site]
    if not folder.is_dir():
        # PDF p.24 uses a different hierarchy in the submission archive.
        labels = {"HQ": "HQ", "HN": "Hanoi", "DN": "DaNang"}
        folder = root / "Configurations" / f"{labels[site]}_Startup_Configs"
    text = (folder / f"{name}_startup.cfg").read_text()
    if f"hostname {name}" not in text.splitlines() or not text.rstrip().endswith("\nend"):
        raise ValueError("Incomplete startup export")
    rows = re.findall(r"^vlan (\d+)\n name (\S+)", text, re.M)
    if not rows:
        raise ValueError("No VLAN definitions found")
    table = "1 default active\n" + "\n".join(f"{vid} {label} active" for vid, label in rows)
    return plan(text, table, baseline, catalog, site)


# Separate, explicit canary profile. The shared N4 baseline never supplies CLI text.
LOCAL_AAA = ("aaa new-model", "aaa authentication login default local",
             "aaa authorization exec default local")


def local_aaa_plan(config, username):
    """Accept only existing privileged local SSH users on an uncustomized IOS lab."""
    if not re.fullmatch(r"[\w.-]+", username):
        raise ValueError("Unexpected account")
    # Ignore banner contents when inspecting global and line configuration.
    config = re.sub(r"^banner \S+ (\^C|.)(.*?)\1[ \t]*$", "", config, flags=re.M | re.S)
    if re.search(r"^banner ", config, re.M):
        raise ValueError("Unparsed banner")
    if not re.search(rf"^username {re.escape(username)} privilege 15 secret [589] \S+$", config, re.M):
        raise ValueError("Missing privileged local secret")
    # IOSv can append spaces to the EXEC authorization line. Keep policy
    # tokens and indentation exact, ignoring only trailing horizontal padding.
    current = {line.rstrip(" \t") for line in config.splitlines() if line.startswith("aaa ")}
    current.discard("aaa session-id common")
    if current and current != set(LOCAL_AAA):
        raise ValueError("Existing or incomplete AAA policy")
    vtys = re.findall(r"^line vty [^\n]+\n((?:[ \t]+[^\n]*\n)*)", config, re.M)
    if not vtys or "ip ssh version 2" not in config.splitlines():
        raise ValueError("Missing SSH policy")
    for block in vtys:
        lines = block.splitlines()
        login = [line.strip() for line in lines if line.strip().startswith("login")]
        if " transport input ssh" not in lines or (login != ["login local"] and
                not (current and login in ([], ["login authentication default"]))):
            raise ValueError("Unexpected VTY policy")
    return [] if current else list(LOCAL_AAA)
