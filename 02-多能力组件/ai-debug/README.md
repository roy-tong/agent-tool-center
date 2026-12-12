# AI 产品调试台（@roy-tong/dsh-ai-debug）

给本地开发的 AI 产品接一个调试闭环：**发输入 → 收输出 → 存用例 → 跑回归 → 对比两轮**，并且支持多个产品之间切换。

产品改完 prompt、换完模型、调完参数之后，最怕「感觉变好了，但别的地方坏了」。这个插件把每次输出连同伴随它的目标配置和提示词指纹一起存档，下一轮直接告诉你哪条变了、哪条修好了、哪条你曾经认可的结果反而变差了。

三个入口，共用一份数据：

| 入口 | 适合 |
| --- | --- |
| **DSH 内「调试台」面板**（左侧导航） | 边和 agent 聊边手动试、切产品、看运行历史 |
| DSH 工具 `aip_*` | 在会话里让我跑、我读结果、我提改动，改完再跑 |
| 网页调试台 / CLI | 独立使用、脚本化回归、CI |

面板是 DSH 插件的一部分：Host 半把控制台挂在 DSH 自己的 Web 服务 `/ai-debug` 下，浏览器半注册左侧导航项并用同源 iframe 显示。装好后**刷新一次 DSH 页面**即可看到（客户端插件不在开发模式下不热更）。

## 安装

```bash
dsh plugin --profile desktop add "/Users/tongxiarui/Documents/AI 工作台/05-工具中心/02-多能力组件/ai-debug"
```

或在会话里用 `plugin_manager` 安装本地目录。装好后：

- 工具目录里出现 9 个 `aip_*` 工具；
- DSH 左侧导航出现「调试台」，点开就是完整控制台（首次安装刷新一次页面）。

## 注册产品

三个产品各自一套目标、用例、提示词和运行记录。注册一次即可：

```text
aip_product action=add id=askovo name=Askovo dir="/Users/.../01-商业项目/ovo family/Askovo" note="产品问题 → 业务方案"
aip_product action=add id=growovo name=Growovo dir="/Users/.../01-商业项目/ovo family/Growovo" note="GTM / 增长执行"
aip_product action=add id=verovo name=Verovo dir="/Users/.../01-商业项目/ovo family/Verovo" note="AI 成本与结果核验"
```

```text
aip_product action=list
aip_product action=activate id=growovo
```

调试台网页顶部有产品下拉框，切换后用例、运行记录、目标全部跟着切。

产品数据默认放在注册表旁边（`~/.aip-debug/products/<id>/`），不进代码仓库。

## 接产品

每个产品可以有多个目标（比如「快速路由」和「完整跑」）。用 `aip_target` 添加：

```jsonc
// A. OpenAI 兼容接口
{ "type": "openai", "label": "本地模型", "baseUrl": "http://127.0.0.1:8000/v1", "model": "my-product" }

// B. 任意 HTTP JSON 接口
{ "type": "http", "label": "业务接口", "url": "http://127.0.0.1:8000/api/chat",
  "body": { "q": "{{input}}" }, "responsePath": "data.answer" }

// C. 命令行（stdin 传输入，stdout 当输出）
{ "type": "command", "label": "CLI 产品", "command": "python3 mkt.py content brief xiaohongshu --topic \"{{input}}\"",
  "cwd": "代码仓库/Growovo" }
```

```text
aip_target action=add id=route target={"type":"command","command":"..."}
aip_target action=test id=route
```

`cwd` 相对产品目录解析；`{{input}}` / `{{system}}` 可在 `command`、`url`、`body`、`headers` 里用。默认把输入写进 stdin，`useStdin:false` 时才完全依赖命令模板。

已经预置的三个产品：

| 产品 | 目标 | 做什么 |
| --- | --- | --- |
| Askovo | `route`（stdin→问题，`--dry-run`）、`demo` | 产品问题路由与推理链骨架，零网络 |
| Growovo | `brief`（stdin→选题）、`demo` | 小红书内容 brief / 零网络演示 |
| Verovo | `demo` | 内置合成样例的账单与交付核验 |

## 快速开始

```text
aip_status product=askovo
aip_run product=askovo input="家用摄像头夜间告警误报，想验证样机" saveAs="摄像头误报验证"
aip_case product=askovo action=add name="宠物看护试点" input="宠物远程看护，是否值得为离家主人做两周手机巡检试点？" tags=["硬件"]
aip_suite product=askovo
```

改完产品再跑：

```text
aip_suite product=askovo
aip_compare product=askovo
aip_review product=askovo
```

`aip_suite` 会自动和同一目标上一轮套件对比；`aip_review` 把失败项、你标为「要改」的项、备注和提示词整理成评审素材，我据此提下一版改动。

## 迭代工作流（和 DSH 里的 agent 配合）

1. 你给一条真实输入，`aip_run` 拿输出；
2. 你说「太啰嗦 / 语气不对 / 漏了字段」，我把判断记进运行记录（网页里点 👎 + 备注，或调用反馈接口）；
3. 我读运行记录和你的产品代码/prompt，提出具体改动建议；
4. 改动落地后 `aip_suite` 跑全套，`aip_compare` 对照上一轮 —— 变差的条目会被单独标出来；
5. 循环。

