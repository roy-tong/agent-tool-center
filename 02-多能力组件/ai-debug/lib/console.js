import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { compareRuns } from './compare.js'
import { Bench } from './registry.js'
import { runSingle, runSuite, summarize } from './runner.js'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const clientSessions = new Map()
const DEFAULT_PORT = Number(process.env.AIP_DEBUG_PORT || 4319)

function sendJson(res, status, value) {
  const body = JSON.stringify(value)
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'content-length': Buffer.byteLength(body),
  })
  res.end(body)
}

function readBody(req, limit = 4 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0
    const chunks = []
    req.on('data', (chunk) => {
      size += chunk.length
      if (size > limit) {
        reject(new Error('请求体过大'))
        req.destroy()
        return
      }
      chunks.push(chunk)
    })
    req.on('end', () => {
      if (chunks.length === 0) return resolve({})
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')))
      } catch (error) {
        reject(new Error(`JSON 解析失败：${error.message}`))
      }
    })
    req.on('error', reject)
  })
}

export function state(project, bench, product) {
  const config = project.config()
  const clients = [...clientSessions.values()].slice(-5)
  return {
    clientLoadedAt: clients.length ? clients[clients.length - 1].at : null,
    clients,
    registry: bench.filePath,
    products: bench.products(),
    active: bench.activeId(),
    product: product ? { id: product.id, name: product.name, dir: product.dir, note: product.note } : null,
    projectDir: project.projectDir,
    root: project.root,
    activeTarget: config.activeTarget,
    targets: project.targets(),
    prompt: project.promptInfo(),
    cases: project.cases(),
    runs: project.listRuns(40),
  }
}

/** Mutate one case entry inside a stored run (verdict / note). */
function annotate(project, runId, caseId, patch) {
  const run = project.readRun(runId)
  if (!run) throw new Error(`没有运行记录 ${runId}`)
  const entry = run.cases.find((c) => c.caseId === caseId || c.name === caseId)
  if (!entry) throw new Error(`运行 ${runId} 里没有用例 ${caseId}`)
  if (patch.verdict !== undefined) entry.verdict = patch.verdict
  if (patch.note !== undefined) entry.note = patch.note
  entry.annotatedAt = new Date().toISOString()
  run.summary = summarize(run)
  project.saveRun(run)
  return entry
}

