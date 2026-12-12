"""Compare an inventory switch's SSH key with a trusted console fingerprint."""
import argparse
import hmac
from pathlib import Path
import socket
import subprocess

import paramiko

from backup_device import BASE, load_device


def record(host, key, expected, path):
    print(f"{host} {key.get_name()} {key.get_bits()} {key.fingerprint}", flush=True)
    if not hmac.compare_digest(key.fingerprint, expected):
        raise SystemExit("MISMATCH: check the switch console. No key written.")
    path.parent.mkdir(mode=0o700, exist_ok=True)
    if path.exists():
        result = subprocess.run(["ssh-keygen", "-F", host, "-f", str(path)],
                                capture_output=True, text=True)
        if result.returncode == 0:
            rows = [line.split() for line in result.stdout.splitlines()
                    if line and not line.startswith("#")]
            if rows and all(row[1:3] == [key.get_name(), key.get_base64()] for row in rows):
                print("VERIFIED_EXISTING")
                return
            raise SystemExit("CONFLICT: review existing known_hosts entries. No key written.")
        if result.returncode != 1 or result.stderr:
            raise SystemExit("Cannot verify existing known_hosts. No key written.")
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
    parser.add_argument("device")
    parser.add_argument("fingerprint", help="SHA256 fingerprint from the switch console")
    args = parser.parse_args()
    device = load_device(BASE / "inventory.yaml", args.device)
    host, port = device["host"], device["port"]
    with socket.create_connection((host, port), timeout=10) as sock:
        with paramiko.Transport(sock, disabled_algorithms={"kex": [
            "diffie-hellman-group1-sha1", "diffie-hellman-group-exchange-sha1"
        ]}) as transport:
            transport.start_client(timeout=30)
            key = transport.get_remote_server_key()
    record(host if port == 22 else f"[{host}]:{port}", key, args.fingerprint,
           Path.home() / ".ssh" / "known_hosts")


if __name__ == "__main__":
    main()
