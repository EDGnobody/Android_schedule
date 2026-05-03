#!/usr/bin/env python3
"""Bayesian optimizer for Android fluency-related scheduler tunables."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import warnings
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

warnings.filterwarnings("ignore", category=UserWarning)


DEFAULT_PACKAGE = "com.ss.android.ugc.aweme"
DEFAULT_SAMPLE_WINDOW = 2.0
DEFAULT_RANDOM_STATE = 1024


@dataclass(frozen=True)
class TunableParam:
    key: str
    path: str
    search_min: int
    search_max: int
    purpose: str
    is_frequency: bool = False


TUNABLE_PARAMS = [
    TunableParam(
        key="policy0_min_freq",
        path="/sys/devices/system/cpu/cpufreq/policy0/scaling_min_freq",
        search_min=408_000,
        search_max=1_008_000,
        purpose="小核频率下限，减少轻负载和突发 UI 任务升频延迟",
        is_frequency=True,
    ),
    TunableParam(
        key="policy0_max_freq",
        path="/sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq",
        search_min=1_200_000,
        search_max=1_800_000,
        purpose="小核频率上限，平衡基础性能与功耗",
        is_frequency=True,
    ),
    TunableParam(
        key="policy4_min_freq",
        path="/sys/devices/system/cpu/cpufreq/policy4/scaling_min_freq",
        search_min=408_000,
        search_max=1_200_000,
        purpose="第一组大核频率下限，降低游戏主线程/渲染线程突发卡顿",
        is_frequency=True,
    ),
    TunableParam(
        key="policy4_max_freq",
        path="/sys/devices/system/cpu/cpufreq/policy4/scaling_max_freq",
        search_min=1_608_000,
        search_max=2_256_000,
        purpose="第一组大核频率上限，控制重负载峰值性能",
        is_frequency=True,
    ),
    TunableParam(
        key="policy6_min_freq",
        path="/sys/devices/system/cpu/cpufreq/policy6/scaling_min_freq",
        search_min=408_000,
        search_max=1_200_000,
        purpose="第二组大核频率下限，支撑持续高负载场景",
        is_frequency=True,
    ),
    TunableParam(
        key="policy6_max_freq",
        path="/sys/devices/system/cpu/cpufreq/policy6/scaling_max_freq",
        search_min=1_608_000,
        search_max=2_256_000,
        purpose="第二组大核频率上限，控制高负载性能与热风险",
        is_frequency=True,
    ),
    TunableParam(
        key="migration_cost",
        path="/proc/sys/kernel/sched_migration_cost_ns",
        search_min=500_000,
        search_max=2_000_000,
        purpose="任务跨核迁移成本，影响缓存局部性和负载均衡",
    ),
    TunableParam(
        key="swappiness",
        path="/proc/sys/vm/swappiness",
        search_min=20,
        search_max=100,
        purpose="内存交换倾向，影响内存压力和 ZRAM 交换",
    ),
]

PARAM_BY_KEY = {param.key: param for param in TUNABLE_PARAMS}
WRITE_ORDER = [
    "policy0_max_freq",
    "policy0_min_freq",
    "policy4_max_freq",
    "policy4_min_freq",
    "policy6_max_freq",
    "policy6_min_freq",
    "migration_cost",
    "swappiness",
]


@dataclass
class CommandResult:
    stdout: str
    stderr: str
    returncode: int


@dataclass
class MetricSample:
    timestamp: float
    total_frames: Optional[int]
    janky_frames: Optional[int]
    cpu_stat: Optional[list[int]]
    context_switches: Optional[int]
    battery_temp: Optional[int]
    current_now: Optional[int]


class AdbClient:
    def __init__(
        self,
        adb_bin: str = "adb",
        serial: Optional[str] = None,
        root: bool = False,
        timeout: float = 5.0,
    ) -> None:
        self.adb_bin = adb_bin
        self.serial = serial
        self.root = root
        self.timeout = timeout

    def shell(self, command: str, *, timeout: Optional[float] = None) -> CommandResult:
        args = [self.adb_bin]
        if self.serial:
            args.extend(["-s", self.serial])
        args.append("shell")
        if self.root:
            args.extend(["su", "-c", command])
        else:
            args.append(command)

        try:
            completed = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout,
                check=False,
            )
        except FileNotFoundError:
            return CommandResult("", f"adb not found: {self.adb_bin}", 127)
        except subprocess.TimeoutExpired:
            return CommandResult("", f"timeout after {timeout or self.timeout}s", 124)

        return CommandResult(
            stdout=completed.stdout.strip(),
            stderr=completed.stderr.strip(),
            returncode=completed.returncode,
        )


def parse_first_int(text: str) -> Optional[int]:
    match = re.search(r"-?\d+", text)
    return int(match.group(0)) if match else None


def parse_proc_stat(text: str) -> Optional[list[int]]:
    line = text.splitlines()[0].strip() if text.strip() else ""
    if not line.startswith("cpu "):
        return None
    parts = line.split()[1:]
    if len(parts) < 4:
        return None
    try:
        return [int(part) for part in parts]
    except ValueError:
        return None


def cpu_load_between(before: Optional[list[int]], after: Optional[list[int]]) -> Optional[float]:
    if not before or not after or len(before) != len(after):
        return None
    deltas = [max(0, end - start) for start, end in zip(before, after)]
    total_delta = sum(deltas)
    idle_delta = deltas[3]
    if total_delta <= 0:
        return None
    return round(100 * (1 - idle_delta / total_delta), 2)


def normalize_battery_temp(raw_value: Optional[int]) -> Optional[float]:
    if raw_value is None:
        return None
    if abs(raw_value) > 1000:
        return round(raw_value / 1000.0, 2)
    if abs(raw_value) > 100:
        return round(raw_value / 10.0, 2)
    return float(raw_value)


def metric_delta(before: Optional[int], after: Optional[int]) -> int:
    if before is None or after is None:
        return 0
    return max(0, after - before)


def load_skopt():
    try:
        from skopt import gp_minimize
        from skopt.space import Integer
    except ImportError as exc:
        raise SystemExit(
            "缺少贝叶斯优化依赖 scikit-optimize。\n"
            "请先在项目根目录执行：python3 -m pip install -r requirements.txt"
        ) from exc
    return gp_minimize, Integer


class AndroidBayesianTuner:
    def __init__(
        self,
        adb: AdbClient,
        package: str,
        sample_window: float,
        log_path: Path,
        restore_each_round: bool,
    ) -> None:
        self.adb = adb
        self.package = package
        self.sample_window = sample_window
        self.log_path = log_path
        self.restore_each_round = restore_each_round
        self.round_index = 0
        self.original_values: dict[str, Optional[int]] = {}
        self.available_frequencies: dict[str, list[int]] = {}

    def read_node(self, path: str) -> Optional[int]:
        result = self.adb.shell(f"cat {path}", timeout=3.0)
        if result.returncode != 0:
            return None
        return parse_first_int(result.stdout)

    def write_node(self, path: str, value: int) -> bool:
        result = self.adb.shell(f"echo {value} > {path}", timeout=3.0)
        if result.returncode != 0:
            return False
        error_text = f"{result.stdout}\n{result.stderr}".lower()
        return "permission denied" not in error_text and "invalid argument" not in error_text

    def read_available_frequencies(self, param: TunableParam) -> list[int]:
        if not param.is_frequency:
            return []
        base_dir = param.path.rsplit("/", 1)[0]
        result = self.adb.shell(f"cat {base_dir}/scaling_available_frequencies", timeout=3.0)
        if result.returncode != 0:
            return []
        values = [int(item) for item in re.findall(r"\d+", result.stdout)]
        return sorted(set(values))

    def snap_value(self, key: str, value: int) -> int:
        param = PARAM_BY_KEY[key]
        value = max(param.search_min, min(param.search_max, int(value)))
        freqs = self.available_frequencies.get(key, [])
        valid_freqs = [freq for freq in freqs if param.search_min <= freq <= param.search_max]
        if not valid_freqs:
            return value
        return min(valid_freqs, key=lambda freq: abs(freq - value))

    def normalize_action(self, raw_action: dict[str, int]) -> dict[str, int]:
        action = {key: self.snap_value(key, value) for key, value in raw_action.items()}
        for policy in ("policy0", "policy4", "policy6"):
            min_key = f"{policy}_min_freq"
            max_key = f"{policy}_max_freq"
            if action[min_key] > action[max_key]:
                action[min_key], action[max_key] = action[max_key], action[min_key]
        return action

    def apply_action(self, action: dict[str, int]) -> tuple[dict[str, Optional[int]], dict[str, bool]]:
        after_values: dict[str, Optional[int]] = {}
        write_success: dict[str, bool] = {}
        for key in WRITE_ORDER:
            param = PARAM_BY_KEY[key]
            target = action[key]
            write_success[key] = self.write_node(param.path, target)
            time.sleep(0.05)
            after_values[key] = self.read_node(param.path)
        return after_values, write_success

    def restore_original_values(self) -> dict[str, object]:
        restored: dict[str, object] = {}
        for key in WRITE_ORDER:
            original = self.original_values.get(key)
            if original is None:
                restored[key] = {"target": None, "success": False, "after": None}
                continue
            param = PARAM_BY_KEY[key]
            success = self.write_node(param.path, original)
            time.sleep(0.05)
            restored[key] = {
                "target": original,
                "success": success,
                "after": self.read_node(param.path),
            }
        return restored

    def collect_metric_sample(self) -> MetricSample:
        gfxinfo = self.adb.shell(f"dumpsys gfxinfo {self.package}", timeout=8.0)
        total_frames = None
        janky_frames = None
        total_match = re.search(r"Total frames rendered:\s+(\d+)", gfxinfo.stdout)
        if total_match:
            total_frames = int(total_match.group(1))
        jank_match = re.search(r"Janky frames:\s+(\d+)", gfxinfo.stdout)
        if jank_match:
            janky_frames = int(jank_match.group(1))

        cpu_stat = parse_proc_stat(self.adb.shell("head -n 1 /proc/stat", timeout=3.0).stdout)
        context_switches = parse_first_int(self.adb.shell("grep '^ctxt' /proc/stat", timeout=3.0).stdout)
        battery_temp = parse_first_int(
            self.adb.shell("cat /sys/class/power_supply/battery/temp 2>/dev/null", timeout=3.0).stdout
        )
        current_now = parse_first_int(
            self.adb.shell("cat /sys/class/power_supply/battery/current_now 2>/dev/null", timeout=3.0).stdout
        )
        return MetricSample(
            timestamp=time.time(),
            total_frames=total_frames,
            janky_frames=janky_frames,
            cpu_stat=cpu_stat,
            context_switches=context_switches,
            battery_temp=battery_temp,
            current_now=current_now,
        )

    def compute_cost(self, before: MetricSample, after: MetricSample) -> dict[str, Optional[float]]:
        delta_total = metric_delta(before.total_frames, after.total_frames)
        delta_jank = metric_delta(before.janky_frames, after.janky_frames)
        elapsed = max(0.001, after.timestamp - before.timestamp)
        fps = round(delta_total / elapsed, 2)
        if delta_total > 0:
            jank_rate = round((delta_jank / delta_total) * 100.0, 4)
        else:
            jank_rate = 50.0

        cpu_load = cpu_load_between(before.cpu_stat, after.cpu_stat)
        context_delta = None
        if before.context_switches is not None and after.context_switches is not None:
            context_delta = max(0, after.context_switches - before.context_switches)

        temp_c = normalize_battery_temp(after.battery_temp)
        thermal_penalty = 0.0
        if temp_c is not None and temp_c > 45.0:
            thermal_penalty = round((temp_c - 45.0) * 5.0, 3)

        cpu_penalty = cpu_load if cpu_load is not None else 100.0
        cost = round(jank_rate * 20.0 + cpu_penalty + thermal_penalty, 4)

        return {
            "elapsed": round(elapsed, 3),
            "delta_total_frames": float(delta_total),
            "delta_janky_frames": float(delta_jank),
            "fps": fps,
            "jank_rate": jank_rate,
            "cpu_load": cpu_load,
            "context_switch_delta": float(context_delta) if context_delta is not None else None,
            "battery_temp_c": temp_c,
            "thermal_penalty": thermal_penalty,
            "cost": cost,
        }

    def append_log(self, record: dict[str, object]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    def prepare(self) -> None:
        self.original_values = {param.key: self.read_node(param.path) for param in TUNABLE_PARAMS}
        self.available_frequencies = {
            param.key: self.read_available_frequencies(param) for param in TUNABLE_PARAMS if param.is_frequency
        }

        missing = [key for key, value in self.original_values.items() if value is None]
        if missing:
            raise RuntimeError(f"无法读取这些节点的原始值: {', '.join(missing)}")

        self.append_log(
            {
                "event": "prepare",
                "timestamp": time.time(),
                "package": self.package,
                "sample_window": self.sample_window,
                "restore_each_round": self.restore_each_round,
                "params": [asdict(param) for param in TUNABLE_PARAMS],
                "original_values": self.original_values,
                "available_frequencies": self.available_frequencies,
            }
        )

    def objective(self, values: list[int]) -> float:
        self.round_index += 1
        raw_action = {param.key: int(value) for param, value in zip(TUNABLE_PARAMS, values)}
        action = self.normalize_action(raw_action)

        print(f"\n[第 {self.round_index:02d} 轮] 下发参数")
        for key in WRITE_ORDER:
            print(f"  {key}: {action[key]}")

        before = self.collect_metric_sample()
        after_write_values, write_success = self.apply_action(action)
        failed_keys = [key for key, success in write_success.items() if not success]

        if failed_keys:
            cost = 10_000.0
            metrics = {
                "elapsed": 0.0,
                "delta_total_frames": 0.0,
                "delta_janky_frames": 0.0,
                "fps": 0.0,
                "jank_rate": 100.0,
                "cpu_load": None,
                "context_switch_delta": None,
                "battery_temp_c": None,
                "thermal_penalty": 0.0,
                "cost": cost,
            }
            after = self.collect_metric_sample()
            print(f"  -> 写入失败: {', '.join(failed_keys)}，本轮记为高损失")
        else:
            time.sleep(self.sample_window)
            after = self.collect_metric_sample()
            metrics = self.compute_cost(before, after)
            cost = float(metrics["cost"] if metrics["cost"] is not None else 10_000.0)
            print(
                "  -> "
                f"FPS: {metrics['fps']:.2f} | "
                f"掉帧率: {metrics['jank_rate']:.2f}% | "
                f"CPU负载: {metrics['cpu_load']}% | "
                f"温度: {metrics['battery_temp_c']}℃ | "
                f"Cost: {cost:.2f}"
            )

        restore_status: Optional[dict[str, object]] = None
        if self.restore_each_round:
            restore_status = self.restore_original_values()

        self.append_log(
            {
                "event": "round",
                "round": self.round_index,
                "timestamp": time.time(),
                "package": self.package,
                "raw_action": raw_action,
                "action": action,
                "after_write_values": after_write_values,
                "write_success": write_success,
                "failed_keys": failed_keys,
                "before": asdict(before),
                "after": asdict(after),
                "metrics": metrics,
                "restore_status": restore_status,
            }
        )
        return cost


def build_search_space(integer_cls) -> list[object]:
    return [
        integer_cls(param.search_min, param.search_max, name=param.key)
        for param in TUNABLE_PARAMS
    ]


def default_log_path() -> Path:
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    return Path(f"bayesian_tuning_{timestamp}.jsonl")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", default=DEFAULT_PACKAGE, help="目标应用包名。")
    parser.add_argument("--adb", default="adb", help="adb 可执行文件路径。")
    parser.add_argument("--serial", help="多设备连接时指定 adb serial。")
    parser.add_argument("--root", action="store_true", help="通过 su -c 读写节点。")
    parser.add_argument("--calls", type=int, default=20, help="贝叶斯优化总轮数。")
    parser.add_argument("--random-starts", type=int, default=6, help="随机探索轮数。")
    parser.add_argument("--sample-window", type=float, default=DEFAULT_SAMPLE_WINDOW, help="每轮采样秒数。")
    parser.add_argument("--prepare-seconds", type=float, default=3.0, help="开始前等待测试人员准备的秒数。")
    parser.add_argument("--random-state", type=int, default=DEFAULT_RANDOM_STATE, help="随机种子。")
    parser.add_argument("--log", type=Path, default=default_log_path(), help="JSONL 日志路径。")
    parser.add_argument("--keep-best", action="store_true", help="结束后保留最优参数；默认恢复原始值。")
    parser.add_argument(
        "--no-restore-each-round",
        dest="restore_each_round",
        action="store_false",
        default=True,
        help="每轮采样后不立即恢复原始值，只在程序结束时恢复或保留最优值。",
    )
    return parser


def print_selected_params() -> None:
    print("本次选择 8 个训练参数:")
    for param in TUNABLE_PARAMS:
        print(f"  - {param.key}: {param.search_min}..{param.search_max} | {param.purpose}")


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    if args.random_starts > args.calls:
        raise SystemExit("--random-starts 不能大于 --calls")

    adb = AdbClient(adb_bin=args.adb, serial=args.serial, root=args.root)
    identity = adb.shell("id; getprop ro.product.model", timeout=6.0)
    if identity.returncode != 0:
        print("ADB shell failed. 请检查设备连接。", file=sys.stderr)
        if identity.stderr:
            print(identity.stderr, file=sys.stderr)
        return 1

    tuner = AndroidBayesianTuner(
        adb=adb,
        package=args.package,
        sample_window=args.sample_window,
        log_path=args.log,
        restore_each_round=args.restore_each_round,
    )

    print("=== Android 流畅度贝叶斯调参 ===")
    print(identity.stdout)
    print(f"目标包名: {args.package}")
    print(f"日志路径: {args.log}")
    print_selected_params()
    print("\n请确保设备屏幕亮起，目标应用处于前台并运行稳定负载。")
    time.sleep(args.prepare_seconds)

    result = None
    try:
        gp_minimize, integer_cls = load_skopt()
        tuner.prepare()
        result = gp_minimize(
            func=tuner.objective,
            dimensions=build_search_space(integer_cls),
            n_calls=args.calls,
            n_initial_points=args.random_starts,
            random_state=args.random_state,
        )
    finally:
        if result is None or not args.keep_best:
            if tuner.original_values:
                restore_status = tuner.restore_original_values()
                tuner.append_log(
                    {
                        "event": "final_restore",
                        "timestamp": time.time(),
                        "restore_status": restore_status,
                    }
                )

    if result is None:
        return 1

    best_raw_action = {param.key: int(value) for param, value in zip(TUNABLE_PARAMS, result.x)}
    best_action = tuner.normalize_action(best_raw_action)

    if args.keep_best:
        after_write_values, write_success = tuner.apply_action(best_action)
        tuner.append_log(
            {
                "event": "keep_best",
                "timestamp": time.time(),
                "best_action": best_action,
                "after_write_values": after_write_values,
                "write_success": write_success,
            }
        )

    print("\n" + "=" * 52)
    print("=== 贝叶斯寻优结束 ===")
    print("=" * 52)
    print(f"Best Cost: {result.fun:.4f}")
    print("最优参数:")
    for key in WRITE_ORDER:
        print(f"  {key}: {best_action[key]}")
    if args.keep_best:
        print("\n最优参数已保留在设备中。")
    else:
        print("\n已恢复实验前的原始参数。若要保留最优参数，请加 --keep-best。")
    print(f"完整日志: {args.log}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
