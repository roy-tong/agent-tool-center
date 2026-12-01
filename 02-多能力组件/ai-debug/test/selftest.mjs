/**
 * End-to-end self test for the debug bench engine. Runs entirely offline:
 * mock + stub HTTP servers + a local command target.
 *
 *   node test/selftest.mjs
 */
import assert from 'node:assert/strict'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { compareRuns } from '../lib/compare.js'
import { startConsole } from '../lib/console.js'
import { runSingle, runSuite } from '../lib/runner.js'
import { Bench } from '../lib/registry.js'
import { Project } from '../lib/store.js'

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'aip-selftest-'))
const passed = []
function ok(name) {
  passed.push(name)
  console.log(`  ✓ ${name}`)
}

function stub(handler) {
  return new Promise((resolve) => {
    const server = http.createServer(handler)
    server.listen(0, '127.0.0.1', () => {
      resolve({ server, url: `http://127.0.0.1:${server.address().port}`, close: () => server.close() })
    })
  })
}

const openaiStub = await stub((req, res) => {
  let body = ''
  req.on('data', (c) => {
    body += c
  })
  req.on('end', () => {
    const parsed = JSON.parse(body)
    const system = parsed.messages.find((m) => m.role === 'system')?.content || ''
    const user = parsed.messages.find((m) => m.role === 'user')?.content || ''
    res.writeHead(200, { 'content-type': 'application/json' })
    res.end(
      JSON.stringify({
        id: 'stub',
        model: parsed.model,
        choices: [{ message: { role: 'assistant', content: `[${system.slice(0, 6)}] ${user}` }, finish_reason: 'stop' }],
        usage: { prompt_tokens: 12, completion_tokens: 7 },
      }),
    )
  })
})

const httpStub = await stub((req, res) => {
  let body = ''
  req.on('data', (c) => {
    body += c
  })
  req.on('end', () => {
    const parsed = JSON.parse(body || '{}')
    res.writeHead(200, { 'content-type': 'application/json' })
    res.end(JSON.stringify({ data: { answer: `HTTP 收到：${parsed.q || parsed.input}` } }))
  })
})

console.log(`\n临时项目：${tmp}\n`)

