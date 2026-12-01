import os from 'node:os'
import path from 'node:path'
import { Project } from './store.js'
import { isDir, nowIso, readJson, slug, writeJson } from './util.js'

const EMPTY = { version: 1, active: null, products: {} }

/** Registry file: `AIP_DEBUG_REGISTRY`, else `~/.aip-debug/registry.json`. */
export function registryPath(env = process.env) {
  if (env.AIP_DEBUG_REGISTRY) return path.resolve(env.AIP_DEBUG_REGISTRY)
  return path.join(os.homedir(), '.aip-debug', 'registry.json')
}

export function loadRegistry(file = registryPath()) {
  const data = readJson(file, null)
  if (!data || typeof data !== 'object') return { ...EMPTY, products: {} }
  return {
    version: 1,
    active: data.active || null,
    products: { ...(data.products || {}) },
  }
}

export function saveRegistry(data, file = registryPath()) {
  writeJson(file, { version: 1, active: data.active || null, products: data.products || {} })
  return data
}

/**
 * The product registry: a small set of local AI products, each with its own
 * debug project. Switching products switches targets, cases, prompts and runs.
 */
export class Bench {
  constructor({ file = registryPath(), cwd } = {}) {
    this.file = file
    this.cwd = cwd || process.cwd()
    this.data = loadRegistry(this.file)
  }

  reload() {
    this.data = loadRegistry(this.file)
    return this
  }

  get filePath() {
    return this.file
  }

  products() {
    return Object.values(this.data.products)
      .map((product) => ({ ...product, active: product.id === this.activeId() }))
      .sort((a, b) => String(a.name || a.id).localeCompare(String(b.name || b.id), 'zh-Hans-CN'))
  }

  activeId() {
    if (this.data.active && this.data.products[this.data.active]) return this.data.active
    return Object.keys(this.data.products)[0] || null
  }

  get(id) {
    const product = this.data.products[id]
    if (!product) throw new Error(`没有名为 ${id} 的产品（可用：${Object.keys(this.data.products).join(', ') || '无'}）`)
    return product
  }

  add({ id, name, dir, note, activate = true }) {
    if (!dir) throw new Error('产品需要 dir')
    const abs = path.resolve(dir)
    if (!isDir(abs)) throw new Error(`产品目录不存在：${abs}`)
    const productId = id ? slug(id) : slug(name || path.basename(abs))
    this.data.products[productId] = {
      id: productId,
      name: name || path.basename(abs),
      dir: abs,
      note: note || '',
      addedAt: this.data.products[productId]?.addedAt || nowIso(),
    }
    if (activate || !this.data.active) this.data.active = productId
    saveRegistry(this.data, this.file)
    return this.data.products[productId]
  }

  remove(id) {
    this.get(id)
    delete this.data.products[id]
    if (this.data.active === id) this.data.active = Object.keys(this.data.products)[0] || null
    saveRegistry(this.data, this.file)
    return { removed: id }
  }

  activate(id) {
    this.get(id)
    this.data.active = id
    saveRegistry(this.data, this.file)
    return id
  }

  /** Directory holding every product's debug data (kept out of the code repos). */
  get productsDir() {
    return path.join(path.dirname(this.file), 'products')
  }

  /** Where one product's debug project lives. */
  dataDirFor(product) {
    if (product.dataDir) return path.resolve(product.dir, product.dataDir)
    return path.join(this.productsDir, product.id)
  }

  /**
   * Open the debug project for a product (or the fallback working directory
   * when no product is registered yet).
   */
  project(id) {
    const productId = id || this.activeId()
    if (productId) {
      const product = this.get(productId)
      return Project.open({ projectDir: this.dataDirFor(product), workDir: product.dir })
    }
    return Project.open({ projectDir: this.cwd })
  }

  /** The product whose project is being used, or null for the fallback project. */
  productOf(project) {
    const root = path.resolve(project.root)
    for (const product of Object.values(this.data.products)) {
      const expected = path.join(this.dataDirFor(product), '.aip-debug')
      if (path.resolve(expected) === root) return product
    }
    return null
  }
}

export { Project }
