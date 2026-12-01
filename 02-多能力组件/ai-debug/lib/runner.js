import { callTarget, describeTarget, targetFingerprint } from './adapters.js'
import { sha } from './util.js'

/**
 * Resolve the system prompt for one run: explicit override wins, then the
 * project prompt file.
 */
export function resolveSystemPrompt(project, override) {
  if (typeof override === 'string' && override.length > 0) {
    return { text: override, hash: sha(override), source: 'override' }
  }
  const info = project.promptInfo()
  return { text: info.text, hash: info.hash, source: info.exists ? 'file' : 'none' }
}

async function invoke(project, target, system, entry, signal) {
  const started = Date.now()
  try {
    const result = await callTarget(target, entry.input, {
      system,
      timeoutMs: target.timeoutMs,
      projectDir: project.projectDir,
      signal,
    })
    return {
      ...entry,
      output: result.output,
      ok: true,
      ms: result.ms,
      usage: result.usage,
      meta: result.meta,
      error: null,
    }
  } catch (error) {
    return {
      ...entry,
      output: '',
      ok: false,
      ms: Date.now() - started,
      usage: null,
      meta: {},
      error: error?.message || String(error),
    }
  }
}

function baseRun(project, target, system, mode) {
  return {
    id: project.newRunId(),
    createdAt: new Date().toISOString(),
    mode,
    targetId: target.id,
    targetLabel: target.label || target.id,
    targetType: target.type,
    targetSummary: describeTarget(target),
    fingerprint: targetFingerprint(target),
    systemHash: system.hash,
    systemSource: system.source,
    systemPreview: system.text.slice(0, 400),
    cases: [],
  }
}

/**
 * Run a single input against a target.
 * @param {import('./store.js').Project} project
 */
export async function runSingle(project, options) {
  const {
    input,
    targetId,
    systemPrompt,
    saveAs,
    tags = [],
    signal,
  } = options
  if (!input || !String(input).trim()) throw new Error('input 不能为空')
  const target = project.target(targetId)
  const system = resolveSystemPrompt(project, systemPrompt)

  let caseId = null
  if (saveAs) {
    const record = project.upsertCase({ name: saveAs, input, tags })
    caseId = record.id
  }

  const run = baseRun(project, target, system, 'single')
  const entry = await invoke(project, target, system.text, { caseId, name: saveAs || '临时输入', input }, signal)
  run.cases.push(entry)
  run.summary = summarize(run)
  project.saveRun(run)
  return run
}

/**
 * Run saved cases (all, or a filtered subset) against a target.
 */
export async function runSuite(project, options = {}) {
  const { caseIds, tags, targetId, systemPrompt, signal, onProgress } = options
  let cases = project.cases()
  if (Array.isArray(caseIds) && caseIds.length > 0) {
    const wanted = new Set(caseIds)
    cases = cases.filter((c) => wanted.has(c.id))
  }
  if (Array.isArray(tags) && tags.length > 0) {
    const wanted = new Set(tags)
    cases = cases.filter((c) => (c.tags || []).some((t) => wanted.has(t)))
  }
  if (cases.length === 0) throw new Error('没有匹配的用例；先用 aip_case 添加，或在控制台把输入存为用例')

  const target = project.target(targetId)
  const system = resolveSystemPrompt(project, systemPrompt)
  const run = baseRun(project, target, system, 'suite')

  for (const [index, testCase] of cases.entries()) {
    if (signal?.aborted) break
    onProgress?.({ index: index + 1, total: cases.length, case: testCase })
    const entry = await invoke(
      project,
      target,
      system.text,
      { caseId: testCase.id, name: testCase.name, input: testCase.input },
      signal,
    )
    run.cases.push(entry)
  }
  run.summary = summarize(run)
  project.saveRun(run)
  return run
}

export function summarize(run) {
  const cases = run.cases || []
  return {
    total: cases.length,
    ok: cases.filter((c) => c.ok).length,
    failed: cases.filter((c) => !c.ok).length,
    good: cases.filter((c) => c.verdict === 'good').length,
    bad: cases.filter((c) => c.verdict === 'bad').length,
    totalMs: cases.reduce((sum, c) => sum + (c.ms || 0), 0),
  }
}
