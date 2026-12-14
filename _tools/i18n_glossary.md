# 中英文对照术语表（英文译文校对用）

校对 `src/i18n/en/*.json` 时按这份表统一用词。同一个中文词全库只用一个英文说法；
标了「可分语境」的除外。

## 一、验收 / 判据这一组

| 中文 | 英文（统一用这个） | 说明 |
| --- | --- | --- |
| 验收 | Acceptance | |
| 验收标准 | Acceptance Criteria | 交付前定下的那把尺子 |
| 判据 | Acceptance Criteria | 与「验收标准」同一个词；判据 = 判合格不合格的依据。标题与标签用 Title Case（Acceptance Criteria），正文与简洁表达用句首小写 |
| 判定标准 | Decision Criteria | 制度里判定一件事合不合规的那条标准，与验收不是一回事，不要写成 acceptance criteria |
| 复核 | Review | 已经有人做过了，再核一遍 |
| 复查 | Recheck | 周期性回看 |
| 核查 | Audit | 查得严，带「挑毛病」的口气 |
| 核对 | Checking | 拿两样东西对着比 |
| 检查 | Inspection | 通用「查一遍」 |
| 验证 | Verification | 用证据证明结论成立 |
| 校验 | Validation | 数据/格式是否合规 |

- 这几个词在中文里本就是不同的动作，**不要互相替换**，但**同一个词全库只能有一种英文**。

## 二、排查 / 诊断

| 中文 | 英文（统一用这个） | 说明 |
| --- | --- | --- |
| 排查 | Troubleshooting | 找原因并修掉 |
| 诊断 | Diagnosis | 只定位不修 |
| 归因 | Root Cause | |

## 三、界面与文档

| 中文 | 英文（统一用这个） | 说明 |
| --- | --- | --- |
| 界面 | Interface | 指界面这一层整体时（交互、布局、控件、组件库）；专指视觉层（文字、配色、卡顿、主题）时用 UI，见第六节 |
| 页面 | Page | |
| 说明 | Instructions | 对操作步骤的说明 |
| 备注 | Note | 一句话的补充 |
| 文档 | Documentation | |
| 规范 | Conventions | 团队约定下来的规矩 |
| 标准 | Standards | 对外公开的标准 |
| 格式 | Format | |
| 口径 | Definitions | 统计上「按什么算」 |
| 图表（论文里的） | Figures | |
| 图表（看板/网页里的） | Charts | 可分语境 |

## 四、交付与验收

| 中文 | 英文（统一用这个） | 说明 |
| --- | --- | --- |
| 交付 | Deliver | 交付句一律用 `Deliver …`，不用 `Give me …` / `Produce …` |
| 交付物 | Deliverables | |
| 复盘 | Retrospective | |
| 上手 | Onboarding | |
| 交接 | Handoff | |
| 决策 | Decision-making | |
| 取舍 | Trade-offs | |
| 方案 | Approach | |
| 分工 | Roles | |
| 批量 | Batch | |
| 边界 | Boundary | |
| 边界条件 | Edge Cases | 可分语境 |

## 五、其他已定的词

下表由 `_tools/i18n_tags.py` 的 `CANON` 生成，改词请改那个文件，两边不要各写一份。

| 中文 | 英文 | 说明 |
| --- | --- | --- |
| 交叉 | Cross-Check | |
| 会议 | Meeting | |
| 体积 | Size | |
| 体验 | User Experience | |
| 依据 | Rationale | |
| 修复 | Fixes | |
| 修改 | Revision | |
| 公式 | Formulas | |
| 写入 | Writes | |
| 决策 | Decision-making | |
| 切换 | Switching | |
| 创新 | Innovation | |
| 匹配 | Fit | |
| 口径 | Definitions | |
| 合并 | Merging | |
| 周报 | Weekly Report | |
| 图 | Figure | |
| 图表 | Charts | |
| 基准 | Benchmarks | |
| 复现 | Reproduction | |
| 复盘 | Retrospective | |
| 多端 | Multiple Devices | |
| 定位 | Tracing | |
| 实验 | Experiment | |
| 审稿 | Peer Review | |
| 对标 | Benchmarking | |
| 建议 | Recommendations | |
| 引用 | Citations | |
| 归档 | Archiving | |
| 待办 | Action Items | |
| 打印 | Print | |
| 批量 | Batch | |
| 报告 | Report | |
| 报表 | Report | |
| 指标 | Metrics | |
| 排序 | Sorting | |
| 提炼 | Distillation | |
| 插件 | Plugins | |
| 摘要 | Abstract | |
| 收藏 | Favorites | |
| 改写 | Rewriting | |
| 改进 | Improvement | |
| 整理 | Tidying | |
| 文案 | Copy | |
| 文献 | Literature | |
| 方向 | Direction | |
| 方案 | Approach | |
| 方法 | Method | |
| 替换 | Replacement | |
| 权限 | Permission | |
| 来源 | Sources | |
| 查找 | Find | |
| 核对 | Checking | |
| 格式 | Format | |
| 检索 | Search | |
| 检验 | Testing | |
| 汇总 | Summary | |
| 流程 | Workflow | |
| 测试 | Testing | |
| 版本 | Versions | |
| 研究 | Research | |
| 筛选 | Filtering | |
| 精简 | Concision | |
| 结果 | Results | |
| 结论 | Conclusion | |
| 统计 | Statistics | |
| 署名 | Authorship | |
| 脚本 | Scripts | |
| 自检 | Self-Check | |
| 节奏 | Pace | |
| 补齐 | Completion | |
| 表单 | Forms | |
| 表格 | Tables | |
| 要点 | Key Points | |
| 计算 | Computation | |
| 记录 | Records | |
| 论文 | Paper | |
| 论证 | Argument | |
| 设置 | Settings | |
| 评估 | Assessment | |
| 说明 | Explanation | |
| 边界 | Boundary | |
| 迁移 | Migration | |
| 重试 | Retries | |
| 项目 | Project | |
| 风险 | Risk | |

