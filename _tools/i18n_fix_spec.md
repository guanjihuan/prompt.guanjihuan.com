# 全量修订规范（改稿会话用）

本轮目标：把 64 个分类、712 条提示词的中文正文与英文译文，按下面这份规范逐条改到一致。
**只改内容，不动结构**：frontmatter 的 `id` / `name` / `icon` / `desc` / `section` / `order`、分类的拆分与合并、
条目的增删与搬家，一律由主控会话负责，改稿会话不要碰。

---

## 0. 改法

- **只能按 `<!-- id: xxx -->` 定点 Edit**（正文段一处、`<!-- s: -->` 一处、英文 JSON 里同 id 的一处）。
  严禁用 Write 整文件重写——会把 `## 标题` 行和 `<!-- id/t/s -->` 注释行弄丢。
- 改前重新 Read 一遍目标块（并行会话可能已改过）。
- **改一条中文正文，就必须同步改同 id 的英文 `content` 与 `short`。**
  英文 `short` 译的是**中文 `<!-- s: -->` 那一行**，不是正文。中文 short 与英文 short 必须讲同一件事。

## 1. 中文正文的硬指标

| 项 | 要求 |
| --- | --- |
| 段数 | 1 段，2~3 句 |
| 总字数 | 65~100 字（标点算） |
| 单句 | ≤54 字 |
| 标签 | 2~3 个 |
| 简洁表达 `<!-- s: -->` | 15~40 字，**严格短于**正文，读起来是**一条可直接粘贴的祈使句**（不是对提示词的描述） |
| 数字 | 中文与数字之间各留一个空格（`每页 2~3 句`）；拉丁单位贴紧（`300ms`、`44px`） |
| 收尾 | 每条正文最后一句必须是「交付……」句 |

- 判据先行的条目（标题含 `验收` / `复核` / `评估` / `批准` / `授权` / `复现` / `核验` / `核查` / `抽查`）：
  正文必须同时有「开工前 / 事先」定判据，和一句「不因结果不理想而放宽」类的不放宽条款。
- **正文里要求的每个动作，都要在交付清单里出现；交付清单里的每一样，正文里都要有对应的动作。**
  对不上就两边对齐（通常补正文的一步，或删掉交付里多出来的那项）。

## 2. 英文译文的硬指标

- `title`：Title Case，不带句末标点。
- `short`：一条祈使句，8~20 个词，句号结尾。
- `content`：2~3 句，祈使句开头，句号结尾。
- **正文里不允许出现中文标点**（`，。；：「」（）`）。
- **正文里不允许出现分号 `;`**——中文正文里的分号要拆成独立句子（`.`）。
- 不写 `please`，不写 `you need to`（中文「要……」直接用动词开头）。
- 交付句一律用 `Deliver …`，不用 `Give me …` / `Produce …` / `hand over …`。
- 英文 `short` 不能丢中文 short 里的限定词（见下）。
- 英文 `content` 不能丢中文正文里的限定词（时间、范围、条件、不放宽、失败处理…）。

## 3. 术语表（`_tools/i18n_glossary.md`，同一中文词全库只留一种英文）

