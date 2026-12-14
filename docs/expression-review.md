# 提示词表达与翻译审校清单

2026-12-14，对全库 715 条提示词（65 个分类文件）逐条做中英对照审校。

- 机械门禁先行跑过且全部通过：`_tools/check_file.py`（0 error / 0 warn）、`_tools/i18n_gate.py`（硬伤 0、建议 0）、
  `_tools/i18n_audit.py`、`_tools/i18n_deep.py`、`_tools/style_audit.py`、`_tools/desc_audit.py`、
  `_tools/principle_audit.py`（硬伤 0）、`_tools/content_audit.py`（0 条）。
- 因此本清单只收录**机器判不了、需要人读**的问题：语意走样、漏译增译、术语口径不统一、英文语法与用词、中文表达毛病。
- 715 条 id 与 `src/i18n/en/*.json` 完全配对，无缺项、无多余项。

严重度约定：**A** 语意错误（照着做会做错事）＞ **B** 漏译/增译与术语不统一 ＞ **C** 英文语法与用词 ＞ **D** 中文表达冗余。

---

## 一、A 类：语意错误（照做会做错）

### 1. 中文正文与标题/简洁表达说的不是一件事

| 文件 | id | 条目 | 问题 | 建议 |
| --- | --- | --- | --- | --- |
| 00-decide.md | p-1e9f12fef3b790dc | 评估现状并排出改进路线 | 标题与简洁表达都要求"先看清现状"，正文却从"先定下项目要达到的目标状态"开始，全文没有"看清现状"这一步 | 正文首句补「先看清项目现状」 |
| 20-comm.md | p-796682cc9b7b2b6d | 整理访谈记录并提炼洞察 | 「数每位受访者说了什么」缺宾语，读不出到底数什么 | 「逐位受访者统计提到了哪些观点」 |
| 44-office-report.md | p-fd7a0b5c24e8567 | 准备汇报要用的数据 | 「不管单元格公式」语义断裂，正文通篇没提公式，这条限制凭空多出 | 「不下钻到单元格公式」 |
| 37-delegate.md | p-7a5a2d4dcfd1d1f7 | 把任务要求得更深 | 「说清除任务本身还要用哪些原始材料」断句歧义，可读成"把任务本身清掉" | 「说清除了任务本身，还要额外用哪些…」 |
| 37-delegate.md | p-df973f022857824c | 借别的领域的方法来审视 | 英文标题 "Review Your Own Work" 相对中文标题是增译；中文标题缺宾语（正文与简洁表达有对象，只是标题没写） | 严重度实为 C 类；英文标题改 "Borrow Methods from Another Field to Review the Deliverable"，中文标题补宾语 |
| 06-security.md | p-1e2c5d0410773111 | 查输入是否都挡住了 | 同一段"漏掉"重复两次，且"过一遍"与首句"挨个过一遍"重复 | 第二句改为「补上漏掉的限制：大小限制、类型判断和转义处理当场改到位」 |
| 38-deliver.md | p-665a398574cc4b94 | 列清这次交付了什么 | 同分类内其他条目一律用"交付"，此处用"产出"，指同一件事 | 统一为"交付" |

### 2. 英文把中文的否定、范围限定、顺序改掉（会改变指令强度）

| 文件 | id | 条目 | 问题 | 建议 |
| --- | --- | --- | --- | --- |
| 04-test.md | p-baa6a994322b8815 | 查关键路径有没有测试 | short 写"must never fail"，正文写"least allowed to fail"，强度被改写 | short 统一为 "least allowed to fail" |
| 06-security.md | p-044 | 改造密钥注入方式 | 英文多出一条中文没有的要求"把已提交的密钥从历史里取出" | 删去该从句 |
| 08-data-store.md | p-3f05ff66bdf7c2da | 保证并发数据一致性 | 中文"业务数据"被译成 "business operations"（业务操作） | 改为 "the business data" |
| 09-git.md | p-7c2da417e3b50fa1 | 核实改动是否还在 | 中文"查不出原因就停"译成 "stop if unclear"，把"原因查不出"弱化成"情况不清楚" | "stop if the reason cannot be found" |
| 10-build-release.md | p-6a547df932ecb93b | 让项目的构建与安装更快 | 中文第 1 句两层要求（"不用等太久"+"构建安装快一点"），英文只留前者 | "Make builds and installs finish sooner after a code change" |
| 11-runtime.md | p-9c77c42cf1885f9e | 增强服务容错能力 | 中文"间隔逐步拉长"的"逐步"丢失 | "lengthen the interval between attempts step by step" |
| 00-decide.md | p-4cd417f416483235 | 先做最小可用版本验证方向 | 英文把"先做最小版本再试方向"两步倒过来，并多出 "before you have built everything" | 首句改为 "Build the smallest runnable version…, then use it to test…" |
| 18-web.json | p139 / 18-web.md | 接入统计与第三方脚本 | 「首屏」在同文件 p123 的 short 译作 "above the fold"，此处作 "the first screen" | 统一 |
| 23-career.json | p-ae477e45c86abc2c | 分析岗位匹配与差距 | 英文多出中文没有的 "honestly" | 删去 |
| 24-research.md | p-89590d68be4abb71 | 按纳入标准筛文献 | 简洁表达只剩"存留或排除"两档，丢了"待定"第三档，也丢了"事先定好标准" | 补全三档与事先定标准 |
| 25-topic.md | p187 / p190 | 评估并分类候选课题、核查创新点是否成立 | 简洁表达丢了"开工前定阈值/不因结果不理想就放宽/查不到不算创新成立"等硬约束 | 简洁表达补上 |
| 26-repro.md | p260 | 构建可复现环境 | 简洁表达丢了"判据开工前定好基准与容差、不因结果放宽" | 简洁表达补上 |
| 27-data-analysis.json | p271 / p267 / p265 | — | JSON 里 p271 排在 p267、p265 之后，与 md 顺序不一致（md 为 p271 → p267 → p265）。**不影响渲染**（build.py 按 md 顺序生成、按 id 取译文），只是 diff 噪音 | 把三个键调回与 md 一致 |
| 33-review.md | p239 | 评审稿件并排查拒稿风险 | 简洁表达要"分级意见"，正文只给"五项问题"没有分级；正文交付的"风险表"简洁表达里没有 | 两边对齐 |
| 33-review.md | p-bbfae97935c4c07d | 撰写同行评审意见 | 同一条里"分级意见"在正文无处落地 | 简洁表达去掉 graded，或正文补分级依据 |
| 42-office-doc.json | p-ca4d7e28f91b5234 | 标注引用与来源出处 | 简洁表达凭空多出"排除指标定义"这条限定 | 改为 "stay at the document level" |
| 54-verify.md | p-37bf1632e62e88da | 按五层归因一次失败 | 中文"能力边界"缩成"模型限制"（the limits of the model），把智能体的能力边界说成模型上限 | "the capability boundary of the agent" |
| 54-verify.md | p-94b4ed2778d81cc3 | 多次生成看通过率 | short 漏掉"通过率阈值"的"阈值"（正文与标题都靠阈值立判据） | short 补 threshold |
| 63-project-audit.md | p-4409fd4705a0677a | 核查真实负载下的稳定性 | short 把"不因结果不理想而放宽"换成 "afterwards"，条件丢失 | "and do not loosen them because the results disappoint" |
| 63-project-audit.md | p012 | 全项目检查与当场修复 | short 把"该修的当场修"换成 "fix what matters now"（重要的），与正文 "fix on the spot" 口径不一 | short 改 "fix whatever should be fixed on the spot" |
| 70-challenge.md | p-8a14fc64fc3c62ec | 找出抄不走的那部分 | 英文多出中文没有的年限限定 "years of work" | 改 "accumulated experience" |
| 71-agent-work.json | p-8a2b957d8e39fbc4 | 设定智能体预算与超时 | short 把"给任务设预算与超时上限"改成 "for the agent"，作用对象从任务变成智能体 | 改 "for the task" |
| 42-office-doc.json | p-1829304152637485 | 写清办事流程与所需材料 | 「退回原因」被写成 "the common returns"（退回的东西） | "the common reasons for rejection" |

