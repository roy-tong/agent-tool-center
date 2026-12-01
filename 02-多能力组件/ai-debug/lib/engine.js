/**
 * Public programmatic facade, shared by the DSH plugin, the CLI and tests.
 * Everything here is dependency-free and safe to use outside DSH.
 */
export { callTarget, describeTarget, targetFingerprint, TargetError } from './adapters.js'
export { compareRuns, similarity } from './compare.js'
export { startConsole, DEFAULT_PORT } from './console.js'
export { runSingle, runSuite, summarize } from './runner.js'
export { Project, resolveRoot } from './store.js'
