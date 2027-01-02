import type { Locale } from "@/i18n/routing";
import type { SkillDetail, SkillEntryPoint } from "@/lib/content/types";

type SkillTranslation = Partial<Omit<SkillDetail, "entryPoints" | "slug">> & {
  entryPoints?: Partial<Pick<SkillEntryPoint, "description" | "label">>[];
};

const skillTranslations: Partial<Record<Locale, Record<string, SkillTranslation>>> = {
  "zh-CN": {
    "comment-strategist": {
      category: "代码文档",
      blurb: "添加高价值代码注释，同时避免注释噪音。",
      lead: "一个注释编辑工作流，让代码更容易理解，而不是把语法翻译成散文。",
      overview:
        "当文件需要围绕意图、约束、数据含义、公共契约或非显然控制流留下持久注释时使用此 skill。它会先读取本地注释风格，必要时移除薄弱或重复的注释，只添加能帮助后续读者推理代码的注释。",
      bestFor: [
        "为导出的函数、接口、类、类型和配置对象补充文档。",
        "用经得起实现变化的说明替换过时或只复述语法的注释。",
        "澄清字段、选项、状态变体，以及属于契约一部分的分支含义。",
      ],
      workflow: [
        "编辑前先阅读顶层定义，让注释匹配文件真实的所有权边界。",
        "识别附近注释的语言、语气、密度和格式约定。",
        "按读者价值排序候选注释，并选择最小但有用的粒度。",
        "在添加新注释前改写或移除低价值注释，保持一致的文档声音。",
        "复读最终文件，确认每条注释在小的实现细节变化后仍然成立。",
      ],
      outputs: [
        "默认只提交针对注释的补丁，除非用户明确要求更广的代码修改。",
        "解释分支为何存在、字段意味着什么，或哪里容易误用的注释。",
        "包含所请求验证结果的简洁完成说明。",
      ],
      guardrails: [
        "不要添加只是复述语法的叙述。",
        "除非当前请求明确要求，不要 stage、commit 或推进 Git 状态。",
        "匹配仓库现有注释风格，而不是强行引入新的文档体系。",
      ],
      entryPoints: [
        { description: "注释选择、粒度和清理规则。", label: "工作流" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "exhaustive-code-slimmer": {
      category: "代码清理",
      blurb: "用 DX 感知的架构门禁最大化安全删码。",
      lead: "一个删除优先的工作流，用于减少需维护代码，同时保持外部可观察行为不变。",
      overview:
        "当代码库需要激进但有纪律的简化时使用此 skill。它会建立行为保持 oracle，审计可删除代码，并穷尽测试删除和简化候选项。仅审计的请求止于建议；实施沿用已批准范围，只为尚未决定的架构问题准备具体选项。该 skill 仅支持显式调用：用户必须使用 `$exhaustive-code-slimmer` 调用；仅凭提示词匹配不会自动激活。",
      bestFor: [
        "寻找可删除文件、分支、导出、依赖、包装层和重复逻辑。",
        "用 build、typecheck、test、lint、smoke 或 contract oracle 验证删减候选项。",
        "诊断阻碍安全删除的架构问题，并在重构前提出 DX 导向的选项。",
      ],
      workflow: [
        "记录基线文件、LOC、字节数、依赖、大文件、重复块以及生成或 vendor 目录。",
        "在仓库可用时运行审计和架构 DX 扫描。",
        "删除代码前设计当前可用的最强行为保持 oracle。",
        "跨每一层枚举删除、简化、依赖、配置、测试和架构候选项。",
        "搜索精确或分区后的候选集合，直到当前前沿没有未测试候选项。",
      ],
      outputs: [
        "前后指标、已接受候选项、被拒绝的高风险候选项和瘦身比例。",
        "最终代码缩减结果的 oracle 命令和剩余盲点。",
        "当安全瘦身涉及尚未决定的设计或范围时，给出具体架构选项。",
      ],
      guardrails: [
        "不要把压缩、混淆、纯空白删除或注释删除算作代码瘦身。",
        "没有证据时不要删除公共 API、迁移、兼容 shim、安全检查、运维日志或配置。",
        "架构变更须处于已批准范围内；已有授权贯穿候选评估和验证，不重复审批。",
      ],
      entryPoints: [
        { description: "穷尽式瘦身工作流、oracle 规则和批准门禁。", label: "工作流" },
        { description: "仓库清单、指标和候选项枚举助手。", label: "代码瘦身审计" },
        { description: "基于 oracle 命令的精确和分区候选搜索。", label: "穷尽式收缩" },
        { description: "删除和简化候选项目录。", label: "转换目录" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "composable-components": {
      category: "组件架构",
      blurb: "构建公共 Part 真正可配置的 React 复合组件 API。",
      lead: "一套自包含的组件创作契约，用于构建公共接缝诚实的无障碍 primitive 与产品 composer。",
      overview:
        "在创建或重构 React compound component、数据驱动 Part、多态宿主元素或其私有文件布局时使用此 skill。它明确规定调用方数量不影响契约质量：即使当前只有一个生产调用方，公共 Part 仍必须可达，原生 props 与 ref 必须透明，事件与样式必须可组合，状态所有权必须清晰，而组件拥有重复数据时必须提供真实的渲染边界。",
      bestFor: [
        "设计带受控状态、语义 Part、asChild、焦点、键盘和 ARIA 契约的 Radix 风格 primitive。",
        "构建视觉 Part 不依赖具体 store 或同步实现的产品 compound component。",
        "让集合 Item、空状态、Trigger 与 Content 区域无需复制内部行为即可替换。",
        "用职责明确的下划线目录组织组件本地私有文件。",
      ],
      workflow: [
        "先判断 primitive 与 product 行为，再决定重复数据迭代归消费者还是组件所有。",
        "根据状态、数据、语义、内容、样式、交互和集成职责确定公共接缝，而不是根据当前调用方数量。",
        "定义会在缺失 owner 时抛错的 Context 边界，以及合适的受控或 Provider 驱动状态契约。",
        "让每个公共宿主 Part 透明传递 props 与 ref，明确组合事件和样式，并暴露稳定状态属性。",
        "移除 child type 发现、静默丢弃 children，以及让导出 Part 无法触达的固定嵌套默认实现。",
        "应用私有目录分类，并在完成前验证至少一种有意义的替代排列或渲染器。",
      ],
      outputs: [
        "一个所声明 Part 均可直接使用或通过显式边界替换的 compound namespace。",
        "类型化的状态、Item 渲染、宿主 props、无障碍和元素替换契约。",
        "最小私有目录布局，以及所声明组合接缝确实可用的证据。",
      ],
      guardrails: [
        "不要因为只有一个生产调用方就降低 API 质量，也不要为了显得可复用而臆造配置。",
        "不要导出会被便利 facade 永久替换为内部副本的装饰性 Part。",
        "不要把 child.type 身份扫描、只取第一个匹配项或静默丢弃 children 当作组合协议。",
        "不要让样式 hooks 取代语义 HTML、键盘行为、焦点管理或 ARIA。",
        "保持 skill 自包含；它的组合决策不能要求预先安装其他 skills。",
      ],
      entryPoints: [
        { description: "分类、核心决策、创作清单和完成门槛。", label: "工作流" },
        {
          description: "与调用方数量无关的质量、Part 可达性、数据渲染、状态、宿主 props 和无障碍规则。",
          label: "组合契约",
        },
        { description: "私有下划线目录职责、命名、树形结构、导入和紧凑布局指导。", label: "目录布局" },
      ],
    },
    "find-local-skill": {
      category: "Agent 工作流",
      blurb: "先拆解请求，再寻找相关本地 skills。",
      lead:
        "一个 skill 选择工作流，用于先拆解请求、盘点本地 skills、选择适用项，再进入正常分析。",
      overview:
        "当 agent 需要在规划、路由或实现请求前检查可用本地 skills 时使用此 skill。它会把请求拆成交付物、工作流阶段、工具、领域和隐含前置条件，再结合会话内 skill 元数据和本地扫描器，覆盖普通项目 skills 文件夹、Cursor、Claude Code、OpenCode、Codex、共享 Agent Skills roots 和插件 skill 缓存，只加载真正影响任务做法的 skill 内容。",
      bestFor: [
        "在需求分析、规划或实现前寻找相关本地 skills。",
        "把模糊或多阶段请求通过显式 skill 选择来路由，而不是依赖记忆。",
        "发现由交付物、工具或工作流阶段隐含出来的前置 skills。",
        "审计普通项目 skills 文件夹、Cursor、Claude Code、OpenCode、Codex 和共享 Agent Skills roots 的可用 skill 覆盖。",
        "区分 `product-design:index` 这类带命名空间的插件 skills。",
      ],
      workflow: [
        "把请求拆成显式动作、交付物、工件、工具、工作流阶段和隐含前置条件。",
        "在读取额外 skill 内容前，先盘点会话上下文中已有的 skills。",
        "文件系统可用时运行本地扫描器，覆盖支持的用户、项目和插件 roots。",
        "在 broad inventory 之后，针对单个 facet 或紧密同义词组做聚焦补充搜索。",
        "用 skill 名、带命名空间的插件名、描述、显式提及、工具、文件类型、产品、领域、工作流线索和拆解出的前置条件做匹配。",
        "只选择会实质改变工作方式的 skills。",
        "按依赖顺序应用选中的 skill 工作流，再继续用户要求的分析或实现。",
      ],
      outputs: [
        "一段简短 skill 选择摘要，为每个选中 skill 给出一个理由。",
        "使用所选工作流产出的分析、计划、实现指导或实际工作成果。",
        "没有找到合适本地 skill 时的明确说明。",
      ],
      guardrails: [
        "拆解、盘点和选择完成前，不要开始解法分析。",
        "不要加载无关 skill 内容。",
        "第一次 broad inventory 前，不要用 query 缩小范围。",
        "不要把不相关的拆解 facet 塞进一个长 scanner query，因为 scanner 会要求所有词都匹配。",
        "当命名空间插件条目和泛用名称都可能匹配时，优先选择命名空间插件条目。",
      ],
      entryPoints: [
        { description: "Skill 盘点、选择和分析顺序规则。", label: "工作流" },
        { description: "扫描常见本地 skill roots 的文件系统工具。", label: "本地 skill 扫描器" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "github-context7-research": {
      category: "依赖库研究",
      blurb: "用源码与变更历史验证第三方库文档。",
      lead:
        "一个版本感知的证据工作流，用只读 GitHub 源码、测试和变更历史核对 Context7 公共文档。",
      overview:
        "当编码决策依赖外部库、SDK 或框架的精确 API 或行为时，使用这个可隐式自动调用的 skill。它会解析库与目标版本，通过 Context7 建立受支持的公共契约，把 GitHub 证据映射到同一发布版本，并区分文档用法、实现细节、测试以及 Issue 或 PR 的历史上下文。",
      bestFor: [
        "针对当前版本或项目锁定版本实现外部依赖接入。",
        "诊断公共文档未充分解释的运行时行为。",
        "检查 API 变化、回归、Bug workaround 和发布历史。",
        "用公共文档、精确 ref 源码和聚焦测试验证建议。",
      ],
      workflow: [
        "从用户输入或消费项目中识别包、规范仓库、具体问题和目标版本。",
        "解析 Context7 library ID，并只查询该版本与问题所需的公共文档。",
        "把包版本映射到不可变的 GitHub tag 或 commit，而不是静默使用默认分支。",
        "检查公共导出、类型、实现、测试和示例，只在需要时补充 release、commit、Issue 或 PR。",
        "核对两组证据，并把受支持用法与观察到的内部实现、历史上下文和 workaround 分开报告。",
      ],
      outputs: [
        "基于受支持公共契约的直接实现或诊断建议。",
        "用于验证的 Context7 library ID 与版本，以及 GitHub 仓库 ref 或 commit。",
        "对证据一致、冲突、版本映射未决、证据缺口和推断的明确说明。",
      ],
      guardrails: [
        "GitHub MCP 只用于只读研究；隐式调用永远不授权仓库写操作。",
        "不要把版本化文档与无关分支或发布版本的源码静默比较。",
        "不要把私有、生成、弃用、兼容层、测试专用或 feature-flagged 内部 API 推荐为公共 API。",
        "不要向 Context7 发送凭证、私有源码、专有标识符或个人数据。",
      ],
      entryPoints: [
        { description: "版本匹配、证据路由、核对、报告和只读 guardrails。", label: "工作流" },
        { description: "GitHub 与 Context7 MCP 依赖及隐式调用策略。", label: "运行时元数据" },
      ],
    },
    "how-why": {
      category: "代码理解",
      blurb: "追踪功能的实现路径，了解团队当初为何这样设计。",
      lead: "沿着代码看功能如何实现，查阅项目记录了解设计缘由，也可以把两者联系起来。",
      overview:
        "询问当前项目的实现或设计缘由时，Agent 可以自动选用这个 skill。你也可以显式调用 $how-why。问实现时，它会阅读相关代码。问设计初衷时，它会查阅 Git 提交、PR 讨论和决策记录。",
      bestFor: [
        "从点击保存到页面显示新值，中间发生了什么？",
        "哪个模块负责维护草稿？谁可以更新它？",
        "当初为什么把校验移到服务端？客户端还保留了哪些检查？",
      ],
      workflow: [
        "判断问题涉及当前实现、设计历史，还是两者都涉及。",
        "解释实现时，从入口沿着关键分支和状态变化追踪到结果。",
        "追溯设计时，找到相关改动，查证作者当时记录的理由。",
        "标明代码位置或历史来源，并指出现有证据的缺口。",
      ],
      outputs: [
        "直接回答问题，附上对应的代码位置或历史记录链接。",
        "区分有据可查的事实、推断和尚未确定的部分。",
      ],
      guardrails: [
        "只读分析项目，不改文件或 Git 状态，不运行项目或测试。",
        "避免仅凭当前实现推断作者当初的意图。",
        "排查故障用 $code-doctor，采集运行时证据用 $debug，调研第三方库用 github-context7-research。",
      ],
      entryPoints: [
        { description: "代码路径追踪、设计历史调查与证据引用方法。", label: "工作流" },
        { description: "显示名称、简短介绍和默认提示词。", label: "运行时元数据" },
      ],
    },
    "git-commit": {
      category: "Git 工作流",
      blurb: "根据 staged diff 起草 Conventional Commit 消息。",
      lead: "一个窄范围 commit 消息助手，只查看 index 并返回准确的 Conventional Commit 草稿。",
      overview:
        "当 staged changes 已准备好但 commit 文案需要更精确时使用此 skill。它检查 staged status、staged stats 和 staged diff，再根据即将提交的真实行为推断正确的 Conventional Commit 类型和消息，不会修改仓库。",
      bestFor: [
        "从当前 staged 批次生成清晰的 subject 和 body。",
        "检查 staged 工作是否混杂到不适合一个诚实的 commit。",
        "让 commit 文案扎根于即将提交的内容，而不是分支名或意图。",
      ],
      workflow: [
        "检查 `git status --short`、`git diff --cached --stat` 和 `git diff --cached`。",
        "如果没有 staged 内容则停止，而不是退回去看 unstaged work。",
        "根据 staged 行为推断 commit 类型，而不是只看分支名或意图。",
        "起草 Conventional Commit subject 和 body，准确命名用户可见或结构性变化。",
        "只返回消息文本，不运行 `git commit`。",
      ],
      outputs: [
        "一份 Conventional Commit 消息建议。",
        "当 staged 批次混杂或有误导性时给出警告。",
        "不修改仓库。",
      ],
      guardrails: [
        "只检查 staged changes。",
        "不要 stage 文件、读取 unstaged diff 或创建 commit。",
        "不要发明 staged diff 中看不见的产品上下文。",
      ],
      entryPoints: [
        { description: "只检查 staged 内容并起草 Conventional Commit 的规则。", label: "工作流" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    mr: {
      category: "Git 工作流",
      blurb: "使用并维护 Git MR/PR 辅助 CLI。",
      lead: "一个 Git 合并请求工作流，用于安全运行 mr CLI，覆盖分支策略、默认 detached 模式、请求提供方、配置、冲突恢复、自动更新提示和工具维护。",
      overview:
        "当需要通过 `mr`、`mrm`、`mrt` 或 `mrp` 创建、预览、配置、排查、安装、更新、卸载或维护 Git 合并请求或拉取请求时使用此 skill。它让 agent 遵循 CLI 真实的请求提供方行为、非阻塞更新提示和 inline/detached 冲突恢复路径，而不是自造手写 git 恢复步骤。",
      bestFor: [
        "从当前分支创建或预览到 master、test、prerelease 或任意目标分支的 Git 合并请求或拉取请求。",
        "检查本地是否缺少 mr，并在用户确认后安装。",
        "在 merge、rebase、merge-target、direct PR 和 detached 无感模式之间做选择。",
        "配置 CNB、GitHub、GitLab 或自定义请求命令。",
        "理解自动更新提示，以及禁用提示的环境变量。",
        "处理停住的 merge 或 rebase 状态，并保留 CLI 拥有的 resume 路径。",
        "维护 CLI 背后的 TypeScript/Pastel/Ink/Zod 实现。",
      ],
      workflow: [
        "执行会修改 MR 分支的命令前，先用 `git status --short --branch` 检查仓库状态。",
        "解析目标别名；对含糊的 MR 请求，先澄清 source、target，以及保留还是删除重建 MR 分支。",
        "当策略、无感模式或仓库状态不清楚时，先用 `--dry-run`。",
        "一次只运行一种策略，并尊重 `MR_STRATEGY`、`mr.strategy`、`MR_DETACHED` 和 `mr.detached` 的配置优先级。",
        "把交互式更新提示当作信息性 stderr，不当成工作流输出或命令失败。",
        "发生冲突时，把解决动作交给用户；只有在冲突已 staged 后，才重跑匹配的 `mr` resume 命令。",
        "编辑 CLI 项目时，先确认实现仓库身份，不假设本机路径，并让 README 行为说明、命令示例、图示和自动更新提示说明与实现保持一致。",
      ],
      outputs: [
        "`mr`、`mrm`、`mrt` 和 `mrp` 工作流的安全命令选择。",
        "自动更新提示的解释和禁用指导。",
        "与当前 CLI 实现一致的冲突 handoff 和 resume 指令。",
        "针对 mr 项目的有范围维护建议和验证命令。",
      ],
      guardrails: [
        "不要组合多个策略 flag，也不要把 `--rm-mr` 和 `--pr` 一起用。",
        "不要用手写 git commit、手动 push 或 shortcut `--pr` 流程替代 CLI 冲突恢复。",
        "除非用户明确要求该具体操作，否则不要修改已停住的 merge/rebase 状态。",
      ],
      entryPoints: [
        { description: "MR 命令选择、策略规则和冲突恢复 guardrails。", label: "工作流" },
        { description: "详细命令面、无感模式、配置、安装和维护说明。", label: "CLI 参考" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "split-commits": {
      category: "Git 工作流",
      blurb: "把混杂 working tree 拆成聚焦的本地 commits。",
      lead: "一个有纪律的 staging 工作流，把宽泛本地修改拆成短而可审查的 commit 序列。",
      overview:
        "当无关事项、重构、行为变化、生成文件或可分离 hunk 混在一起时使用此 skill。它规划逻辑批次，一次 stage 一个批次，并调用 `git-commit` 生成消息。用户授权可以覆盖单个批次或整轮提交；仅在尚未授权时，对准备好的批次请求确认，并遵守用户要求的逐批确认。",
      bestFor: [
        "分离同一个 working tree 中的无关事项。",
        "把重构和行为变化分开。",
        "构建更容易审查、回滚和解释的本地 commits。",
      ],
      workflow: [
        "检查当前 Git 状态，包括 staged 和 unstaged 工作。",
        "判断修改是否需要拆分，并写出简短 commit 计划。",
        "改变 staged 文件前尊重现有 index 内容。",
        "一次只 stage 一个逻辑批次，并只包含属于该批次的文件和 hunk。",
        "调用 `git-commit` 并展示 staged 摘要和消息；已有授权覆盖该批次时继续提交，否则请求确认。",
      ],
      outputs: [
        "一组聚焦 commits 的建议顺序。",
        "一次一个 staged 批次，并配套 Conventional Commit 草稿。",
        "在用户明确授权的批次或提交序列内创建本地 commits。",
      ],
      guardrails: [
        "不要把 push 包含在拆分工作流里。",
        "不要为了方便把无关修改压进一个 commit。",
        "重塑 index 时不要覆盖用户已有修改。",
      ],
      entryPoints: [
        { description: "Commit 规划、staging、批准和排序规则。", label: "工作流" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "multitask-coordinator": {
      category: "Agent 协作",
      blurb: "跨 subagent 与子任务会话，通过层级化任务与决策所有权协调多步骤工作。",
      lead:
        "一个层级协调器：分配任务、决策和写入所有权，让每个节点在本地、subagent 或持久子任务会话中执行，保护 worker 上下文，路由冲突并验证集成结果。",
      overview:
        "用于需要协调并行或依赖工作流的非平凡多步骤任务，或把一项自包含的工作交给独立会话。显式调用后，root parent 构建任务与决策图，为每个重大决策域和写入边界分配唯一 owner，为每个节点选择本地、subagent 或持久子任务执行载体，为用户要求的子任务会话撰写自包含 brief，让每个子任务保持为 leaf，或任命为协调自身部分的有界 sub-root，仅为可独立分解的子树任命有界 subplanner，在层级或上下文交接需要共享记忆时使用有所有权且单写者的临时实体文档，以事件驱动方式调度就绪工作、路由冲突，并保留最终集成与清理所有权。该 skill 仅支持显式调用：由用户使用 `$multitask-coordinator` 调用，或由持久子任务 brief 点名它来任命有界 sub-root；仅凭提示词匹配不会自动激活。",
      bestFor: [
        "通过显式任务与决策图协调并行和依赖工作流。",
        "把独占决策域委派给容量与范围受限的递归 subplanner。",
        "把自包含工作交给持久子任务会话，附带完整 brief、leaf 或有界 sub-root 角色、隔离分支，并由用户掌握合并关口。",
        "需要时通过有所有权且单写者的临时实体文档共享已接受决策和 handoff。",
        "在大型仓库或迁移中防止决策脑裂、过期契约和重叠写入。",
        "在已验收结果解锁依赖工作时保持健康 worker 不被打断。",
        "审计层级编排中的所有权漂移、失控递归、争用或验证缺口。",
      ],
      workflow: [
        "在已有授权内框定根规格，并在派发 writer 前读取适用规则和 dirty state。",
        "冻结实施契约前，把受影响的现有能力及其与新增能力的交互纳入根验收；探索未决边界，不把假设的模式拆分或所有权变化当作既定要求。",
        "构建带依赖、owner、执行载体、稳定输入、范围、证据和验收标准的任务与决策图。",
        "运行内需要结果的节点留在本地或 subagent；只有用户要求、且有独立交付物的工作才启动持久子任务会话，启动前先核实前提，选择基于包含其输入的分支的隔离工作区，并让它保持为 leaf，除非其工作可独立分解到足以作为有界 sub-root 运行。",
        "需要临时记忆时，在共享容器中创建独占运行目录，并遵守明确指定的运行路径与保留策略。",
        "让当前 planner 保留小型或紧耦合工作；仅为独占且可分解的子树任命 subplanner。",
        "将 worker 绑定到已接受的决策和契约版本，再在所有权、隔离和集成容量内派发有用的就绪工作。",
        "增量检查终态证据，按类型路由冲突，并在验收后立即解锁依赖项。",
        "重试失败的 writer 前，确认其已停止写入，检查部分改动，并提供恢复后的基线。",
        "依据现有能力图检查集成行为，包括共存与交接场景；把缺口交给共享决策 owner 解决，并区分视觉、局部交互和端到端结论。",
        "完成必需且与风险匹配的集成检查后收尾；仅在出现新增改动、失败或未解决疑点时继续验证。",
      ],
      outputs: [
        "一份带明确层级、依赖、决策 owner 和写入边界的任务与决策图。",
        "一个可选的 marker-owned 临时记忆根目录，包含精确路径且每份文档只有一个 writer。",
        "带委派权限、稳定输入、范围、证据和验证要求的 subplanner 与 worker 合同。",
        "自包含的持久子任务 brief，携带子任务角色、冻结的决策、边界、完成标准、检查项和预期报告。",
        "对已验收工作、冲突路由、过期输入、阻塞点、剩余风险和最终验证的证据化综合。",
      ],
      guardrails: [
        "在仓库规则、dirty state、决策所有权和写入所有权明确前，不要派发 writer。",
        "不要为同一重大决策域或共享写入边界分配多个 owner。",
        "worker 可在已接受契约内自行处理常规、可逆的细节；内部验收不扩大授权，也无需为已授权工作再次请求批准。",
        "不要让普通 worker 继续委派；只有明确任命的 subplanner 才能获得后代容量和范围。",
        "不要扫描、广泛注入、并发编辑或不安全删除临时共享记忆文档。",
        "保护健康 worker 的连续执行；仅在失败、冲突、超时、安全风险、新指令或资源限制等规定条件下干预。",
        "没有审查改动文件、产物、命令输出或其他具体证据前，不要把 worker 输出当作事实。",
        "不要启动用户未要求的持久子任务会话；合并、停止或归档会话都需用户同意。",
        "让有界 sub-root 留在 brief 的写入边界和授予的决策域内，使用自己的共享记忆，也不启动用户未要求的会话。",
      ],
      entryPoints: [
        { description: "层级任务与决策所有权、冲突路由、健康 worker 连续性、综合和验证规则。", label: "工作流" },
        { description: "磁盘协调记忆的位置、所有权、内容、保留和安全清理规则。", label: "临时共享记忆" },
        { description: "何时让节点作为独立会话运行，以及前提核实、leaf 或 sub-root 角色选择、brief 内容、工作区与基线选择、协调、合并关口，以及被任命的 sub-root 如何运行其部分。", label: "持久子任务" },
        { description: "层级调度、决策一致性和编排有效性的指标与场景。", label: "调度审计" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "plan-mode": {
      category: "规划",
      blurb: "创建目录化的可编辑 Markdown 实施计划工作区。",
      lead:
        "以目录为一等公民的规划工作流：用精炼的 plan.md 作为总入口，按需扩展调研、设计、决策与任务分片文档，并进行全目录完整性校验。",
      overview:
        "当期望的交付物或阶段是可审阅、可编辑的计划工作区、架构与方案权衡分析或结构化实施交接时使用此 skill。它默认创建计划目录（`docs/plans/<YYYY-MM-DD>-<slug>/plan.md`）且不生成多余空文件，随复杂度按需通过 CLI 扩展 `research.md`、`design.md`、`decisions.md`、`tasks/<shard>.md` 与 `grill-me/`，并在交接前校验标题、占位符、相对链接与目录索引完整性。在某个待办要新建东西之前，调研会按概念搜索仓库、标准库和已声明的依赖，并记录复用决定，这部分接替了原 `reduce-reinvention` skill 的规划侧能力。只要求规划时停在实施前；已授权实施时沿用既有授权继续，不额外增加审批门禁。",
      bestFor: [
        "在独立自包含的计划目录中规划多文件实现、架构、路由、数据流或权衡较多的工作。",
        "保持 `plan.md` 简洁便于审批，同时按需将深度调研（`research.md`）、契约图示（`design.md`）与决策账本（`decisions.md`）拆分到伴随文档。",
        "将分阶段或并行任务拆分为互不重叠的 `tasks/<shard>.md` 执行分片，便于按需授权与 subagent 投喂。",
        "在待办新建东西之前先查找已有代码、标准库能力或已声明的依赖，并记录采用、适配、扩展还是自建。",
        "在 `<plan-dir>/grill-me/` 内聚落盘 `grill-me` 拷问会话，或归档外部已完成的规划级 outcome。",
        "在仅规划阶段严守项目文件只读边界，或在已有授权范围内实施全部或选定待办与分片。",
      ],
      workflow: [
        "先判断当前阶段仅限规划还是已授权实施，随后初始化或复用 `<plan-dir>/plan.md` 并给出路径。",
        "开展与风险相称的只读调研，包括在任何待办新建东西之前按概念搜索可复用资产，让 `plan.md` 聚焦目标、代码引用、带复用决定的主待办、验证命令与授权状态。",
        "仅在内容确需分层时通过 `plan_artifact.py add` 创建并自动索引 `research.md`、`design.md`、`decisions.md` 或 `tasks/<shard>.md`。",
        "仅当未决选择会实质改变计划时提出聚焦澄清问题，并立即将结论写回目录文档。",
        "结合证据压力测试假设；需要深度拷问时用 `--dir <plan-dir>/grill-me` 调用 `grill-me`，或用 `add --kind grill-outcome` 归档外部结果。",
        "对整个计划目录运行 `plan_artifact.py check`，通过后交付规划结果或按授权实施待办与分片并完成约定验证。",
      ],
      outputs: [
        "通过校验的计划目录（`plan.md` 及按需创建的 `research.md`、`design.md`、`decisions.md`、`tasks/*.md`）。",
        "运行压力测试时内聚或归档在 `grill-me/` 下并已索引到 `plan.md` 的记录与规划结果。",
        "通过 `plan_artifact.py status/check --output` 可选导出的结构化 JSON 状态与校验报告。",
        "清晰的计划/分片实施交接，或附带相称验证结果的已授权实现。",
      ],
      guardrails: [
        "仅规划阶段写入严格限定于 `<plan-dir>/` 与 `grill-me` 产物，不得编辑项目代码、安装包、启动服务或修改 Git 状态。",
        "不要提前生成空白伴随文档，也不要在 `<plan-dir>` 中留下未索引的孤儿 Markdown 文件。",
        "实施前必须从磁盘重读 `plan.md` 与目标 `tasks/*.md` 分片；已有授权覆盖的工作无需再次请求批准。",
      ],
      entryPoints: [
        { description: "目录优先的规划边界、CLI 工作流、依赖协同与交接规则。", label: "工作流" },
        { description: "初始化计划目录、按需生成并索引伴随文档、输出状态摘要并校验全目录完整性。", label: "计划目录 CLI" },
        { description: "覆盖 init、add、status、check、grill-me 归档及单文件兼容的回归测试。", label: "CLI 回归测试" },
        { description: "渐进式分层规范、伴随文档结构、索引规则与分片交接契约。", label: "目录结构规范" },
        { description: "生命周期、模式边界、研究策略、图示与常见失败模式。", label: "架构参考" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    debug: {
      category: "运行时采集",
      blurb: "记录复现期间的运行时事件，标出采集缺口。",
      lead:
        "用断点和结构化探针记录复现过程中发生的事，核对哪些事件已经写入日志、哪些记录可能缺失。",
      overview:
        "可以单独使用 $debug 抓取事件、操作采集器，也可以离线汇总已保存的日志。两个技能都安装后，$debug 会把故障定位和修复请求交给 $code-doctor。你明确要求采集，或排查中缺少运行时证据时，Code Doctor 会调用 $debug。",
      bestFor: [
        "$debug 我来复现搜索结果显示旧数据的问题，帮我记录请求和响应的先后顺序。",
        "$debug 采集 WebSocket 流开头 30 秒的事件，保持连接打开。",
        "$debug 汇总上次采集结果，检查事件序列有没有缺口。",
      ],
      workflow: [
        "明确要观察的事件和采集终点。可以记录正常流程作为对照，也可以检验具体假设。复现前先校验断点和探针计划。",
        "一次设置好首批安全的断点。暂停可能改变时序时，改用非暂停探针。",
        "复用项目日志或恢复已记录的采集会话。请你复现前，先确认采集已开启，并提供仪表盘状态。",
        "你回复复现完成后，代理会停用本轮探针，尽可能完成待写入的日志并冻结采集器。无需手动点击停止或冻结。",
        "核对探针触发次数、采集器接收的事件数和实际写入的记录数。汇总结果、标出缺口，将证据交给你或 Code Doctor。",
        "补采或复验时使用新的运行 ID。清理时先保留所需证据，再核对各轮记录，移除本次排查的临时探针。共享或由宿主提供的采集器保持运行。",
      ],
      outputs: [
        "经过校验的采集计划，以及会话、运行 ID 和观察时段的记录。",
        "按关联关系整理的事件摘要、检查点、序列缺口和证据位置。",
        "已移除和为下一轮保留的探针与临时文件清单。",
      ],
      guardrails: [
        "单独采集时不判断故障根因，也不改变业务行为。",
        "每轮默认由你复现，除非你明确委托本轮或剩余各轮。要求分析已有证据不会改变复现安排。",
        "按记录恢复原会话，复用可用的仪表盘。采集器保持冻结，直到下一轮准备就绪。",
        "日志中排除敏感信息。活动探针每次触发都单独写入一条 NDJSON 记录，合并发送也保留全部事件。",
        "无法确认日志送达或探针停用时，标记为采集不完整。单凭事件缺失或断点未命中，无法排除某条执行路径。",
      ],
      entryPoints: [
        { label: "工作流", description: "规划采集、协调复现、交接证据并清理现场。" },
        { label: "覆盖规划", description: "根据观察目标设置断点和探针，在复现前检查覆盖范围。" },
        { label: "运行时参考", description: "启动采集器、管理会话、记录结构化日志及清理。" },
        { label: "浏览器参考", description: "选择浏览器原生适配器，设置持续流检查点，记录 fetch 请求和生命周期事件。" },
        { label: "覆盖校验器", description: "校验流程观察和假设检验两类计划中的断点、探针及覆盖范围。" },
        { label: "相对路径助手", description: "计算并校验临时辅助文件的相对路径。包名和别名由项目自身解析。" },
        { label: "会话助手", description: "启动、检查和停止本地采集器，使用已记录的就绪文件恢复会话。" },
        { label: "日志摘要器", description: "先汇总 NDJSON 记录并检查事件连续性，再查看具体事件。" },
        { label: "采集器", description: "本地 NDJSON 采集器和仪表盘的实现。" },
        { label: "生命周期测试", description: "覆盖会话、采集计划同步、事件关联摘要和仪表盘的回归测试。" },
        { label: "采集计划测试", description: "检查调试器策略、断点批次、计划结构、映射和检查点。" },
        { label: "仪表盘摘要测试", description: "检查消息、事件名、探针 ID、空白和空状态的显示。" },
      ],
    },
    "grill-me": {
      category: "计划压力测试",
      blurb: "一次一个高杠杆问题，压力测试计划或设计。",
      lead: "一个结构化追问工作流，用于明确假设、权衡、风险和范围边界。",
      overview:
        "当计划、设计、rollout 或技术方向需要在实现前接受压力测试时使用此 skill。它一次问一个问题，保持 Markdown Q&A log 同步，并在决策足够具体、可交给另一位工程师执行时产出可规划结果。",
      bestFor: [
        "把模糊计划转化为明确的成功标准、非目标和阶段边界。",
        "发现隐藏失败模式、不可逆决策和 stakeholder 成本。",
        "从实时问答会话中产出可规划记录。",
      ],
      workflow: [
        "为当前会话开始或恢复本地 grilling log。",
        "询问最高杠杆的未解决问题，而不是收集浅层偏好。",
        "在相关时覆盖目标、范围、stakeholders、替代方案、风险、验证、rollout 和 rollback。",
        "随着计划变清晰，同步维护对话记录。",
        "最终生成 planning-ready outcome Markdown，并移除 active session 指针。",
      ],
      outputs: [
        "一份实时 Q&A transcript。",
        "一份最终的 planning-ready outcome document。",
        "明确的假设、权衡、风险和开放决策。",
      ],
      guardrails: [
        "一次只问一个问题。",
        "不要把模糊回答当作最终规划输入。",
        "完成后不要留下 active session pointer。",
      ],
      entryPoints: [
        { description: "提问标准、覆盖地图和最终化流程。", label: "工作流" },
        { description: "本地 transcript 和 outcome 文件支持。", label: "会话脚本" },
        { description: "已记录追问行为和会话生命周期说明。", label: "参考" },
      ],
    },
    "aside-devtools": {
      category: "浏览器调试",
      blurb: "使用 Aside 原生 CDP 调试标签页，在 Codex 中也可使用 ChatGPT 浏览器扩展。",
      lead: "在问题发生的 Aside 标签页中追踪失败请求、检查布局或分析性能。",
      overview:
        "需单独安装官方 aside-browser 技能。用 $aside-devtools 显式调用，支持斜杠命令的环境也可使用 /aside-devtools。普通页面检查沿用 Aside 官方流程。排查内存泄漏或导入本地文件时，所有宿主都优先使用 Aside 原生 CDP。其他深度调试任务中，Codex 优先使用 ChatGPT 浏览器扩展，扩展不可用或缺少所需能力时可改用 Aside 原生 CDP。Antigravity、Claude Code 等其他宿主跳过扩展，使用 Aside 原生 CDP。各宿主均可按需使用 Chrome DevTools MCP 的专项工具。",
      bestFor: [
        "结合请求详情和控制台消息排查 HTTP 错误。",
        "追踪网络事件的先后顺序，或在调试器支持时设置断点并暂停执行。",
        "使用支持相应功能的 MCP 服务记录性能轨迹、获取堆快照、模拟运行环境或执行 Lighthouse 审计。",
      ],
      workflow: [
        "确认目标标签页，根据当前宿主和所需证据选择调试通道。",
        "验证连接和目标页实际支持的操作，再开始采集。",
        "只收集与问题相关的数据，完成后恢复临时设置并保留用户原有的标签页。",
      ],
      outputs: [
        "针对目标页的调试结论、相关证据和未能采集的内容。",
        "定位远程调试连接故障。在 Codex 中还可排查 ChatGPT 扩展连接问题。",
      ],
      guardrails: [
        "同一标签页只使用一个控制通道，并对请求中的敏感信息脱敏。",
        "连接 MCP 前说明它可能访问所有标签页，由用户确认远程调试授权。",
      ],
      entryPoints: [
        { label: "工作流", description: "显式调用、通道选择和调试后清理。" },
        { label: "Aside 原生 CDP", description: "在 Aside REPL 中采集事件、验证命令支持情况并释放调试会话。" },
        { label: "ChatGPT 扩展（仅限 Codex）", description: "识别并接管 Aside 标签页，验证原始 CDP 访问能力。" },
        { label: "扩展连接恢复（仅限 Codex）", description: "排查扩展和 Native Messaging 连接故障。" },
        { label: "Chrome DevTools MCP", description: "连接 Aside，执行 Lighthouse 审计、分析性能轨迹、获取堆快照或模拟运行环境。" },
        { label: "MCP 连接检查", description: "在 macOS 上只读检查调试端口和 MCP 配置，无需接管页面。" },
      ],
    },
    "code-doctor": {
      category: "故障排查与代码审查",
      blurb: "定位具体故障的根因，或审查改动带来的行为回归和结构风险。",
      lead:
        "描述故障或指定要审查的改动。Code Doctor 会追踪证据，按你的要求修复问题，并对照原始目标验收。",
      overview:
        "本页的安装命令默认带上可选的 $debug。即使工作区没有改动，Code Doctor 也能用代码、测试和已有日志排查故障。仅在需要运行时采集时才查找 $debug。若未安装，它会提示单独安装的命令，继续排查并说明哪些结论尚无法验证。直接调用 $code-doctor 且未指定任务时，默认审查行为和结构。你也可以只查一项，或沿用 Bugbot 和 Thermobot 的历史报告。",
      bestFor: [
        "$code-doctor 为什么旧搜索结果偶尔会覆盖新结果？只解释原因，不改代码。",
        "$code-doctor 修复搜索结果被旧数据覆盖的问题并验收。需要记录请求时序时用 $debug。",
        "$code-doctor 检查当前分支的行为回归和结构风险。",
        "$code-doctor 只检查暂存改动中用户可见的行为。",
        "$code-doctor 只检查这段提交的可维护性。",
        "$code-doctor 修复上份报告里的 B1 和 F2。",
        "$code-doctor 验收上次修复，不重新全面审查。",
      ],
      workflow: [
        "排查具体故障时，对照预期行为和实际表现，追踪最早的异常状态或错误判断如何导致最终现象。",
        "Code Doctor 可以先请 $debug 记录正常流程作为对照，再检查证据是否完整，逐一验证可能的原因。",
        "审查改动时，确认比较基线，按要求检查行为、结构或两者，保存发现的问题和覆盖缺口。",
        "收到修复请求后，消除故障根因，复验原始问题和相关场景。需要运行时证据时，请 $debug 单独采集一轮。",
        "如果用过 $debug 采集，Code Doctor 会在排查结束时通知它清理资源。仅做验收时也一样。",
        "验收审查报告中的修复时，复核前几轮的结果，并分别与原始基线和本轮修复前的快照比较。",
      ],
      outputs: [
        "故障排查会给出从根因到现象的证据链，或说明还有哪一环无法确定。",
        "审查报告为行为问题（B1、B2）和结构问题（F1、F2）分别编号，并列出每项判断的证据。",
        "修复后说明实际改动、验收结果和剩余风险。",
      ],
      guardrails: [
        "仅要求诊断或审查时不修改业务行为。只做审查时保留源码和 Git 暂存区原状。",
        "故障可能早已存在。将回归归因于某次改动前，先对照基线核实。",
        "同一根因再次引发回归时，先重新评估实现方案。",
        "前几轮的阻断问题会持续影响交付，直到复核确认已修复，或有权决定的人明确接受例外。",
      ],
      entryPoints: [
        { label: "工作流", description: "选择故障排查、代码审查或跟进先前的工作。" },
        { label: "故障排查", description: "从现象追查原因，按需请 $debug 采集运行时证据，验收授权范围内的修复。" },
        { label: "根因记录", description: "跨轮次记录证据、已排除的原因和待确认的问题。" },
        { label: "审查范围", description: "确定要审查的改动和比较基线。" },
        { label: "行为审查", description: "追踪生产缺陷和用户可见回归，定位引发问题的改动。" },
        { label: "结构审查", description: "检查职责归属、代码复用和不必要的复杂度。" },
        { label: "修复决策", description: "按根因归并问题，在授权范围内选择修复方案。" },
        { label: "验收", description: "核对原始目标、指定问题和本轮修复的影响。" },
        { label: "快照脚本", description: "记录 Git 快照，识别审查范围外的改动。" },
        { label: "报告校验", description: "检查报告各项内容是否一致。" },
        { label: "修复记录", description: "追踪每轮修复的决策和验收结果。" },
      ],
    },
    "artifact-template-soft-focus-color-haze": {
      category: "图像生成",
      blurb: "用全新构图创作克制的抽象柔焦色雾图像。",
      lead: "一个感知输出模式的图像生成模板，用于创作细颗粒柔色场与暧昧失焦主体。",
      overview:
        "使用此 skill 以 Soft-Focus Color Haze 的视觉语言创作新图像，而不复制两份保留参考图中的主体或布局。它会为纯背景与主体引导请求选用独立参考，以宽阔低频色彩体积构图，并保持安静留白、哑光颗粒与清晰冷暖分离。",
      bestFor: [
        "生成色彩动势克制、留有安静低细节区域的全出血抽象背景。",
        "将提供的图像或指定主体转化为半抽象、柔焦的色彩存在。",
        "生成在位置、裁切、流向与留白方向上都有明显差异的变体。",
        "在不依赖锐利轮廓、硬阴影或写实材质细节的情况下保持主体与色场分离。",
      ],
      workflow: [
        "从 skill 包中解析标准背景参考与专用主体风格参考。",
        "将每个输出分类为纯背景或主体引导，并保持两种模式互不污染。",
        "只选一份与模式匹配的风格参考，将其作为视觉语言证据，而不是编辑目标。",
        "主体引导输出必须先依据用户指定或明确随机构图卡锁定位置。",
        "从宽阔柔焦色彩体积开始生成，再检查抽象度、色彩分离、位置、颗粒以及对参考布局的独立性。",
      ],
      outputs: [
        "一张使用 Soft-Focus Color Haze 视觉语言全新构图的全出血图像。",
        "不暗示焦点物体或可识别图案的纯背景图像。",
        "除非明确要求可读性，否则语义种子保持暧昧的主体引导图像。",
        "当请求多个输出时，生成构图明显不同的变体。",
      ],
      guardrails: [
        "不要复制保留参考图的主体、几何、精确色值、裁切或空间排列。",
        "除非用户明确要求比较或融合，不要同时传入两份模板参考。",
        "不要先构建写实物体再模糊；从一开始就应用失焦色彩平面构建图像。",
        "不要让主体融入背景、在缩略图尺寸立即变得写实，或偏离锁定位置。",
      ],
      entryPoints: [
        { description: "模式路由、风格语法、构图卡、对比门禁与视觉 QA 规则。", label: "工作流" },
        { description: "标准背景参考与预览图路径。", label: "模板元数据" },
        { description: "纯背景生成的风格参考。", label: "背景参考" },
        { description: "主体引导生成的风格参考。", label: "主体参考" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
    "high-fidelity-prototype": {
      category: "交互设计",
      blurb: "从需求、设计稿或现有界面出发，做出可以亲手操作、反复体验的高保真原型。",
      lead: "按实际使用尺寸体验新交互，从第一次操作到看见结果，遇到问题还能重试。",
      overview:
        "“我想先在手机上试试改约。要是选好的时段被抢走，换个时段后，之前写的备注还在吗？”支持自动选择技能的智能体能从这样的需求中判断出你想试用原型。它会用真实控件和模拟响应做出这段流程，再对照设计稿或现有产品检查操作结果。",
      bestFor: [
        "根据需求、设计稿或录屏，尝试一条新的操作流程。",
        "在现有界面上试验新方案，保留快捷键、草稿和原有操作。",
        "在目标平台上检查动效、焦点切换和窗口行为。",
      ],
      workflow: [
        "根据要验证的问题，选择可点击的设计稿、网页原型或原生应用。",
        "先跑一遍现有交互，或根据需求做出一个有代表性的完整场景。",
        "让相关控件共享操作状态，在调用外部服务时模拟响应。",
        "按目标尺寸实际操作，检查中断后能否恢复，再从头体验一遍。",
      ],
      outputs: [
        "按要求制作的原型、可编辑源文件，以及打开和重放的方法。",
        "简要说明复用了什么、改了什么、哪些行为是模拟的，以及实际验证了哪些结果。",
      ],
      guardrails: [
        "把演示控件与产品界面分开，使用独立的测试数据，避免影响真实账户。",
        "窗口激活、键盘焦点等系统行为需要在目标平台上验证。",
      ],
      entryPoints: [
        { label: "原型制作流程", description: "选择合适的载体，串起完整交互并验证结果。" },
        { label: "原生原型", description: "隔离运行环境，检查桌面窗口、移动端输入和动效。" },
      ],
    },
    "product-motion-film": {
      category: "动效设计",
      blurb: "从一次真实操作出发，用贴合产品的运镜、字体和声音制作宣传片。",
      lead: "抓住产品为用户带来变化的那一刻，从分镜开始，一直做到配好声音的完整成片。",
      overview:
        "一段语音变成相互关联的笔记，改动一张图纸后所有视图随之更新。先找到观众能看见的变化，再决定镜头何时推进、何时停稳，哪一声提示能让操作更容易看懂。可以从实际产品、源码、录屏、素材或创意简报开始。已有成片时，可以按原速对照两版，找出画面抖动或声音错位的原因。",
      bestFor: [
        "制作产品发布片，或用一支短片讲清一个功能。",
        "对照实际产品还原一次完整交互，保留真实的操作过程和结果。",
        "重剪缺少记忆点的段落，修正窗口漂移、字幕遮挡和声音错位。",
      ],
      workflow: [
        "选出观众最需要看到的结果，在产品中核对实现它的步骤。",
        "比较不同的开场和结尾。设计英雄镜头时，先找到上一场留下的线索和下一场要用到的结果。",
        "带着声音试剪最难的段落，选择最能让观众记住产品变化的表现方式。",
        "在实际画面里分别试排界面、标题和字幕。字幕需要流光时，从产品配色中取色。",
        "阅读和输入时让容器停稳。物体跨镜头移动时，衔接好位置和速度。",
        "按正常速度完整观看成片，再静音检查操作逻辑，交付前复核导出文件的画面和声音。",
      ],
      outputs: [
        "逐镜分镜，或完整成片、可编辑工程和重新导出说明。",
        "按需交付字幕文件、无字幕版或新旧版本的并排对照。",
        "带时间码的复核记录和所测片段的数据。",
      ],
      guardrails: [
        "从当前产品重新构思开场、配色和节奏，避免沿用上一支片的套路。",
        "说明模拟画面和压缩过的等待时间。演示时避开私人数据和真实交易。",
        "同时检查镜头和容器的位置，保留输入、选中等局部反馈。",
      ],
      entryPoints: [
        { label: "影片制作流程", description: "从选择演示内容到剪辑、复核与交付。" },
        { label: "英雄镜头设计", description: "从每场独有的动作里构思视觉高潮，连着前后镜头按原速回看。" },
        { label: "字体与配色", description: "在具体镜头里对比字体，选择清晰且符合产品风格的字幕颜色。" },
        { label: "本地制作工具", description: "配置渲染环境、混音，导出有字幕和无字幕的版本。" },
        { label: "窗口与卡片稳定性", description: "核对四角坐标，在导出文件中追踪固定细节。" },
        { label: "全片对照", description: "原速比较整片，对齐相同的操作，检查关键转场。" },
        { label: "检测脚本", description: "测量画面变化、字幕对比度、静止区间位移和音频时间偏差。" },
      ],
    },
    "youtube-analysis": {
      category: "YouTube 分析",
      blurb: "先检查依赖和 vidIQ 积分，再用 vidIQ 和 YouTube Data API 分析频道与视频，或按 brief 找博主。",
      lead: "一个 YouTube 分析工作流：先确认数据源就绪、按余额规划 vidIQ 积分，再动手花钱。",
      overview:
        "当结论需要依赖具体 YouTube 频道或视频的真实数据时使用此 skill，比如合作视频复盘、签约前的达人评估、频道体检、竞品对比、内容拆解、评论区分析，以及按 brief 找合适的博主。它先识别用户真正要弄清或决定的事，而不是把请求套进固定的任务类型，然后把 vidIQ MCP 和官方 YouTube Data API v3 结合起来：批量数据走免费 API，复用已付费的 vidIQ 结果，最后输出标注了推断和待补充数据的 Markdown 报告。任何支持 MCP 的 agent 都能用，附带脚本需要 Python 3.8+。该 skill 支持自动触发：只要请求需要依赖真实的 YouTube 频道或视频数据，agent 就可以自动启用；用户也可以直接用 `$youtube-analysis` 调用。无论哪种方式，花费积分和配额前的预检与预算关卡都照常执行。",
      bestFor: [
        "复盘表现不佳的商单或达人视频，包括评论区有转化、后台却没记到的归因缺口。",
        "签约前评估博主：受众匹配度、播放稳定性、竞品赞助，以及标明假设的注册量估算。",
        "频道体检、竞品对比、视频内容拆解和评论情绪分析。",
        "按 brief 找博主：关键词和竞品反查发现、批量初筛、公开联系邮箱和分档名单。",
      ],
      workflow: [
        "识别意图：目标和它服务的决策、分析对象及其角色、能改变结论的证据、积分上限和交付形式。",
        "免费查询 vidIQ 余额确认连接，运行 YouTube Data API 预检；缺什么就引导安装什么。",
        "先复用已完成的 vidIQ 任务，再按实时余额或用户给的上限规划付费调用，高价计划先确认。",
        "用免费 API 脚本拉取频道基准、description 审计、商单扫描和匿名化的评论摘要。",
        "需要找博主时，先按配额规划关键词矩阵并反查竞品，再用从 brief 推出的打分表批量初筛。",
        "只把积分花在 vidIQ 独有的数据上，比如字幕、分镜时间轴和同龄播放曲线。",
        "按证据需要组合分析模块，出 Markdown 报告，写明数据来源、推断、缺口和实际花费的积分。",
      ],
      outputs: [
        "vidIQ 和 YouTube Data API 的就绪情况表，以及缺失项的安装步骤。",
        "列出每项调用单价、剩余余额和重置日期的 vidIQ 积分计划。",
        "评论者已匿名、推断已标注、并列出需向博主索取数据的 Markdown 报告。",
        "分档的博主名单（Markdown 和 CSV），含播放中位数、冲突标记，以及带来源的公开联系邮箱。",
      ],
      guardrails: [
        "查余额、做预算之前不花 vidIQ 积分；用户给了上限就不超出。",
        "不让用户把 API key 贴进聊天，也不用 yt-dlp 或浏览器自动化抓取 youtube.com。",
        "不把从评论推断的受众画像当成实测数据。",
        "不猜博主邮箱；隐藏的商务邮箱列出来交给用户自己查看。",
      ],
      entryPoints: [
        { description: "意图识别、预检、积分闸门、数据采集、分析和交付步骤。", label: "工作流" },
        { description: "各客户端的 vidIQ MCP 安装方法和 YouTube Data API key 的保存方式。", label: "安装指引" },
        { description: "API 与 vidIQ 的分工、工具单价、各分析模块的积分成本、API 配额和数据边界。", label: "数据源" },
        { description: "可组合的分析模块：表现、内容、受众、转化漏斗、达人匹配、预测、竞品对比、诊断和找博主。", label: "分析模块" },
        { description: "预检、积分规划、API 拉取、指标计算、频道发现和初筛脚本都在这个目录下。", label: "脚本" },
        { description: "此 skill 的可选 agent 运行时元数据。", label: "运行时元数据" },
      ],
    },
  },
};

export function getSkillTranslation(slug: string, locale: Locale) {
  return skillTranslations[locale]?.[slug];
}