async function handleApi(req, res, bench, url) {
  const pathname = url.pathname
  const queryProduct = url.searchParams.get('product') || undefined
  const contextOf = (body = {}) => {
    const project = bench.project(body.product || queryProduct || undefined)
    return { project, product: bench.productOf(project) }
  }

  if (req.method === 'POST' && pathname === '/api/client-ready') {
    const body = await readBody(req).catch(() => ({}))
    clientSessions.set(req.headers['user-agent'] || 'unknown', {
      at: new Date().toISOString(),
      href: body.href || '',
      title: body.title || '',
      userAgent: req.headers['user-agent'] || '',
    })
    return sendJson(res, 200, { ok: true })
  }
  if (req.method === 'GET' && pathname === '/api/state') {
    const { project, product } = contextOf({})
    return sendJson(res, 200, state(project, bench, product))
  }
  if (req.method === 'GET' && pathname === '/api/products') {
    return sendJson(res, 200, { products: bench.products(), active: bench.activeId(), registry: bench.filePath })
  }
  if (req.method === 'POST' && pathname === '/api/product') {
    const body = await readBody(req)
    if (body.action === 'add') bench.add(body)
    else if (body.action === 'remove') bench.remove(body.id)
    else bench.activate(body.id)
    bench.reload()
    const { project, product } = contextOf({})
    return sendJson(res, 200, state(project, bench, product))
  }
  if (req.method === 'GET' && pathname === '/api/prompt') {
    const { project } = contextOf({})
    return sendJson(res, 200, project.promptInfo())
  }
  if (req.method === 'POST' && pathname === '/api/prompt') {
    const body = await readBody(req)
    const { project } = contextOf(body)
    return sendJson(res, 200, project.savePrompt(String(body.text ?? '')))
  }
  if (req.method === 'POST' && pathname === '/api/run') {
    const body = await readBody(req)
    const { project, product } = contextOf(body)
    const run = await runSingle(project, {
      input: body.input,
      targetId: body.targetId,
      systemPrompt: body.systemPrompt,
      saveAs: body.saveAs,
      tags: body.tags,
    })
    return sendJson(res, 200, { run, state: state(project, bench, product) })
  }
  if (req.method === 'POST' && pathname === '/api/suite') {
    const body = await readBody(req)
    const { project, product } = contextOf(body)
    const run = await runSuite(project, {
      caseIds: body.caseIds,
      tags: body.tags,
      targetId: body.targetId,
      systemPrompt: body.systemPrompt,
    })
    return sendJson(res, 200, { run, state: state(project, bench, product) })
  }
  if (req.method === 'POST' && pathname === '/api/compare') {
    const body = await readBody(req)
    const { project } = contextOf(body)
    const runs = project.listRuns(2)
    const base = body.baseId ? project.readRun(body.baseId) : runs[1] ? project.readRun(runs[1].id) : null
    const head = body.headId ? project.readRun(body.headId) : runs[0] ? project.readRun(runs[0].id) : null
    if (!base || !head) throw new Error('对比需要两条运行记录')
    return sendJson(res, 200, compareRuns(base, head))
  }
  if (req.method === 'POST' && pathname === '/api/cases') {
    const body = await readBody(req)
    const { project, product } = contextOf(body)
    if (body.action === 'remove') {
      project.removeCase(body.id)
    } else if (body.action === 'update') {
      project.upsertCase({ ...body.case, id: body.case?.id })
    } else {
      project.upsertCase(body.case || body)
    }
    return sendJson(res, 200, state(project, bench, product))
  }
  if (req.method === 'POST' && pathname === '/api/feedback') {
    const body = await readBody(req)
    const { project } = contextOf(body)
    const entry = annotate(project, body.runId, body.caseId, { verdict: body.verdict, note: body.note })
    return sendJson(res, 200, { entry })
  }
  if (req.method === 'POST' && pathname === '/api/target') {
    const body = await readBody(req)
    const { project, product } = contextOf(body)
    const config = project.config()
    if (body.active) {
      if (!config.targets[body.active]) throw new Error(`没有目标 ${body.active}`)
      config.activeTarget = body.active
      project.saveConfig(config)
    }
    return sendJson(res, 200, state(project, bench, product))
  }
  const runMatch = /^\/api\/runs\/([\w.-]+)$/.exec(pathname)
  if (req.method === 'GET' && runMatch) {
    const { project } = contextOf({})
    const run = project.readRun(runMatch[1])
    if (!run) return sendJson(res, 404, { error: 'not found' })
    return sendJson(res, 200, run)
  }
  return sendJson(res, 404, { error: `未知接口 ${req.method} ${pathname}` })
}

/**
 * Start the local debugging console. One server serves every registered
 * product; `product` selects which product's project a request works on.
 * @param {{file?: string, cwd?: string}} options registry location
 */
export async function startConsole(options = {}) {
  const host = options.host || '127.0.0.1'
  const requested = Number(options.port || DEFAULT_PORT)
  const bench = new Bench({ file: options.file, cwd: options.cwd })

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, `http://${req.headers.host || `${host}:${requested}`}`)
    try {
      if (url.pathname.startsWith('/api/')) {
        bench.reload()
        await handleApi(req, res, bench, url)
        return
      }
      if (url.pathname === '/' || url.pathname === '/index.html') {
        const html = fs.readFileSync(path.join(HERE, 'console.html'), 'utf8')
        res.writeHead(200, {
          'content-type': 'text/html; charset=utf-8',
          'cache-control': 'no-store',
          'content-length': Buffer.byteLength(html),
        })
        res.end(html)
        return
      }
      res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' })
      res.end('Not found')
    } catch (error) {
      sendJson(res, 500, { error: error?.message || String(error) })
    }
  })

  const listen = (port) =>
    new Promise((resolve, reject) => {
      const onError = (error) => {
        server.off('listening', onListening)
        reject(error)
      }
      const onListening = () => {
        server.off('error', onError)
        resolve(port)
      }
      server.once('error', onError)
      server.once('listening', onListening)
      server.listen(port, host)
    })

  let port = requested
  let lastError
  for (let attempt = 0; attempt < 12; attempt += 1) {
    try {
      port = await listen(requested + attempt)
      lastError = null
      break
    } catch (error) {
      lastError = error
      if (error.code !== 'EADDRINUSE') throw error
    }
  }
  if (lastError) throw lastError

  return {
    url: `http://${host}:${port}/`,
    port,
    host,
    bench,
    close: () =>
      new Promise((resolve) => {
        server.close(() => resolve())
      }),
  }
}

export { DEFAULT_PORT }