---

## 二、B 类：英文漏译（中文有、英文没有）

| 文件 | id | 条目 | 漏掉的内容 |
| --- | --- | --- | --- |
| 14-ui-interaction.json | category | 交互与表单 | desc「撤销重做」只译出 the undo，redo 丢失 |
| 13-ui-visual.json | category | 界面视觉与主题 | desc「整体风格与动效」「布局重构」里的"整体风格""重构"丢失 |
| 11-runtime.json | p-838db29b5869c395 | 查新环境能不能跑起来 | short 漏掉「卡住就改」 |
| 11-runtime.json | p-082 | 配置静态资源缓存策略 | 漏掉「用户刷新就看到新东西」的"刷新"触发条件 |
| 12-cleanup.json | p059 | 归档废弃与无关文件 | short 漏掉「改掉受影响的路径」的"受影响的" |
| 13-ui-visual.json | p-cc3d057d9e81587b | 制作桌面悬浮窗小工具 | short 漏「状态实时更新」；content 漏「与设置项」 |
| 19-docs.json | p145 | 核对并更新项目文档 | 多出项见第四节；另 short 漏「安装」等要求见 p146 |
| 19-docs.json | p146 | 写安装与使用教程 | short 漏掉"安装"这一半要求 |
| 19-docs.json | p-0af3588768a2590b | 提取图片文档文字与表格 | short 漏掉「结构化」这个约束 |
| 19-docs.json | p151 | 编写许可证与引用说明 | 漏掉"兼容性"（英文写成 check it against the dependencies） |
| 19-docs.json | p160 | 统一署名与版权信息 | short 漏掉"为空就不显示"；正文 it 指代不清 |
| 20-comm.json | p-07668bdaf8fffc32 | 撰写用户访谈提纲 | 漏译"单列"（只写 mark，没说要单独成一份） |
| 21-slide.json | p167 | 改写内容页标题为论点 | 走样：「列出需要回查的页面」译成"要去查来源" |
| 22-teach.json | p-b705c6440b026d61 | 制作记忆卡片 | 另见第五节术语 |
| 24-research.json | p177 | 撰写带推导的文献综述 | short 漏掉"围绕研究方向"这一范围限定 |
| 24-research.json | p181 | 开展同类工作查新 | short 漏掉"比较问题、方法与证据" |
| 24-research.json | category | 文献调研与综述 | desc 漏「全景调研」整项 |
| 25-topic.json | category | 研究方向与选题 | desc「用数据判断冷热」被弱化成 "the trend" |
| 26-repro.json | p255 | 记录每步运行信息 | 英文首句只剩做法，"跑完能查回去"这个需求被挤到 short |
| 28-paper.json | p203 | 撰写论文引言 | short 丢"先…再…最后"的次序要求 |
| 28-paper.json | p194 | 撰写论文摘要 | short 漏掉"首句交代问题或结论" |
| 30-polish.json | p215 | 统一术语与表达 | 「上下标」只译出下标 |
| 30-polish.json | p219 | 统一参考文献格式 | short 漏掉"每条文献都与正文双向对应" |
| 30-polish.json | p-f3883d9db4640be1 | 去掉文字里的 AI 腔 | short 漏掉 data |
| 31-paper-parts.json | p209 | 编译论文并检查产出 | 漏掉"警告"这一类交付物 |
| 38-deliver.md / 38-deliver.json | p-7e6bd6002dc886fa | 让结论配得上可复核的对照 | 中文 short「开工前定好对照判据…不因结果不理想而放宽」在英文里丢了一半 |
| 39-govern.json | p-02752688b0fcf3c9 | 给项目立一套基本盘 | short 漏掉"环境" |
| 40-tidy.json | p-9476888152dd972f | 深度整理项目各处 | 见第四节（多出 doc links） |
| 42-office-doc.json | p-b93c6e17d80a4123 | 列出文档大纲与要点摘要 | short 把"要点摘要"写成"结构摘要" |
| 42-office-doc.json | p-d4e5f60718293041 | 制定制度与流程 | 见第五节术语（判定标准） |
| 50-writing.json | p-b6527e8bee891619 | 翻译并保留结构 | short 漏掉「不擅自增删」整条要求 |
| 50-writing.md | p-f5ee69835a8a5370 | 先给大纲再逐轮收窄 | 简洁表达漏掉「骨架偏了就退回大纲重来」这条硬要求 |
| 51-boundary.json | p-ad9c9c87f325515e | 判据照抄领域既有检验 | short 漏掉"找不到现成的才另立"这个前提 |
| 56-responsibility.json | category | 责任、分工与判断力 | desc「凭据按人分开」只译出 accounts |
| 56-responsibility.json | p-31372ea5a4ee7279 | 留一部分代表性的活自己做 | 标题漏掉限定词"代表性" |
| 61-implementation.json | p-8a8996b920548e44 | 方向没定先做可验证内核 | short 漏掉"再往上生长"这一步 |
| 61-implementation.json | category | 实现与迭代 | desc「多端」换成 platforms |
| 66-paper-argument.json | p-7330603263e7ae4a | 讲清机理与概念 | short 漏掉否定约束「不做数据罗列」 |
| 67-criteria-review.md | p-6402aa9145d1c3c9 | 先定判据再放手 | 简洁表达漏掉「看到结果也不放宽判据」 |
| 69-product-config.json | p-3e7b9d40c5821fa6 | 实现恢复默认设置 | 「默认值校验」的"校验"动作丢失 |
| 70-challenge.md / 70-challenge.json | p-eaacdf82ae82690f | 拿行业一流做法当尺子 | 「最好的做法」= 做法/实践，译成 the best work 会被读成"最好的作品" |
| 71-agent-work.json | p-ae7316f1c092ce31 | 检查后台任务与产物 | short 漏掉"验证产物规格" |
| 26-repro.md | p-89590d68be4abb71 | 按纳入标准筛文献 | 见第一节 |

---

## 三、B 类：英文增译（英文有、中文没有）

