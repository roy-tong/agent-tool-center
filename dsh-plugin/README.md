# @roy-tong/dsh-tool-center

把 `agent-tool-center` 接进 DeepSeek Harness 的组合包（bundle）：一个 Host 插件，自动发现 `skills/` 下的本地 skill（含独立拆分的 `my-voice` 与 `my-taste`）并注册 **4 个可执行工具**。安装后不需要逐个端挂符号链接，skill 与管线跟着 profile 走。

- 包类型：DSH bundle（`dsh.bundle.patch`）+ Host 插件（无 Web UI）
- 依赖：DSH `0.2.x`（`@deepseek-ai/dsh-tools` / `dsh-skill` 由安装提供，不随包下载）
- 代码位置：本仓库 `dsh-plugin/`，工具与 skill 仍以工具中心为唯一实体，插件只做接线

## 安装

本地路径安装（推荐，改动即时生效）：

```bash
dsh plugin --profile desktop add "$TOOL_CENTER_ROOT/dsh-plugin"
```

或在 DSH Web 的「插件」页安装本地目录，或用 `plugin_manager` 工具：

```json
{ "action": "install_bundle", "target": "<TOOL_CENTER_ROOT>/dsh-plugin" }
```

安装后重启或等 HMR 重新组合；当前会话下一步的工具目录里会出现 `tc_*` 工具，skill 目录里会出现工具中心的 skill。

卸载：

```bash
dsh plugin --profile desktop remove @roy-tong/dsh-tool-center
```

## 注册了什么

### 工具

| 工具 | 管线 | 说明 |
|---|---|---|
| `tc_report_html` | `01-单环节能力/report-html` | 多份 Markdown / 目录 / JSON 清单 → 单个自包含 HTML（文档树 + 全文搜索） |
| `tc_deck_audit` | `01-单环节能力/pptx-deck-toolkit` | `.pptx` 的 C1–C10 几何审计，或 content 模块的契约校验 |
| `tc_deck_scaffold` | `01-单环节能力/deck-scaffold` | 从模板初始化 Vite + React + TS 的 HTML deck 工程 |
| `tc_page_contact_sheets` | `01-单环节能力/document-processing` | 把 `page-*.png` 拼成 contact sheet，检查整份文档排版 |

所有相对路径按**会话工作目录**解析，支持 `~`。工具通过子进程调用本地脚本，超时与取消（`exec.signal`）会终止子进程。

### Skill

插件扫描工具中心的 `skills/`，把每个 `SKILL.md` 注册为一个 bundled skill（rank 600，低于项目级 `.dsh/skills` 与 `.agents/skills`，不会抢占项目内同名 skill）。

当前默认可发现 `skills/` 目录下的所有第一方与挂载 skill（含独立拆分的 `my-voice` 与 `my-taste`）：

```
b2b-account-mapping   bilibili-transcript   deck-design      deck-humanizer
expert-review-outreach impeccable            iread            khazix-writer
my-taste              my-voice              shuorenhua       warm-email-outreach
```

**SURE 不在这个列表里，也不应该在这里。** SURE（Structured User Research with Evidence）已并入产品 Askovo，代码在 `01-商业项目/ovo family/Askovo/skills/askovo/scripts/sure_engine.py`；它由 `askovo` 这一个 skill 承载，不再有独立的 `user-demand-research` skill。工具中心原来的断链已删除。DSH 里的 Askovo 能力来自产品自己的 `~/.agents/skills/askovo`（或将来独立的产品 bundle），不要塞回工具中心重复分发。

遇到断链时插件会显式告警（skill 名 + 链接目标），不会再静默消失：

```
tool-center: 跳过断链 skill "user-demand-research" -> ../../02-研究项目/...（ENOENT）。
如果这项能力已并入产品，请在 skills/ 里删除该链接并在产品侧维护。
```

### 与产品的关系

这个 bundle 只覆盖**能力层**（工具中心的 skill + 管线），不包含任何产品：

| 层 | 内容 | 接入 DSH 的方式 |
|---|---|---|
| 产品层 | Askovo（含 SURE 引擎）、Growovo、Verovo、iRead 等 | 各自的 Skill / CLI / MCP；需要时做独立 product bundle |
| 能力层 | 工具中心的原子 skill 与单环节管线 | 本 bundle |
| 分发层 | profile 的 bundle 选择 | `dsh plugin add` / 插件页 |

