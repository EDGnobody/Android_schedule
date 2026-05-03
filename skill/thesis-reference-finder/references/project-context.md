# Project Context

## Thesis

Title: 基于安卓平台面向流畅度的智能感知调度算法研究

Student: 李承远, 软件2203班, U202217233

Advisor: 苏曙光

Task period: 2025-11-27 to 2026-05-20

Workspace: `/Users/satomafuyu/PyCharmMiscProject/毕业设计`

## Source Documents

- Task book: `/Users/satomafuyu/PyCharmMiscProject/毕业设计/docs/模板/基于安卓平台面向流畅度的智能感知调度算法研究 任务书.doc`
- Opening report: `/Users/satomafuyu/PyCharmMiscProject/毕业设计/docs/模板/开题报告.doc`
- Implementation progress: `/Users/satomafuyu/PyCharmMiscProject/毕业设计/docs/项目进展/方案实现.docx`
- Development manual: `/Users/satomafuyu/PyCharmMiscProject/毕业设计/docs/项目进展/开发手册.docx`
- Existing PDFs: `/Users/satomafuyu/PyCharmMiscProject/毕业设计/docs/参考文献`

## Required Research Content

- Collect system parameters related to Android fluency and study collection techniques, key logs, monitoring tools, and eBPF.
- Study Android/Linux kernel scheduling principles and scheduling-policy modification mechanisms.
- Study fluency-related threads, cooperative thread correlation, and cooperation through shared data such as frame buffers.
- Select, prune, optimize, and deploy AI models under resource constraints.
- Study the relationship between Android/Linux multicore task migration and fluency.

## Current Implementation Progress

The current design has three layers:

- PC/Python plus ADB tuning loop for sysfs/procfs parameters, including `little_freq_max`, `little_freq_min`, `sched_migration_cost_ns`, and `swappiness`; feedback uses battery temperature, current, CPU load, `dumpsys gfxinfo`, and context switches.
- Bayesian optimization demo using `scikit-optimize` to minimize a jank-heavy cost function over bounded scheduling parameters.
- Android Framework jank detection and prewarning through a system service, Choreographer, and FrameMetrics-style monitoring.
- Linux kernel VIP scheduling extension that adds VIP marking, a VIP queue, and a `/proc/vip` interface for key threads.

## Existing Foreign References

These five foreign-language items already appear in `docs/参考文献` or the opening report. Verify metadata before final submission, but do not duplicate them as "new" additions.

1. Machmudi M A, Putra Y W S, Naim A G. Proximal Policy Optimization for Adaptive Resource Allocation in Mobile OS Kernels: Enhancing Multitasking Efficiency. Jurnal Teknik Informatika (JUTIF), 2025, 6(6): 5621-5631.
2. Han J, Lee S. Performance Improvement of Linux CPU Scheduler Using Policy Gradient Reinforcement Learning for Android Smartphones. IEEE Access, 2020, 8: 11031-11045.
3. Dou X, Liu L, Xiao L. An Intelligent Scheduling Approach on Mobile OS for Optimizing UI Smoothness and Power. ACM Transactions on Architecture and Code Optimization, 2025, 22(1): Article 12.
4. Basha S J, Shaik S, Nagori N, et al. Mobile Gaming Experience: An Approach based on Thread Scheduler & Thread Priority Manager. 2023 IEEE 30th International Conference on High Performance Computing, Data, and Analytics (HiPC), 2023: 31-40.
5. Real-Time Object Detection and Recognition in Embedded Systems Using Open-Source Computer Vision Frameworks. This existing PDF is foreign-language, but it is weakly related to the thesis unless the final paper discusses edge model deployment as a supporting technique. Prefer replacing or down-ranking it if enough stronger foreign references are found.
