from __future__ import annotations

import argparse
import ipaddress
import socket
import ssl
from time import time

DESCRIPTION = "Check a host's TLS certificate on port 443 and warn before it expires"


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", required=True, help="Hostname to check")
    parser.add_argument(
        "--warn-days", type=int, default=14,
        help="Warn at this many whole days remaining or fewer (default: 14)",
    )
    parser.add_argument(
        "--allow-remote", action="store_true",
        help="Permit connections to non-loopback addresses",
    )


def _peer_certificate(host: str, addresses: list[tuple]) -> dict:
    context = ssl.create_default_context()
    last_error = OSError("No addresses found")
    for family, kind, proto, _, address in addresses:
        # Connect to the checked address, keeping the hostname for TLS verification.
        with socket.socket(family, kind, proto) as raw:
            raw.settimeout(5)
            try:
                raw.connect(address)
            except OSError as exc:
                last_error = exc
                continue
            with context.wrap_socket(raw, server_hostname=host) as tls:
                return tls.getpeercert()
    raise last_error


def run(args: argparse.Namespace) -> int:
    host = args.host.strip()
    if not host or args.warn_days < 0:
        print("[ERROR] Provide a non-empty --host and a non-negative --warn-days.")
        return 1

    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        if not args.allow_remote and any(
            not ipaddress.ip_address(address[0]).is_loopback for *_, address in addresses
        ):
            print(f"[ERROR] Checking non-loopback host '{host}' requires --allow-remote.")
            return 1

        cert = _peer_certificate(host, addresses)
        if not cert or not cert.get("notAfter"):
            raise ValueError("Missing certificate expiration date")
        remaining = ssl.cert_time_to_seconds(cert["notAfter"]) - time()
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {host}: {exc}")
        return 1

    if remaining <= 0:
        print(f"[WARNING] {host}: TLS certificate has expired.")
        return 2

    days = int(remaining // 86400)
    warning = days <= args.warn_days
    unit = "day" if days == 1 else "days"
    print(f"[{'WARNING' if warning else 'OK'}] {host}: TLS certificate expires in {days} {unit}.")
    return 2 if warning else 0