关键点：**「认可过」的输出是硬约束**。你在某轮把某条标记为 👍，之后那一条的输出变了、失败了或者被你标成 👎，`aip_compare` 会把它算作 `verdictRegressions`，不会混在「变化」里被忽略。

## 调试台

两种打开方式：

- **DSH 内**：左侧导航「调试台」，或直接访问 `http://127.0.0.1:<DSH端口>/ai-debug/`；
- **浏览器直连**：`aip_console` 返回的 `http://127.0.0.1:4319/`（不依赖 DSH，适合单独开窗口）。

功能一致：

![调试台（Growovo）](docs/console-growovo.png)

- 顶部切产品、切目标；
- 中间输入 → 运行，右侧保留历史，可勾两条对比；
- 左侧用例列表，点一条回填输入；「运行全部用例」批量回归；
- 输出下方 👍 认可 / 👎 要改 + 备注，写入运行记录；
- 系统提示词可直接改，保存时自动留一版到 `prompts/history/`；
- 深链：`?run=<运行 id>` 直接看某轮，`?compare=<基准 id>,<本轮 id>` 直接开对比。

## 命令行

```bash
aip product list|add|use|remove
aip status --product askovo
aip run "输入内容" --product askovo --save 用例名
aip suite --product growovo --tag 增长
aip compare --product verovo --base <id> --head <id>
aip target test --id route --product askovo
aip prompt set prompts/system.md --product askovo
aip serve --port 4319
```

`--dir <目录>` 直接指定项目（绕过产品注册表）；`--json` 输出原始 JSON。

## 数据长什么样

```text
~/.aip-debug/
├── registry.json                     产品注册表（active + products）
└── products/
    ├── askovo/.aip-debug/
    │   ├── config.json               目标配置（activeTarget + targets）
    │   ├── cases.json                用例
    │   ├── prompts/system.md         当前系统提示词（可选）
    │   └── runs/20261106-135845.json 每轮运行：输入、输出、耗时、usage、指纹、判断
    ├── growovo/.aip-debug/...
    └── verovo/.aip-debug/...
```

每个产品也可以用自己的目录：`aip_product add ... dir=<项目> dataDir=.aip-debug` 时数据进项目内。默认放注册表旁边，避免污染代码仓库。

`.aip-debug/.gitignore` 默认忽略 `runs/` 和 `prompts/history/`。

每次运行记录两个指纹：

- `fingerprint`：目标配置（baseUrl / model / 参数 / 命令）的哈希；
- `systemHash`：系统提示词的哈希。

对比时指纹不同会单独提示，避免「明明产品或提示词换了，却以为只是模型波动」。

## 工具一览

| 工具 | 作用 |
| --- | --- |
| `aip_product` | 产品注册、切换、列出 |
| `aip_status` | 看当前产品、目标、提示词、用例数、最近运行 |
| `aip_target` | 增删改查调试目标，`test` 探活 |
| `aip_run` | 发一条输入、拿输出、存档（可顺手存成用例） |
| `aip_suite` | 批量跑用例，并自动和上一轮同目标套件对比 |
| `aip_compare` | 对比任意两轮，标出变化/修复/回归/认可结果变差 |
| `aip_review` | 把一轮里的失败项、「要改」项和备注整理成评审素材 |
| `aip_case` | 用例增删查 |
| `aip_console` | 起网页调试台，返回地址 |

## 目标配置参考

| 字段 | 适用 | 说明 |
| --- | --- | --- |
| `type` | 全部 | `openai` / `http` / `command` / `mock` |
| `label` | 全部 | 显示名 |
| `timeoutMs` | 全部 | 单次调用超时，默认 120000 |
| `baseUrl` `model` `params` `headers` | openai | 走 `/chat/completions`；`params` 原样并入请求体 |
| `apiKey` / `apiKeyEnv` | openai | 直接给 key，或从环境变量读 |
| `systemPromptFile` | openai/http | 相对项目目录的提示词文件 |
| `url` `method` `body` `responsePath` | http | `{{input}}` / `{{system}}` 模板；点号取字段 |
| `command` `cwd` `useStdin` `env` | command | 命令里也能写 `{{input}}`；默认 stdin 传输入 |
| `responsePath` | openai | 响应不是标准 chat 结构时指定文本字段 |

## 常见问题

**连不上本地服务**：先 `curl` 确认端口和路径；`openai` 类型默认请求 `<baseUrl>/chat/completions`，路径不同时用 `url` 指完整地址。

**流式接口**：当前按非流式解析，请求体固定 `stream:false`。只支持流式时，用 `http` 类型接一个非流式封装。

**输出取不到**：响应不是 `choices[0].message.content` 时，给目标加 `responsePath`，如 `data.reply.text`。

**命令失败**：先看运行记录里的 stderr；`cwd` 相对**产品目录**解析，不是数据目录。

**端口占用**：`aip_console` / `aip serve` 从 4319 起顺延，返回实际 URL。

**想换数据位置**：`AIP_DEBUG_REGISTRY` 指定注册表路径；产品级用 `dataDir`。

## 自测

```bash
node test/selftest.mjs
```

离线跑 14 项：mock / openai 桩 / http 桩 / 命令目标、用例与套件、提示词留痕、回归判定、多产品隔离与切换、控制台 API、失败降级、持久化。

## 许可

MIT
