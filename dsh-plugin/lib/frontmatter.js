/**
 * Minimal YAML front-matter reader for SKILL.md files.
 *
 * Only the scalar keys the skill registry needs are interpreted: `name`,
 * `description`, `whenToUse`, `disable-model-invocation` and
 * `user-invocable`. Nested maps (`metadata:`) are skipped on purpose so the
 * provider does not need a YAML dependency.
 */

const KEY_LINE = /^([A-Za-z0-9_.-]+):(.*)$/
const BLOCK_HEADER = /^[|>][+-]?$/

function isBlank(line) {
  return line.trim().length === 0
}

function indentation(line) {
  return line.length - line.trimStart().length
}

function stripComment(value) {
  // A `#` only starts a comment when preceded by whitespace; "C#" stays text.
  const match = /\s#/.exec(value)
  return match === null ? value : value.slice(0, match.index).trimEnd()
}

function unquote(value) {
  const text = value.trim()
  if (text.length >= 2 && text.startsWith('"') && text.endsWith('"')) {
    try {
      return JSON.parse(text)
    } catch {
      return text.slice(1, -1)
    }
  }
  if (text.length >= 2 && text.startsWith("'") && text.endsWith("'")) {
    return text.slice(1, -1).replaceAll("''", "'")
  }
  return text
}

function readBlock(lines, start, parentIndent) {
  const collected = []
  let index = start
  while (index < lines.length) {
    const line = lines[index]
    if (isBlank(line)) {
      collected.push('')
      index += 1
      continue
    }
    if (indentation(line) <= parentIndent) break
    collected.push(line)
    index += 1
  }
  const contentful = collected.filter((line) => !isBlank(line))
  const trim = contentful.length === 0 ? 0 : Math.min(...contentful.map(indentation))
  const dedented = collected.map((line) => (isBlank(line) ? '' : line.slice(trim)))
  while (dedented.length > 0 && dedented[dedented.length - 1] === '') dedented.pop()
  return { lines: dedented, next: index }
}

function foldBlock(lines, style) {
  if (style.startsWith('|')) return lines.join('\n')
  const paragraphs = [[]]
  for (const line of lines) {
    if (line === '') paragraphs.push([])
    else paragraphs[paragraphs.length - 1].push(line)
  }
  return paragraphs.map((paragraph) => paragraph.join(' ')).join('\n')
}

function parseMapping(lines) {
  const data = {}
  let index = 0
  while (index < lines.length) {
    const line = lines[index]
    if (isBlank(line) || line.trimStart().startsWith('#')) {
      index += 1
      continue
    }
    const indent = indentation(line)
    const match = KEY_LINE.exec(line.trimStart())
    if (match === null || indent > 0) {
      // Nested mapping entry or malformed line: skip it without touching the
      // last top-level key.
      index += 1
      continue
    }
    const key = match[1]
    const rest = match[2].trim()
    index += 1
    if (BLOCK_HEADER.test(rest)) {
      const block = readBlock(lines, index, indent)
      data[key] = foldBlock(block.lines, rest)
      index = block.next
      continue
    }
    if (rest.length === 0) {
      // Either an empty value or a nested map; both are irrelevant here.
      const block = readBlock(lines, index, indent)
      index = block.next
      data[key] = ''
      continue
    }
    data[key] = unquote(stripComment(rest))
  }
  return data
}

/**
 * Split a document into its YAML front matter and body.
 * @param {string} text - raw file content.
 * @returns {{ data: Record<string, string>, body: string }}
 */
export function parseFrontmatter(text) {
  const normalized = text.replace(/^\uFEFF/, '').replaceAll('\r\n', '\n')
  const lines = normalized.split('\n')
  if (lines[0]?.trim() !== '---') return { data: {}, body: normalized }
  let end = -1
  for (let index = 1; index < lines.length; index += 1) {
    if (lines[index].trim() === '---') {
      end = index
      break
    }
  }
  if (end === -1) return { data: {}, body: normalized }
  return {
    data: parseMapping(lines.slice(1, end)),
    body: lines.slice(end + 1).join('\n'),
  }
}

/**
 * Parse one of the skill invocation booleans, accepting YAML spellings.
 * @param {string | undefined} value
 * @returns {boolean | undefined} undefined when the value is not a recognized boolean.
 */
export function parseBoolean(value) {
  if (typeof value !== 'string') return undefined
  const normalized = value.trim().toLowerCase()
  if (['true', 'yes', 'on', '1'].includes(normalized)) return true
  if (['false', 'no', 'off', '0'].includes(normalized)) return false
  return undefined
}