## 六、同一中文词的两种实义（不算译法不统一，保留）

同一个中文词在库里本来就指两种东西，英文也该分成两个词，不要硬并：

| 中文 | 英文 A | 英文 B | 区别 |
| --- | --- | --- | --- |
| 界面 | Interface | UI | 界面这一层整体（交互、布局、控件、组件库）/ 专指视觉层（文字、配色、卡顿、主题） |
| 边界 | Boundary | Edge Cases | 范围边界 / 边界条件 |
| 表格 | Tables | Spreadsheet | 普通表格 / Excel 里的表 |
| 引用 | Citations | References | 引文 / 站内链接、单元格引用 |
| 统计 | Statistics | Analytics | 统计方法 / 网站访客统计 |
| 记录 | Records | Logging | 归档记录 / 运行日志 |
| 说明 | Explanation | Instructions, Note | 道理说明 / 操作说明 / 一句话备注 |
| 会议 | Meeting | Conference | 工作会 / 学术会议 |
| 图表 | Charts | Figures | 看板图表 / 论文图表 |
| 综述 | Review | Systematic Review | 文献综述 / 系统综述 |
| 接口 | API | Interface | 服务接口 / 命令行接口 |
| 汇报 | Reporting | Presentation | 述职汇报 / 演示汇报 |
| 筛选 | Filtering | Screening | 界面筛选 / 学术筛文献 |

这些是 `_tools/i18n_tags.py` 里的 `ALLOW` 表，巡检脚本认这份表。

## 七、拼写

全库统一用**美式拼写**：

`judgment`（不是 judgement）、`color`（不是 colour）、`behavior`（不是 behaviour）、
`license`（不是 licence）、`analyze`（不是 analyse）、`labor`（不是 labour）、
`organize`（不是 organise）、`summarize`（不是 summarise）、`artifact`（不是 artefact）、
`center`（不是 centre）、`defense`（不是 defence）、`rigor`（不是 rigour）、`gray`（不是 grey）。

## 八、措辞习惯

- 标题：Title Case，不带句末标点。
- 标签：Title Case，单数优先（`Permission` 不写 `Permissions`，`Report` 不写 `Reports`）。
  同一中文词在同一个文件里出现两种写法，必须统一。
- `short`（简洁表达）：一条可直接粘贴的祈使句，英文 8~20 词，结尾带句号。
- `content`（正文）：祈使句开头的段落，2~4 句，结尾带句号。
  英文按句号切分比中文碎是自然现象（中文一个分号在英文里变成一句），
  目标 3 句、允许 4 句，**不要为了凑句数去改写正文**——改写容易把意思改坏。
  真正超限的是 5 句，那要收。
- 祈使句开头：中文「要……」「先……」「把……」都是祈使句，英文用动词开头
  （`Make sure ...` / `Ensure ...` / `Set ...`），不要写成 `So ...`——
  `So` 起头是陈述句，读起来像在描述一个已经成立的状态，不是在下指令。
- 不要出现中文标点（`，。；：「」`）和全角括号。
- 中文正文里的分号（`；`）在英文里拆成独立句子，不要保留成 `;`。
- 不要写 `please`，中文没有这个客套。
- 不要写 `you need to`，中文写「要……」就是祈使句，直接用动词开头。
- 标签里的 `Key Points`、`Key points` 统一成 `Key Points`。
