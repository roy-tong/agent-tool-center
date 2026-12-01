import assert from 'node:assert/strict'
import { mkdir, mkdtemp, symlink, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { createSkillProvider } from '../lib/skills.js'

test('skips a broken skill symlink and reports its target', async () => {
  const root = await mkdtemp(join(tmpdir(), 'dsh-skill-root-'))
  const good = join(root, 'good-skill')
  await mkdir(good)
  await writeFile(join(good, 'SKILL.md'), '---\nname: good-skill\ndescription: A good skill.\n---\n\n# Good\n', 'utf8')
  await symlink('/nonexistent/legacy-skill', join(root, 'legacy-skill'))

  const warnings = []
  const provider = createSkillProvider({
    skillsRoot: root,
    rank: 600,
    logger: { warn: (message) => warnings.push(message) },
  })

  const candidates = await provider.list()
  assert.deepEqual(
    candidates.map((candidate) => candidate.name),
    ['good-skill'],
  )
  assert.ok(warnings.some((message) => message.includes('断链') && message.includes('/nonexistent/legacy-skill')))
})

test('skips a directory without SKILL.md but keeps scanning', async () => {
  const root = await mkdtemp(join(tmpdir(), 'dsh-skill-root-'))
  await mkdir(join(root, 'not-a-skill'))
  const flat = join(root, 'flat-skill.md')
  await writeFile(flat, '---\nname: flat-skill\ndescription: Flat skill.\n---\n\n# Flat\n', 'utf8')

  const provider = createSkillProvider({ skillsRoot: root, rank: 600 })
  const candidates = await provider.list()
  assert.deepEqual(
    candidates.map((candidate) => candidate.name),
    ['flat-skill'],
  )
})
