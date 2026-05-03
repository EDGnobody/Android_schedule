# Search Protocol

## Search Query Matrix

Use mixed Chinese and English queries. Combine one project concept, one technical mechanism, and one validation target.

English seeds:

- Android scheduler UI smoothness power reinforcement learning
- Android CFS EAS scheduling game performance frame rate
- mobile game thread scheduling priority manager FPS
- Linux scheduler policy gradient Android smartphone
- Android jank detection Choreographer FrameMetrics SurfaceFlinger RenderThread
- Android Perfetto ftrace eBPF scheduling latency
- Bayesian optimization Android system tuning CPU frequency sched_migration_cost
- mobile edge AI resource scheduling pruning quantization reinforcement learning

Chinese seeds:

- 安卓 流畅度 调度 算法 掉帧
- Android 卡顿检测 Choreographer FrameMetrics
- Linux CFS EAS 调度 安卓 游戏 帧率
- eBPF ftrace Perfetto 安卓 性能监控
- 强化学习 CPU 调度 安卓
- 任务迁移 调度 开销 缓存 失效 安卓
- 线程优先级 游戏 渲染线程 调度

## Source Priority

Prefer sources in this order:

1. Peer-reviewed papers from IEEE, ACM, USENIX, Springer, Elsevier, Wiley, MDPI only when relevant, and official conference proceedings.
2. Chinese academic databases or journal pages: CNKI, WanFang, VIP, journal official sites, university repositories.
3. Official platform documentation: Android Developers, AOSP docs, Linux kernel docs, Perfetto, eBPF, bpftrace, ftrace documentation.
4. arXiv/preprints only when the work is clearly relevant and metadata is stable.
5. Blog posts, GitHub READMEs, vendor docs, and tutorials only for engineering background; do not overuse them as thesis references.

## Screening Rubric

Score each candidate 0-3:

- 3: Directly about Android/mobile scheduling, jank, game FPS, EAS/CFS, RL scheduling, or verified Android tracing.
- 2: About Linux scheduling, eBPF/performance tracing, edge AI deployment, or resource management with a clear bridge to this thesis.
- 1: General mobile systems, optimization, or AI deployment with only a loose connection.
- 0: Unrelated, unverifiable, duplicate, or only matches a keyword.

Prefer score 2-3 items. Include score 1 only when the bibliography still needs background coverage and clearly label why it is secondary.

## Required Final Checks

- Total references >= 20.
- Foreign-language references >= 5.
- Existing five foreign references are counted only after metadata verification.
- Every new entry has at least one authoritative link.
- No duplicate titles, translated duplicates, or same paper from conference/journal versions unless both are intentionally cited.
- Avoid generic object-detection or YOLO references unless the final thesis section explicitly uses them for mobile model deployment.

## Recommended Bibliography Shape

Aim for this distribution when adding references:

- 5-7 Android/Linux scheduling and task migration references.
- 4-5 Android UI fluency, jank, frame metrics, rendering pipeline, game performance references.
- 3-4 tracing/monitoring references: eBPF, ftrace, Perfetto, systrace, system logs.
- 3-4 AI or RL-based resource scheduling references.
- 2-3 model pruning, quantization, or mobile deployment references, only if tied to the AI scheduling component.
- 2-4 Chinese references that cover Android/Linux scheduling, mobile performance optimization, or system monitoring in Chinese thesis style.

## Citation Style

Unless the user specifies another format, output references in GB/T 7714-like style:

- Journal: `[n] Authors. Title[J]. Journal, Year, Volume(Issue): Pages. DOI/URL.`
- Conference: `[n] Authors. Title[C]//Conference. Publisher, Year: Pages. DOI/URL.`
- Book or docs: `[n] Organization/Author. Title[EB/OL]. URL, access date.`

Use Chinese punctuation for Chinese references and preserve official English titles for foreign references.