| 中文 | 英文 | 备注 |
| --- | --- | --- |
| 验收 | Acceptance | |
| 验收标准 / 判据 | Acceptance Criteria | 复合说法保留具体名词 |
| 复核 | Review | 已经有人做过，再核一遍 |
| 复查 | Recheck | 周期性回看 |
| 核查 | Audit | 查得严 |
| 核对 | Checking | 拿两样东西对着比 |
| 检查 | Inspection | 通用「查一遍」 |
| 验证 | Verification | 用证据证明结论成立 |
| 校验 | Validation | 数据/格式是否合规 |
| 排查 | Troubleshooting | 找原因并修掉 |
| 诊断 | Diagnosis | 只定位不修 |
| 交付 / 交付物 | Deliver / Deliverables | 交付句用 `Deliver` |
| 复盘 | Retrospective | 不是 review |
| 交接 | Handoff | |
| 口径 | Definitions | 「按什么算」 |
| 边界 | Boundary | 范围边界 |
| 边界条件 | Edge Cases | 边界条件 |
| 界面 | Interface | 专指视觉层（文字、配色、卡顿、主题）时用 UI；别把两种混在一条里 |
| 页面 | Page | |
| 规范 | Conventions | 团队约定的规矩 |
| 标准 | Standards | 对外公开的标准 |
| 格式 | Format | |
| 说明 | Explanation / Instructions / Note | 三个义项见术语表 |
| 结论 | Conclusion | |
| 依据 | Rationale | |
| 定位 | Tracing | |
| 方案 | Approach | |
| 分工 | Roles | |
| 批量 | Batch | |
| 决策 / 取舍 | Decision-making / Trade-offs | |
| 引用 | Citations | 引文；站内链接/单元格引用是 References |
| 文献 | Literature | |
| 摘要 | Abstract | |
| 论证 | Argument | |
| 审稿 | Peer Review | |
| 图表 | Figures（论文）/ Charts（看板网页） | |
| 表格 | Tables / Spreadsheet | Excel 里的表 |
| 汇报 | Reporting（述职）/ Presentation（演示） | |
| 筛选 | Filtering（界面）/ Screening（学术筛文献） | |
| 综述 | Review / Systematic Review | 系统综述 |
| 接口 | API（服务）/ Interface（命令行） | |
| 公式 | Formulas | |
| 迁移 | Migration | 不是 moves |
| 检验 | Testing | 不是 inspection |
| 检查（动作） | Inspection | |
| 工作区 | working tree | 统一一种说法 |

**标签**与正文同一口径：`Title Case`、单数优先、与中文 `<!-- t: -->` **逐位对齐**（顺序必须一致）。

## 4. 这一轮要专门盯的四类毛病

1. **英文 short ≠ 中文 short**
   中文 short 里有、英文 short 里没有的限定词，一律补回去。常见漏点：
   `交付` / `失败` / `重试` / `保存` / `撤销` / `核对` / `权限上限` / `双栏三态` / `可跳过` /
   `不挡` / `自动续` / `按规则` / `可复现代码` / `判据不放宽` / `前提不成立就换方法`。
   反过来，英文 short 里多出来的词（中文没有的量化、对象、责任归属）一律删掉。

2. **英文 content ≠ 中文正文**（漏译 / 增译 / 语义反向）
   - 漏译：中文有的限定词英文没有 → 补上。
   - 增译：英文凭空多出来的词（`for years`、`three rounds`、`months later`、`the guardrails`、
     `argument order`、专有名词、多出来的责任归属句）→ 删掉。
   - 语义反向：中文说「不是…才算」英文写成「…才算」这类 → 改过来。

3. **术语撞车**：同一个中文词在库里出现两种英文（criteria / acceptance criteria、
   interface / UI、work tree / work area、paging / pagination、Report / Reporting、
   Review / Retrospective）→ 按上表统一。

4. **正文与交付清单对不上** → 对齐。

## 5. 每轮改完必须跑

```bash
python _tools/check_file.py src/prompts/NN-xxx.md     # 每条：error 0、warn 0
python build.py --check                               # 全库校验
python _tools/i18n_audit.py                           # 中英文对照
python _tools/i18n_deep.py                            # 深度比对
python _tools/style_audit.py                          # 句长/枚举/交付动词
python _tools/content_audit.py                        # 结构与详略
python _tools/quality_scan.py                         # 可读性
```

> `build.py` 的解析规则本轮改过：`<!-- id/t/s -->` 只在「条目标题之后、正文开始之前」认；
> 正文里的同形注释按正文处理；代码块没闭合会直接报错。改的时候别把注释行放到正文后面。
