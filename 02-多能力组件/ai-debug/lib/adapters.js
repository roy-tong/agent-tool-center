import { spawn } from 'node:child_process'
import path from 'node:path'
import { getPath, sha, sleep, template } from './util.js'

export class TargetError extends Error {
  constructor(message, details = {}) {
    super(message)
    this.name = 'TargetError'
    this.details = details
  }
}

/** Human readable one-liner for a target, used in reports. */
export function describeTarget(target) {
  switch (target.type) {
    case 'openai':
      return `OpenAI 兼容 · ${target.baseUrl || '(未设置 baseUrl)'} · ${target.model || '(未设置 model)'}`
    case 'http':
      return `HTTP ${target.method || 'POST'} ${target.url || '(未设置 url)'}`
    case 'command':
      return `命令 · ${target.command || '(未设置 command)'}`
    case 'mock':
      return 'Mock 回声（不调用真实产品）'
    default:
      return `未知类型 ${target.type}`
  }
}

/** Stable identity of a target configuration, so runs record what produced them. */
export function targetFingerprint(target) {
  const { id, label, ...rest } = target
  return sha(JSON.stringify(rest), 10)
}

function joinUrl(base, suffix) {
  return `${String(base).replace(/\/+$/, '')}/${String(suffix).replace(/^\/+/, '')}`
}

function extractOpenAIText(data) {
  const choice = data?.choices?.[0]
  const content = choice?.message?.content ?? choice?.text
  if (typeof content === 'string') return content
  if (Array.isArray(content)) {
    return content
      .map((part) => (typeof part === 'string' ? part : part?.text || ''))
      .join('')
  }
  return undefined
}

async function withTimeout(promise, timeoutMs, label) {
  let timer
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new TargetError(`${label} 超时（${timeoutMs}ms）`, { timeout: true })), timeoutMs)
  })
  try {
    return await Promise.race([promise, timeout])
  } finally {
    clearTimeout(timer)
  }
}

async function callOpenAI(target, input, { system, timeoutMs, signal }) {
  const baseUrl = target.baseUrl
  if (!baseUrl) throw new TargetError('目标缺少 baseUrl')
  const body = {
    model: target.model,
    messages: [
      ...(system ? [{ role: 'system', content: system }] : []),
      { role: 'user', content: input },
    ],
    stream: false,
    ...(target.params || {}),
  }
  const headers = { 'content-type': 'application/json', ...(target.headers || {}) }
  const apiKey = target.apiKey || (target.apiKeyEnv ? process.env[target.apiKeyEnv] : '') || ''
  if (apiKey) headers.authorization = `Bearer ${apiKey}`

  const url = target.url || joinUrl(baseUrl, target.path || 'chat/completions')
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.addEventListener('abort', abort, { once: true })
  try {
    const response = await withTimeout(
      fetch(url, { method: 'POST', headers, body: JSON.stringify(body), signal: controller.signal }),
      timeoutMs,
      '请求',
    )
    const text = await response.text()
    let data
    try {
      data = JSON.parse(text)
    } catch {
      data = { raw: text }
    }
    if (!response.ok) {
      throw new TargetError(`HTTP ${response.status}：${text.slice(0, 500)}`, { status: response.status, body: text })
    }
    const output = target.responsePath ? getPath(data, target.responsePath) : extractOpenAIText(data)
    if (output === undefined || output === null) {
      throw new TargetError(`无法从响应中取到文本（可设置 responsePath）：${text.slice(0, 300)}`, { body: data })
    }
    return {
      output: typeof output === 'string' ? output : JSON.stringify(output, null, 2),
      usage: data.usage || null,
      meta: { model: data.model || target.model, finishReason: data.choices?.[0]?.finish_reason || null },
      raw: data,
    }
  } finally {
    signal?.removeEventListener('abort', abort)
  }
}

