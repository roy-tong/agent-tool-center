/** contact sheet：把 docx/deck 渲染出的 page-*.png 拼成可快速检查排版的联系表。 */

import { readdir } from 'node:fs/promises'
import { join } from 'node:path'
import { processFailure, runProcess } from '../process.js'
import { requireDirectory, resolveCwd, resolveInput } from '../tool-utils.js'

const SCRIPT = ['01-单环节能力', 'document-processing', 'make_docx_contact_sheets.py']

function positiveInteger(value, label, fallback) {
  if (value === undefined) return fallback
  if (!Number.isInteger(value) || value < 1) throw new Error(`${label} 必须是正整数`)
  return value
}

/**
 * @param {{ get?: (name: string) => unknown }} ctx
 * @param {import('../config.js').ToolCenterConfig} config
 */
export function createPageContactSheetsTool(ctx, config) {
  return {
    name: 'tc_page_contact_sheets',
    description:
      '把一组渲染页图片（page-1.png、page-2.png …）按行列拼成 contact sheet，便于一次性检查整份 docx/deck 的排版跳页、空白页和图文错位。图片放在同一目录，输出到该目录下的 contact_sheets/；优先使用 ImageMagick montage，未安装时使用 DSH Python 自带的 Pillow。',
    parameters: {
      renderDir: {
        type: 'string',
        required: true,
        description: '包含 page-*.png 的目录。',
      },
      columns: { type: 'integer', description: '每行页数，默认 2。' },
      rows: { type: 'integer', description: '每列页数，默认 2。' },
      pageWidth: { type: 'integer', description: '每页缩略图宽度（像素），默认 700。' },
    },
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          sheets: { type: 'array', required: true, items: { type: 'string' } },
          count: { type: 'integer', required: true },
          message: { type: 'string', required: true },
        },
      },
      render: (_args, value) => [{ type: 'text', text: value.message }],
    },
    async execute(args, exec) {
      const cwd = await resolveCwd(ctx, exec)
      const renderDir = resolveInput(args.renderDir, cwd)
      await requireDirectory(renderDir, '渲染图片目录')
      const columns = positiveInteger(args.columns, 'columns', 2)
      const rows = positiveInteger(args.rows, 'rows', 2)
      const pageWidth = positiveInteger(args.pageWidth, 'pageWidth', 700)

      const script = join(config.toolCenterRoot, ...SCRIPT)
      const argv = [script, renderDir, '--columns', String(columns), '--rows', String(rows), '--page-width', String(pageWidth)]
      const result = await runProcess(config.python, argv, {
        cwd,
        signal: exec.signal,
        timeoutMs: Math.min(config.timeoutMs, 120_000),
      })
      if (result.code !== 0) throw processFailure('contact sheet', result)

      const outputDir = join(renderDir, 'contact_sheets')
      const entries = await readdir(outputDir).catch(() => [])
      const sheets = entries
        .filter((name) => name.toLowerCase().endsWith('.png'))
        .sort()
        .map((name) => join(outputDir, name))
      return {
        sheets,
        count: sheets.length,
        message:
          sheets.length === 0
            ? `脚本执行成功但没有在 ${outputDir} 找到联系表 PNG`
            : `已生成 ${sheets.length} 张联系表：\n${sheets.join('\n')}`,
      }
    },
  }
}
