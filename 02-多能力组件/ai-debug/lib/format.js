import path from 'node:path'
import { describeTarget } from './adapters.js'
import { formatTime, ms, truncate } from './util.js'

const PREVIEW = 2500

function fence(text, max = PREVIEW) {
  const body = String(text || '').trim()
  const clipped = body.length > max ? `${body.slice(0, max)}\n…（已截断，完整内容见运行记录）` : body
  return ['```text', clipped, '```'].join('\n')
}

export function formatStatus(project, consoleUrl, extra = {}) {
  const { product, bench } = extra
  const config = project.config()
  const cases = project.cases()
  const runs = project.listRuns(5)
  const prompt = project.promptInfo()
  const lines = []
  if (product) lines.push(`**当前产品**：${product.name}（${product.id}）· \`${product.dir}\``)
  lines.push(`**调试项目**：\`${project.projectDir}\``)
  if (path.normalize(project.root) !== path.normalize(path.join(project.projectDir, '.aip-debug'))) {
    lines.push(`**数据目录**：\`${project.root}\``)
  }
  lines.push(`**当前目标**：${config.activeTarget} · ${describeTarget(project.target(config.activeTarget))}`)
  lines.push(`**系统提示词**：${prompt.exists ? `已启用（${prompt.hash}，${prompt.text.length} 字）` : '未设置（可选，写入 .aip-debug/prompts/system.md）'}`)
  lines.push(`**用例**：${cases.length} 个${cases.length ? `（${cases.slice(0, 6).map((c) => c.id).join(', ')}${cases.length > 6 ? '…' : ''}）` : ''}`)
  if (runs.length) {
    lines.push('', '**最近运行**：')
    for (const run of runs) {
      lines.push(`- \`${run.id}\` · ${run.targetLabel} · ${run.ok}/${run.count} 通过 · ${formatTime(run.createdAt)}`)
    }
  } else {
    lines.push('', '还没有运行记录。用 `aip_run` 发一条输入，或先 `aip_status` 看配置。')
  }
  if (config.targets.mock && Object.keys(config.targets).length === 1) {
    lines.push('', '> 现在只有 mock 回声目标。用 `aip_target` 接真实产品：openai / http / command 三种适配器任选。')
  }
  if (bench) {
    const products = bench.products()
    if (products.length) {
      const currentId = product?.id || products.find((p) => p.active)?.id
      lines.push('', `**已注册产品**：${products.map((p) => `${p.name}${p.id === currentId ? '（当前）' : ''}`).join(' / ')}`)
    }
  }
  if (consoleUrl) lines.push('', `**调试台**：${consoleUrl}`)
  return lines.join('\n')
}

export function formatRun(run) {
  const entry = run.cases?.[0]
  if (!entry) return `运行 \`${run.id}\` 没有结果`
  const head = [
    `**运行** \`${run.id}\` · ${run.targetLabel} · ${ms(entry.ms)}${entry.ok ? '' : ' · 失败'}`,
    `**输入**：${truncate(entry.input, 120)}`,
  ]
  if (!entry.ok) head.push('', `**错误**：${entry.error}`)
  if (entry.ok) {
    head.push('', '**输出**：', fence(entry.output))
    if (entry.usage) {
      const u = entry.usage
      head.push('', `tokens：in ${u.prompt_tokens ?? u.input_tokens ?? '-'} / out ${u.completion_tokens ?? u.output_tokens ?? '-'}`)
    }
  }
  head.push('', `记录：\`.aip-debug/runs/${run.id}.json\``)
  return head.join('\n')
}

export function formatSuite(run) {
  const lines = [
    `**套件运行** \`${run.id}\` · ${run.targetLabel} · ${run.summary.ok}/${run.summary.total} 通过`,
    '',
    '| 用例 | 状态 | 耗时 | 输出摘要 |',
    '| --- | --- | --- | --- |',
  ]
  for (const entry of run.cases) {
    const status = entry.ok ? (entry.verdict === 'good' ? '✅ 已认可' : entry.verdict === 'bad' ? '❌ 待改' : '· 通过') : '💥 失败'
    const summary = entry.ok ? truncate(entry.output.replace(/\s+/g, ' '), 60) : truncate(entry.error, 60)
    lines.push(`| ${entry.name} | ${status} | ${ms(entry.ms)} | ${summary.replace(/\|/g, '\\|')} |`)
  }
  lines.push('', `记录：\`.aip-debug/runs/${run.id}.json\``)
  return lines.join('\n')
}