try {
  // ---------------------------------------------------------------- engine
  const project = Project.open({ projectDir: tmp })
  assert.ok(fs.existsSync(path.join(tmp, '.aip-debug', 'config.json')))
  ok('初始化 .aip-debug 目录与默认配置')

  project.putTarget('mock', { type: 'mock', label: '回声', prefix: '回声' })
  const single = await runSingle(project, { input: '第一轮输入', saveAs: '首条用例' })
  assert.equal(single.cases[0].ok, true)
  assert.match(single.cases[0].output, /回声：第一轮输入/)
  assert.ok(project.readRun(single.id))
  ok('单次运行并落盘')

  project.upsertCase({ name: '自我介绍', input: '介绍一下你自己', tags: ['基础'] })
  project.upsertCase({ name: '边界空问', input: '???', tags: ['边界'] })
  assert.equal(project.cases().length, 3)
  ok('用例增删查')

  const suiteA = await runSuite(project, {})
  assert.equal(suiteA.summary.total, 3)
  assert.equal(suiteA.summary.ok, 3)
  ok('批量跑用例')

  const filtered = await runSuite(project, { tags: ['边界'] })
  assert.equal(filtered.summary.total, 1)
  ok('按标签筛选用例')

  project.savePrompt('你是简洁的助手，只回答一句。')
  const suiteB = await runSuite(project, {})
  const diff = compareRuns(suiteA, suiteB)
  assert.equal(diff.promptChanged, true)
  assert.equal(diff.summary.total, 3)
  assert.ok(diff.rows.every((row) => row.status === 'same'))
  ok('提示词变更留痕，输出未变时对比标记 same')

  // annotate + verdict regression
  const runFile = project.readRun(suiteA.id)
  runFile.cases[0].verdict = 'good'
  project.saveRun(runFile)
  project.savePrompt('你是啰嗦的助手。')
  const suiteC = await runSuite(project, {})
  const diff2 = compareRuns(project.readRun(suiteA.id), suiteC)
  assert.equal(diff2.summary.verdictRegressions, 1)
  ok('“认可过”的结果变差会被标为回归')

  // ------------------------------------------------------------- adapters
  project.putTarget('openai', {
    type: 'openai',
    label: 'OpenAI 兼容桩',
    baseUrl: `${openaiStub.url}/v1`,
    model: 'stub-model',
    params: { temperature: 0 },
  })
  const openaiRun = await runSingle(project, { input: '你好', targetId: 'openai', systemPrompt: '系统' })
  assert.equal(openaiRun.cases[0].ok, true, openaiRun.cases[0].error)
  assert.match(openaiRun.cases[0].output, /\[系统\] 你好/)
  assert.equal(openaiRun.cases[0].usage.prompt_tokens, 12)
  ok('openai 适配器：请求形状、文本抽取、usage')

  project.putTarget('http', {
    type: 'http',
    label: 'HTTP 桩',
    url: httpStub.url,
    method: 'POST',
    body: { q: '{{input}}' },
    responsePath: 'data.answer',
  })
  const httpRun = await runSingle(project, { input: '问题', targetId: 'http' })
  assert.match(httpRun.cases[0].output, /HTTP 收到：问题/)
  ok('http 适配器：模板请求体 + responsePath')

  project.putTarget('command', { type: 'command', label: '命令桩', command: 'cat' })
  const cmdRun = await runSingle(project, { input: '命令行输入', targetId: 'command' })
  assert.equal(cmdRun.cases[0].ok, true, cmdRun.cases[0].error)
  assert.equal(cmdRun.cases[0].output, '命令行输入')
  ok('command 适配器：stdin 传入、stdout 取回')

  // ------------------------------------------------------------- registry
  const alphaDir = path.join(tmp, 'alpha')
  const betaDir = path.join(tmp, 'beta')
  fs.mkdirSync(alphaDir, { recursive: true })
  fs.mkdirSync(betaDir, { recursive: true })
  const bench = new Bench({ file: path.join(tmp, 'registry.json'), cwd: tmp })
  bench.add({ id: 'alpha', name: 'Alpha', dir: alphaDir })
  bench.add({ id: 'beta', name: 'Beta', dir: betaDir })
  assert.equal(bench.activeId(), 'beta')
  const alphaProject = bench.project('alpha')
  const betaProject = bench.project('beta')
  assert.notEqual(alphaProject.root, betaProject.root)
  assert.equal(alphaProject.projectDir, alphaDir)
  alphaProject.upsertCase({ name: 'alpha only', input: 'alpha' })
  assert.equal(alphaProject.cases().length, 1)
  assert.equal(betaProject.cases().length, 0)
  bench.activate('alpha')
  assert.equal(new Bench({ file: path.join(tmp, 'registry.json') }).activeId(), 'alpha')
  ok('多产品注册表：切换、数据隔离、持久化')

  // -------------------------------------------------------------- console
  const consoleHandle = await startConsole({ file: path.join(tmp, 'registry.json'), port: 0, cwd: tmp })
  const base = consoleHandle.url.replace(/\/$/, '')
  const state = await (await fetch(`${base}/api/state`)).json()
  assert.equal(state.products.length, 2)
  assert.equal(state.cases.length, 1)
  assert.equal(state.active, 'alpha')
  assert.ok(state.targets.some((t) => t.id === 'mock'))

  const runResponse = await (
    await fetch(`${base}/api/run`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ input: '控制台输入', targetId: 'mock', product: 'alpha' }),
    })
  ).json()
  assert.equal(runResponse.run.cases[0].ok, true)

  const secondRun = await (
    await fetch(`${base}/api/run`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ input: '第二轮输入', targetId: 'mock', product: 'alpha' }),
    })
  ).json()

  const feedback = await (
    await fetch(`${base}/api/feedback`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ runId: runResponse.run.id, caseId: '临时输入', verdict: 'bad', note: '太啰嗦' }),
    })
  ).json()
  assert.equal(feedback.entry.verdict, 'bad')

  const compared = await (
    await fetch(`${base}/api/compare`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ baseId: runResponse.run.id, headId: secondRun.run.id, product: 'alpha' }),
    })
  ).json()
  assert.equal(compared.summary.total, 1)
  assert.equal(compared.rows[0].status, 'changed')
  const html = await (await fetch(base + '/')).text()
  assert.match(html, /AI 产品调试台/)
  ok('控制台 API：state / run / feedback / compare / 页面')

  await consoleHandle.close()

  // ------------------------------------------------------------- failures
  project.putTarget('broken', { type: 'http', label: '坏目标', url: 'http://127.0.0.1:1/none', timeoutMs: 800 })
  const brokenRun = await runSingle(project, { input: 'x', targetId: 'broken' })
  assert.equal(brokenRun.cases[0].ok, false)
  assert.ok(brokenRun.cases[0].error)
  ok('目标不可用时记录失败而不是崩溃')

  const persisted = JSON.parse(fs.readFileSync(path.join(tmp, '.aip-debug', 'cases.json'), 'utf8'))
  assert.equal(persisted.cases.length, 3)
  ok('用例持久化')

  console.log(`\n全部通过：${passed.length} 项。数据目录：${path.join(tmp, '.aip-debug')}\n`)
} finally {
  openaiStub.close()
  httpStub.close()
}
