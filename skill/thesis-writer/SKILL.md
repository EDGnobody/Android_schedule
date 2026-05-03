---
name: thesis-writer
description: Draft and iteratively revise the graduation thesis for "基于安卓平台面向流畅度的智能感知调度算法研究" from this repository's real sources. Use when Codex needs to summarize docs/参考文献 papers, inspect docs/模板 thesis files, use docs/项目进展 and source code as evidence, create or refine a thesis outline, draft Chinese academic thesis sections, check factual rigor, manage citation placement, or prepare content for the project thesis without inventing unsupported details.
---

# Thesis Writer

## Overview

Use this skill to write the thesis as an evidence-driven, staged collaboration. The thesis must be based on the repository's documents, references, source code, and confirmed user answers; do not draft the whole thesis at once unless the user explicitly asks for that.

Read `references/writing-protocol.md` before drafting substantial thesis content, checking rigor, or asking the user to confirm the structure.

## Source Map

Resolve paths from the project root, normally `/Users/satomafuyu/PyCharmMiscProject/毕业设计`.

- `docs/模板/附件1.2：本科毕业设计（论文）格式示例(20250225修订).doc`: authoritative school formatting attachment for the final thesis. It governs cover, declaration, abstracts, TOC, heading hierarchy, body text, captions, references, appendix, acknowledgements, and Chinese/Latin font pairing.
- `docs/模板/本科生毕业设计论文-模板.doc`: original thesis template and section expectations. Use as structural context, but when formatting conflicts with the 2025 attachment, the attachment governs.
- `docs/模板/开题报告.doc` and `docs/模板/基于安卓平台面向流畅度的智能感知调度算法研究 任务书.doc`: topic scope, objectives, expected deliverables, and constraints.
- `docs/参考文献/`: papers to summarize and cite. Verify what each paper actually supports before using it.
- `docs/项目进展/方案实现.docx` and `docs/项目进展/开发手册.docx`: project progress, implementation plan, and engineering details.
- `adb_bayesian_tuner.py`, `discover_android_tunables.py`, `requirements.txt`: current implementation evidence.
- `skill/android-fluency-scheduler/references/`: project-specific implementation notes and development workflow.
- `skill/thesis-reference-finder/`: use or inspect when the task involves expanding, verifying, or formatting references.

If a required source file is missing, unreadable, or ambiguous, report that limitation and ask the user for the missing information before writing claims that depend on it.

## Core Workflow

1. **Gather evidence first.** Inspect the template, task/opening documents, progress documents, reference PDFs, and relevant source code for the requested thesis part. Load only the files needed for the current step.
2. **Build or revise the outline before drafting.** Propose a thesis chapter/section structure with short bullet points, expected evidence sources, and open questions. Wait for the user's confirmation or correction before writing full prose.
3. **Draft incrementally.** After the outline is confirmed, write one chapter, section, or subsection at a time. Keep each drafting pass small enough for the user to review.
4. **Attach evidence notes.** For each drafted section, state which project files, documents, or references support it, and list unresolved facts separately.
5. **Ask when uncertain.** Ask the user whenever a detail cannot be verified from local materials, such as experiment results, device model, Android version, board/kernel version, actual test data, final implementation status, or school-specific formatting requirements.
6. **Iterate with the user.** Revise the section based on feedback, then move to the next section only after the current direction is clear.

## Rigor Rules

- Never invent experiment data, performance improvements, device specifications, algorithm results, citation metadata, implementation status, or user decisions.
- Distinguish completed work, planned work, design intent, and inferred rationale. Use precise wording such as "本文设计", "当前实现", "计划验证", or "从代码可见" only when supported.
- Cite only sources that were inspected or already verified. If a reference merely seems related by filename, summarize it as unverified until its content is read.
- Do not use a paper to support claims outside its actual scope. Reject or flag weakly related literature rather than forcing it into the thesis.
- When local documents conflict, surface the conflict and ask which version should govern.
- Keep academic wording formal, specific, and restrained. Avoid exaggerated claims such as "显著提升" unless supported by measured results.
- Preserve traceability: every technical claim should be backed by a file, a cited paper, a user confirmation, or an explicitly marked assumption.

## Drafting Outputs

For an outline, include:

- Proposed chapter and section titles.
- One-sentence purpose for each section.
- Main evidence sources.
- Questions that block accurate writing.

For a section draft, include:

- Polished Chinese academic prose matching the thesis topic.
- Citation placeholders only where the cited source has been matched to the claim.
- A short "依据与待确认" note after the draft, unless the user asks for clean thesis text only.

For template or final-document work:

- Inspect the `.doc`/`.docx` template before changing structure.
- Prefer drafting reviewed text first, then applying it to the Word template.
- Use the document-processing workflow when editing or rendering Word files, and visually verify formatting if producing a final `.docx` artifact.
