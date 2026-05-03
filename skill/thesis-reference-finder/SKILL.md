---
name: thesis-reference-finder
description: Find, verify, and organize real references for the graduation thesis "基于安卓平台面向流畅度的智能感知调度算法研究". Use when Codex needs to search Chinese or foreign literature, expand a bibliography to 20+ references, ensure at least 5 foreign-language references, avoid duplicating the user's existing 5 foreign papers, validate citation truthfulness, or format references for this Android/Linux fluency-aware scheduling project.
---

# Thesis Reference Finder

## Core Workflow

Use this workflow for literature search or bibliography cleanup for this thesis.

1. Read `references/project-context.md` first to recover the project topic, required document locations, implementation progress, and the five existing foreign references.
2. Read `references/search-protocol.md` before doing any web search, source screening, or final bibliography formatting.
3. Inspect the current `docs/参考文献` and any user-provided bibliography before adding new items. Preserve verified existing references unless the user asks for replacement.
4. Browse the web for every new candidate reference. Do not invent titles, authors, venues, years, DOIs, page ranges, or URLs from memory.
5. Prefer references that directly support one of the thesis tracks:
   - Android/Linux scheduling, CFS/EAS, task migration, CPU frequency, cgroups, scheduler tunables.
   - Android UI fluency, jank/FPS/frame metrics, SurfaceFlinger, RenderThread, game workloads.
   - eBPF/ftrace/Perfetto/systrace/low-overhead mobile performance monitoring.
   - Reinforcement learning, Bayesian optimization, or lightweight AI for resource scheduling.
   - Model pruning, quantization, or edge/mobile deployment only when tied to scheduling decisions.
6. Keep the final set at 20 or more references. Foreign-language references must be at least 5; the project already has 5, so extra Chinese references can be added only after confirming the existing foreign references remain valid.
7. Exclude weakly related papers such as generic object detection, unrelated YOLO/car material, or AI deployment work with no clear scheduling, system-performance, or mobile resource-management link.

## Verification Rules

- Verify each reference against a reliable source: publisher page, DOI resolver, Crossref, IEEE/ACM/Springer/Elsevier/USENIX/arXiv official page, CNKI/WanFang/VIP, journal site, conference proceedings, Android/Linux official docs, or the project's existing PDF.
- Use at least two independent signals for fragile items when possible, such as DOI plus publisher page, or PDF metadata plus proceedings page.
- If metadata conflicts, report the conflict instead of silently choosing one version.
- Mark any item as "needs manual access check" when the title is visible but the authoritative page is paywalled or inaccessible.
- Never cite search-result snippets as the only source for a reference.

## Output Expectations

For a literature-search result, provide:

- A short project-fit summary.
- A numbered candidate bibliography with citation metadata complete enough for the thesis.
- For each new item: source link, why it fits, and which thesis track it supports.
- A count summary: total references, foreign-language count, Chinese count, new additions, duplicates removed.
- A brief note on any references rejected for being unverifiable or weakly related.

When the user provides a draft reference list, optionally run:

```bash
python3 /Users/satomafuyu/PyCharmMiscProject/毕业设计/skill/thesis-reference-finder/scripts/reference_audit.py path/to/references.txt
```

The audit script checks counts, likely foreign-language entries, DOI/URL presence, and duplicate-looking entries. Treat it as a formatting and coverage check, not as truth verification.
