import { createHash } from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'

export function sha(text, length = 12) {
  return createHash('sha256').update(String(text)).digest('hex').slice(0, length)
}

export function nowIso() {
  return new Date().toISOString()
}

/** Local-time compact stamp, e.g. 20261106-134512. */
export function stamp(date = new Date()) {
  const p = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}${p(date.getMonth() + 1)}${p(date.getDate())}-${p(date.getHours())}${p(date.getMinutes())}${p(date.getSeconds())}`
}

export function slug(text, fallback = 'case') {
  const s = String(text ?? '')
    .trim()
    .toLowerCase()
    .replace(/[\s_/\\]+/g, '-')
    .replace(/[^\p{L}\p{N}-]+/gu, '')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '')
  return s || fallback
}

export function readJson(file, fallback) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch (error) {
    if (error && error.code === 'ENOENT') return fallback
    throw new Error(`读取 ${file} 失败：${error.message}`)
  }
}

export function writeJson(file, value) {
  fs.mkdirSync(path.dirname(file), { recursive: true })
  const tmp = `${file}.tmp-${process.pid}`
  fs.writeFileSync(tmp, `${JSON.stringify(value, null, 2)}\n`)
  fs.renameSync(tmp, file)
}

export function readText(file, fallback = '') {
  try {
    return fs.readFileSync(file, 'utf8')
  } catch (error) {
    if (error && error.code === 'ENOENT') return fallback
    throw new Error(`读取 ${file} 失败：${error.message}`)
  }
}

/** Dot-path getter: `data.choices.0.message.content`. */
export function getPath(value, dotted) {
  if (!dotted) return value
  let cursor = value
  for (const key of String(dotted).split('.')) {
    if (cursor === null || cursor === undefined) return undefined
    cursor = Array.isArray(cursor) && /^\d+$/.test(key) ? cursor[Number(key)] : cursor[key]
  }
  return cursor
}

/** Recursively replace `{{input}}` / `{{system}}` placeholders in strings. */
export function template(value, vars) {
  if (typeof value === 'string') {
    return value.replace(/\{\{\s*(\w+)\s*\}\}/g, (match, key) =>
      Object.prototype.hasOwnProperty.call(vars, key) ? String(vars[key] ?? '') : match,
    )
  }
  if (Array.isArray(value)) return value.map((item) => template(item, vars))
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, template(v, vars)]))
  }
  return value
}

export function truncate(text, max = 120) {
  const s = String(text ?? '')
  return s.length <= max ? s : `${s.slice(0, max)}…`
}

export function ms(value) {
  if (!Number.isFinite(value)) return '-'
  return value < 1000 ? `${Math.round(value)}ms` : `${(value / 1000).toFixed(1)}s`
}

export function isDir(dir) {
  try {
    return fs.statSync(dir).isDirectory()
  } catch {
    return false
  }
}

export function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true })
  return dir
}

export function parseTime(id) {
  // 20261106-134512-ab12 → Date
  const m = /^(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})/.exec(String(id))
  if (!m) return new Date(0)
  return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6]))
}

export function sleep(msValue) {
  return new Promise((resolve) => setTimeout(resolve, msValue))
}

export function safeJson(value, max = 2000) {
  try {
    const text = JSON.stringify(value)
    return text.length > max ? `${text.slice(0, max)}…` : text
  } catch {
    return String(value)
  }
}

/** Local `YYYY-MM-DD HH:mm` for human-facing reports. */
export function formatTime(iso) {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return String(iso ?? '')
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}