| 文件 | id | 条目 | 多出来的内容 |
| --- | --- | --- | --- |
| 06-security.md | p-42090226297aab27 | 引入外部服务前核对条款 | 英文多出 "so nothing falls back to a substitute"；且"本机已装"丢成 available |
| 06-security.md | p-50075c570f323856 | 装插件前查来源与权限 | 标题多出"第三方"，漏掉"与权限"；short 漏掉"凭据和权限"的范围 |
| 13-ui-visual.json | p094 | 实现多主题与深色模式 | 多出 "and check the charts are still readable" |
| 14-ui-interaction.json | p-9a8193e1a513dacc | 实现草稿自动保存 | 多出 "in any editing feature" |
| 15-i18n.json | p-b4744d8df04b5d88 | 为文档提供多语言版本 | 正文多出 "user-facing" |
| 19-docs.json | p145 | 核对并更新项目文档 | 多出 "the notes on the directories"（目录说明） |
| 21-slide.json | p164 | 调整幻灯片风格 | 多出 "and the information hierarchy" |
| 28-paper.json | p-5f1adca0636430b1 | 给不同读者写三种摘要 | 多出 "the numbers"，且"事实"丢失 |
| 28-paper.json | p205 | 写讨论与局限 | 多出 "and why" |
| 28-paper.json | p-e78717e860170cb7 | 撰写结果章节 | 「图表」多出 tables（术语表：论文里的图表 = Figures） |
| 34-grant.json | p-8b2b51bafe222949 | 撰写结题报告 | 见第五节 |
| 40-tidy.json | p-9476888152dd972f | 深度整理项目各处 | short 多出 "and the doc links" |
| 45-office-audit.json | p-cbf478e2984b1ef1 | 合并效应量做元分析 | 括号内 "flip the sign where needed" 中文无对应 |
| 11-runtime.json | p-4e5df5c82934bb01 | 编写运维自动化脚本 | short 多出 safely |
| 12-cleanup.json | p058 | 清理收尾并更新说明 | 多出 "experiment" 这一限定 |
| 37-delegate.json | p-b73198cf8253ff09 | 补齐提示词缺的那一栏 | 多出"只问一次""列出选项"两条要求 |
| 69-product-config.json | p-6e14a95da938999e | 实现内容导入与解析 | 多出 "and say why" |
| 68-ui-detail.json | p-8d74a5d0a0454c93 | 统一界面文案与提示语气 | short 多出 "and say what to do next" |
| 67-criteria-review.json | p-a43e260174a42985 | 让验收的人有材料也能叫停 | 多出 "for now" |
| 65-stats-design.json | p-cbf478e2984b1ef1 | 合并效应量做元分析 | 同上 |

---

## 四、B 类：术语与口径不统一（同一中文词，多种英文）

### 4.1 判据 / 验收标准
术语表定：验收 = Acceptance，验收标准/判据 = Acceptance Criteria。
但全库下列位置用了别的写法，需要统一：

- `45-office-audit.json`：p-a06778899aabbcc、p-1f9c2d7e46a0789 的 short 写 "the criteria"，同文件其他条用 "the acceptance criteria"。
- `54-verify.json`：p-064ad326ebd2160b、p-94b4ed2778d81cc3、p-1cedec768712da66 用 "the agreed criteria"，同文件 p-37bf1632e62e88da 用 "acceptance criteria"。
- `65-stats-design.json` p231：short "the criteria" / content "the decision criteria"，`decision criteria` 全库没有这个说法。
- `67-criteria-review.json` 全篇用 "the criteria"，与 `37-delegate.json`、`71-agent-work.json` 的 "acceptance criteria" 不一致。
- `71-agent-work.json` p276 正文用 checks / check items，标签用 Inspection。
- `42-office-doc.json` p-d4e5f60718293041 把"判定标准"（办事合规判定）译成 acceptance criteria，与"验收"混淆，建议 decision criteria。

