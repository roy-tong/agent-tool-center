/** Wiring shared by the Cordis entry and the test harness. */

import { resolveConfig } from './config.js'
import { createSkillProvider } from './skills.js'
import { createDeckAuditTool } from './tools/deck-audit.js'
import { createDeckScaffoldTool } from './tools/deck-scaffold.js'
import { createPageContactSheetsTool } from './tools/page-contact-sheets.js'
import { createReportHtmlTool } from './tools/report-html.js'

/** Tool id → factory. Ids match the `enabledTools` config values. */
export const TOOL_FACTORIES = {
  report_html: createReportHtmlTool,
  deck_audit: createDeckAuditTool,
  deck_scaffold: createDeckScaffoldTool,
  page_contact_sheets: createPageContactSheetsTool,
}

/**
 * Build the Cordis `apply` function.
 *
 * The DSH entry injects `defineTool` and the registry's bundled rank so this
 * module stays testable without the harness runtime.
 *
 * @param {{ defineTool: (definition: any) => any, skillRank: number }} deps
 */
export function createToolCenter({ defineTool, skillRank }) {
  return function apply(ctx, input = {}) {
    const config = resolveConfig(input)

    const provider = createSkillProvider({
      skillsRoot: config.skillsRoot,
      rank: skillRank,
      logger: ctx.logger,
    })
    ctx.skills.registerProvider(() => provider)

    const registered = []
    for (const id of config.enabledTools) {
      const factory = TOOL_FACTORIES[id]
      if (factory === undefined) {
        ctx.logger?.warn?.(`tool-center: 未知工具 "${id}"，已跳过。可用：${Object.keys(TOOL_FACTORIES).join(', ')}`)
        continue
      }
      ctx.tools.register(defineTool(factory(ctx, config)))
      registered.push(id)
    }

    ctx.logger?.info?.(
      `tool-center: 注册 ${registered.length} 个工具（${registered.join(', ')}），skill 根：${config.skillsRoot}`,
    )
  }
}
