"""Read-only CLI for the same discovery engine as the desktop app."""
import argparse
import asyncio
from dataclasses import asdict
import json
import sys

from .discovery import interfaces, scan


def main():
    parser = argparse.ArgumentParser(description="Toon gevonden netwerkprinters als JSON.")
    parser.add_argument("--interface", help="Netwerkkaart, standaard de actieve verbinding")
    parser.add_argument("--bereik", default="", help="Een of meer IPv4-adressen of privésubnetten, gescheiden door komma's")
    parser.add_argument("--v1", action="store_true", help="SNMPv1 gebruiken")
    args = parser.parse_args()
    network = next((net for net in interfaces() if not args.interface or net.device == args.interface), None)
    if not network:
        parser.error("Geen lokaal netwerk gevonden.")
    try:
        scope = network.scope(args.bereik)
    except ValueError as exc:
        parser.error(str(exc))
    print(network.device, scope, file=sys.stderr)
    results = []
    asyncio.run(scan(network, scope, "public", 0 if args.v1 else 1, results.append, lambda *_: None))
    print(json.dumps([asdict(p) for p in results], default=str, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
