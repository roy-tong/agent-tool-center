import http from 'node:http'
import { describeTarget } from './adapters.js'
import { compareRuns } from './compare.js'
import { startConsole } from './console.js'
import { formatCases, formatCompare, formatReview, formatRun, formatStatus, formatSuite } from './format.js'
import { Bench } from './registry.js'
import { runSingle, runSuite } from './runner.js'
import { Project } from './store.js'
import { truncate } from './util.js'

export const name = 'ai-debug'
export const inject = ['tools']

const consoles = new Map()
let inDshUrl = null

function execCwd(exec) {
  try {
    return (
      exec?.agent?.session?.header?.cwd ||
      exec?.agent?.session?.cwd ||
      exec?.agent?.cwd ||
      exec?.cwd ||
      undefined
    )
  } catch {
    return undefined
  }
}

/**
 * Resolve which product/project a tool call works on.
 * Order: explicit product → explicit directory → registry's active product →
 * the calling session's working directory.
 */
function openContext(args, exec) {
  const cwd = execCwd(exec)
  const bench = new Bench({ cwd })
  if (args?.product) {
    const project = bench.project(args.product)
    return { project, product: bench.productOf(project), bench }
  }
  if (args?.projectDir) {
    const project = Project.open({ projectDir: args.projectDir })
    return { project, product: null, bench }
  }
  if (bench.activeId()) {
    const project = bench.project()
    return { project, product: bench.productOf(project), bench }
  }
  return { project: Project.open({ projectDir: cwd }), product: null, bench }
}

async function consoleFor(bench) {
  const file = bench.filePath
  const existing = consoles.get(file)
  if (existing) return existing
  const handle = await startConsole({ file, cwd: bench.cwd })
  consoles.set(file, handle)
  return handle
}

/** The console the DSH panel talks to; started with the plugin so the tab works immediately. */
function ensureConsole() {
  return consoleFor(new Bench({ cwd: process.cwd() }))
}

/**
 * Proxy `/ai-debug/*` on the DSH web origin to the local console server. Same
 * origin keeps the embedded panel free of CORS and port guessing.
 */
async function proxyConsole(req, res) {
  let handle
  try {
    handle = await ensureConsole()
  } catch (error) {
    res.writeHead(502, { 'content-type': 'text/plain; charset=utf-8' })
    res.end(`调试台未启动：${error.message}`)
    return
  }
  if (req.url === '/ai-debug') {
    res.writeHead(302, { location: '/ai-debug/' })
    res.end()
    return
  }
  const target = req.url.slice('/ai-debug'.length) || '/'
  const upstream = http.request(
    {
      host: '127.0.0.1',
      port: handle.port,
      path: target,
      method: req.method,
      headers: { ...req.headers, host: `127.0.0.1:${handle.port}` },
    },
    (response) => {
      res.writeHead(response.statusCode || 502, response.headers)
      response.pipe(res)
    },
  )
  upstream.on('error', (error) => {
    if (!res.headersSent) res.writeHead(502, { 'content-type': 'text/plain; charset=utf-8' })
    res.end(`调试台不可用：${error.message}`)
  })
  req.pipe(upstream)
}

const productParam = {
  type: 'string',
  description: '产品 id（askovo / growovo / verovo …）；不传时用当前激活产品',
}

const projectDirParam = {
  type: 'string',
  description: '项目目录（默认取当前激活产品；没有产品时取当前会话工作区）；调试数据写入其下的 .aip-debug/',
}

function textResult(extra = {}) {
  return {
    ...extra,
    output: { schema: { type: 'string' }, render: (_a, v) => [{ type: 'text', text: v }] },
  }
}