### 4.2 其他词
| 中文 | 冲突位置 | 现状 | 建议 |
| --- | --- | --- | --- |
| 审查 | 02-code-check.json p013 标签用 Review | 与同文件 p020「评审」的 Review 撞车，术语表「复核」才是 Review | 改 Audit |
| 越权 | 06-security.json p-bc4bf3e4a8a6a89d 用 Privilege Escalation | 07-api.json、08-data-store.json 用 unauthorized access | 全库统一 |
| 核查 | 36-loop.json category.desc 用 "strict checks" | 同文件 p-0704841c03732cdc 标题 "Rigorous Audit"、标签 Audit | 改 "strict audits" |
| 核查 | 24-research.json p181 用 "need checking" | 同文件另有标签 Audit | 改 "need an audit" |
| 检查 | 38-deliver.json p-7d33445566778899 用 Check | 与「核对 = Checking」几乎同形 | 改 Inspect |
| 检查 | 06-security.json p-81e5ef04d21dcaeb 用 "the check results" | 同文件标签已用 Inspection | 改 "the inspection results" |
| 检查 | 71-agent-work.json p285 用 "the check result" | 术语表「检验 = Testing」 | 改 "the test result" |
| 用例 | 15-i18n.json p-877be4e9022940a1 用 use cases，p116/p117 用 examples | 全库他处（04/27）为 test cases | 三处统一 test cases |
| 批量 | 17-product.json p-ef580195b6c9a3ae 用 "bulk clear"，16-list-search.json desc 用 "the bulk actions" | 术语表定 Batch，16 号标签正是 Batch Operations | 统一 Batch |
| 摘要 | 17-product.json p125 用 summary | 术语表定 Abstract | 改 abstract |
| 节奏 | 60-demand.json p-9a072a449371eff8 用 cadence，另有 rhythm | 术语表定 Pace | 统一 Pace |
| 合并 | 65-stats-design.json p-cbf478e2984b1ef1 用 Pooling | 全库 Merging | 改 Merging |
| 创新 | 34-grant.json p249/category.desc 用 "the novelty"，36-loop.json p293 用 "the contribution" 指创新点 | 术语表定 Innovation，同文件标签也用 Innovation | 统一 innovation points |
| 文献 | 35-agent.json p010 用 "a source" | 术语表定 Literature，来源 = Sources | 改 literature |
| 归档 / 存档 | 55-record.json p-1e2ce239b3646f85 用 Archive，26-repro.json p257 用 Storage | 术语表定 Archiving | 统一 |
| 改写 | 12-cleanup.json p310 用 Update | 术语表定 Rewriting | 改 Rewrite |
| 规范 | 51-boundary.json p-ad9c9c87f325515e 用 industry standards | 术语表定 Conventions；同库 39/42 用 conventions | 改 industry conventions |
| 整理 | 40-tidy.json category.name 用 Cleanup | Cleanup 已固定给「清理」（12-cleanup、43-office-sheet） | 改 Tidying |
| 校验 | 43-office-sheet.json p-6e4a7c8d9f0b1235 用 check，06-security.json p047 的边界用 Boundary | 校验 = Validation，边界条件 = Edge Cases | 分别改 validation / edge cases |
| 接口 | 07-api.json p-8f368909c4c95168 content 用 external interface | 标题用 External APIs，术语表接口 = API | 统一 external API |
| 多端 | 61-implementation.json category.desc 用 platforms | 同文件标签 Multiple Devices | 改 multiple devices |
| 边界 | 06-security.json p047、07-api.json p068 用 Boundary 指边界条件 | 术语表：范围边界 = Boundary，边界条件 = Edge Cases | 改 edge cases |
| 工作区 | 37-delegate.json p-7ff53c945f1d4c7c、p-ef016deee34509bf 用 working tree | git 专有说法，语义窄化 | 改 workspace |
| 统计 | 45-office-audit.json p-3900112233445567 标签用 Matching 表示「比对」 | 与「匹配 = Matching」撞词 | 改 Comparing |
| 判据 | 63-project-audit.md p-b477ee4d24de95cb 正文写"标准"，标题/标签/交付写"判据" | 同一概念一条里两个说法 | 正文统一"判据" |
| 评分表 | 58-hiring.json p-4c6b0adf615b074f 标题 Scorecard / desc 与 content "the score sheet" | 同文件两种 | 统一 |
| 条件 | 58-hiring.json p-a3e7663451c49c52 标题用 Criteria，正文用 conditions | 同条自相矛盾，且 Criteria 在本库留给"判据" | 标题改 Conditions |
| 岗位 | 58-hiring.json p-b23926b11d185326 标签 Job Description | 标签中文是"岗位"（职位） | 改 Role / Position |
| 可信度 | 55-record.json p-a2db8c792f9e9297 标签 Trust | 词义偏窄 | 改 Credibility |
| 固化 | 35-agent.json p274 标签 Standardization | 是"固定下来" | 改 Codification |
| 闭环 | 33-review.json p244 标签 Follow-Through | 不是"闭环"本身 | 改 Closure |
| 排版 | 30-polish.json p213 标题 Typography | 实际指版面（编号、间距、缩进、页边距） | 改 Layout |
| 排版 | 29-figure.json p235 标题/标签 Typography | 同上，这条管面板间距与导出尺寸 | 标题改 Layout，标签改 Layout |
| 图注/表注 | 31-paper-parts.json p206 标题 "Figure and Table Captions" | 图注与表注是两种东西，与正文、标签 Table Notes 矛盾 | 标题 "Figure Captions and Table Notes" |
| 复现 | 28-paper.json p-39d37fa142e5668a short 用 repeat | 术语表 Reproduction，正文用 reproduce | 改 reproduce |
| 考核指标 | 34-grant.json p-8b2b51bafe222949 只译 metric，p246 译 assessment metrics | 同文件两种 | 统一 assessment metric |
| 录入/用例 | 43-office-sheet.json p-ec6f9a4b13d7456 用 "onto one basis" 表示"口径" | 同文件另有 "budget definitions" | 改 definitions |
| 口径 | 46-office-dash.json p-1d9f2a3b4c5d678a / p-2e0a3b4c5d6e789b 用 definition 与 definitions 两种 | 同文件两种 | 统一 definitions |
| 异常 | 46-office-dash.json p-2e0a3b4c5d6e789b、p-8e609123456f70a 正文用 the odd ones / the odd figure | 标签用 Anomalies，且 odd 指代不清 | 改 anomalies |
| 离群记录 | 45-office-audit.json p-9f5566778899aabb 用 the odd records | 标签 Outliers | 改 the outlying records |
| 单据 | 43-office-sheet.json category.desc 用 the reimbursement records | 同文件各条一律 receipts | 改 receipts |
| 述职 | 44-office-report.json 同一文件 work-review / Work Reporting 两种，category.name 丢掉"述职" | — | 统一并补回 |
| 汇报 | 21-slide.json p169 标签 Presentation、p-d3a4b5c6d7e8f90 标签 Reporting | 同文件两种 | 统一 Presentation |
| 卡片 | 22-teach.json p-b705c6440b026d61 用 Flashcards，71-agent-work.json 用 Cards | 全库不统一 | 统一 Cards |
| 检验 | 22-teach.json p176 标题用 Assess | 术语表 Testing，同文件 desc 也不同说法 | 改 Test |
| 路线 | 22-teach.json p172 标题 Path / 标签 Roadmap | 同条两种 | 统一 |
| 立意 | 25-topic.json desc "the premise" vs p188 标签 "Framing" | 同文件两种 | 统一 |
| 路线图 | 25-topic.json desc "the route map" vs p191 标题标签 "Roadmap" | 同文件两种 | 统一 |
| 对标 | 26-repro.json desc "the comparison against a reference" | 同文件条目自身用 Benchmarking | 改 benchmarking |
| 核对表 | 27-data-analysis.json p271 用 reconciliation table | 24-research 已定 checking | 统一 |
| 排版/图 | 62-code-reading.json p-ace6bd5d5df33afd「流程说明」用 diagram | 同文件 p-17ae27df5308cc46「流转图」才对应 diagram | 改 flow description |
| 检查 | 32-verify.json p230 用 check | 术语表复查 = Recheck | 改 recheck |
| 重查 | 36-loop.json p290 正文"重查一遍"与简洁表达"重新核查"都译 audit | 一个中文两词 | 正文改 recheck |
| 表格 | 43-office-sheet.json p-4b52637485960718 标题用 Reconcile | 术语表核对 = Checking，且同文件对账已用 Reconciliation | 改 Check |
| 方案 | 44-office-report.json p-7f5b8d9e0a1c2346 标签 Options | 术语表方案 = Approach | 改 Approach |
| 要点 | 46-office-dash.json p-4a2c5d6e7f8091b 用 highlights | 术语表要点 = Key Points | 改 key points |
| 判定标准 | 45-office-audit.json p-9b7d0f1a2c3e4568 标签 Criteria | 术语表判据 = Acceptance Criteria | 改 Acceptance Criteria |
| 隐私数据 | 06-security.json p043 short "personal data" / content "private data" | 同一条两种 | 统一 personal data |
| 型号 | 58-hiring.json p-a3e7663451c49c52 用 résumé / Resume / Resumes | 同文件两种拼写 | 统一 resume |
| 首屏 | 见第一节 p139 | — | — |

---

## 五、C 类：英文语法、用词、标点

