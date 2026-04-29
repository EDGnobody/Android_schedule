#!/usr/bin/env python3
"""Discover Android sysfs/procfs tunables that are suitable for optimization.

The script only reads files and checks writability; it does not change device
parameters. Run it on the machine that can access the Android board through ADB.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import PurePosixPath
from typing import Optional


DEFAULT_DIRS = [
    "/sys/devices/system/cpu/cpufreq",
    "/sys/devices/system/cpu",
    "/sys/class/devfreq",
    "/proc/sys/kernel",
    "/proc/sys/vm",
    "/dev/cpuset",
    "/dev/stune",
    "/dev/cpuctl",
]

EXCLUDED_NAME_RE = re.compile(
    r"("
    r"uevent|modalias|subsystem|driver|name|type|state|status|"
    r"trace|stats?|statistics|time_in_state|trans_table|affected_cpus|"
    r"related_cpus|cpuinfo_.*|scaling_available_.*|available_.*"
    r")$"
)

DANGEROUS_NAME_RE = re.compile(
    r"(drop_caches|panic|reboot|poweroff|hotplug|online|offline|kptr_restrict)$"
)

INTEGER_RE = re.compile(r"[-+]?\d+")
FLOAT_RE = re.compile(r"[-+]?(?:\d+\.\d*|\d*\.\d+)")


@dataclass
class Tunable:
    path: str
    name: str
    value: str
    value_type: str
    writable: bool
    suggested_min: Optional[float]
    suggested_max: Optional[float]
    range_source: str
    recommend: bool
    reason: str


class Adb:
    def __init__(
        self,
        adb_bin: str = "adb",
        serial: Optional[str] = None,
        use_su: bool = False,
        timeout: float = 8.0,
    ) -> None:
        self.adb_bin = adb_bin
        self.serial = serial
        self.use_su = use_su
        self.timeout = timeout

    def shell(self, cmd: str, timeout: Optional[float] = None) -> tuple[int, str, str]:
        args = [self.adb_bin]
        if self.serial:
            args.extend(["-s", self.serial])
        args.append("shell")
        if self.use_su:
            args.extend(["su", "-c", cmd])
        else:
            args.append(cmd)

        try:
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout,
            )
        except subprocess.TimeoutExpired:
            return 124, "", "timeout"
        except FileNotFoundError:
            return 127, "", f"adb not found: {self.adb_bin}"

        return result.returncode, result.stdout.strip(), result.stderr.strip()


def quote_path(path: str) -> str:
    return shlex.quote(path)


def list_remote_files(adb: Adb, root: str, max_depth: int) -> list[str]:
    q_root = quote_path(root)
    cmd = (
        f"if [ -f {q_root} ]; then "
        f"echo {q_root}; "
        f"elif [ -d {q_root} ]; then "
        f"find {q_root} -maxdepth {max_depth} \\( -type f -o -type l \\) 2>/dev/null; "
        f"fi"
    )
    code, out, _ = adb.shell(cmd, timeout=20)
    if code != 0 or not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def read_remote_file(adb: Adb, path: str, max_chars: int = 512) -> Optional[str]:
    q_path = quote_path(path)
    code, out, _ = adb.shell(f"head -c {max_chars} {q_path} 2>/dev/null", timeout=4)
    if code != 0:
        return None
    return out.replace("\x00", "").strip()


def is_writable(adb: Adb, path: str) -> bool:
    q_path = quote_path(path)
    code, _, _ = adb.shell(f"test -w {q_path}", timeout=3)
    return code == 0


def first_line(value: str) -> str:
    for line in value.splitlines():
        line = line.strip()
        if line:
            return line
    return ""


def classify_value(raw_value: str) -> str:
    value = first_line(raw_value)
    if INTEGER_RE.fullmatch(value):
        return "int"
    if FLOAT_RE.fullmatch(value):
        return "float"

    tokens = value.split()
    if 1 < len(tokens) <= 32 and all(INTEGER_RE.fullmatch(token) for token in tokens):
        return "int_list"

    if len(raw_value.splitlines()) > 1:
        return "multi_line"

    return "text"


def parse_numbers(value: Optional[str]) -> list[int]:
    if not value:
        return []
    return [int(item) for item in INTEGER_RE.findall(value)]


def sibling_path(path: str, name: str) -> str:
    return str(PurePosixPath(path).parent / name)


def infer_range(adb: Adb, path: str, value_type: str) -> tuple[Optional[float], Optional[float], str]:
    if value_type not in {"int", "float"}:
        return None, None, ""

    base_name = PurePosixPath(path).name

    if base_name in {"scaling_min_freq", "scaling_max_freq"}:
        freqs = parse_numbers(read_remote_file(adb, sibling_path(path, "scaling_available_frequencies")))
        if freqs:
            return min(freqs), max(freqs), "scaling_available_frequencies"

    if base_name in {"min_freq", "max_freq"}:
        freqs = parse_numbers(read_remote_file(adb, sibling_path(path, "available_frequencies")))
        if freqs:
            return min(freqs), max(freqs), "available_frequencies"

    known_ranges = [
        (r"/proc/sys/vm/swappiness$", 0, 100, "linux_vm_range"),
        (r"/proc/sys/vm/dirty_background_ratio$", 0, 100, "linux_vm_range"),
        (r"/proc/sys/vm/dirty_ratio$", 0, 100, "linux_vm_range"),
        (r"/proc/sys/kernel/sched_migration_cost_ns$", 500_000, 2_000_000, "project_plan_range"),
        (r"/proc/sys/kernel/sched_cfs_bandwidth_slice_us$", 1_000, 100_000, "conservative_kernel_range"),
        (r"/proc/sys/kernel/sched_rt_period_us$", 100_000, 1_000_000, "conservative_kernel_range"),
        (r"/proc/sys/kernel/sched_rt_runtime_us$", -1, 1_000_000, "conservative_kernel_range"),
    ]

    for pattern, min_value, max_value, source in known_ranges:
        if re.search(pattern, path):
            return min_value, max_value, source

    return None, None, ""


def should_skip(path: str) -> bool:
    name = PurePosixPath(path).name
    if EXCLUDED_NAME_RE.search(name):
        return True
    if "/power/" in path or "/thermal/" in path:
        return True
    return False


def build_reason(path: str, value_type: str, writable: bool, range_source: str) -> tuple[bool, str]:
    name = PurePosixPath(path).name
    reasons: list[str] = []

    if value_type not in {"int", "float"}:
        return False, f"not numeric scalar: {value_type}"

    if DANGEROUS_NAME_RE.search(name):
        return False, "dangerous/high impact control node"

    if not writable:
        reasons.append("not writable by current adb shell")

    if range_source:
        reasons.append(f"range inferred from {range_source}")
    else:
        reasons.append("numeric but no safe range inferred")

    interesting = any(
        marker in path
        for marker in (
            "/cpufreq/",
            "/devfreq/",
            "/proc/sys/kernel/sched_",
            "/proc/sys/vm/",
            "/dev/stune/",
            "/dev/cpuctl/",
            "/dev/cpuset/",
        )
    )
    if interesting:
        reasons.append("scheduling/performance related path")

    recommend = writable and bool(range_source) and interesting
    return recommend, "; ".join(reasons)


def discover(adb: Adb, dirs: list[str], max_depth: int) -> list[Tunable]:
    paths: list[str] = []
    seen: set[str] = set()
    for root in dirs:
        for path in list_remote_files(adb, root, max_depth):
            if path not in seen:
                seen.add(path)
                paths.append(path)

    tunables: list[Tunable] = []
    for path in sorted(paths):
        if should_skip(path):
            continue

        raw_value = read_remote_file(adb, path)
        if raw_value is None:
            continue

        value = first_line(raw_value)
        if len(value) > 120:
            continue

        value_type = classify_value(raw_value)
        writable = is_writable(adb, path)
        suggested_min, suggested_max, range_source = infer_range(adb, path, value_type)
        recommend, reason = build_reason(path, value_type, writable, range_source)

        tunables.append(
            Tunable(
                path=path,
                name=PurePosixPath(path).name,
                value=value,
                value_type=value_type,
                writable=writable,
                suggested_min=suggested_min,
                suggested_max=suggested_max,
                range_source=range_source,
                recommend=recommend,
                reason=reason,
            )
        )

    return tunables


def print_table(title: str, items: list[Tunable], limit: int) -> None:
    print(f"\n=== {title} ({len(items)}) ===")
    if not items:
        print("(none)")
        return

    rows = items[:limit]
    header = f"{'w':1} {'type':8} {'value':14} {'range':22} path"
    print(header)
    print("-" * len(header))
    for item in rows:
        range_text = ""
        if item.suggested_min is not None and item.suggested_max is not None:
            range_text = f"{item.suggested_min:g}..{item.suggested_max:g}"
        print(
            f"{'Y' if item.writable else 'N':1} "
            f"{item.value_type[:8]:8} "
            f"{item.value[:14]:14} "
            f"{range_text[:22]:22} "
            f"{item.path}"
        )

    if len(items) > limit:
        print(f"... {len(items) - limit} more omitted; use --limit {len(items)} to print all.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan Android sysfs/procfs nodes and list Bayesian-optimization candidates."
    )
    parser.add_argument(
        "--dirs",
        nargs="+",
        default=DEFAULT_DIRS,
        help="Remote directories/files to scan. Default: common CPU/devfreq/procfs/cgroup paths.",
    )
    parser.add_argument("--max-depth", type=int, default=4, help="find recursion depth per directory.")
    parser.add_argument("--adb", default="adb", help="adb executable path.")
    parser.add_argument("--serial", help="adb device serial, useful when multiple devices are connected.")
    parser.add_argument("--su", action="store_true", help="run adb shell commands through su -c.")
    parser.add_argument("--limit", type=int, default=80, help="max rows printed per table.")
    parser.add_argument("--show-all", action="store_true", help="also print non-recommended numeric nodes.")
    parser.add_argument("--json", dest="json_path", help="write full discovery result to a JSON file.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    adb = Adb(adb_bin=args.adb, serial=args.serial, use_su=args.su)

    code, device_state, err = adb.shell("getprop ro.product.model; id", timeout=6)
    if code != 0:
        print("ADB shell failed. Please check device connection.", file=sys.stderr)
        if err:
            print(err, file=sys.stderr)
        return 1

    print("=== Android Tunable Discovery ===")
    print(device_state)
    print(f"scan_dirs: {', '.join(args.dirs)}")
    print(f"max_depth: {args.max_depth}, su: {args.su}")

    tunables = discover(adb, args.dirs, args.max_depth)
    recommended = [item for item in tunables if item.recommend]
    numeric = [item for item in tunables if item.value_type in {"int", "float"}]
    writable_numeric = [item for item in numeric if item.writable]

    print_table("Recommended optimization candidates", recommended, args.limit)
    print_table("Writable numeric nodes", writable_numeric, args.limit)
    if args.show_all:
        print_table("All numeric nodes", numeric, args.limit)

    output = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "scan_dirs": args.dirs,
        "max_depth": args.max_depth,
        "su": args.su,
        "device": device_state,
        "recommended_count": len(recommended),
        "writable_numeric_count": len(writable_numeric),
        "tunables": [asdict(item) for item in tunables],
    }

    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as file:
            json.dump(output, file, ensure_ascii=False, indent=2)
        print(f"\nJSON written to: {args.json_path}")

    print("\nNext step: paste the Recommended optimization candidates table here.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
