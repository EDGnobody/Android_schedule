#!/usr/bin/env python3
"""ADB helpers for the Android fluency scheduling graduation project."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Optional


NODES_RW = {
    "little_freq_max": "/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq",
    "little_freq_min": "/sys/devices/system/cpu/cpu0/cpufreq/scaling_min_freq",
    "migration_cost": "/proc/sys/kernel/sched_migration_cost_ns",
    "swappiness": "/proc/sys/vm/swappiness",
}

NODES_RO = {
    "battery_temp": "/sys/class/power_supply/battery/temp",
    "current_now": "/sys/class/power_supply/battery/current_now",
}


@dataclass
class CommandResult:
    stdout: str
    stderr: str
    returncode: int


def adb_shell(command: str, *, root: bool = False, timeout: float = 3.0) -> CommandResult:
    if root:
        full_command = ["adb", "shell", "su", "-c", command]
    else:
        full_command = ["adb", "shell", command]

    try:
        completed = subprocess.run(
            full_command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        return CommandResult("", "adb not found", 127)
    except subprocess.TimeoutExpired:
        return CommandResult("", f"timeout after {timeout}s", 124)

    return CommandResult(completed.stdout.strip(), completed.stderr.strip(), completed.returncode)


def parse_first_int(text: str) -> Optional[int]:
    match = re.search(r"-?\d+", text)
    return int(match.group(0)) if match else None


def read_node(path: str) -> Optional[int]:
    result = adb_shell(f"cat {path}")
    if result.returncode != 0 or not result.stdout:
        return None
    return parse_first_int(result.stdout)


def write_node(path: str, value: int, *, root: bool = True) -> bool:
    result = adb_shell(f"echo {value} > {path}", root=root)
    return result.returncode == 0 and "Permission denied" not in result.stderr


def get_proc_stat_line() -> Optional[str]:
    result = adb_shell("head -n 1 /proc/stat")
    return result.stdout if result.returncode == 0 and result.stdout else None


def get_cpu_load() -> Optional[float]:
    line = get_proc_stat_line()
    if not line:
        return None
    parts = line.split()[1:]
    if len(parts) < 4:
        return None
    values = [int(part) for part in parts]
    total_time = sum(values)
    idle_time = values[3]
    if total_time <= 0:
        return None
    return round(100 * (1 - idle_time / total_time), 2)


def get_context_switches() -> Optional[int]:
    result = adb_shell("grep ctxt /proc/stat")
    if result.returncode != 0:
        return None
    return parse_first_int(result.stdout)


def get_gfxinfo(package: str) -> dict[str, Optional[int]]:
    result = adb_shell(f"dumpsys gfxinfo {package}", timeout=8.0)
    total_frames = None
    janky_frames = None

    total_match = re.search(r"Total frames rendered:\s+(\d+)", result.stdout)
    if total_match:
        total_frames = int(total_match.group(1))

    jank_match = re.search(r"Janky frames:\s+(\d+)", result.stdout)
    if jank_match:
        janky_frames = int(jank_match.group(1))

    return {
        "total_frames": total_frames,
        "janky_frames": janky_frames,
        "returncode": result.returncode,
    }


def print_json(payload: object) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))


def command_list_nodes(_: argparse.Namespace) -> int:
    print_json({"writable": NODES_RW, "read_only": NODES_RO})
    return 0


def command_read(args: argparse.Namespace) -> int:
    nodes = {**NODES_RW, **NODES_RO}
    path = nodes.get(args.name, args.name)
    value = read_node(path)
    print_json({"name": args.name, "path": path, "value": value})
    return 0 if value is not None else 1


def command_write(args: argparse.Namespace) -> int:
    path = NODES_RW.get(args.name, args.name)
    before = read_node(path)
    success = write_node(path, args.value, root=args.root)
    time.sleep(args.delay)
    after = read_node(path)
    print_json(
        {
            "name": args.name,
            "path": path,
            "requested_value": args.value,
            "before": before,
            "after": after,
            "success": success,
        }
    )
    return 0 if success else 1


def command_snapshot(args: argparse.Namespace) -> int:
    payload: dict[str, object] = {
        "timestamp": time.time(),
        "rw_nodes": {name: read_node(path) for name, path in NODES_RW.items()},
        "ro_nodes": {name: read_node(path) for name, path in NODES_RO.items()},
        "cpu_load": get_cpu_load(),
        "context_switches": get_context_switches(),
    }
    if args.package:
        payload["gfxinfo"] = get_gfxinfo(args.package)
    print_json(payload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_nodes = subparsers.add_parser("list-nodes", help="Print known sysfs/procfs nodes.")
    list_nodes.set_defaults(func=command_list_nodes)

    read = subparsers.add_parser("read", help="Read a known node name or raw path.")
    read.add_argument("name", help="Node key such as little_freq_max, or a raw path.")
    read.set_defaults(func=command_read)

    write = subparsers.add_parser("write", help="Write a known writable node or raw path.")
    write.add_argument("name", help="Writable node key, or a raw path.")
    write.add_argument("value", type=int, help="Integer value to write.")
    write.add_argument("--root", action="store_true", help="Run through su -c.")
    write.add_argument("--delay", type=float, default=0.2, help="Seconds to wait before reading back.")
    write.set_defaults(func=command_write)

    snapshot = subparsers.add_parser("snapshot", help="Collect current project metrics.")
    snapshot.add_argument("--package", help="Android package name for dumpsys gfxinfo.")
    snapshot.set_defaults(func=command_snapshot)

    return parser


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
