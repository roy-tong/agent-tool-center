/** Character-bigram Jaccard similarity; works for CJK and Latin text. */
export function similarity(a, b) {
  const left = String(a || '').slice(0, 4000)
  const right = String(b || '').slice(0, 4000)
  if (!left && !right) return 1
  if (!left || !right) return 0
  if (left === right) return 1
  const grams = (text) => {
    const set = new Set()
    for (let i = 0; i < text.length - 1; i += 1) set.add(text.slice(i, i + 2))
    return set
  }
  const A = grams(left)
  const B = grams(right)
  let shared = 0
  for (const gram of A) if (B.has(gram)) shared += 1
  const union = A.size + B.size - shared
  return union === 0 ? 1 : shared / union
}

function keyOf(entry, index) {
  return entry.caseId || entry.name || `#${index}`
}

function normalize(entry) {
  return {
    ok: Boolean(entry?.ok),
    output: String(entry?.output || '').trim(),
    ms: entry?.ms || 0,
    verdict: entry?.verdict || null,
    note: entry?.note || '',
    error: entry?.error || null,
  }
}

/**
 * Compare two runs case by case.
 * @returns summary + rows describing every case present in either run.
 */
export function compareRuns(base, head) {
  const baseMap = new Map()
  ;(base?.cases || []).forEach((entry, index) => baseMap.set(keyOf(entry, index), { entry, index }))
  const headMap = new Map()
  ;(head?.cases || []).forEach((entry, index) => headMap.set(keyOf(entry, index), { entry, index }))

  const keys = [...headMap.keys(), ...[...baseMap.keys()].filter((key) => !headMap.has(key))]
  const rows = keys.map((key) => {
    const baseEntry = baseMap.get(key)?.entry
    const headEntry = headMap.get(key)?.entry
    const b = baseEntry ? normalize(baseEntry) : null
    const h = headEntry ? normalize(headEntry) : null
    let status
    if (!b) status = 'added'
    else if (!h) status = 'removed'
    else if (!b.ok && h.ok) status = 'fixed'
    else if (b.ok && !h.ok) status = 'regressed'
    else if (!b.ok && !h.ok) status = 'still-failing'
    else status = b.output === h.output ? 'same' : 'changed'

    return {
      key,
      caseId: headEntry?.caseId ?? baseEntry?.caseId ?? null,
      name: headEntry?.name ?? baseEntry?.name ?? key,
      input: (headEntry || baseEntry)?.input || '',
      status,
      similarity: b && h && b.ok && h.ok ? Number(similarity(b.output, h.output).toFixed(3)) : null,
      lengthDelta: b && h ? h.output.length - b.output.length : null,
      msDelta: h && b ? h.ms - b.ms : null,
      base: b,
      head: h,
      // A case the person marked good before but that no longer passes or was
      // marked bad now is the strongest regression signal we can compute.
      verdictRegression: Boolean(b?.verdict === 'good' && h && h.verdict !== 'good'),
    }
  })

  const count = (status) => rows.filter((row) => row.status === status).length
  return {
    base: base ? { id: base.id, createdAt: base.createdAt, targetId: base.targetId, fingerprint: base.fingerprint, systemHash: base.systemHash } : null,
    head: head ? { id: head.id, createdAt: head.createdAt, targetId: head.targetId, fingerprint: head.fingerprint, systemHash: head.systemHash } : null,
    targetChanged: Boolean(base && head && base.fingerprint !== head.fingerprint),
    promptChanged: Boolean(base && head && base.systemHash !== head.systemHash),
    summary: {
      total: rows.length,
      same: count('same'),
      changed: count('changed'),
      fixed: count('fixed'),
      regressed: count('regressed'),
      stillFailing: count('still-failing'),
      added: count('added'),
      removed: count('removed'),
      verdictRegressions: rows.filter((row) => row.verdictRegression).length,
    },
    rows,
  }
}
