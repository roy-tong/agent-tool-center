/** deck 审计：pptx 几何检查（C1–C10）与 content 模块契约校验。 */

import { join } from 'node:path'
import { processFailure, runProcess } from '../process.js'
import { requireFile, resolveCwd, resolveInput, truncate } from '../tool-utils.js'

const SCRIPT = ['01-单环节能力', 'pptx-deck-toolkit', 'audit_deck.py']

/**
 * @param {{ get?: (name: string) => unknown }} ctx
 * @param {import('../config.js').ToolCenterConfig} config
 */
export function createDeckAuditTool(ctx, config) {
  return {
    name: 'tc_deck_audit',
    description:
      '审计 python-pptx 直排 deck：对 .pptx 跑 C1–C10 几何检查（出画布、越边距、压页脚、文本溢出、跑出卡片、卡片重叠、文本重叠、底部间距、字号一致性），或对 content 模块跑内容契约校验（字段、重叠、【待填】占位）。pptx 和 content 二选一。退出码 1 表示发现问题而不是工具失败；结果里 status=issues 时请把 report 当作待修清单。',
    parameters: {
      pptx: { type: 'string', description: '待审计的 .pptx 路径。与 content 二选一。' },
      content: {
        type: 'string',
        description: '内容模块 .py 路径（--content 模式），与 pptx 二选一。',
      },
      strict: { type: 'boolean', description: '严格模式：WARN/INFO 也计入失败。' },
      allowBleed: { type: 'boolean', description: '把画布外出血降级为 WARN（封面大圆等刻意出血）。' },
      margin: { type: 'number', description: '覆盖横向安全边距（英寸）。' },
      footerY: { type: 'number', description: '覆盖页脚带上沿（英寸）。' },
      json: { type: 'string', description: '把问题清单同时写一份 JSON 到这里。' },
    },
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          status: { type: 'string', enum: ['pass', 'issues'], required: true },
          exitCode: { type: 'integer', required: true },
          report: { type: 'string', required: true },
          issuesFile: { type: 'string' },
        },
      },
      render: (_args, value) => [
        {
          type: 'text',
          text: value.status === 'pass' ? `deck 审计通过。\n${value.report}` : `deck 审计发现问题：\n${value.report}`,
        },
      ],
    },
    async execute(args, exec) {
      if ((args.pptx === undefined) === (args.content === undefined)) {
        throw new Error('请提供 pptx 或 content 之一（且只能一个）')
      }
      const cwd = await resolveCwd(ctx, exec)
      const script = join(config.toolCenterRoot, ...SCRIPT)
      await requireFile(script, 'deck 审计脚本')

      const argv = []
      if (args.pptx !== undefined) argv.push(resolveInput(args.pptx, cwd))
      else argv.push('--content', resolveInput(args.content, cwd))
      if (args.strict === true) argv.push('--strict')
      if (args.allowBleed === true) argv.push('--allow-bleed')
      if (args.margin !== undefined) argv.push('--margin', String(args.margin))
      if (args.footerY !== undefined) argv.push('--footer-y', String(args.footerY))
      const issuesFile = args.json === undefined ? undefined : resolveInput(args.json, cwd)
      if (issuesFile !== undefined) argv.push('--json', issuesFile)

      const result = await runProcess(config.python, [script, ...argv], {
        cwd,
        signal: exec.signal,
        timeoutMs: config.timeoutMs,
      })
      if (result.code !== 0 && result.code !== 1) throw processFailure('deck 审计', result)

      const report = truncate((result.stdout || result.stderr).trim(), 12_000)
      return {
        status: result.code === 0 ? 'pass' : 'issues',
        exitCode: result.code ?? 0,
        report: report.length === 0 ? '（脚本没有输出）' : report,
        ...(issuesFile === undefined ? {} : { issuesFile }),
      }
    },
  }
}