| 文件 | id | 条目 | 问题 | 建议 |
| --- | --- | --- | --- | --- |
| 07-api.json | p064 | 实现接口鉴权 | "Work out the business roles and the operations into a permission matrix" 介词错位 | "Turn the business roles and the operations into a permission matrix" |
| 07-api.json | p-9ac16ebad91538ce | 设计命令行接口 | "follow the naming the project already uses" 缺名词 | "follow the project's existing naming conventions" |
| 10-build-release.json | p-63a5c912b7575191 | 用特性开关控制发布节奏 | "the changes no flag protects" 定语从句缺关系词 | "the changes that no flag covers" |
| 06-security.json | p044 | 改造密钥注入方式 | "value-less samples" 非自然英语 | "samples without real values" |
| 06-security.json | p-42090226297aab27 | 引入外部服务前核对条款 | 标题 "Check the Data Terms" 搭配不自然 | "Check the Terms Before Bringing in an External Service" |
| 06-security.json | p-50075c570f323856 | 装插件前查来源与权限 | 标题漏"与权限"，多"第三方" | "Check a Plugin's Source and Permissions Before Installing It" |
| 06-security.json | p-42090226297aab27 | 引入外部服务前核对条款 | "核对表"译成 check，丢"表"这个交付物形态 | "the checking table" |
| 08-data-store.json | p071 | 设计数据迁移 | "the parties depending on it" 指代不清 | "who depends on it" |
| 09-git.json | p051 | 提交前核对完整差异 | "sweep out the debug code…" 语义偏"清扫掉" | "rule out the debug code…" |
| 10-build-release.json | p081 | 打包发布并支持回滚 | "development leftovers" 口语化不明确 | "remove the development artifacts" |
| 05-perf.json | p036 | 定位并优化性能瓶颈 | "Base the answer to where…" 介词用错；"pick an algorithm, a cache, or a data structure" 读成三项都要 | "Ground where the program is slow in data instead of guesses" / "choose between…" |
| 03-refactor.json | p023 | 核心代码提取为模块 | "what it takes in and what it gives back" 等三处不达意 | "state its inputs and outputs, define the error and side-effect boundaries, and keep the interface stable" |
| 03-refactor.json | p005 | 合并重复实现 | "each piece of work" 把"同一件事"变成复数泛指 | "Let one thing have only one implementation" |
| 03-refactor.json | p-9c4e18b37a05d2f6 | 修好之后顺手优化 | 标签 Follow-Through 与"顺带"相反 | 改 Incidental / Along the Way |
| 02-code-check.json | p013 | 仅审查不修改 | "the order to handle them in" 不地道 | "the priority order for handling them" |
| 00-decide.json | p-f4cd49a90ca92521 | 把目标拆成可衡量量的指标 | 同条内「指标」= Indicators / Metrics 两种；「检查节奏/频率」= rhythm / frequency 两种 | 统一 Metrics 与 check cadence |
| 00-decide.json | p-d2bf0cf0d4b978cd | 把含糊的大问题拆成小问题 | 标题 "Vague Big Questions" 生硬 | "Break a Vague Question into Smaller Ones" |
| 02-code-check.json | p-b960b1cc438e1b8c | 统一格式化与静态检查规则 | 同条内 static analysis / lint 两种 | 统一 |
| 04-test.json | p-41964e7c5c9e9059 | 长任务里保持目标不走偏 | "and compare" 缺比较对象；"阶段对照表"的"表"丢失 | "compare the current output against them" / "comparison table" |
| 11-runtime.json | p-1ed25ee499b4af92 | 排查进程与文件占用 | 标题用 Investigate，同文件其余用 Troubleshoot | 统一 Troubleshoot |
| 11-runtime.json | p-9abdcdc543ff75e9 | 搭建本地开发环境 | short 用 check，正文用 verification | short 改 verify |
| 11-runtime.json | p-0aad11c5093a9f8d | 排查页面白屏与报错 | short "network calls" / content "network requests" | 统一 network requests |
| 12-cleanup.json | p310 | 下线内容并改写引用 | 见术语表 | — |
| 13-ui-visual.json | p-cc3d057d9e81587b | 制作桌面悬浮窗小工具 | 见第二节 | — |
| 14-ui-interaction.json | p-dcdaad90a98052fe | 实现文件树管理 | "Give the sidebar file tree new, rename, delete, and drag support" 中式英语 | "Let the sidebar file tree create, rename, delete, and drag items" |
| 14-ui-interaction.json | p-2ab71490fcfc7f96 | 集成富文本编辑并清洗粘贴 | "rich formatting that still needs a person" 不达意 | "the complex layouts that still need manual handling" |
| 14-ui-interaction.json | p-affef6325ca25977 | 实现分步表单与流程向导 | "the steps only the backend can decide" 走样 | "the parts only the backend can decide" |
| 14-ui-interaction.json | p-f08263c95a1d7b04 | 显示保存状态与离开提醒 | 漏"实现"（见第二节） | — |
| 15-i18n.json | p116 | 本地化日期时间 | "the 12/24-hour clock" 指时间制式不是钟 | "the 12- or 24-hour time format" |
| 15-i18n.json | category | 国际化与本地格式 | "Several languages" 与同文件 "Multiple Languages" 不一致 | "Multilingual content and the local formats" |
| 15-i18n.json | p114 | 新增一种语言 | short "term mapping table" / content "term glossary" | 统一 |
| 16-list-search.json | p-3168d81d0a0ee015 | 实现列表批量选择与操作 | "the selecting across the pages" 不是合法名词短语 | "the selection across pages" |
| 16-list-search.json | p104 | 实现列表字段排序 | "which way it runs" 搭配错误 | "which direction it sorts" |
| 16-list-search.json | p-ae7537dde2524359 | 实现最近打开记录 | 「倒序」被挂到 time 上 | "with the time, newest first" |
| 16-list-search.json | p108 | 实现内容收藏功能 | "keep the count in step for the rest" 含糊 | "from then on" |
| 16-list-search.json | p-d0874b8a512cd750、p-18e75c73c2c1921b | 跨文件全文搜索、列表数据导出 | 「大数据量」译成 collection / dataset | 统一 "a large data volume" |
| 17-product.json | p-cc38d13a38a3254c | 预置示例数据 | short 里 "the thing" 空泛；正文多出 small | 改 how to use it / 去掉 small |
| 17-product.json | p126 | 实现用户反馈处理流程 | "the reply back" 不自然 | "for the reply going back" |
| 18-web.json | p-569908f36cdc5067 | 实现图表智能推荐 | 「畸形输入」= malformed，不是 messy | "the malformed input" |
| 18-web.json | p-c833f204407e0dfa | 制作个人主页 | short "sample work" / content "representative work" | 统一 |
| 18-web.json | p-04ca6ea9479aaafe | 打印与导出 PDF 版式 | "need a human hand" 不达意 | "need manual adjustment" |
| 18-web.json | p122 | 制作 404 错误页面 | "dead address" 非惯用 | "a wrong or missing address" |
| 18-web.json | p130 | 重构现有网站为静态站 | "keep the content in Markdown, and the styles in CSS" 并列断裂 | "in Markdown and the styles in CSS" |
| 18-web.json | p131 | 制作带出处的科普长页 | 「背景」是 context，不是出处 | "the background and how it developed" |
| 19-docs.json | p-c90620150847dd91 | 查文档与实际用法是否一致 | "are really like that" 中式英语 | "actually match the code" |
| 19-docs.json | p143 | 编写 API 文档 | "the public interfaces" 与 API 文档混淆 | "the public API endpoints" |
| 19-docs.json | p152 | 总结长篇资料 | 「关键观点」= arguments，与「论证」撞 | "the key viewpoints" |
| 20-comm.json | p157 | 多方分工确认 | 走样：「成员确认后作为验收依据」译成"把成员的确认当作验收标准" | "treat the table confirmed by the people involved as the acceptance basis" |
| 20-comm.json | p153 | 写邮件或通知 | "against what you have" 指代不清 | "match what the body says" |
| 20-comm.json | p-a21eb985ecd6228d | 准备会议议程 | "the material" 单数不可数；"Deliver the agenda in time order" | "the materials" / "ordered by time" |
| 21-slide.json | p-4100a70f49e249f | 制作学术海报 | 「图表为主」译成 lead with 变成"以图表开头" | "make the figures the main content" |
| 22-teach.json | p-aa1da45d28d4022f | 制作带示例的学习教程 | 「依赖特定环境」= 运行环境，setup 换了概念 | "depend on a specific environment" |
| 22-teach.json | p171 | 出题并提供详解 | 「难度说明」译成"每个难度等级是干什么用的" | "explain the difficulty scale" |
| 22-teach.json | p174 | 辨析易混概念 | "Separate two easily mixed-up concepts by…" 用词不达意 | "Compare two easily confused concepts: definitions, acceptance criteria, use cases, and memory anchors" |
| 22-teach.json | p-cbc72837b003f9a2 | 梳理工作经历与成果 | short 漏"按任务、行动、结果"的结构 | 补全 |
| 28-paper.json | p204 | 组织相关工作 | "where it reaches" 语义含混；short 把"共性与局限"并成 shared limits | "the scope it covers" / "shared ground and limits" |
| 28-paper.json | p205 | 写讨论与局限 | "which scope the conclusion covers" 不合语法 | "say which cases the conclusion covers and the scope it applies to" |
| 30-polish.json | p217 | 去掉套话与重复 | "Make every sentence… do some work" 照口语直译 | "pull its weight" |
| 30-polish.json | p211 | 按目标期刊风格审阅全文 | 中文限定"不至于因写作要求被退回"，英文放宽成"够投出去" | "Make sure the manuscript will not be turned down for writing requirements" |
| 30-polish.json | category | 润色与学术风格 | desc「降低重复率」这个动作译成现象 "the textual overlap" | "reducing the textual overlap" |
| 31-paper-parts.json | category | 论文要素与产出 | desc「图注表注」压成 captions；「编译与产出检查」压成 the compiled output | 分别补全 |
| 31-paper-parts.json | p202 | 核对图与正文对应关系 | "the figures to redraw" 覆盖不了"要改的图" | "the figures to change" |
| 31-paper-parts.json | p-e5a4e4fa3d4b8ab1 | 标出数据与代码的可用性 | 标签 Availability 与中文"声明"对不上 | 改 Statement |
| 32-verify.md | p-39d37fa142e5668a | 撰写方法章节 | 顿号连排 5 项，超过 4 项上限 | 分组用分号衔接 |
| 33-review.json | p242 | 执行投稿前自查 | 「数据够不够」译成"数据是否支撑结论"，与下一句重复 | "whether there is enough data" |
| 33-review.json | p-8c25322ba5ee0e3e | 准备学位论文送审材料 | 标签 Submission 与同文件"投稿"混同 | "Thesis Review" |
| 33-review.json | p-79ff8d979f7223ac | 处理匿名稿与格式合规 | "its anonymization rules" 先行词歧义 | "the journal's anonymization requirements" |
| 33-review.json | p-8e8af25306453d5c | 撰写会议摘要与口头报告 | "Write the abstract to the conference requirements" 搭配生硬 | "to meet the conference requirements" / "to fit the time slot" |
| 33-review.json | p-bd7c569f612fb5ff | 准备答辩问答 | "the follow-up it might draw" 搭配错 | "the follow-up question it might draw" |
| 34-grant.json | p247 | 改进实验方案 | 「流程改进」漏"改进"；「新增条件」弱化成 "what extra each item needs" | "the process improvements" / "the new conditions each item adds" |
| 34-grant.json | p251 | 补充可行性论证 | "the technical reserves" 读作资金储备 | "the technical groundwork" |
| 34-grant.json | p-82899b1bdba2efda | 写数据管理计划 | "who may reach it" 不搭 | "who may access it" |
| 34-grant.json | p253 | 编制预算与考核指标 | 关系从句只挂在 deadline 上 | 把 "that can be checked…" 提到三项之前 |
| 35-agent.json | p-d240e5e3a85d27c6 | 为智能体接入外部工具 | 「数据范围」译成 "the data it can reach"，范围丢失 | "limit the data scope to the minimum" |
| 36-loop.json | category.desc | 工作指令块 | "restructurability" 自造词；"driving on" 只表"继续往前走" | "refactoring" / "working on its own" |
| 36-loop.json | p-8f63fa42f87d2b25 | 自然表达指令块 | "from the user's side of it" 译法生硬 | "from the user's point of view" |
| 37-delegate.json | p-b1644cd1d38a0da4 | 判断一件事该不该交出去 | short 用 risk、正文用 responsibility | 统一 responsibility |
| 37-delegate.json | category.desc | 委托、授权与交代 | 漏「保主流程」 | "cutting features while keeping the main flow" |
| 38-deliver.json | p-7e6bd6002dc886fa | 让结论配得上可复核的对照 | 标题 Verifiable 与本条标签「验证 = Verification」撞义 | "with Comparisons Others Can Reproduce" |
| 39-govern.json | p-e8b008e6c4fddc55 | 把关键决定记下来 | short 写成"选了它的原因"，正文是"为什么不选其他方案" | "why the others were not chosen" |
| 40-tidy.json | p-72d4956085d88d6f | 找出长期没人维护的部分 | short "find the repeats" 丢了"成因" | "group the recurring causes" |
| 40-tidy.json | category | 项目整理与一致性 | 见术语表 | — |
| 42-office-doc.json | p-c41b8d2e6f70a319 | 规范公文的格式与要素 | short "without styling or contents"，contents 会被读成文档内容 | "without styling or a table of contents" |
| 42-office-doc.json | p-d4e5f60718293041 | 制定制度与流程 | 见术语表 | — |
| 42-office-doc.json | p-ca4d7e28f91b5234 | 标注引用与来源出处 | 见第二节 | — |
| 45-office-audit.json | p-2a0d3e8f57b189a | 和历史同期或基准对照 | 「历史同期」被限成"去年同期"；tag 又写 Same Period | 改 "the same period in an earlier year"，或中文改成"去年同期" |
| 45-office-audit.json | p-5b11223344556678 | 抽样复核数据准确性 | short 漏掉"复核抽样"这个动作 | 补 "Review the sample: …" |
| 45-office-audit.json | p-394a3292d350b79d 等 | — | 见术语表 | — |
| 46-office-dash.json | p-6c4e7f8091234d5 | 定期自动生成报表 | 「及时告警」的"及时"漏译 | "raise the warning in time" |
| 46-office-dash.json | p-2e0a3b4c5d6e789b | 搭建指标看板 | 「异常判定规则」译成 "the rules for flagging"，丢了"异常""判定" | "the rules for flagging anomalies" |
| 46-office-dash.json | p-8e609123456f70a | 给异常数字配处置说明 | 「反馈时限」译成 feedback interval（反馈间隔） | "the deadline for the feedback" |
| 46-office-dash.json | category | 报表与指标看板 | desc「异常数字」译成 odd number | "each anomalous figure" |
| 47-office-word.json | p-8012345678901234 | 修掉文档里的格式问题 | short 只剩「全角」，漏「半角」 | "the mixed full-width and half-width characters" |
| 47-office-word.json | p-2a3b4c5d6e7f8012 | 设置标题层级并生成目录 | 同一文件「目录」= Contents / table of contents 两种；正文漏「自动」 | 统一 "table of contents"；补 "generated automatically" |
| 48-office-excel.json | p-e67890f012345678 | 用定义名称管理区域 | 标题 "Manage the Ranges with Named Ranges" 同词重复 | "Manage Ranges with Defined Names" |
| 48-office-excel.json | p-c4567890def01234 | 用查找函数做匹配 | 「人工抽查」的抽样含义丢失 | "can be spot-checked by hand" |
| 49-office-ppt.json | p-5df6071223344556 | 压缩文件体积 | 「传得快」译成 loads quickly；short 与正文两处不一 | "so it can be sent and still transfers fast" |
| 49-office-ppt.json | p-2ac3d4e5f6071223 | 替换整套字体与配色 | "replace the text and the shape colors" 读成"替换文字" | "replace the colors of the text and the shapes" |
| 49-office-ppt.json | p-19b2c3d4e5f60712 | 用母版统一版式 | 「标识」= 品牌标识，译成 the mark | "the position of the logo" |
| 49-office-ppt.json | p-8023445566778899 | 搭一套可套用的模板 | "Cover the usual cases with a cover slide…" 撞词含混 | "Prepare the usual set: a cover slide…" |
| 50-writing.json | p-33bf385fc8a4aa0e | 写出一句话的核心结论 | "Pick the conclusion… out of the whole piece" 介词错 | "from the whole piece" |
| 50-writing.json | p-7c12cd2289132f96 | 给文字写好开头与收束 | 「取舍说明」译成 reasoning，与术语表 Trade-offs 不符 | "with the trade-offs for each" |
| 55-record.json | p-4ff5dcb3f7cd2851 | 把判据与记录分开保管 | "one attempt to overstep its access" 不成句 | "to exceed its permissions" |
| 55-record.json | p-6985f742b5a366fd | 打包一份能重跑的复现包 | 「照着就能重跑」译成 "rerun it as it is" | "rerun it by following the kit" |
| 55-record.json | p-cb4b20e86411d47b | 评估可复现到了哪一层 | "where it was not" 语法勉强 | "list what is missing for the levels not reached" |
| 58-hiring.json | p-bb8476e47741454c | 核实候选人简历里的说法 | 英文给无性别的"候选人"加了男性限定 "he"（两处："material he can provide"、"because he is in a hurry"），全库他处用 they。中文原文也用了「他提供的材料」 | 英文改 they；中文改「候选人提供的材料」 |
| 58-hiring.json | p-4c6b0adf615b074f | 设计面试题与评分表 | 见术语表 | — |
| 58-hiring.json | p-a3e7663451c49c52 | 按条件初筛简历 | 见术语表；另 résumé/Resume 两种拼写 | — |
| 60-demand.json | p-3df2e13ef4f801fe | 开展竞品分析 | 标签 Competitors 违反"单数优先" | 改 Competitor |
| 62-code-reading.json | category | 代码导览与接手 | "comments on the key parts" 读成"评注" | "adding comments to the key logic" |
| 62-code-reading.json | p-ace6bd5d5df33afd | 讲清代码在做什么 | 「流程说明」用 diagram | "a single flow description" |
| 62-code-reading.json | p-b12c83610e513b18 | 为关键逻辑补注释与说明 | "or say nothing" 不达意 | "or carry no information" |
| 62-code-reading.json | p-e295235dc84823f5 | 以接手新人的视角查 | "wherever it blocks you" 指代不清 | "wherever the code blocks your progress" |
| 63-project-audit.json | p-3f7c1a92be40d568 | 分维度检查并排出处理顺序 | 标题/标签 Inspect，交付物写 "check report" | "the inspection report" |
| 63-project-audit.json | p-d308fee1629c41a6 | 用新会话冷启动复查项目 | "the development process already settled" 主语失当 | "Do not let the assumptions the earlier development took for granted bias the review" |
| 63-project-audit.json | category | 项目体检与整改 | desc「堵根因」= close the root cause 读成"关掉根因"；「维度排查」的排查丢失 | "close off the root cause"；"dimension-by-dimension troubleshooting" |
| 65-stats-design.json | category | 统计方法与实验设计 | desc「问卷量表与抽样」漏「量表」 | "the questionnaire and scale, and the sampling" |
| 66-paper-argument.json | p198 | 控制并均衡论文篇幅 | 末段缺谓语，整条读不通 | "move the rest into the supplement" |
| 66-paper-argument.json | p-e1cc2ad9c62f36ba | 补写物理图像的讨论 | 「推测」译成口语 guess | "as speculative" |
| 66-paper-argument.json | p-120b9cec3cd91cd1 | 写出论文的贡献声明 | "what it opens" 省略宾语 | "and what new opening it creates" |
| 66-paper-argument.json | category | 论文构思与论证 | 英文名丢掉"构思"，多出 Structure | "Paper Ideation and Argument" |
| 67-criteria-review.json | p-dd59b56c0d033a06 | 按后果分层安排复核 | 「分层复核表」译成 plan | "the tiered review table" |
| 67-criteria-review.json | p-a43e260174a42985 | 让验收的人有材料也能叫停 | "for now" 增译；"wherever something is missing" 语序生硬 | 见第三节 |
| 67-criteria-review.json | category | 验收判据与独立复核 | 「合格与好坏两套标准」应为 standards；「叫停资格」漏"资格"；「事后独立验收」漏"独立" | 逐项补 |
| 68-ui-detail.json | p-545e4ac985bd0ae6 | 统一各处对同一对象的命名 | 泛指 people + "wherever they meet it" 不地道 | "Make users recognize in the interface that these are all the same thing" |
| 68-ui-detail.json | p-aedd244d38331da6 | 配置应用与站点图标 | it 指代不清 | "the same icon everywhere they appear" |
| 68-ui-detail.json | p-d326efc58c856875 | 简化复杂界面 | "the people" 泛指 | "something anyone can pick up at a glance" |
| 68-ui-detail.json | p-190231abc58b3c8e | 调优界面可读性 | 「别一处大一处小」是双向要求，英文只留"一处更大" | "keep the sizes consistent" |
| 68-ui-detail.json | p-8d74a5d0a0454c93 | 统一界面文案与提示语气 | "the shared glossary" 会与本仓库 i18n 术语表混淆；short 多出 "say what to do next" | "a single set of shared terms" |
| 69-product-config.json | p121 | 添加关于页面或区域 | 「那一项」译成 entry point，与正文"入口"混淆 | "the corresponding item" |
| 69-product-config.json | p-6f216a7287f9bd94 等 4 条 | 产品配置与数据接入 | 「验证结果」译成 the checks，全库应为 verification results | 统一 |
| 69-product-config.json | p-a05dcffc7b23996c | 设计产品设置页面 | 「影响范围」弱化；「生效时机」缩成 the timing | "the scope it affects" / "when a change takes effect" |
| 69-product-config.json | p-6369f443879734c5 | 实现表格数据解析 | 「多分隔符」译成 several delimiters | "multiple delimiters" |
| 71-agent-work.json | 10 条（p278、p275、p-fba3212dbf78ba83、p-4c6e7921eab86b6b、p-4ad46fb5d3682909、p-8a2b957d8e39fbc4、p-ae7316f1c092ce31、p282、p285、p-24575d370a45f9e8） | 智能体工作约定 | 英文正文整片以 "So + 从句" 开头且无主句，句子残缺；与 67~70 片祈使句体例不一致 | 每条改祈使句开头 |
| 71-agent-work.json | p-8a2b957d8e39fbc4 | 设定智能体预算与超时 | "running away" 不达意；"consumption ceiling" 生硬 | "without getting out of control" / "the cost ceiling" |
| 71-agent-work.json | p285 | 评测提示词质量 | 「边界情况」= edge conditions，同文件另一处 edge cases | 统一 edge cases |
| 70-challenge.json | p-eaacdf82ae82690f | 拿行业一流做法当尺子 | 见第二节 | — |
| 39-govern.json | p-02752688b0fcf3c9 | 给项目立一套基本盘 | 见第二节 | — |