async function callHTTP(target, input, { system, timeoutMs, signal }) {
  if (!target.url) throw new TargetError('目标缺少 url')
  const vars = { input, system }
  const method = (target.method || 'POST').toUpperCase()
  const url = template(target.url, vars)
  const headers = { 'content-type': 'application/json', ...(template(target.headers || {}, vars) || {}) }
  const bodyValue = target.body !== undefined ? template(target.body, vars) : { input, system }
  const init = { method, headers, signal }
  if (method !== 'GET' && method !== 'HEAD') init.body = typeof bodyValue === 'string' ? bodyValue : JSON.stringify(bodyValue)

  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.addEventListener('abort', abort, { once: true })
  try {
    const response = await withTimeout(fetch(url, { ...init, signal: controller.signal }), timeoutMs, '请求')
    const text = await response.text()
    if (!response.ok) throw new TargetError(`HTTP ${response.status}：${text.slice(0, 500)}`, { status: response.status })
    let data = text
    const contentType = response.headers.get('content-type') || ''
    if (contentType.includes('json')) {
      try {
        data = JSON.parse(text)
      } catch {
        /* keep text */
      }
    }
    let output
    if (typeof data === 'string') output = data
    else if (target.responsePath) output = getPath(data, target.responsePath)
    else output = getPath(data, 'output') ?? getPath(data, 'text') ?? getPath(data, 'content') ?? data
    if (output === undefined || output === null) {
      throw new TargetError(`无法从响应中取到文本（可设置 responsePath）：${text.slice(0, 300)}`)
    }
    return {
      output: typeof output === 'string' ? output : JSON.stringify(output, null, 2),
      usage: null,
      meta: { status: response.status, contentType },
      raw: data,
    }
  } finally {
    signal?.removeEventListener('abort', abort)
  }
}

function runCommand(command, { cwd, env, input, timeoutMs, useStdin, signal }) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, {
      cwd,
      shell: true,
      env: { ...process.env, ...env, AIP_INPUT: input },
    })
    let stdout = ''
    let stderr = ''
    let settled = false
    const timer = setTimeout(() => {
      if (settled) return
      settled = true
      child.kill('SIGKILL')
      reject(new TargetError(`命令超时（${timeoutMs}ms）`, { timeout: true }))
    }, timeoutMs)
    const onAbort = () => {
      if (settled) return
      settled = true
      child.kill('SIGKILL')
      reject(new TargetError('命令已取消'))
    }
    signal?.addEventListener('abort', onAbort, { once: true })

    child.stdout.on('data', (chunk) => {
      stdout += chunk
    })
    child.stderr.on('data', (chunk) => {
      stderr += chunk
    })
    child.on('error', (error) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      reject(new TargetError(`命令启动失败：${error.message}`))
    })
    child.on('close', (code) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      signal?.removeEventListener('abort', onAbort)
      if (code !== 0) {
        reject(new TargetError(`命令退出码 ${code}：${(stderr || stdout).slice(-500)}`, { code, stderr }))
        return
      }
      resolve({ output: stdout.trimEnd(), stderr, code })
    })

    if (useStdin !== false) child.stdin.end(input)
    else child.stdin.end()
  })
}

async function callCommand(target, input, { system, timeoutMs, projectDir, signal }) {
  if (!target.command) throw new TargetError('目标缺少 command')
  const vars = { input, system }
  const command = template(target.command, vars)
  const cwd = target.cwd ? path.resolve(projectDir, target.cwd) : projectDir
  const result = await runCommand(command, {
    cwd,
    env: template(target.env || {}, vars),
    input,
    timeoutMs,
    useStdin: target.useStdin,
    signal,
  })
  if (!result.output) throw new TargetError(`命令没有输出${result.stderr ? `（stderr：${result.stderr.slice(-300)}）` : ''}`)
  return { output: result.output, usage: null, meta: { exitCode: result.code }, raw: null }
}

async function callMock(target, input) {
  await sleep(120)
  const prefix = target.prefix || '收到'
  return {
    output: `${prefix}：${input}`,
    usage: null,
    meta: { mock: true },
    raw: null,
  }
}

/**
 * Invoke one target.
 * @param {object} target resolved target (with `id`)
 * @param {string} input user content
 * @param {{system?: string, timeoutMs?: number, projectDir?: string, signal?: AbortSignal}} options
 * @returns {Promise<{output: string, usage: object|null, meta: object, raw: unknown}>}
 */
export async function callTarget(target, input, options = {}) {
  const { system = '', projectDir = process.cwd(), signal } = options
  const timeoutMs = options.timeoutMs || target.timeoutMs || 120000
  const started = Date.now()
  let result
  switch (target.type) {
    case 'mock':
      result = await callMock(target, input)
      break
    case 'openai':
      result = await callOpenAI(target, input, { system, timeoutMs, signal })
      break
    case 'http':
      result = await callHTTP(target, input, { system, timeoutMs, signal })
      break
    case 'command':
      result = await callCommand(target, input, { system, timeoutMs, projectDir, signal })
      break
    default:
      throw new TargetError(`未知目标类型：${target.type}`)
  }
  return { ...result, ms: Date.now() - started }
}
