import fs from 'node:fs'
import path from 'node:path'
import { ensureDir, nowIso, parseTime, readJson, readText, sha, slug, stamp, writeJson } from './util.js'

const DEFAULT_CONFIG = {
  version: 1,
  activeTarget: 'mock',
  targets: {
    mock: { type: 'mock', label: '回声示例' },
  },
  defaults: { timeoutMs: 120000 },
}

const DEFAULT_CASES = { version: 1, cases: [] }

/**
 * Locate the debug store for a project.
 * Priority: explicit dir → nearest `.aip-debug` walking up → `AIP_DEBUG_HOME` → `<cwd>/.aip-debug`.
 */
export function resolveRoot({ projectDir, env = process.env } = {}) {
  if (projectDir) {
    const abs = path.resolve(projectDir)
    return path.basename(abs) === '.aip-debug' ? abs : path.join(abs, '.aip-debug')
  }
  let cursor = path.resolve(env.AIP_DEBUG_CWD || process.cwd())
  for (;;) {
    const candidate = path.join(cursor, '.aip-debug')
    if (fs.existsSync(candidate)) return candidate
    const parent = path.dirname(cursor)
    if (parent === cursor) break
    cursor = parent
  }
  if (env.AIP_DEBUG_HOME) return path.resolve(env.AIP_DEBUG_HOME)
  return path.join(process.cwd(), '.aip-debug')
}

export class Project {
  /**
   * @param {string} root the `.aip-debug` store directory
   * @param {{workDir?: string}} [options] the product directory this store
   *   belongs to; commands resolve relative paths and `{{input}}` file paths
   *   against it instead of the store's parent directory
   */
  constructor(root, options = {}) {
    this.root = path.resolve(root)
    this.workDir = options.workDir ? path.resolve(options.workDir) : null
    this.configPath = path.join(this.root, 'config.json')
    this.casesPath = path.join(this.root, 'cases.json')
    this.runsDir = path.join(this.root, 'runs')
    this.promptsDir = path.join(this.root, 'prompts')
    this.promptPath = path.join(this.promptsDir, 'system.md')
    this.historyDir = path.join(this.promptsDir, 'history')
  }

  static open(options = {}) {
    const project = new Project(resolveRoot(options), { workDir: options.workDir })
    project.init()
    return project
  }

  get projectDir() {
    if (this.workDir) return this.workDir
    return path.basename(this.root) === '.aip-debug' ? path.dirname(this.root) : this.root
  }

  get exists() {
    return fs.existsSync(this.configPath)
  }

  init() {
    ensureDir(this.root)
    ensureDir(this.runsDir)
    if (!fs.existsSync(this.configPath)) writeJson(this.configPath, DEFAULT_CONFIG)
    if (!fs.existsSync(this.casesPath)) writeJson(this.casesPath, DEFAULT_CASES)
    const ignore = path.join(this.root, '.gitignore')
    if (!fs.existsSync(ignore)) {
      fs.writeFileSync(ignore, '# 调试运行记录可能含敏感输入，默认不提交\nruns/\nprompts/history/\n')
    }
    return this
  }

  // ---------------------------------------------------------------- config

  config() {
    const value = readJson(this.configPath, DEFAULT_CONFIG)
    return {
      ...DEFAULT_CONFIG,
      ...value,
      targets: { ...DEFAULT_CONFIG.targets, ...(value.targets || {}) },
      defaults: { ...DEFAULT_CONFIG.defaults, ...(value.defaults || {}) },
    }
  }

  saveConfig(config) {
    writeJson(this.configPath, config)
    return config
  }

  /**
   * Add or replace a target.
   * @param {string} id
   * @param {object} target
   * @param {boolean} [activate]
   */
  putTarget(id, target, activate = false) {
    const config = this.config()
    config.targets[id] = { ...target, id }
    if (activate || !config.targets[config.activeTarget]) config.activeTarget = id
    return this.saveConfig(config)
  }

  removeTarget(id) {
    const config = this.config()
    if (!config.targets[id]) throw new Error(`没有名为 ${id} 的调试目标`)
    delete config.targets[id]
    if (config.activeTarget === id) {
      config.activeTarget = Object.keys(config.targets)[0] || 'mock'
      if (!config.targets[config.activeTarget]) config.targets.mock = { ...DEFAULT_CONFIG.targets.mock }
    }
    return this.saveConfig(config)
  }