Askovo、Growovo、Verovo 都是 Skill + MCP + CLI 三入口的产品，SURE 只是 Askovo 的内部引擎。把 SURE 当成独立项目或独立 skill，会重复分发并制造第二份真相。

## 配置

在 profile 的 `cordis.patch.yml` 里按 id 覆盖：

```yaml
- id: tool-center
  config:
    toolCenterRoot: /path/to/agent-tool-center
    skillsRoot: /path/to/agent-tool-center/skills
    python: /opt/homebrew/bin/python3
    bash: /bin/bash
    enabledTools: [report_html, deck_audit]
    timeoutMs: 180000
```

| 字段 | 默认值 | 说明 |
|---|---|---|
| `toolCenterRoot` | 本包上一级目录 | 含 `skills/` 与 `01-单环节能力/` 的工具中心根 |
| `skillsRoot` | `<toolCenterRoot>/skills` | skill 扫描根；只扫一层（`<name>/SKILL.md` 或 `<name>.md`） |
| `python` | `$DSH_TOOL_CENTER_PYTHON` → `$DSH_PYTHON` → DSH 运行时 Python → 系统 `python3` | 跑管线脚本的解释器 |
| `bash` | `bash` | `deck-scaffold` 用的 shell |
| `enabledTools` | 四个全开 | 要注册的工具 id：`report_html`、`deck_audit`、`deck_scaffold`、`page_contact_sheets` |
| `timeoutMs` | `180000` | 单次子进程超时（5s–900s） |

DSH 自带的 Python 已含 `python-pptx`、`Pillow`、`python-docx`，四个工具在本机无需额外安装依赖。

## 工作方式

```
profile package.json
  dsh.profile.bundles = [..., "@roy-tong/dsh-tool-center"]
        │
        ▼
cordis.patch.yml  → 插入一行 tool-center
        │
        ▼
lib/index.js  (Cordis 插件，inject: tools + skills)
  ├─ ctx.skills.registerProvider(...)  → 读取 <skillsRoot>/*/SKILL.md
  └─ ctx.tools.register(defineTool(...)) → 四个工具
```

- skill 提供方每次 `list()` 重新扫描目录，新增/改名 skill 不需要改代码；正文每次 `get()` 重新读取。
- 工具定义使用 `defineTool`，参数 schema 由 DSH 在执行前校验；工具结果只返回声明的 JSON 值。
- 插件不复制 skill、不修改工具中心、不写 profile 以外的文件（工具产物写到调用方指定路径）。

## 开发与测试

```bash
cd dsh-plugin
node --test          # 13 个单测：frontmatter、四个工具的真实脚本调用、注册接线
```

单测直接调用 `lib/plugin.js` 的工厂函数，用假的 `ctx`，不需要启动 DSH；端到端加载用临时 profile：

```bash
dsh plugin --profile pluginweb add "$PWD"
dsh --profile pluginweb --no-open --port 61234
```

## 发布注意

- 包本身**不打包** skill 正文：`files` 只有 `lib/`、`cordis.patch.yml`、README，skill 从 `toolCenterRoot/skills` 读取。发布到 npm 给他人用时，需要把可再分发的 skill 一并放进包并改 `skillsRoot`。
- 本仓库 `.gitignore` 已排除第三方 skill（`khazix-writer`、`impeccable`、`shuorenhua`）和挂载副本（`bilibili-transcript`、`iread`、`deck-humanizer`）；这些不在本仓库分发范围内，插件只在本机暴露它们。
- 工具执行的是本地 Python/shell 脚本，等同授予宿主用户权限；只安装可信来源的插件。

## 已知限制

- 只做 Host 侧能力，没有 Web UI 卡片、没有自定义渲染；工具结果显示为纯文本。
- 依赖工具中心 checkout 的目录结构；单独 npm 安装时必须自带脚本与 skill。
- skill 目录只扫一层，嵌套 `**/SKILL.md` 不会发现（与 DSH 文件系统提供方一致）。
- macOS 的 `ui-automation`（Swift 键鼠脚本）没有封装为工具：模型直接控制鼠标风险过高，保留为手动脚本。