const tools = [
  {
    name: 'aip_product',
    description:
      '管理被调试的本地 AI 产品：list 列出、add 注册、remove 移除、activate 切换。每个产品有自己的目标、用例、提示词和运行记录。',
    parameters: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['list', 'add', 'remove', 'activate'], description: '操作' },
        id: { type: 'string', description: '产品 id（add 时可省略，从名称生成）' },
        name: { type: 'string', description: '显示名，如 Askovo' },
        dir: { type: 'string', description: '产品代码目录（add 必填）' },
        note: { type: 'string', description: '一句话说明这个产品做什么' },
      },
      required: ['action'],
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args) {
      const bench = new Bench({ cwd: process.cwd() })
      if (args.action === 'add') {
        const product = bench.add({ id: args.id, name: args.name, dir: args.dir, note: args.note })
        return `已注册产品 **${product.name}**（${product.id}）→ \`${product.dir}\`\n数据目录：\`${product.dir}/.aip-debug\``
      }
      if (args.action === 'remove') {
        if (!args.id) throw new Error('remove 需要 id')
        bench.remove(args.id)
        return `已移除产品 ${args.id}`
      }
      if (args.action === 'activate') {
        if (!args.id) throw new Error('activate 需要 id')
        bench.activate(args.id)
        const project = bench.project(args.id)
        return `当前产品：**${args.id}**\n数据目录：\`${project.root}\`\n下一步：用 aip_target 配它的调用方式，或 aip_status 看现状。`
      }
      const products = bench.products()
      if (!products.length) return '还没有注册产品。用 `aip_product action=add id=askovo name=Askovo dir=<产品目录>` 添加。'
      return [
        `**产品列表**（注册表：\`${bench.filePath}\`）`,
        ...products.map(
          (p) => `- ${p.active ? '**' : ''}${p.name}${p.active ? '**（当前）' : ''} · \`${p.id}\` · ${p.dir}${p.note ? ` · ${p.note}` : ''}`,
        ),
        '',
        '切换：`aip_product action=activate id=<产品>`；调试台网页顶部也能切。',
      ].join('\n')
    },
  },
  {
    name: 'aip_status',
    description:
      '查看 AI 产品调试台状态：当前产品、调试项目路径、目标、系统提示词、用例数量、最近运行记录。开始调试或不确定配置时先调用。',
    parameters: {
      type: 'object',
      properties: { product: productParam, projectDir: projectDirParam },
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args, exec) {
      const { project, product, bench } = openContext(args, exec)
      const handle = consoles.get(bench.filePath)
      return formatStatus(project, inDshUrl || handle?.url, { product, bench })
    },
  },
  {
    name: 'aip_target',
    description:
      '管理当前产品的调试目标（接入方式）。action=list 列出；add 添加；remove 删除；activate 切换；test 用一条探测输入试跑。' +
      '目标类型：openai（OpenAI 兼容 /v1/chat/completions）、http（任意 JSON 接口）、command（命令行，stdin 传入）、mock（回声）。',
    parameters: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['list', 'add', 'remove', 'activate', 'test'], description: '操作' },
        id: { type: 'string', description: '目标 id，如 local' },
        target: {
          type: 'object',
          description:
            'add 时的目标配置。openai: {type,label,baseUrl,model,apiKeyEnv?,systemPromptFile?,params?,headers?}；' +
            'http: {type,label,url,method?,headers?,body?,responsePath?}；command: {type,label,command,cwd?,useStdin?,env?}',
          additionalProperties: true,
        },
        activate: { type: 'boolean', description: 'add 后是否设为当前目标（默认 true）' },
        input: { type: 'string', description: 'test 时发送的探测输入（默认“你好，请用一句话介绍你自己”）' },
        product: productParam,
        projectDir: projectDirParam,
      },
      required: ['action'],
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args, exec) {
      const { project } = openContext(args, exec)
      const config = project.config()
      switch (args.action) {
        case 'list': {
          const rows = project.targets().map((t) => `- ${t.active ? '**' : ''}${t.id}${t.active ? '**（当前）' : ''} · ${describeTarget(t)}`)
          return ['**调试目标**', ...rows, '', `配置：\`${project.configPath}\``].join('\n')
        }
        case 'add': {
          if (!args.id) throw new Error('add 需要 id')
          if (!args.target || typeof args.target !== 'object') throw new Error('add 需要 target 对象')
          const target = args.target
          if (!target.type) throw new Error('target.type 必填（openai / http / command / mock）')
          project.putTarget(args.id, target, args.activate !== false)
          const next = project.target(args.id)
          return `已添加目标 **${args.id}**：${describeTarget(next)}${args.activate !== false ? '（已设为当前）' : ''}`
        }
        case 'remove': {
          if (!args.id) throw new Error('remove 需要 id')
          project.removeTarget(args.id)
          return `已删除目标 ${args.id}`
        }
        case 'activate': {
          if (!args.id) throw new Error('activate 需要 id')
          project.target(args.id)
          project.saveConfig({ ...config, activeTarget: args.id })
          return `当前目标已切换为 ${args.id}`
        }
        case 'test': {
          const target = project.target(args.id)
          const input = args.input || '你好，请用一句话介绍你自己'
          const result = await runSingle(project, { input, targetId: target.id })
          const entry = result.cases[0]
          if (!entry.ok) return `目标 **${target.id}** 测试失败：${entry.error}`
          return [
            `目标 **${target.id}** 可用 · ${describeTarget(target)}`,
            '',
            '输入：' + truncate(input, 80),
            '```text',
            truncate(entry.output, 900),
            '```',
            `耗时 ${entry.ms}ms · 记录 \`.aip-debug/runs/${result.id}.json\``,
          ].join('\n')
        }
        default:
          throw new Error(`未知 action：${args.action}`)
      }
    },
  },
  {
    name: 'aip_run',
    description:
      '把一段内容发给当前产品并拿回输出，同时存档（输出、耗时、token、目标与提示词指纹）。用于“我输出内容→看结果→提改动”的迭代主循环。',
    parameters: {
      type: 'object',
      properties: {
        input: { type: 'string', description: '发给产品的内容' },
        targetId: { type: 'string', description: '目标 id（默认当前目标）' },
        systemPrompt: { type: 'string', description: '本次临时覆盖系统提示词（不写入文件）' },
        saveAs: { type: 'string', description: '把这次输入同时存成用例，值为用例名' },
        tags: { type: 'array', items: { type: 'string' }, description: 'saveAs 时给用例打标签' },
        product: productParam,
        projectDir: projectDirParam,
      },
      required: ['input'],
      additionalProperties: false,
    },
    ...textResult({ timeoutMs: 600000 }),
    async execute(args, exec) {
      const { project, bench } = openContext(args, exec)
      const run = await runSingle(project, {
        input: args.input,
        targetId: args.targetId,
        systemPrompt: args.systemPrompt,
        saveAs: args.saveAs,
        tags: args.tags || [],
      })
      const handle = consoles.get(bench.filePath)
      const text = formatRun(run)
      return handle ? `${text}\n\n调试台：${handle.url}` : text
    },
  },
  {
    name: 'aip_suite',
    description:
      '按用例批量跑回归，并与同一目标的上一次套件运行自动对比，返回通过率、变化和回归项。产品改完后用它确认没有变差。',
    parameters: {
      type: 'object',
      properties: {
        caseIds: { type: 'array', items: { type: 'string' }, description: '只跑这些用例（默认全部）' },
        tags: { type: 'array', items: { type: 'string' }, description: '只跑带这些标签的用例' },
        targetId: { type: 'string', description: '目标 id（默认当前目标）' },
        systemPrompt: { type: 'string', description: '本次临时覆盖系统提示词' },
        product: productParam,
        projectDir: projectDirParam,
      },
      additionalProperties: false,
    },
    ...textResult({ timeoutMs: 1800000 }),
    async execute(args, exec) {
      const { project, bench } = openContext(args, exec)
      const previous = project
        .listRuns(20)
        .map((summary) => project.readRun(summary.id))
        .find((run) => run && run.mode === 'suite' && (!args.targetId || run.targetId === args.targetId))

      const run = await runSuite(project, {
        caseIds: args.caseIds,
        tags: args.tags,
        targetId: args.targetId,
        systemPrompt: args.systemPrompt,
      })
      let text = formatSuite(run)
      if (previous && previous.id !== run.id) {
        const diff = compareRuns(previous, run)
        text += `\n\n### 较上一轮（${previous.id}）\n\n${formatCompare(diff, { limit: 12 })}`
      }
      const handle = consoles.get(bench.filePath)
      return handle ? `${text}\n\n调试台：${handle.url}` : text
    },
  },
  {
    name: 'aip_compare',
    description:
      '对比两次运行：哪些输出变了、修复了还是回归了，并标出你曾认可的结果是否变差。默认比较最近两轮。',
    parameters: {
      type: 'object',
      properties: {
        baseId: { type: 'string', description: '基准运行 id（默认倒数第二次）' },
        headId: { type: 'string', description: '本轮运行 id（默认最近一次）' },
        full: { type: 'boolean', description: '展开全部差异行' },
        product: productParam,
        projectDir: projectDirParam,
      },
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args, exec) {
      const { project } = openContext(args, exec)
      const runs = project.listRuns(50)
      const headId = args.headId || runs[0]?.id
      const baseId = args.baseId || runs[1]?.id
      if (!headId || !baseId) return '至少需要两次运行记录才能对比。先用 aip_run 或 aip_suite 跑两轮。'
      const base = project.readRun(baseId)
      const head = project.readRun(headId)
      if (!base || !head) throw new Error('找不到指定的运行记录')
      return formatCompare(compareRuns(base, head), { full: Boolean(args.full) })
    },
  },
  {
    name: 'aip_review',
    description:
      '把一轮运行整理成评审素材：失败条目、你标为「要改」的条目、备注、系统提示词，一次性拿全，用来分析问题并提出下一版改动。',
    parameters: {
      type: 'object',
      properties: {
        runId: { type: 'string', description: '运行 id（默认最近一轮）' },
        product: productParam,
        projectDir: projectDirParam,
      },
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args, exec) {
      const { project } = openContext(args, exec)
      const id = args.runId || project.listRuns(1)[0]?.id
      if (!id) return '还没有运行记录。先 aip_run 跑一轮，再让我整理评审素材。'
      const run = project.readRun(id)
      if (!run) throw new Error(`找不到运行记录 ${id}`)
      return formatReview(project, run)
    },
  },
  {
    name: 'aip_case',
    description: '管理调试用例：list 列出、add 新增或覆盖、remove 删除。用例是回归测试的固定输入集合。',
    parameters: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['list', 'add', 'remove'], description: '操作' },
        id: { type: 'string', description: '用例 id（remove 必填；add 时可指定）' },
        name: { type: 'string', description: '用例名' },
        input: { type: 'string', description: '用例输入' },
        tags: { type: 'array', items: { type: 'string' }, description: '标签，如 ["边界", "多轮"]' },
        expect: { type: 'string', description: '期望输出/检查点，供人和模型评审参考' },
        product: productParam,
        projectDir: projectDirParam,
      },
      required: ['action'],
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args, exec) {
      const { project } = openContext(args, exec)
      if (args.action === 'list') return formatCases(project)
      if (args.action === 'add') {
        if (!args.input) throw new Error('add 需要 input')
        const record = project.upsertCase({ id: args.id, name: args.name, input: args.input, tags: args.tags, expect: args.expect })
        return `已保存用例 **${record.id}**（${record.name}）`
      }
      if (args.action === 'remove') {
        if (!args.id) throw new Error('remove 需要 id')
        project.removeCase(args.id)
        return `已删除用例 ${args.id}`
      }
      throw new Error(`未知 action：${args.action}`)
    },
  },
  {
    name: 'aip_console',
    description:
      '打开本地调试台网页（切换产品、输入、实时看输出、存用例、批量回归、两轮对比、给输出打认可/要改）。返回可直接打开的 URL。',
    parameters: {
      type: 'object',
      properties: {
        port: { type: 'number', description: '端口（默认 4319，占用时自动顺延）' },
        product: productParam,
        projectDir: projectDirParam,
      },
      additionalProperties: false,
    },
    ...textResult(),
    async execute(args, exec) {
      const { project, bench } = openContext(args, exec)
      if (args.product) {
        try {
          bench.activate(args.product)
        } catch {
          /* an unknown product still resolves through openContext above */
        }
      }
      const handle = await consoleFor(bench)
      const products = bench.products()
      return [
        ...(inDshUrl ? [`**DSH 内**：${inDshUrl} —— 左侧导航「调试台」（首次安装后刷新一次页面）`] : []),
        `**浏览器直连**：${handle.url}`,
        '',
        products.length ? `已注册产品：${products.map((p) => p.name).join(' / ')}（顶部切换）` : `当前项目：\`${project.projectDir}\``,
        `当前产品：${bench.activeId() || '(未注册)'} · 目标 ${bench.project().config().activeTarget}`,
        '在网页里可以切换产品、输入内容、看输出、存用例、跑回归、对比两轮，并把“认可/要改”的意见记到运行记录里；这些记录我也能读取，用来提改动建议。',
      ].join('\n')
    },
  },
]

export function apply(ctx) {
  for (const definition of tools) {
    try {
      ctx.tools.register({
        ...definition,
        parameters: { ...definition.parameters, type: 'object' },
      })
    } catch (error) {
      // A single broken tool must not take the whole plugin (and the user's
      // session) down.
      console.error(`[ai-debug] 注册工具 ${definition.name} 失败：`, error)
    }
  }

  // The web panel served from the DSH origin (same-origin, no extra URL to open).
  ctx.inject(['webServer'], (webCtx) => {
    try {
      inDshUrl = `${webCtx.webServer.getOrigin()}/ai-debug/`
    } catch {
      inDshUrl = '/ai-debug/'
    }
    webCtx.effect(
      () => webCtx.webServer.register({ kind: 'prefix', path: '/ai-debug', handler: proxyConsole }),
      'ai-debug: console route',
    )
  })

  // Start the console with the plugin so the in-DSH panel is ready on first click.
  ensureConsole().catch((error) => console.error('[ai-debug] 启动调试台失败：', error))

  ctx.effect(() => {
    return () => {
      for (const handle of consoles.values()) {
        handle.close().catch(() => {})
      }
      consoles.clear()
    }
  })
}

export { tools }
