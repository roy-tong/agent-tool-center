import assert from 'node:assert/strict'
import { join } from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { createToolCenter, TOOL_FACTORIES } from '../lib/plugin.js'

const PACKAGE_ROOT = fileURLToPath(new URL('..', import.meta.url))
const TOOL_CENTER_ROOT = join(PACKAGE_ROOT, '..')

function harness(config = {}) {
  const tools = new Map()
  const providers = []
  const logs = []
  const ctx = {
    get: () => undefined,
    logger: {
      info: (message) => logs.push(['info', message]),
      warn: (message) => logs.push(['warn', message]),
    },
    tools: {
      register: (definition) => tools.set(definition.name, definition),
    },
    skills: {
      registerProvider: (create) => providers.push(create()),
    },
  }
  const defineTool = (definition) => definition
  createToolCenter({ defineTool, skillRank: 600 })(ctx, { toolCenterRoot: TOOL_CENTER_ROOT, ...config })
  return { tools, providers, logs, ctx }
}

test('registers every tool in the default set', () => {
  const { tools } = harness()
  assert.equal(tools.size, Object.keys(TOOL_FACTORIES).length)
  for (const name of ['tc_report_html', 'tc_deck_audit', 'tc_deck_scaffold', 'tc_page_contact_sheets']) {
    assert.ok(tools.has(name), `missing ${name}`)
  }
})

test('honours enabledTools and warns on unknown ids', () => {
  const { tools, logs } = harness({ enabledTools: ['report_html', 'nope'] })
  assert.deepEqual([...tools.keys()], ['tc_report_html'])
  assert.ok(logs.some(([level, message]) => level === 'warn' && message.includes('nope')))
})

test('the skill provider lists the checkout skills and loads bodies', async () => {
  const { providers } = harness()
  assert.equal(providers.length, 1)
  const provider = providers[0]
  assert.equal(provider.name, 'tool-center')

  const candidates = await provider.list()
  assert.ok(candidates.length >= 10, `expected at least 10 skills, got ${candidates.length}`)
  const names = candidates.map((candidate) => candidate.name)
  for (const expected of ['my-voice', 'shuorenhua', 'deck-humanizer', 'bilibili-transcript', 'iread']) {
    assert.ok(names.includes(expected), `missing skill ${expected}`)
  }
  for (const candidate of candidates) {
    assert.equal(candidate.provider, 'tool-center')
    assert.equal(candidate.rank, 600)
    assert.ok(candidate.description.length > 0)
    assert.ok(candidate.invocation.modelInvocable)
  }

  const loaded = await provider.get(candidates[0])
  assert.equal(loaded.name, candidates[0].name)
  assert.ok(loaded.content.length > 0)
  assert.ok(loaded.resourceBase.path.length > 0)
})