---

## 六、分类说明（category.desc）专项

除上面逐条提到的 desc 问题外，还有整体性问题：中文 desc 用顿号列条目，英文 desc 用逗号 + "and" 列，两边条目的**切分粒度不一致**，导致读者以为覆盖范围不同。建议改法：英文 desc 按中文 desc 的顿号项一一对应，逗号只用于同项内的并列。

| 文件 | 缺漏的 desc 项 |
| --- | --- |
| 15-i18n.json | 「本地化」未译出 |
| 17-product.json | 「找回」「退订」「站内」三处限定丢失 |
| 19-docs.md / 11-runtime.md 等 | 中文 desc 的顿号项在英文里被合并成短语，粒度变粗 |

---

## 七、修改优先级建议

1. **先修 A 类 24 条**：这些会直接导致"照着做会做错事"，包括正文与标题/简洁表达打架、否定与范围限定丢失。
2. **再修术语口径**：第四节约 40 组词表，统一后需要跑 `_tools/i18n_tags.py`、`_tools/i18n_gate.py` 复检。
3. **然后修 71-agent-work.json 的整片祈使句体例**：10 条一起改最省事。
4. **最后清 C 类语法与用词**：多是措辞层面，不影响理解，但影响英文读者观感。
5. 改完按 `docs/philosophy.md` 的体例复检：正文 ≤100 字、单句 ≤55 字、顿号连排 ≤4 项；
   英文 short 8~20 词、content 2~3 句、Title Case、美式拼写、无中文标点、无 `please`、交付句用 `Deliver`。

