---
name: android-fluency-scheduler
description: Support development of the graduation project "基于安卓平台面向流畅度的智能感知调度算法研究". Use when working on Android/Linux fluency-aware scheduling, ADB/sysfs/procfs data collection, Bayesian or lightweight AI tuning, Framework jank detection services, Linux kernel VIP scheduling, eBPF/ftrace tracing, RK Android builds, project documentation, experiments, or thesis implementation plans for this repository.
---

# Android Fluency Scheduler

## Core Workflow

When this skill is invoked, first identify whether the request is about one of four tracks:

1. **PC/ADB tuning loop**: Python control plane, ADB communication, sysfs/procfs node reads/writes, gfxinfo parsing, Bayesian optimization, reward/cost design.
2. **Android Framework jank sensing**: system service, AIDL/Manager wiring, Choreographer or FrameMetrics monitoring, temporary boost actions.
3. **Linux kernel VIP scheduling**: task_struct flags, CFS runqueue changes, VIP entity queue, `/proc/vip` interface, scheduler validation.
4. **Project workflow or writing**: Android source setup, build/flash commands, eadb/bpftrace/ftrace usage, thesis/development-manual consistency.

Load only the relevant reference file:

- `references/project-brief.md`: project goals, hard requirements, source document locations.
- `references/implementation-notes.md`: technical design already drafted and project-specific constants.
- `references/dev-workflow.md`: Android build, flash, git, ADB, eadb, bpftrace, and ftrace notes.

## Development Guardrails

- Preserve the graduation project direction: Android device fluency under heavy workloads, especially low hardware configuration and mainstream heavy games.
- Prefer incremental, measurable experiments over broad rewrites. Each scheduling change should name the observed metric, action space, safety bound, and rollback path.
- Treat writes to `/sys`, `/proc/sys`, and custom `/proc` interfaces as risky. Read and back up original values before writing, validate after writing, and restore values after experiments unless the user explicitly asks to keep them.
- For model or algorithm changes, keep the first working path simple: deterministic ADB helpers, bounded action space, short sampling window, logged metrics, repeatable random seed.
- For Framework changes, keep class/package paths and build integration explicit. Check AIDL, Manager, Service, SystemServer registration, SystemServiceRegistry, boot jar allowlist, SELinux implications, and `make update-api`.
- For kernel changes, account for scheduler locking, task lifetime, runqueue consistency, duplicate VIP queue entries, enqueue/dequeue symmetry, and failure paths before changing CFS behavior.
- When writing documentation, align wording with the existing three-part architecture: AI adaptive tuning, real-time jank detection/prewarning, and VIP scheduling for key threads.

## Useful Script

Use `scripts/adb_fluency_probe.py` when a task needs a repeatable starting point for device probing:

```bash
python3 skill/android-fluency-scheduler/scripts/adb_fluency_probe.py list-nodes
python3 skill/android-fluency-scheduler/scripts/adb_fluency_probe.py snapshot --package com.example.game
python3 skill/android-fluency-scheduler/scripts/adb_fluency_probe.py read little_freq_max
python3 skill/android-fluency-scheduler/scripts/adb_fluency_probe.py write swappiness 60 --root
```

Patch the script instead of rewriting ad hoc ADB helpers when adding new project metrics.

## Expected Outputs

For code changes, include:

- What subsystem changed and why.
- The exact metric or behavior being improved.
- How to run or validate it on the Android board/device.
- Any safety assumptions, required root access, or restore steps.

For experiment plans, include:

- Target package/workload.
- Action parameters and bounds.
- State/reward metrics.
- Sampling window and number of rounds.
- Rollback and logging plan.