export function formatCases(project) {
  const cases = project.cases()
  if (cases.length === 0) return '还没有用例。用 `aip_case` 添加，或在控制台里把输入存为用例。'
  const lines = ['| 用例 | 标签 | 输入 |', '| --- | --- | --- |']
  for (const item of cases) {
    lines.push(`| ${item.id} | ${(item.tags || []).join(', ')} | ${truncate(item.input.replace(/\s+/g, ' '), 50).replace(/\|/g, '\\|')} |`)
  }
  return lines.join('\n')
}

export function formatCompare(diff, { limit = 20, full = false } = {}) {
  const s = diff.summary
  const lines = []
  lines.push(
    `**对比** ${diff.base ? `\`${diff.base.id}\`` : '(空)'} → ${diff.head ? `\`${diff.head.id}\`` : '(空)'}`,
  )
  lines.push(
    `相同 ${s.same} · 变化 ${s.changed} · 修复 ${s.fixed} · 回归 ${s.regressed} · 仍失败 ${s.stillFailing} · 新增 ${s.added} · 移除 ${s.removed}`,
  )
  const flags = []
  if (diff.promptChanged) flags.push('系统提示词变了')
  if (diff.targetChanged) flags.push('目标配置变了')
  if (s.verdictRegressions) flags.push(`${s.verdictRegressions} 个曾被你认可的输出变差`)
  if (flags.length) lines.push(`⚠️ ${flags.join('；')}`)

  const interesting = diff.rows.filter((row) => row.status !== 'same' || row.verdictRegression)
  const shown = full ? interesting : interesting.slice(0, limit)
  if (shown.length) {
    lines.push('', '| 用例 | 变化 | 相似度 | 字数变化 | 输出（前/后） |', '| --- | --- | --- | --- | --- |')
    for (const row of shown) {
      const before = !row.base
        ? '（无）'
        : row.base.ok
          ? truncate(row.base.output.replace(/\s+/g, ' '), 40)
          : `(失败) ${truncate(row.base.error || '', 30)}`
      const after = !row.head
        ? '（无）'
        : row.head.ok
          ? truncate(row.head.output.replace(/\s+/g, ' '), 40)
          : `(失败) ${truncate(row.head.error || '', 30)}`
      const sim = row.similarity === null ? '-' : row.similarity.toFixed(2)
      const delta = row.lengthDelta === null ? '-' : `${row.lengthDelta > 0 ? '+' : ''}${row.lengthDelta}`
      lines.push(`| ${row.name} | ${row.status} | ${sim} | ${delta} | ${before} → ${after} |`)
    }
    if (shown.length < interesting.length) {
      lines.push('', `其余 ${interesting.length - shown.length} 条未展开（用 full=true 查看全部）`)
    }
  } else {
    lines.push('', '所有用例输出与基准一致。')
  }
  return lines.join('\n')
}

/**
 * Review digest for one run: everything the agent needs to reason about "what
 * is wrong and what should change", without dumping every passing output.
 */
export function formatReview(project, run) {
  const cases = run.cases || []
  const flagged = cases.filter((c) => !c.ok || c.verdict === 'bad')
  const good = cases.filter((c) => c.verdict === 'good')
  const lines = [
    `**评审素材** 运行 \`${run.id}\` · ${run.targetLabel} · ${cases.length} 条（失败 ${cases.filter((c) => !c.ok).length} · 标为要改 ${cases.filter((c) => c.verdict === 'bad').length} · 已认可 ${good.length}）`,
    `目标指纹 ${run.fingerprint} · 提示词 ${run.systemHash || '(无)'} · ${formatTime(run.createdAt)}`,
  ]
  if (run.systemPreview) {
    lines.push('', '系统提示词（前 400 字）：', '```text', run.systemPreview, '```')
  }
  if (flagged.length === 0) {
    lines.push('', '没有失败或标为「要改」的条目。')
  } else {
    for (const entry of flagged) {
      lines.push('', `---`, `**${entry.name}**${entry.verdict === 'bad' ? ' · 👎 要改' : ''}${entry.ok ? '' : ' · 失败'}`)
      lines.push('', '输入：', '```text', entry.input, '```')
      if (entry.ok) lines.push('', '输出：', fence(entry.output, 1800))
      else lines.push('', `错误：${entry.error}`)
      if (entry.note) lines.push('', `你的备注：${entry.note}`)
    }
  }
  const passed = cases.filter((c) => c.ok && c.verdict !== 'bad')
  if (passed.length) {
    lines.push('', '其余通过条目：' + passed.map((c) => c.name).join('、'))
  }
  return lines.join('\n')
}
