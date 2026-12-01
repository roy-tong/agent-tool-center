/**
 * Cordis entry for the tool-center bundle.
 *
 * Registers one bundled skill provider (the checkout's `skills/` directory) and
 * the local pipelines as typed DSH tools.
 */

import { BUNDLED_SKILL_RANK } from '@deepseek-ai/dsh-skill'
import { defineTool } from '@deepseek-ai/dsh-tools'
import { createToolCenter } from './plugin.js'

/** Stable loader identity. */
export const name = 'tool-center'

/** Services the plugin needs before it can mount. */
export const inject = ['tools', 'skills']

/** @param {any} ctx @param {Record<string, unknown>} [config] */
export function apply(ctx, config = {}) {
  createToolCenter({ defineTool, skillRank: BUNDLED_SKILL_RANK })(ctx, config)
}