---

## 八、中文标签消歧清单（供改 md 用）

同一中文标签在库里对应两种英文标签，而站点按英文标签精确串过滤（`app.js` 的 `pTags(p).indexOf(state.tag)`），
点一种拼法搜不到另一种。逐组查下来，**12 组每组各只有 1 条**，说明不是写法不统一，
而是**两个不同的中文概念共用了同一个中文词**。所以正确做法是改中文标签消歧，不是改英文。

| 中文标签 | 英文 A（条目） | 英文 B（条目） | 建议改中文标签 |
| --- | --- | --- | --- |
| 分类 | Categories（16-list-search / p107 实现标签系统） | Triage（20-comm / p-74010ee339026188 批量处理收到的邮件） | 20-comm 改「甄别」 |
| 卡片 | Flashcards（22-teach / p-b705c6440b026d61 制作记忆卡片） | Cards（71-agent-work / p278 编写提示词卡片） | 22-teach 改「记忆卡片」；71-agent-work 改「提示词卡片」 |
| 后台 | Admin Panel（17-product / p-a8e7a0c990a39769 配置简单管理员登录） | Background（35-agent / p283 汇总后台代理的结果） | 17-product 改「管理后台」；35-agent 改「后台代理」 |
| 审查 | Review（02-code-check / p013 仅审查不修改） | Audit（35-agent / p281 审查既有配置） | 02-code-check 改「代码审查」；35-agent 改「配置审查」 |
| 引导 | Onboarding（17-product / p127 设计新手引导流程） | Guidance（22-teach / p-9e75832737beddb4 引导逐步独立解题） | 17-product 改「新手引导」；22-teach 改「解题引导」 |
| 拆分 | Decomposition（03-refactor / p027 拆分巨型模块） | Splitting（48-office-excel / p-b34567890cdef012 拆分与合并列） | 03-refactor 改「模块拆分」；48-office-excel 改「列拆分」 |
| 撤销 | Reverts（09-git / p057 安全回退改动） | Undo（14-ui-interaction / p102 实现编辑撤销与重做） | 09-git 改「回退」 |
| 目录 | Directories（03-refactor / p024 设计文件结构） | Contents（47-office-word / p-2a3b4c5d6e7f8012 设置标题层级并生成目录） | 03-refactor 改「目录结构」；47-office-word 改「文档目录」 |
| 编码 | Encoding（15-i18n / p119 配置字体与字符集） | Coding（43-office-sheet / p-db5e8f39a02c6345 统一编号与编码规则） | 15-i18n 改「字符编码」；43-office-sheet 改「编号编码」 |
| 资源 | Assets（11-runtime / p083 排查 404 与资源路径） | Resources（44-office-report / p-17b863162e95c7c4 写申请与请示） | 11-runtime 改「静态资源」；44-office-report 改「申请资源」 |
| 存档 | Storage（26-repro / p257 归档计算结果） | Archive（55-record / p-1e2ce239b3646f85 跑通就把提示词与判据存档） | 26-repro 改「结果存档」；55-record 改「提示词存档」 |
| 定时 | Timed Jobs（11-runtime / p079 配置定时任务） | Schedule（46-office-dash / p-5adbc2112602665f 定期自动生成报表） | 11-runtime 改「定时任务」；46-office-dash 改「生成定时」 |

