# UE/UI 走查与验收

## 三层检查

### 1. 源码与静态结构

检查目标文件及相关组件，不只看截图：

- 语义 HTML、可访问名称、label、焦点样式、嵌套交互。
- 图片尺寸、异步占位、弹窗层级、整行点击的原生动作。
- 组件和 token 复用、长内容、空态、状态通知。
- 在 Skill 根目录运行 `python3 scripts/product_ui_audit.py audit 路径`。输出 `product-ux-ui.audit/1` JSON，包含文件、行号、规则和建议。目录扫描支持 HTML、HTM、JSX、TSX、Vue、Svelte。默认跟随相对路径的本地 `.css` 链接，可用 `--no-external-css` 关闭。
- JSX、模板和 CSS 按静态标记推断。动态属性、组件展开、条件分支、根路径样式和完整级联需要在渲染后核对。空目录和不支持的文件返回执行错误。

### 2. 真实渲染

按请求和平台选择检查项。完整 Web 验收首轮覆盖以下场景，实施修改后复测受影响路径。仅走查时保留原页面。

- 用 `chrome-devtools`（`resize_page`、`take_snapshot`、`evaluate_script` 注入 `scripts/browser_ui_probe.js`）或 Playwright 覆盖目标桌面、移动与 320 CSS px；关键流程加 200% 和 400% 缩放。
- 键盘完成主任务；弹窗焦点进入、圈定、Escape、返回。
- 慢网、禁用缓存、图片失败、空、错误、成功、重复点击。
- 长中英文、翻译放大、缺失字段、大数据与权限状态。
- 加载前后截图叠加，确认骨架同构和主按钮稳定。
- 控制台、网络失败、减少动态效果和局部横向滚动。

DevTools MCP 的 `evaluate_script` 接收整个函数表达式。Playwright 的 Node.js 字符串调用需要显式执行函数。以下示例使用已打开目标页面的 `page`，从 Skill 根目录读取脚本。

```js
const fs = await import("node:fs");
const src = fs.readFileSync("scripts/browser_ui_probe.js", "utf8");
const result = await page.evaluate("(" + src + ")()");
console.log(JSON.stringify(result, null, 2));
```

- 探针只检查当前视口、DOM 和焦点，返回 `product-ux-ui.rendered-audit/1`。先调整窗口并等待内容稳定，在 Tab 聚焦、打开对话框等状态下分别采集，核对 `viewport.width`。没有覆盖的状态写 `UNCHECKED`。
- 小于 24×24 CSS px 时检查真实热区、间距和[目标尺寸例外](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)。中心点被覆盖时检查[焦点遮挡范围](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)。这两项只提示复核。可访问名称用浏览器无障碍树复查。
- 维护脚本时运行 `python3 -B -m unittest discover -s tests -v`。环境已提供 Node.js、Playwright 和 Chrome 时，另跑 `node tests/test_browser_ui_probe.cjs` 与 `node tests/test_rendered_ui_compare.cjs`。探针本身不依赖 Playwright。

### 3. 任务与审美

- 用户是否知道自己在哪、能做什么、做完发生了什么。
- 是否能撤销或恢复，是否保留已输入内容。
- 最醒目的元素是否就是当前最重要或最异常的对象。
- 是否还有可以删除而不损害任务的模块、字段、说明和装饰。
- 与成熟产品同任务模式相比，差异是否有用户收益。

机械检查、任务走查和审美判断分别记录。未执行的项目写 `UNCHECKED`，不合并成「全部通过」。

## Finding 格式

```text
[P1] R07 — 首屏图片未预留尺寸
位置：src/ProjectList.html:42
证据：img 无 width/height，慢网时下方「创建项目」按钮下移。
修复：写真实宽高或 aspect-ratio，并在慢网复测。
```

- P0：任务阻断、数据/安全风险、严重可访问性失败。
- P1：主流程受阻、十条规则的实质违反。
- P2：理解、状态反馈和一致性问题。
- P3：视觉精修。

