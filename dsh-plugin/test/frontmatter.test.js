import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { join } from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { parseBoolean, parseFrontmatter } from '../lib/frontmatter.js'

const PACKAGE_ROOT = fileURLToPath(new URL('..', import.meta.url))
const SKILLS_ROOT = join(PACKAGE_ROOT, '..', 'skills')

test('parses a plain front matter and keeps the body', async () => {
  const text = await readFile(join(SKILLS_ROOT, 'my-voice', 'SKILL.md'), 'utf8')
  const { data, body } = parseFrontmatter(text)
  assert.equal(data.name, 'my-voice')
  assert.match(data.description, /Roy Tong/)
  assert.match(body, /^# my-voice/m)
  assert.ok(!body.startsWith('---'))
})

test('parses a block scalar description', async () => {
  const text = await readFile(join(SKILLS_ROOT, 'khazix-writer', 'SKILL.md'), 'utf8')
  const { data } = parseFrontmatter(text)
  assert.equal(data.name, 'khazix-writer')
  assert.match(data.description, /^数字生命卡兹克/)
  assert.match(data.description, /公众号长文/)
})

test('skips nested metadata maps without breaking later keys', () => {
  const { data } = parseFrontmatter(
    ['---', 'name: demo-skill', 'metadata:', '  owner: roy', 'description: hello: world', '---', '', '# Body'].join('\n'),
  )
  assert.equal(data.name, 'demo-skill')
  assert.equal(data.description, 'hello: world')
})

test('parses invocation booleans in every accepted spelling', () => {
  for (const value of ['true', 'YES', 'on', '1']) assert.equal(parseBoolean(value), true)
  for (const value of ['false', 'No', 'off', '0']) assert.equal(parseBoolean(value), false)
  assert.equal(parseBoolean('maybe'), undefined)
  assert.equal(parseBoolean(undefined), undefined)
})
