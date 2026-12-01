/** report-html：把项目里的 Markdown 合成一个自包含 HTML 交付件。 */

import { stat } from 'node:fs/promises'
import { join } from 'node:path'
import { processFailure, runProcess } from '../process.js'
import { requireFile, resolveCwd, resolveInput, truncate } from '../tool-utils.js'

const SCRIPT = ['01-单环节能力', 'report-html', 'build_report_html.py']

/**
 * @param {{ get?: (name: string) => unknown }} ctx
 * @param {import('../config.js').ToolCenterConfig} config
 */
export function createReportHtmlTool(ctx, config) {
  return {
    name: 'tc_report_html',
    description:
      '把一份或多份 Markdown（或一个 JSON 清单）合并成单个自包含 HTML 报告：左侧文档树 + 全文搜索，样式与脚本全部内嵌，无外部依赖。这是工作区「一个项目一个 HTML」约定的标准生成器。适合项目总览、研究终稿、多文档合并交付；生成后可用 tc_deck_audit 的同族工具检查，但 HTML 本身不需要构建。相对路径按会话工作目录解析。',
    parameters: {
      inputs: {
        type: 'array',
        description: 'Markdown 文件或目录路径，可重复；目录会递归收集 *.md。与 manifest 二选一。',
        items: { type: 'string' },
      },
      manifest: {
        type: 'string',
        description: 'JSON 清单路径（清单里定义分组、标题、顺序与主题）。与 inputs 二选一。',
      },
      output: {
        type: 'string',
        required: true,
        description: '输出 HTML 路径。',
      },
      title: { type: 'string', description: '页面主标题。' },
      subtitle: { type: 'string', description: '侧栏品牌区副标题，可包含换行。' },
      split: {
        type: 'boolean',
        description: '按 Markdown 一级标题把单份文件切成多个树节点；适合一份终稿。',
      },
      coverLabel: { type: 'string', description: '--split 时首个一级标题之前的内容节点名，默认「封面」。' },
      root: { type: 'string', description: '相对路径的基准目录（默认会话工作目录）。' },
      theme: {
        type: 'array',
        description: '主题变量，形如 "accent=#0f5ea8"；可传多条。',
        items: { type: 'string' },
      },
    },
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          path: { type: 'string', required: true },
          bytes: { type: 'integer', required: true },
          message: { type: 'string', required: true },
        },
      },
      render: (_args, value) => [{ type: 'text', text: value.message }],
    },
    async execute(args, exec) {
      const cwd = await resolveCwd(ctx, exec)
      const inputs = (args.inputs ?? []).map((entry) => resolveInput(entry, cwd))
      const manifest = args.manifest === undefined ? undefined : resolveInput(args.manifest, cwd)
      if (inputs.length === 0 && manifest === undefined) {
        throw new Error('请提供 inputs（Markdown 文件/目录）或 manifest（JSON 清单）之一')
      }
      const output = resolveInput(args.output, cwd)
      const script = join(config.toolCenterRoot, ...SCRIPT)
      await requireFile(script, 'report-html 脚本')

      const argv = []
      for (const input of inputs) argv.push('-i', input)
      if (manifest !== undefined) argv.push('-m', manifest)
      argv.push('-o', output)
      if (args.title !== undefined) argv.push('--title', args.title)
      if (args.subtitle !== undefined) argv.push('--subtitle', args.subtitle)
      if (args.split === true) argv.push('--split')
      if (args.coverLabel !== undefined) argv.push('--cover-label', args.coverLabel)
      if (args.root !== undefined) argv.push('--root', resolveInput(args.root, cwd))
      for (const theme of args.theme ?? []) argv.push('--theme', theme)

      const result = await runProcess(config.python, [script, ...argv], {
        cwd,
        signal: exec.signal,
        timeoutMs: config.timeoutMs,
      })
      if (result.code !== 0) throw processFailure('report-html', result)

      const info = await stat(output).catch(() => undefined)
      if (info === undefined || !info.isFile()) {
        throw new Error(`report-html 退出成功但没有生成 ${output}，脚本输出：\n${truncate(result.stdout, 2_000)}`)
      }
      const size = info.size
      return {
        path: output,
        bytes: size,
        message: `已生成 HTML：${output}（${Math.max(1, Math.round(size / 1024))} KB）`,
      }
    },
  }
}
