# Writing Protocol

## Staged Collaboration

Start every substantial thesis task by identifying the current stage:

1. Outline planning.
2. Literature review summarization.
3. Method/design writing.
4. Implementation/progress writing.
5. Experiment/evaluation writing.
6. Formatting or final document assembly.

If the user has not confirmed a thesis structure yet, propose the structure first. Do not continue into full chapter prose until the user approves or revises the structure.

## Evidence Ledger

Maintain a lightweight evidence ledger while working:

- Claim: the sentence-level technical or factual assertion.
- Source: local file path, reference paper, code symbol, or user confirmation.
- Status: verified, inferred, planned, or needs confirmation.

Use the ledger mentally for small tasks. Show it explicitly when drafting important sections, when claims are risky, or when the user asks for strict verification.

## Literature Handling

For each reference paper used in prose:

- Extract its actual problem, method, dataset/experiment context, and conclusion before citing it.
- Map it to one thesis role: background, related work, method inspiration, comparison, metric choice, or limitation.
- Avoid turning unrelated computer-vision or generic AI papers into scheduling evidence unless the paper directly supports mobile performance, system scheduling, resource allocation, or fluency measurement.
- If metadata or content cannot be verified, mark it as "待核验" and do not rely on it for a key claim.

## Project Writing Boundaries

Use local source code and progress documents to describe only what exists or what the user has confirmed.

- Python tuning scripts can support claims about ADB-based parameter discovery, metric collection, Bayesian or adaptive tuning loops, and Android tunable exploration only if the code contains that behavior.
- Project notes can support architecture descriptions, but final implementation status still needs confirmation if the repository does not show completed Android Framework or kernel changes.
- Experiments need real values. If logs, screenshots, tables, or measured results are absent, ask the user for data or draft an experiment design instead of writing results.

## User Questions

Ask concise questions when blocked by missing facts. Prefer one to three targeted questions, for example:

- "论文结构是否采用：绪论、相关技术、需求与总体设计、算法设计与实现、实验与分析、总结展望？"
- "实验设备型号、Android 版本和内核版本分别是什么？"
- "当前项目已经完成到 Python 调参原型、Framework 监测服务、还是 kernel VIP 调度修改？"

When the user answers, treat the answer as a source and keep it consistent in later sections.

## Final Text Hygiene

Before delivering a section:

- Check whether every strong claim has evidence.
- Replace unsupported performance language with neutral wording.
- Ensure terminology is consistent: Android 流畅度、卡顿检测/预警、智能感知调度、关键线程/VIP 调度、ADB 调参、系统参数、贝叶斯优化 or other confirmed algorithm names.
- Keep placeholders explicit, such as "【待补充实验数据】", rather than hiding missing information in fluent prose.

## DOCX Formatting Lock

When editing `docs/模板/本科生毕业设计论文-模板-副本.docx`, preserve the template's existing typography instead of restyling manually.

- The authoritative school attachment is `docs/模板/附件1.2：本科毕业设计（论文）格式示例(20250225修订).doc`. When it conflicts with the older thesis template, follow this attachment.
- Cover: "本科毕业设计[论文]" uses 华文中宋 小初/36 pt bold centered; thesis title uses 黑体 二号/22 pt bold centered; cover date uses 华文中宋 三号/16 pt centered. Keep the cover information table centered, with 16 pt Chinese text; use Times New Roman for Latin letters and numbers.
- Declaration page titles: 黑体 小二/18 pt bold centered. Declaration body and signature lines: 宋体 小四/12 pt, 1.5 line spacing; embedded Latin letters and numbers use Times New Roman.
- Chinese abstract title: 黑体 小二/18 pt bold centered. Chinese abstract body: 宋体 小四/12 pt, first-line indent about 2 Chinese characters (about 24 pt), justified, fixed/standard 1.5 line spacing, standard character spacing; embedded Latin terms such as Android, Linux, ADB, VIP, Jank, CPU, GPU use Times New Roman.
- Chinese keywords: "关键词：" uses 黑体 小四/12 pt bold; keyword text uses 宋体 小四/12 pt; embedded Latin terms use Times New Roman. Keep 3-5 keywords.
- English abstract title: Times New Roman 小二/18 pt bold centered. English abstract body and keyword text: Times New Roman 小四/12 pt, justified, 1.5 line spacing, standard character spacing.
- English keywords: "Key words:" or "Key Words:" uses Times New Roman 小四/12 pt bold; keyword text uses Times New Roman 小四/12 pt. Keep 3-5 keywords.
- The Chinese abstract and English abstract are separate front-matter pages: force `Abstract` to start on a new page after the Chinese keywords.
- TOC title: 黑体 小二/18 pt bold centered. TOC chapter entries: 宋体 小四/12 pt bold; other TOC entries: 宋体 小四/12 pt. Letters and Arabic numerals in the TOC use Times New Roman 小四/12 pt. The TOC must start cleanly after the abstracts, but avoid redundant hard page breaks or paragraph-level page breaks that create a blank page.
- Main chapter titles in thesis body, including 参考文献、附录、致谢: 黑体 小二/18 pt bold centered. Chapters must start on a new page.
- Second-level section titles: 黑体 四号/14 pt bold; letters and Arabic numerals use Times New Roman 四号/14 pt bold.
- Third-level and deeper section titles: 黑体 小四/12 pt bold; letters and Arabic numerals use Times New Roman 小四/12 pt bold.
- Body paragraphs in thesis chapters: 宋体 小四/12 pt, first-line indent about 2 Chinese characters (about 24 pt), 1.5 line spacing, standard character spacing. Set western/ascii and hAnsi fonts to Times New Roman so embedded terms such as Android, Linux, CPU, GPU, ADB, sysfs/procfs, VIP, MobiRL, STUN, and Framework render correctly.
- Table captions: placed above tables, 黑体 小四/12 pt; letters and Arabic numerals use Times New Roman 小四/12 pt. Table body: 宋体 五号/10.5 pt; letters and Arabic numerals use Times New Roman 五号/10.5 pt.
- Figure captions: placed below figures, 黑体 小四/12 pt; letters and Arabic numerals use Times New Roman 小四/12 pt.
- References, appendix, and acknowledgements body text: 宋体 小四/12 pt with Latin letters and Arabic numerals in Times New Roman. Footnotes, if used, should be 宋体 小五/9 pt for Chinese and Times New Roman 小五/9 pt for Latin letters and Arabic numerals.
- After any DOCX edit, run structural checks and, when rendering support is available, render the document for visual QA. If full PNG rendering is blocked, state the limitation honestly and still verify DOCX integrity and run-level fonts programmatically.