每条只写一个问题，给证据与修复方向。语义不清时写「候选/待复核」，不把 heuristic 当事实。

## 版本 diff

从同一 Skill 目录、用相同版本和选项生成两份静态报告。以下命令假设已设置 `OLD`、`NEW` 为待比较的文件或目录，报告放在临时目录。

```bash
audit=scripts/product_ui_audit.py
reports=$(mktemp -d) || exit 1
python3 "$audit" audit "$OLD" > "$reports/old.json" || [ "$?" -eq 2 ] || exit 1
python3 "$audit" audit "$NEW" > "$reports/new.json" || [ "$?" -eq 2 ] || exit 1
python3 "$audit" diff "$reports/old.json" "$reports/new.json"
```

- `audit` 有 error 时返回 2，仍会写出报告。`diff` 将新出现的 error 和从 warning 升级的 error 都计入 `new_error`，有回归即返回 2。读取或执行失败返回 1。
- `resolved / persisting / new` 按指纹比较，`escalated` 是 `persisting` 中升级为错误的子集。已有错误可能仍在，需同时查看新版 `audit`。
- 指纹基于规则、目标特征和同名序号，目录模式还包括相对路径。移动行号不会改变指纹，文件改名、同名项增删或文案变化可能影响匹配。关键控件可用稳定的 `data-ux-id`。浏览器报告和视觉变化单独对照。

## 渲染前后 diff

用当前 `scripts/browser_ui_probe.js` 在同一路由、相同视口和对应状态下分别采集旧版与新版。探针会额外返回 `snapshot`：控件与语义区域的稳定标识、几何位置，以及文字和控件密度；不会采集输入值。

Playwright 中显式执行函数并保存报告：

```js
const fs = await import("node:fs");
const src = fs.readFileSync("scripts/browser_ui_probe.js", "utf8");
const result = await page.evaluate("(" + src + ")()");
fs.writeFileSync(process.env.REPORT_PATH, JSON.stringify(result, null, 2));
```

```bash
python3 scripts/product_ui_audit.py render-diff old-render.json new-render.json
```

- 新增 error 或由 warning 升级的 error 计入 `new_error`，命令返回 2；输入失败返回 1；其余返回 0。
- 控件和区域按 `data-ux-id`、DOM `id`、字段 `name` 或可访问名称对齐，同名项按出现次序配对。关键控件应提供稳定 `data-ux-id`；改名或删除入口会作为变化报告。几何坐标使用文档坐标，不受采集时滚动位置影响。
- `layout_changes` 给出坐标、尺寸和位移；默认移动或尺寸变化超过 8 CSS px 进入复核，可用 `--move-threshold` 调整。
- `density` 比较每 100,000 CSS px 的可见文字字符数、每视口文字块数和每视口控件数。默认绝对百分比变化达到 25% 时提示复核，可用 `--density-threshold` 调整。
- 删除控件、控件移动和密度变化是改版复核线索，不自动等于错误。新增问题、问题升级、布局和密度分别记录，不用「页面仍能打开」掩盖回归。
- 两份报告视口不一致会返回执行错误；快照超过 300 个元素被截断时也拒绝出对比结论，应先缩小页面或状态范围。旧版报告没有 `snapshot` 时需用当前探针重新采集。
- 这是 DOM、几何和密度对比，不是截图像素 diff；视觉层级、改版意图和任务收益仍需人工判断。

## 任务流与偏好

- 主任务步数、重复输入、返回成本、失败恢复和危险操作按 [产品任务流走查](task-flow.md) 记录并运行 `flow`。
- 用户明确确认的设计取舍按 [个人设计偏好](design-preferences.md) 用 `preferences` 记录、修订或撤回；不从单次改版自动学习。

## 完成口径

- 源码检查完成不代表渲染通过。
- 渲染无异常不代表任务流畅或审美通过。
- 自动扫描覆盖不到的 R01、R05、R06、R09、R10 必须人工判断。
- 没有真实用户测试时只写「走查结果」，不写「用户验证通过」。
- 没有具名接受时，状态最多为已检查，不写 Accepted。