**连带影响**：`_tools/i18n_tags.py` 的 CANON/ALLOW 是按中文标签做键的，中文标签一改，
表里的键要跟着改成新词（例如 ALLOW 里的 `("卡片","Cards")` 要变成 `("提示词卡片","Cards")`）。
否则 `i18n_tags.py --check` 会把改完的中文标签判成未收录。

**术语表覆盖率的另一件事**：CANON/ALLOW 一共只收录约 100 个标签，库里实际约 900 个，
所以 `i18n_tags.py --check` 现在报「0 处」不是它检查通过，而是它看不到其余 800 个标签。
要么把词表补全，要么在脚本里注明它只覆盖已收录的词。

---

## 九、本轮改动状态（2026-12-14）

### 已改完

| 项 | 数量 | 说明 |
| --- | --- | --- |
| 中文标签消歧 | 22 条 md、12 组 | 第八节那张表全部落地：中文标签按对象改精确，**英文一个没动**（英文本来就是对的） |
| 术语表同步 | CANON +23、ALLOW −10 | 消歧后的中文标签进了 CANON，旧的歧义键从 ALLOW 删掉；另加「静态资源 → Static Assets」「回退 → Rollback」「资源申请 → Resources」 |
| A 类语义错误 | 中文 9 处、英文 48 处 | 正文与标题/简洁表达打架、否定与范围限定丢失、漏译增译 |
| 术语与语法归一 | 英文 129 处 | 同文件两种英文、标签与正文口径不一、非地道英语 |
| CI | 1 行 | `.github/workflows/ci.yml` 的文案审计加上 `i18n_deep.py`；`docs/audit.md` 里「CI 目前跑其中六个」改成「七个都跑」 |

改完门禁全绿：`i18n_deep` / `i18n_gate`（硬伤 0、建议 0）/ `i18n_audit` / `i18n_tags --check` /
`check_file`（error 0、warn 0）/ `style_audit` / `principle_audit` / `content_audit` 全通过，
`pytest` 60 passed，`dist` 已重建并与新构建逐文件一致。

### 没改的（留给人定夺）

1. **纯风格偏好的措辞**：比如把更"地道"的说法换上去但意思不变的，没动——这类改动收益低、回归风险不低。
2. **英文 short 的 8~20 词上限**：几处要补的要求（如「首句交代问题或结论」「先定阈值再分档」）一补就超词数，
   清单里标了取舍，例如 28-paper 的摘要短句改成 `Write the abstract in 3-5 sentences: the problem, method, results and significance, opening with the problem or the conclusion.`（19 词）。
3. **`i18n_criteria.py` 的判定粒度**：该脚本只要一条的中文里出现「判据」，就把这条里所有裸 `criteria` 都改成
   `acceptance criteria`。58 号招聘那条的「核对口径」本该是"核对用的那条"，被脚本改成了验收判据。
   我把英文改成 `the rules for the check` 绕开了（脚本不再误改），**脚本本身没动**——归写它的人。
4. **中文正文里少量措辞**：只改了语义不通或与交付物对不上的那几处；纯润色没做。
