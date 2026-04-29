# Project Brief

## Source Materials

- Task book: `/Users/satomafuyu/Documents/2026毕业设计/基于安卓平台面向流畅度的智能感知调度算法研究 任务书.doc`
- Development manual: `/Users/satomafuyu/Documents/2026毕业设计/开发手册.docx`
- Current implementation plan: `/Users/satomafuyu/Documents/2026毕业设计/方案实现.docx`
- Project workspace: `/Users/satomafuyu/PyCharmMiscProject/毕业设计`

## Graduation Project

Title: 基于安卓平台面向流畅度的智能感知调度算法研究

Student: 李承远, 软件2203班, U202217233

Advisor: 苏曙光

Task period: 2025-11-27 to 2026-05-20

## Required Research Content

- Research system parameters related to fluency and their collection techniques.
- Study key system logs, mainstream monitoring tools, and eBPF technology.
- Study Android/Linux kernel scheduling principles and scheduling-policy modification mechanisms.
- Study threads related to fluency, cooperative thread correlation, and cooperation mechanisms such as shared frame buffers.
- Select, prune, optimize, and deploy AI models under resource constraints.
- Study relationships between Android/Linux multicore task migration and fluency.

## Required Deliverable Direction

Design and implement a scheduling algorithm and software for Android phones or tablets. The system should intelligently sense load, scene, and key parameters, then adjust scheduling strategy so low-spec hardware can remain sufficiently fluent when users play mainstream heavy games.

## Current Architecture

The current solution is a three-layer architecture:

- User-space AI adaptive tuning: PC-side Python plus ADB controls Android sysfs/procfs nodes, collects metrics, and runs Bayesian optimization demos.
- Android Framework jank detection and prewarning: system service monitors FPS/frame timing and triggers temporary CPU frequency or scheduling boosts.
- Linux kernel VIP scheduling: CFS is extended with VIP thread marking and a VIP queue so key threads receive lower scheduling latency.
