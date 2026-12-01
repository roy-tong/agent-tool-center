/** Shared helpers for resolving session-relative paths inside tools. */

import { stat } from 'node:fs/promises'
import { expandPath } from './config.js'

/**
 * The session working directory when the tool runs for an agent, otherwise the
 * host process directory (programmatic calls, tests).
 * @param {{ get?: (name: string) => unknown }} ctx
 * @param {{ agent?: unknown, signal?: AbortSignal }} exec
 * @returns {Promise<string>}
 */
export async function resolveCwd(ctx, exec) {
  try {
    const workingDirectory = /** @type {any} */ (ctx?.get?.('workingDirectory'))
    if (workingDirectory && exec?.agent) {
      return await workingDirectory.ensure(exec.agent, exec.signal)
    }
  } catch {
    // Fall through: a missing working-directory service is not fatal.
  }
  return process.cwd()
}

/**
 * Expand and resolve one model-supplied path.
 * @param {string} value
 * @param {string} cwd
 * @returns {string}
 */
export function resolveInput(value, cwd) {
  const resolved = expandPath(value, cwd)
  if (resolved === undefined) throw new Error('路径不能为空')
  return resolved
}

/** Assert a path exists and is a regular file. */
export async function requireFile(path, label) {
  const info = await stat(path).catch(() => undefined)
  if (info === undefined) throw new Error(`${label}不存在：${path}`)
  if (!info.isFile()) throw new Error(`${label}不是普通文件：${path}`)
  return info
}

/** Assert a path exists and is a directory. */
export async function requireDirectory(path, label) {
  const info = await stat(path).catch(() => undefined)
  if (info === undefined) throw new Error(`${label}不存在：${path}`)
  if (!info.isDirectory()) throw new Error(`${label}不是目录：${path}`)
  return info
}

/** Truncate long process output for the model. */
export function truncate(text, limit) {
  if (text.length <= limit) return text
  return `${text.slice(0, limit)}\n…（${text.length - limit} 字符已省略）`
}