  target(id) {
    const config = this.config()
    const targetId = id || config.activeTarget
    const target = config.targets[targetId]
    if (!target) {
      throw new Error(`没有名为 ${targetId} 的调试目标（可用：${Object.keys(config.targets).join(', ') || '无'}）`)
    }
    return { ...target, id: targetId, timeoutMs: target.timeoutMs || config.defaults.timeoutMs }
  }

  targets() {
    const config = this.config()
    return Object.entries(config.targets).map(([id, t]) => ({ id, ...t, active: id === config.activeTarget }))
  }

  // ----------------------------------------------------------------- cases

  cases() {
    return readJson(this.casesPath, DEFAULT_CASES).cases || []
  }

  saveCases(cases) {
    writeJson(this.casesPath, { version: 1, cases })
    return cases
  }

  upsertCase(input) {
    const cases = this.cases()
    const id = input.id || slug(input.name || input.input, `case-${cases.length + 1}`)
    const existing = cases.findIndex((c) => c.id === id)
    const record = {
      id,
      name: input.name || input.input?.slice(0, 40) || id,
      input: input.input,
      tags: input.tags || [],
      expect: input.expect || '',
      createdAt: existing >= 0 ? cases[existing].createdAt : nowIso(),
      updatedAt: nowIso(),
    }
    if (!record.input) throw new Error('用例必须有 input')
    if (existing >= 0) cases[existing] = record
    else cases.push(record)
    this.saveCases(cases)
    return record
  }

  removeCase(id) {
    const cases = this.cases()
    const next = cases.filter((c) => c.id !== id)
    if (next.length === cases.length) throw new Error(`没有名为 ${id} 的用例`)
    this.saveCases(next)
    return { removed: id }
  }

  // ------------------------------------------------------------------ runs

  newRunId() {
    return `${stamp()}-${Math.random().toString(36).slice(2, 6)}`
  }

  runPath(id) {
    if (!/^[\w.-]+$/.test(String(id))) throw new Error(`非法运行 id：${id}`)
    return path.join(this.runsDir, `${id}.json`)
  }

  saveRun(run) {
    writeJson(this.runPath(run.id), run)
    return run
  }

  readRun(id) {
    return readJson(this.runPath(id), null)
  }

  listRuns(limit = 30) {
    if (!fs.existsSync(this.runsDir)) return []
    const ids = fs
      .readdirSync(this.runsDir)
      .filter((name) => name.endsWith('.json') && !name.startsWith('.'))
      .map((name) => name.slice(0, -5))
    const records = ids
      .map((id) => {
        const run = this.readRun(id)
        if (!run) return null
        return {
          id: run.id,
          createdAt: run.createdAt,
          mode: run.mode,
          targetId: run.targetId,
          targetLabel: run.targetLabel,
          count: run.cases?.length || 0,
          ok: (run.cases || []).filter((c) => c.ok).length,
          failed: (run.cases || []).filter((c) => !c.ok).length,
          fingerprints: run.fingerprint,
          preview: run.cases?.[0]?.input?.slice(0, 60) || '',
          createdAtMs: Date.parse(run.createdAt) || parseTime(id).getTime(),
        }
      })
      .filter(Boolean)
      .sort((a, b) => b.createdAtMs - a.createdAtMs || String(b.id).localeCompare(String(a.id)))
      .slice(0, limit)
    return records
  }

  // ---------------------------------------------------------------- prompt

  /** The active system prompt text, or '' when the project has none. */
  readPrompt() {
    return readText(this.promptPath, '')
  }

  promptInfo() {
    const text = this.readPrompt()
    let updatedAt = null
    try {
      updatedAt = fs.statSync(this.promptPath).mtime.toISOString()
    } catch {
      /* none */
    }
    return { exists: Boolean(text), path: this.promptPath, text, hash: sha(text), updatedAt }
  }

  /** Save a new prompt revision, keeping the previous one under prompts/history/. */
  savePrompt(text) {
    ensureDir(this.promptsDir)
    const previous = this.readPrompt()
    if (previous && previous !== text) {
      ensureDir(this.historyDir)
      fs.writeFileSync(path.join(this.historyDir, `${stamp()}-${sha(previous, 6)}.md`), previous)
    }
    fs.writeFileSync(this.promptPath, text)
    return this.promptInfo()
  }
}
