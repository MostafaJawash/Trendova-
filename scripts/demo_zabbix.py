#!/usr/bin/env python3
"""Written-only Zabbix demonstration helper; uses only the Python standard library."""
from __future__ import annotations

import argparse
import subprocess
import sys
import time


def run(command: list[str], pause: bool) -> int:
    print("$ " + " ".join(command))
    result = subprocess.run(command, check=False)
    if pause:
        input("Press Enter to continue... ")
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--pause", action="store_true")
    parser.add_argument("--step", action="store_true")
    parser.add_argument("--from-results", action="store_true")
    args = parser.parse_args()
    if args.from_results:
        print("NOT VERIFIED: this written-only demo has no saved runtime results")
        return 0
    commands = [[sys.executable, "scripts/zabbix_setup.py", "--verify-scope"], [sys.executable, "scripts/zabbix_setup.py", "--status"]]
    if not args.quick:
        commands.insert(0, [sys.executable, "scripts/zabbix_setup.py"])
    status = 0
    try:
        for command in commands:
            status = status or run(command, args.pause or args.step)
            if args.step:
                time.sleep(0)
    finally:
        print("No containers were changed by this demo unless an optional fault workflow is added explicitly.")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
