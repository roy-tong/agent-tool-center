/**
 * Bundled skill provider for the tool-center checkout.
 *
 * Mirrors the contract of `@deepseek-ai/dsh-skill`: `list()` returns summary
 * candidates, `get()` returns the loaded body. The repository stays the single
 * source of truth — nothing is copied into this package.
 */

import { readFile, readdir, readlink, stat } from 'node:fs/promises'
import { basename, join } from 'node:path'
import { parseBoolean, parseFrontmatter } from './frontmatter.js'

const SKILL_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

function isMarkdown(name) {
  return name.toLowerCase().endsWith('.md')
}

/**
 * Discover skill bundles and flat Markdown skills directly under `root`.
 * Nested trees are intentionally not scanned, matching the filesystem provider.
 */
async function discover(root, providerName, rank, logger) {
  let entries
  try {
    entries = await readdir(root, { withFileTypes: true })
  } catch (error) {
    logger?.warn?.(`tool-center: 无法读取 skill 目录 ${root}：${error.message}`)
    return []
  }

  const candidates = []
  const seen = new Set()

  for (const entry of entries) {
    if (entry.name.startsWith('.')) continue
    const path = join(root, entry.name)
    let directory = entry.isDirectory()
    let file
    try {
      if (entry.isSymbolicLink()) {
        const info = await stat(path)
        directory = info.isDirectory()
        file = directory ? join(path, 'SKILL.md') : isMarkdown(entry.name) ? path : undefined
      } else {
        file = directory ? join(path, 'SKILL.md') : isMarkdown(entry.name) ? path : undefined
      }
    } catch (error) {
      if (entry.isSymbolicLink()) {
        const target = await readlink(path).catch(() => '（无法读取链接目标）')
        logger?.warn?.(
          `tool-center: 跳过断链 skill "${entry.name}" -> ${target}（${error.code ?? error.message}）。` +
            '如果这项能力已并入产品，请在 skills/ 里删除该链接并在产品侧维护。',
        )
      }
      continue
    }
    if (file === undefined) continue

    let text
    try {
      text = await readFile(file, 'utf8')
    } catch (error) {
      logger?.warn?.(`tool-center: 跳过 ${file}：${error.code ?? error.message}`)
      continue
    }
    const { data } = parseFrontmatter(text)
    const name = (data.name || (directory ? basename(path) : basename(path, '.md'))).trim()
    const description = (data.description || '').trim()

    if (!SKILL_NAME.test(name)) {
      logger?.warn?.(`tool-center: 跳过 ${file}：skill 名 "${name}" 不符合 kebab-case`)
      continue
    }
    if (description.length === 0) {
      logger?.warn?.(`tool-center: 跳过 ${file}：缺少 description`)
      continue
    }
    if (seen.has(name)) {
      logger?.warn?.(`tool-center: skill "${name}" 重复，保留第一个（${file}）`)
      continue
    }
    seen.add(name)

    candidates.push({
      name,
      description,
      ...(data.whenToUse ? { whenToUse: data.whenToUse } : {}),
      invocation: {
        modelInvocable: parseBoolean(data['disable-model-invocation']) !== true,
        userInvocable: parseBoolean(data['user-invocable']) !== false,
      },
      source: 'bundled',
      provider: providerName,
      resourceBase: { kind: 'directory', path: directory ? path : root },
      rank,
      locator: file,
      path: file,
    })
  }

  candidates.sort((left, right) => (left.name < right.name ? -1 : left.name > right.name ? 1 : 0))
  return candidates
}

/**
 * Create the provider object registered on `ctx.skills`.
 * @param {{ skillsRoot: string, providerName?: string, rank: number, logger?: { warn?: (message: string) => void } }} options
 */
export function createSkillProvider(options) {
  const providerName = options.providerName ?? 'tool-center'
  const root = options.skillsRoot
  const rank = options.rank

  return {
    name: providerName,
    async list() {
      return discover(root, providerName, rank, options.logger)
    },
    async get(candidate) {
      const content = await readFile(candidate.locator, 'utf8')
      return {
        name: candidate.name,
        description: candidate.description,
        ...(candidate.whenToUse === undefined ? {} : { whenToUse: candidate.whenToUse }),
        invocation: candidate.invocation,
        source: candidate.source,
        provider: providerName,
        resourceBase: candidate.resourceBase,
        path: candidate.path,
        content,
      }
    },
  }
}
