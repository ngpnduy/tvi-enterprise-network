"""Compare an inventory switch's SSH key with a trusted console fingerprint."""
import argparse
import hmac
from pathlib import Path
import socket
import subprocess
import tempfile

import paramiko

from tvi_automation.backup_device import BASE, load_inventory


def rotate(host, key, previous, path, original):
    """Only rotate a single plain RSA entry written by this helper."""
    if path.is_symlink() or not path.is_file():
        raise SystemExit("Expected a regular known_hosts file.")
    lines = original.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.split()[:1] == [host.encode()]]
    if len(matches) != 1 or key.get_name() != "ssh-rsa":
        raise SystemExit("Expected one dedicated RSA entry. No key written.")
    index = matches[0]
    fields = lines[index].split()
    if len(fields) != 3 or fields[1] != b"ssh-rsa":
        raise SystemExit("Unexpected entry format. No key written.")
    old = paramiko.hostkeys.HostKeyEntry.from_line(lines[index].decode().strip())
    if not old or not hmac.compare_digest(old.key.fingerprint, previous):
        raise SystemExit("OLD_KEY_MISMATCH: no key written.")
    lines[index] = f"{host} ssh-rsa {key.get_base64()}\n".encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix="known_hosts.backup-", delete=False) as backup:
        backup.write(original)
    print(f"Backup: {backup.name}")
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / "known_hosts"
        staged.write_bytes(b"".join(lines))
        staged.chmod(0o600)
        if path.is_symlink() or path.read_bytes() != original:
            raise SystemExit("known_hosts changed during verification. Retry.")
        staged.replace(path)
    print("VERIFIED_ROTATED")


def record(host, key, expected, path, previous=None):
    print(f"{host} {key.get_name()} {key.get_bits()} {key.fingerprint}", flush=True)
    if not hmac.compare_digest(key.fingerprint, expected):
        raise SystemExit("MISMATCH: check the switch console. No key written.")
    path.parent.mkdir(mode=0o700, exist_ok=True)
    if path.exists():
        original = path.read_bytes() if previous else None
        result = subprocess.run(["ssh-keygen", "-F", host, "-f", str(path)],
                                capture_output=True, text=True)
        if result.returncode == 0:
            rows = [line.split() for line in result.stdout.splitlines()
                    if line and not line.startswith("#")]
            if rows and all(row[1:3] == [key.get_name(), key.get_base64()] for row in rows):
                print("VERIFIED_EXISTING")
                return
            if previous and len(rows) == 1 and rows[0][:2] == [host, "ssh-rsa"]:
                if path.read_bytes() != original:
                    raise SystemExit("known_hosts changed. Retry.")
                return rotate(host, key, previous, path, original)
            raise SystemExit("CONFLICT: review existing known_hosts entries. No key written.")
        if result.returncode != 1 or result.stderr:
            raise SystemExit("Cannot verify existing known_hosts. No key written.")
    if previous:
        raise SystemExit("Missing previous key. No key written.")
    if not path.exists():
        path.touch(mode=0o600, exist_ok=False)
    with path.open("a+b") as f:
        if f.tell():
            f.seek(-1, 2)
            if f.read(1) != b"\n":
                f.write(b"\n")
        f.write(f"{host} {key.get_name()} {key.get_base64()}\n".encode())
    print("VERIFIED_ADDED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=BASE / "inventory/inventory.yaml")
    parser.add_argument("device")
    parser.add_argument("fingerprint", help="SHA256 fingerprint from the switch console")
    parser.add_argument("--rotate-from", help="Expected SHA256 fingerprint of the previously trusted RSA key")
    args = parser.parse_args()
    matches = [d for d in load_inventory(args.inventory) if d["hostname"] == args.device]
    if len(matches) != 1:
        parser.error("Unknown device")
    device = matches[0]
    host, port = device["host"], device["port"]
    with socket.create_connection((host, port), timeout=10) as sock:
        with paramiko.Transport(sock, disabled_algorithms={"kex": [
            "diffie-hellman-group1-sha1", "diffie-hellman-group-exchange-sha1"
        ]}) as transport:
            transport.start_client(timeout=30)
            key = transport.get_remote_server_key()
    record(host if port == 22 else f"[{host}]:{port}", key, args.fingerprint,
           Path.home() / ".ssh" / "known_hosts", args.rotate_from)


if __name__ == "__main__":
    main()
