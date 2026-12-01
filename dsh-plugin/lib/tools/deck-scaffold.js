/** deck 脚手架：从 template/ 初始化一个 Vite + React + TS 的 HTML deck 工程。 */

import { readdir } from 'node:fs/promises'
import { join } from 'node:path'
import { processFailure, runProcess } from '../process.js'
import { resolveCwd, resolveInput } from '../tool-utils.js'

const SCRIPT = ['01-单环节能力', 'deck-scaffold', 'create-deck.sh']
const PROJECT_ID = /^[a-z0-9][a-z0-9-]*$/

/**
 * @param {{ get?: (name: string) => unknown }} ctx
 * @param {import('../config.js').ToolCenterConfig} config
 */
export function createDeckScaffoldTool(ctx, config) {
  return {
    name: 'tc_deck_scaffold',
    description:
      '用 deck-scaffold 模板初始化一个新的 HTML deck 工程（Vite + React + TypeScript），自动注入 projectId、dataVersion、随机 dev 端口和标题。目标目录必须为空；不要复制旧 deck 工程。初始化后还需在该目录手动执行 pnpm install 与 pnpm run dev（本工具不安装依赖、不启动服务）。',
    parameters: {
      targetDir: { type: 'string', required: true, description: '新工程目录；必须为空或不存在。' },
      projectId: {
        type: 'string',
        required: true,
        description: '项目身份，只允许小写字母、数字与连字符（如 my-deck-20260921）。',
      },
      title: { type: 'string', description: 'deck 标题，写入 <title>；默认与 projectId 相同。' },
    },
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          target: { type: 'string', required: true },
          entries: { type: 'array', required: true, items: { type: 'string' } },
          message: { type: 'string', required: true },
        },
      },
      render: (_args, value) => [{ type: 'text', text: value.message }],
    },
    async execute(args, exec) {
      if (!PROJECT_ID.test(args.projectId)) {
        throw new Error('projectId 只允许小写字母、数字与连字符，且以字母或数字开头')
      }
      const cwd = await resolveCwd(ctx, exec)
      const target = resolveInput(args.targetDir, cwd)
      const script = join(config.toolCenterRoot, ...SCRIPT)

      const argv = [script, target, args.projectId]
      if (args.title !== undefined) argv.push(args.title)

      const result = await runProcess(config.bash, argv, {
        cwd,
        signal: exec.signal,
        timeoutMs: Math.min(config.timeoutMs, 120_000),
      })
      if (result.code !== 0) throw processFailure('deck 脚手架', result)

      const entries = await readdir(target).catch(() => [])
      const message = [
        `已初始化 deck 工程：${target}`,
        `projectId=${args.projectId}`,
        '',
        '下一步：',
        `  cd "${target}"`,
        '  pnpm install',
        '  pnpm run dev',
      ].join('\n')
      return { target, entries: [...entries].sort(), message }
    },
  }
}
