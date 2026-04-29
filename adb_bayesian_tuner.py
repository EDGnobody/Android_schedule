import subprocess
import time
import re
import warnings

try:
    from skopt import gp_minimize
    from skopt.space import Integer
    from skopt.utils import use_named_args
except ImportError as exc:
    raise SystemExit(
        "缺少贝叶斯优化依赖 scikit-optimize。\n"
        "请先在项目根目录执行：python3 -m pip install -r requirements.txt"
    ) from exc

warnings.filterwarnings("ignore", category=UserWarning)

# ==========================================
# 0. 核心配置区
# ==========================================
TARGET_PACKAGE = "com.ss.android.ugc.aweme"  # 抖音包名

NODES_RW = {
    "little_freq_max": "/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq",
    "little_freq_min": "/sys/devices/system/cpu/cpu0/cpufreq/scaling_min_freq",
    "migration_cost": "/proc/sys/kernel/sched_migration_cost_ns",
    "swappiness": "/proc/sys/vm/swappiness"
}


def adb_shell(cmd):
    """执行 ADB 命令"""
    try:
        result = subprocess.run(f"adb shell \"{cmd}\"", shell=True, capture_output=True, text=True, timeout=2)
        return result.stdout.strip()
    except Exception:
        return ""


def write_node(path, value):
    adb_shell(f"echo {value} > {path}")


# ==========================================
# 1. 状态感知与数据拉取
# ==========================================
def get_cpu_load():
    """获取全局 CPU 负载百分比 (0~100)"""
    stat_out = adb_shell("head -n 1 /proc/stat")
    if not stat_out: return 0.0
    parts = stat_out.split()[1:]
    total = sum(map(int, parts))
    idle = int(parts[3])
    load_percent = 100 * (1 - (idle / total)) if total > 0 else 0
    return round(load_percent, 2)


def get_gfxinfo(pkg_name):
    """
    通过 dumpsys gfxinfo 获取渲染总帧数和掉帧数
    返回: (total_frames, janky_frames)
    """
    out = adb_shell(f"dumpsys gfxinfo {pkg_name}")
    total_frames = 0
    janky_frames = 0

    # 提取渲染总帧数
    match_total = re.search(r'Total frames rendered:\s+(\d+)', out)
    if match_total:
        total_frames = int(match_total.group(1))

    # 提取掉帧数 (Janky frames)
    match_jank = re.search(r'Janky frames:\s+(\d+)', out)
    if match_jank:
        janky_frames = int(match_jank.group(1))

    return total_frames, janky_frames


# ==========================================
# 2. 定义安卓调度参数搜索空间 (Search Space)
# ==========================================
space = [
    Integer(1200000, 1800000, name='little_freq_max'),
    Integer(300000, 800000, name='little_freq_min'),
    Integer(500000, 2000000, name='migration_cost'),
    Integer(20, 80, name='swappiness')
]


# ==========================================
# 3. 目标函数 (Cost Function - 核心调优逻辑)
# ==========================================
@use_named_args(space)
def android_scheduling_objective(little_freq_max, little_freq_min, migration_cost, swappiness):
    # 安全锁：确保 max >= min
    if little_freq_max < little_freq_min:
        little_freq_max, little_freq_min = little_freq_min, little_freq_max

    print(
        f"\n[下发参数] 小核Max: {little_freq_max} | 小核Min: {little_freq_min} | 迁移: {migration_cost} | Swap: {swappiness}")

    # 1. 抓取下发前的初始帧数状态
    total_start, jank_start = get_gfxinfo(TARGET_PACKAGE)

    # 2. 下发参数到真机
    write_node(NODES_RW["little_freq_max"], little_freq_max)
    write_node(NODES_RW["little_freq_min"], little_freq_min)
    write_node(NODES_RW["migration_cost"], migration_cost)
    write_node(NODES_RW["swappiness"], swappiness)

    # 3. 等待采样窗口 (2秒钟，让抖音在此期间渲染视频)
    time_window = 2.0
    time.sleep(time_window)

    # 4. 抓取下发后的帧数状态与 CPU 负载
    total_end, jank_end = get_gfxinfo(TARGET_PACKAGE)
    cpu_load = get_cpu_load()

    # 计算 2 秒内的增量帧数
    # 使用 max(0, x) 防止 dumpsys 内部计数器重置导致出现负数
    delta_total = max(0, total_end - total_start)
    delta_jank = max(0, jank_end - jank_start)

    # 计算真实 FPS 和 掉帧率
    fps = delta_total / time_window

    if delta_total > 0:
        jank_rate = (delta_jank / delta_total) * 100.0
    else:
        # 如果抖音在 2 秒内 1 帧都没渲染，说明卡死了或者切到了后台
        # 给一个极端的惩罚值 (例如等效于 50% 的严重掉帧)
        jank_rate = 50.0

    print(f"  └─> [系统反馈] 平均 FPS: {fps:.1f} | 掉帧率: {jank_rate:.2f}% | CPU负载: {cpu_load}%")

    # ---------------------------------------------------------
    # 5. 分数对齐与奖励计算 (量级对齐)
    # ---------------------------------------------------------
    # 量纲：jank_rate (0~100) | cpu_load (0~100)

    # 卡顿惩罚高：权重设为 20.0
    # (即：1% 的掉帧会增加 20 分的 Cost)
    jank_penalty = jank_rate * 20.0

    # 负载惩罚低：权重设为 1.0
    # (即：1% 的负载只增加 1 分的 Cost)
    power_penalty = cpu_load * 1.0

    total_cost = jank_penalty + power_penalty

    print(f"  └─> [综合损失分] Cost: {total_cost:.2f} (卡顿罚分:{jank_penalty:.1f}, 负载罚分:{power_penalty:.1f})")
    return total_cost


# ==========================================
# 4. 启动贝叶斯优化引擎
# ==========================================
if __name__ == "__main__":
    print("=== 开始 Android 智能调度参数寻优 (基于高斯过程) ===\n")
    print(f"目标包名: {TARGET_PACKAGE}")
    print("策略预设: 极度厌恶卡顿 (掉帧权重x20)，容忍负载升高 (负载权重x1)\n")
    print("请确保手机屏幕亮起，并且正在播放视频...")
    time.sleep(3)  # 给测试人员准备时间

    # gp_minimize 在内部使用代理模型不断逼近全局最优解
    result = gp_minimize(
        func=android_scheduling_objective,
        dimensions=space,
        n_calls=15,  # 总共尝试 15 轮
        n_random_starts=5,  # 前 5 次进行全域随机盲测
        random_state=1024
    )

    print("\n" + "=" * 45)
    print("=== 贝叶斯寻优圆满结束 ===")
    print("=" * 45)
    print(f" 最小化损失分 (Best Cost): {result.fun:.2f}")
    print(f"最优 小核Max频率: {result.x[0]}")
    print(f"最优 小核Min频率: {result.x[1]}")
    print(f"最优 任务迁移成本: {result.x[2]}")
    print(f"最优 内存交换倾向: {result.x[3]}")
    print("\n(最优参数已被保留在开发板中，无需还原)")

    # 固化最优参数
    write_node(NODES_RW["little_freq_max"], result.x[0])
    write_node(NODES_RW["little_freq_min"], result.x[1])
    write_node(NODES_RW["migration_cost"], result.x[2])
    write_node(NODES_RW["swappiness"], result.x[3])
