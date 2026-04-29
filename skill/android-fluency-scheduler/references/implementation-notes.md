# Implementation Notes

## PC/ADB Tuning Loop

Exploration architecture: PC-side Python + ADB communication + Android virtual filesystem nodes (`sysfs`/`procfs`). Use this before deeper Android kernel C/C++ changes.

### Writable Action Nodes

| Name | Path | Purpose |
| --- | --- | --- |
| `little_freq_max` | `/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq` | Limit little-core max frequency and base power. |
| `little_freq_min` | `/sys/devices/system/cpu/cpu0/cpufreq/scaling_min_freq` | Raise little-core floor to avoid burst jank. |
| `migration_cost` | `/proc/sys/kernel/sched_migration_cost_ns` | Control task cross-core migration resistance, cache locality, and load balance. |
| `swappiness` | `/proc/sys/vm/swappiness` | Control memory pressure and ZRAM swap tendency. |

### Read-only State/Reward Signals

| Name | Path or command | Purpose |
| --- | --- | --- |
| `battery_temp` | `/sys/class/power_supply/battery/temp` | Thermal throttling risk. |
| `current_now` | `/sys/class/power_supply/battery/current_now` | Instant power/current. |
| `cpu_load` | Parse `/proc/stat` | Global CPU load. |
| `context_switches` | Parse `ctxt` in `/proc/stat` | Lightweight micro-jank proxy. |
| `gfxinfo` | `dumpsys gfxinfo <package>` | Total rendered frames and janky frames. |

### Safe Read/Write Validation

Use a four-step loop:

1. Read and save original values.
2. Write bounded test values.
3. Read again and validate. CPU frequencies may align to supported discrete frequencies, so accept either exact target value or a changed valid value.
4. Restore original values.

### Bayesian Optimization Demo

Current demo direction:

- Use `scikit-optimize` / `skopt.gp_minimize`.
- Search bounds:
  - `little_freq_max`: 1200000 to 1800000 kHz
  - `little_freq_min`: 300000 to 800000 kHz
  - `migration_cost`: 500000 to 2000000 ns
  - `swappiness`: 20 to 80
- Sampling window: 2 seconds after applying proposed parameters.
- Reward/cost idea: heavily punish jank and lightly punish CPU load.
- Baseline cost formula: `total_cost = jank_rate * 20.0 + cpu_load * 1.0`.
- Demo iteration count: `n_calls=15`, `n_random_starts=5`, `random_state=1024`.

Prefer logging each round as structured data: timestamp, package, action values, before/after frame counts, delta frames, delta jank, jank rate, CPU load, context switches, battery temperature, current, cost, restore status.

## Android Framework Jank Detection

The proposed Framework direction is to add a system service that monitors frame timing and frame-buffer state, identifies or predicts jank, and triggers temporary mitigation such as CPU frequency boost or scheduling priority/VIP boost.

### System Service Wiring Checklist

- AIDL interface under `frameworks/base/core/java/android/os/hust/aidl/cyy`.
- Manager class under `frameworks/base/core/java/com/test/cyy`.
- Service class under `frameworks/base/services/core/java/com/android/server/CyyService.java`.
- Register service in:
  - `frameworks/base/core/java/android/content/Context.java`
  - `frameworks/base/services/java/com/android/server/SystemServer.java`
  - `frameworks/base/core/java/android/app/SystemServiceRegistry.java`
- Update boot jar package allowlist: `build/soong/scripts/check_boot_jars/package_allowed_list.txt`.
- Consider SELinux changes in `system/core/init/selinux.cpp`.
- Run `make update-api` when public/current API artifacts require updates.

### Jank Detection APIs

- Use `Choreographer.FrameCallback` to compare adjacent `doFrame` timestamps. Treat ~16.6 ms as the 60 FPS frame interval and classify longer intervals as dropped frames.
- Use `FrameMetrics` when monitoring an Activity/window path. `OnFrameMetricsAvailableListener` can report frame durations and `dropCountSinceLastInvocation`.
- When detecting dropped frames, log enough context to correlate with thread, stack, package, and mitigation action.

## Linux Kernel VIP Scheduling

The proposed kernel direction is to distinguish key normal threads with a VIP flag and prioritize them through a FIFO VIP queue inside the fair scheduler path.

### Current Design Pieces

- Add `is_vip` to `task_struct`.
- Initialize the field in `init/init_task.c`.
- Add `vip_rq_list_node` and a VIP list head to `struct cfs_rq`.
- Implement enqueue, dequeue, and delete helpers for VIP sched entities.
- Modify `pick_next_task_fair`, `enqueue_task_fair`, and `dequeue_task_fair`.
- Add user-space interface `/proc/vip` to set a process VIP flag with `echo "PID VALUE" > /proc/vip`.

### Review Risks Before Kernel Patches

- Avoid duplicate queue entries for the same scheduling entity.
- Keep enqueue/dequeue/delete symmetric across task migration, sleep, wake, and exit.
- Protect runqueue/list operations with the correct scheduler locks.
- Ensure task lifetime and PID lookup are safe when modifying `task_struct`.
- Avoid starvation of normal tasks; define VIP budget or fallback if needed.
- Prefer Linux kernel list APIs over hand-rolled prev/next pointer manipulation unless matching existing code is required.
- Keep proc permissions conservative during real-device experiments.

## Test Thread Module

The implementation plan includes an Android module test binary idea:

- Add a `.cpp` test file and an `Android.bp`.
- Use a `cc_binary` named `vip_task`.
- Compile with `mm` in the module directory after sourcing build env and choosing `lunch`.
- Expected output path pattern: `out/target/product/<product>/system/bin/...`.
