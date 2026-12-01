/**
 * Child-process helper shared by the tool-center tools.
 *
 * The harness tools are cooperative: every call receives an AbortSignal and
 * must stop its work when it fires. This runner kills the whole child on abort
 * or timeout and reports a compact, model-readable error.
 */

import { spawn } from 'node:child_process'

const DEFAULT_MAX_BYTES = 256 * 1024

/**
 * @typedef {object} ProcessResult
 * @property {number | null} code - exit code; null when the child was signalled.
 * @property {string | null} signal
 * @property {string} stdout
 * @property {string} stderr
 * @property {boolean} timedOut
 * @property {boolean} aborted
 */

/**
 * Run a command to completion.
 * @param {string} command
 * @param {string[]} args
 * @param {{ cwd?: string, env?: Record<string, string>, timeoutMs?: number, signal?: AbortSignal, maxBytes?: number }} [options]
 * @returns {Promise<ProcessResult>}
 */
export function runProcess(command, args, options = {}) {
  const {
    cwd,
    env,
    timeoutMs = 120_000,
    signal,
    maxBytes = DEFAULT_MAX_BYTES,
  } = options

  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(abortError())
      return
    }

    const child = spawn(command, args, {
      cwd,
      env: {
        ...process.env,
        PYTHONIOENCODING: 'utf-8',
        PYTHONUTF8: '1',
        ...env,
      },
      stdio: ['ignore', 'pipe', 'pipe'],
    })

    let stdout = ''
    let stderr = ''
    let truncated = false
    let timedOut = false
    let aborted = false
    let settled = false

    const append = (current, chunk) => {
      if (current.length >= maxBytes) {
        truncated = true
        return current
      }
      const next = current + chunk.toString('utf8')
      if (next.length > maxBytes) {
        truncated = true
        return next.slice(0, maxBytes)
      }
      return next
    }

    child.stdout?.on('data', (chunk) => {
      stdout = append(stdout, chunk)
    })
    child.stderr?.on('data', (chunk) => {
      stderr = append(stderr, chunk)
    })

    let killTimer
    const terminate = () => {
      if (child.exitCode !== null || child.signalCode !== null) return
      child.kill('SIGTERM')
      killTimer = setTimeout(() => {
        if (child.exitCode === null && child.signalCode === null) child.kill('SIGKILL')
      }, 3_000)
      killTimer.unref?.()
    }

    const timeout = setTimeout(() => {
      timedOut = true
      terminate()
    }, timeoutMs)
    timeout.unref?.()

    const onAbort = () => {
      aborted = true
      terminate()
    }
    signal?.addEventListener('abort', onAbort, { once: true })

    const cleanup = () => {
      clearTimeout(timeout)
      clearTimeout(killTimer)
      signal?.removeEventListener('abort', onAbort)
    }

    child.on('error', (error) => {
      if (settled) return
      settled = true
      cleanup()
      if (error && /** @type {NodeJS.ErrnoException} */ (error).code === 'ENOENT') {
        reject(new ProcessSpawnError(`找不到可执行文件：${command}`, command))
        return
      }
      reject(error)
    })

    child.on('close', (code, closeSignal) => {
      if (settled) return
      settled = true
      cleanup()
      if (truncated) {
        stderr += `\n[输出已截断到 ${maxBytes} 字节]`
      }
      if (aborted) {
        reject(abortError())
        return
      }
      resolve({
        code,
        signal: closeSignal,
        stdout,
        stderr,
        timedOut,
        aborted: false,
      })
    })
  })
}

/** A command that could not be started at all. */
export class ProcessSpawnError extends Error {
  constructor(message, command) {
    super(message)
    this.name = 'ProcessSpawnError'
    this.command = command
  }
}

function abortError() {
  const error = new Error('操作已取消')
  error.name = 'AbortError'
  return error
}

/**
 * Keep the tail of a long diagnostic so tool results stay readable.
 * @param {string} text
 * @param {number} [limit]
 */
export function tail(text, limit = 4_000) {
  const trimmed = text.trim()
  if (trimmed.length <= limit) return trimmed
  return `…（前 ${trimmed.length - limit} 字符省略）\n${trimmed.slice(-limit)}`
}

/**
 * Format a failed process into an actionable Error message.
 * @param {string} label
 * @param {ProcessResult} result
 */
export function processFailure(label, result) {
  const detail = tail(result.stderr || result.stdout || '（无输出）')
  if (result.timedOut) return new Error(`${label} 超时，已终止。${detail === '' ? '' : `\n${detail}`}`)
  return new Error(`${label} 失败（退出码 ${result.code ?? result.signal}）：\n${detail}`)
}
