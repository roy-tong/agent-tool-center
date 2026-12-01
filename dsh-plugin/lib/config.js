/**
 * Defaults and path resolution for the tool-center bundle.
 *
 * The package normally lives inside the tool-center checkout
 * (`05-工具中心/dsh-plugin/`), so the scripts and skills are resolved from the
 * checkout root. A profile can override any of it through the plugin config.
 */

import { existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, isAbsolute, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const PACKAGE_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const DEFAULT_TOOL_CENTER_ROOT = resolve(PACKAGE_ROOT, '..')

const DEFAULT_TOOLS = [
  'report_html',
  'deck_audit',
  'deck_scaffold',
  'page_contact_sheets',
]

/** Expand a leading `~` and resolve relative paths against `base`. */
export function expandPath(value, base = process.cwd()) {
  if (typeof value !== 'string' || value.trim().length === 0) return undefined
  let text = value.trim()
  if (text === '~') return homedir()
  if (text.startsWith('~/')) text = join(homedir(), text.slice(2))
  return isAbsolute(text) ? resolve(text) : resolve(base, text)
}

function detectPython() {
  const candidates = [
    process.env.DSH_TOOL_CENTER_PYTHON,
    process.env.DSH_PYTHON,
    join(homedir(), '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'bin', 'python3'),
    '/opt/homebrew/bin/python3',
    '/usr/local/bin/python3',
    '/usr/bin/python3',
  ]
  for (const candidate of candidates) {
    if (typeof candidate === 'string' && candidate.length > 0 && existsSync(candidate)) return candidate
  }
  return 'python3'
}

/**
 * @typedef {object} ToolCenterConfig
 * @property {string} toolCenterRoot - checkout root that contains `skills/` and `01-单环节能力/`.
 * @property {string} skillsRoot - directory scanned for SKILL.md bundles.
 * @property {string} python - Python interpreter used by the pipelines.
 * @property {string} bash - shell used by the deck scaffold.
 * @property {string[]} enabledTools - which tools to register.
 * @property {number} timeoutMs - default per-command timeout.
 */

/**
 * Resolve user config into concrete paths.
 * @param {Record<string, unknown>} [input]
 * @returns {ToolCenterConfig}
 */
export function resolveConfig(input = {}) {
  const root = expandPath(/** @type {string} */ (input.toolCenterRoot)) ?? DEFAULT_TOOL_CENTER_ROOT
  const skillsRoot = expandPath(/** @type {string} */ (input.skillsRoot), root) ?? join(root, 'skills')
  const enabled = Array.isArray(input.enabledTools)
    ? input.enabledTools.filter((entry) => typeof entry === 'string')
    : DEFAULT_TOOLS
  const timeoutMs = Number.isFinite(input.timeoutMs) ? Number(input.timeoutMs) : 180_000
  return {
    toolCenterRoot: root,
    skillsRoot,
    python: typeof input.python === 'string' && input.python.length > 0 ? input.python : detectPython(),
    bash: typeof input.bash === 'string' && input.bash.length > 0 ? input.bash : 'bash',
    enabledTools: enabled,
    timeoutMs: Math.min(Math.max(timeoutMs, 5_000), 900_000),
  }
}

export { DEFAULT_TOOLS, PACKAGE_ROOT }
