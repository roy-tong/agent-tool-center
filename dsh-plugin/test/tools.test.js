import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { resolveConfig } from '../lib/config.js'
import { createDeckAuditTool } from '../lib/tools/deck-audit.js'
import { createDeckScaffoldTool } from '../lib/tools/deck-scaffold.js'
import { createPageContactSheetsTool } from '../lib/tools/page-contact-sheets.js'
import { createReportHtmlTool } from '../lib/tools/report-html.js'

const PACKAGE_ROOT = fileURLToPath(new URL('..', import.meta.url))
const TOOL_CENTER_ROOT = join(PACKAGE_ROOT, '..')
const config = resolveConfig({
  toolCenterRoot: TOOL_CENTER_ROOT,
  timeoutMs: 180_000,
})
const ctx = { get: () => undefined }
const exec = { signal: undefined, agent: undefined }

// 1×1 transparent PNG.
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII=',
  'base64',
)

async function workspace() {
  return mkdtemp(join(tmpdir(), 'dsh-tool-center-'))
}

test('tc_report_html merges Markdown into one HTML file', async () => {
  const dir = await workspace()
  const docs = join(dir, 'docs')
  await mkdir(docs)
  await writeFile(join(docs, 'a.md'), '# 报告一\n\n正文 **加粗**。\n', 'utf8')
  await writeFile(join(docs, 'b.md'), '# 报告二\n\n- 项一\n- 项二\n', 'utf8')

  const tool = createReportHtmlTool(ctx, config)
  const output = join(dir, 'out.html')
  const value = await tool.execute({ inputs: [docs], output, title: '测试报告' }, exec)

  assert.equal(value.path, output)
  assert.ok(value.bytes > 0)
  const html = await readFile(output, 'utf8')
  assert.match(html, /报告一/)
  assert.match(html, /报告二/)
})

test('tc_report_html rejects an empty input set', async () => {
  const tool = createReportHtmlTool(ctx, config)
  await assert.rejects(() => tool.execute({ output: '/tmp/never.html' }, exec), /inputs.*manifest/)
})

test('tc_page_contact_sheets builds a sheet from page images', async () => {
  const dir = await workspace()
  for (let index = 1; index <= 4; index += 1) {
    await writeFile(join(dir, `page-${index}.png`), PNG)
  }
  const tool = createPageContactSheetsTool(ctx, config)
  const value = await tool.execute({ renderDir: dir, columns: 2, rows: 2 }, exec)

  assert.equal(value.count, 1)
  assert.ok(existsSync(value.sheets[0]))
})

test('tc_deck_scaffold initializes a project with its id', async () => {
  const dir = await workspace()
  const target = join(dir, 'deck')
  const tool = createDeckScaffoldTool(ctx, config)
  const value = await tool.execute({ targetDir: target, projectId: 'my-deck-test', title: '测试 deck' }, exec)

  assert.equal(value.target, target)
  assert.ok(value.entries.includes('package.json'))
  const deck = await readFile(join(target, 'src', 'data', 'deck.json'), 'utf8')
  assert.match(deck, /my-deck-test/)
  assert.ok(!deck.includes('__PROJECT_ID__'))
  const index = await readFile(join(target, 'index.html'), 'utf8')
  assert.match(index, /测试 deck/)
})

test('tc_deck_scaffold rejects an invalid project id', async () => {
  const tool = createDeckScaffoldTool(ctx, config)
  await assert.rejects(() => tool.execute({ targetDir: '/tmp/x', projectId: 'Bad_ID' }, exec), /projectId/)
})

test('tc_deck_audit runs the geometry audit on a generated pptx', async (t) => {
  const probe = spawnSync(config.python, ['-c', 'import pptx'], { encoding: 'utf8' })
  if (probe.status !== 0) {
    t.skip(`python-pptx 不可用：${probe.stderr.trim()}`)
    return
  }
  const dir = await workspace()
  const pptx = join(dir, 'deck.pptx')
  const script = [
    'import sys',
    'from pptx import Presentation',
    'from pptx.util import Inches, Pt',
    'prs = Presentation()',
    'prs.slide_width = Inches(13.3333)',
    'prs.slide_height = Inches(7.5)',
    'slide = prs.slides.add_slide(prs.slide_layouts[6])',
    "box = slide.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(4), Inches(1))",
    "box.text_frame.text = 'Hello deck'",
    'prs.save(sys.argv[1])',
  ].join('\n')
  const generated = spawnSync(config.python, ['-c', script, pptx], { encoding: 'utf8' })
  assert.equal(generated.status, 0, generated.stderr)

  const tool = createDeckAuditTool(ctx, config)
  const value = await tool.execute({ pptx }, exec)
  assert.ok(['pass', 'issues'].includes(value.status))
  assert.ok(value.report.length > 0)
})
