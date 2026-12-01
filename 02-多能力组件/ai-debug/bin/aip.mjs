#!/usr/bin/env node
/**
 * Command line entry for the AI product debug bench. The DSH plugin exposes
 * the same engine as tools; this CLI keeps the bench usable outside DSH and
 * makes scripted regression runs easy.
 */
import fs from 'node:fs'
import path from 'node:path'
import { compareRuns } from '../lib/compare.js'
import { startConsole } from '../lib/console.js'
import { formatCases, formatCompare, formatRun, formatStatus, formatSuite } from '../lib/format.js'
import { Bench } from '../lib/registry.js'
import { runSingle, runSuite } from '../lib/runner.js'
import { Project } from '../lib/store.js'

const argv = process.argv.slice(2)
const command = argv[0] || 'help'

function parseFlags(args) {
  const flags = {}
  const rest = []
  for (let i = 0; i < args.length; i += 1) {
    const item = args[i]
    if (item.startsWith('--')) {
      const key = item.slice(2)
      if (key === 'full' || key === 'json' || key === 'help') {
        flags[key] = true
      } else {
        flags[key] = args[i + 1]
        i += 1
      }
    } else {
      rest.push(item)
    }
  }
  return { flags, rest }
}

function project(flags) {
  if (flags.dir) return Project.open({ projectDir: flags.dir })
  const bench = new Bench({ cwd: process.cwd() })
  if (flags.product) return bench.project(flags.product)
  if (bench.activeId()) return bench.project()
  return Project.open({ projectDir: process.cwd() })
}

function print(value, asJson) {
  if (asJson) console.log(JSON.stringify(value, null, 2))
  else console.log(value)
}

const help = `AI 产品调试台

用法：
  aip product list|add|remove|use  管理被调试的产品（askovo / growovo / verovo …）
  aip status                      查看项目状态与最近运行
  aip run "<输入>"                发一条输入并记录（--save 名称 可存为用例）
  aip suite                       跑全部用例（--tag 标签 / --case id 过滤）
  aip compare                     对比最近两轮（--base id --head id）
  aip case list|add|remove        管理用例
  aip target list|add|remove|activate|test   管理调试目标
  aip prompt show|set <文件|->    查看/保存系统提示词
  aip serve [--port 4319]         打开网页调试台
  aip init                        初始化 .aip-debug/

通用参数：--product <产品id>  --dir <项目目录>  --json
`

async function main() {
  const { flags, rest } = parseFlags(argv.slice(1))
  switch (command) {
    case 'product': {
      const bench = new Bench({ cwd: process.cwd() })
      const action = rest[0] || 'list'
      if (action === 'list') {
        const products = bench.products()
        if (!products.length) return print('还没有注册产品。用 aip product add --id askovo --name Askovo --dir <目录>')
        return print(
          flags.json
            ? products
            : products.map((p) => `${p.active ? '*' : ' '} ${p.id}\t${p.name}\t${p.dir}`).join('\n'),
        )
      }
      if (action === 'add') {
        if (!flags.dir) throw new Error('用法：aip product add --id askovo --name Askovo --dir <产品目录> [--note 说明]')
        const product = bench.add({ id: flags.id, name: flags.name, dir: flags.dir, note: flags.note, activate: true })
        return print(`已注册产品 ${product.id}（${product.name}）→ ${product.dir}`)
      }
      if (action === 'remove') {
        if (!flags.id) throw new Error('用法：aip product remove --id askovo')
        bench.remove(flags.id)
        return print(`已移除产品 ${flags.id}`)
      }
      if (action === 'use' || action === 'activate') {
        if (!flags.id) throw new Error('用法：aip product use --id askovo')
        bench.activate(flags.id)
        return print(`当前产品：${flags.id}`)
      }
      throw new Error(`未知 product 操作：${action}`)
    }
    case 'init': {
      const p = project(flags)
      print(`已初始化：${p.root}`)
      return
    }
    case 'status': {
      const p = project(flags)
      print(formatStatus(p), flags.json)
      return
    }
    case 'run': {
      const input = rest.join(' ') || flags.input
      if (!input) throw new Error('用法：aip run "<输入>"')
      const p = project(flags)
      const run = await runSingle(p, { input, targetId: flags.target, saveAs: flags.save, systemPrompt: flags.system })
      print(flags.json ? run : formatRun(run))
      return
    }
    case 'suite': {
      const p = project(flags)
      const run = await runSuite(p, {
        caseIds: flags.case ? [flags.case] : undefined,
        tags: flags.tag ? [flags.tag] : undefined,
        targetId: flags.target,
        systemPrompt: flags.system,
      })
      const previous = p.listRuns(20).map((s) => p.readRun(s.id)).find((r) => r && r.mode === 'suite' && r.id !== run.id)
      print(flags.json ? run : formatSuite(run))
      if (previous) console.log(`\n### 较上一轮（${previous.id}）\n\n${formatCompare(compareRuns(previous, run), { limit: 12 })}`)
      return
    }
    case 'compare': {
      const p = project(flags)
      const runs = p.listRuns(50)
      const head = p.readRun(flags.head || runs[0]?.id)
      const base = p.readRun(flags.base || runs[1]?.id)
      if (!base || !head) throw new Error('至少需要两次运行记录')
      print(flags.json ? compareRuns(base, head) : formatCompare(compareRuns(base, head), { full: Boolean(flags.full) }))
      return
    }
    case 'case': {
      const p = project(flags)
      const action = rest[0] || 'list'
      if (action === 'list') return print(flags.json ? p.cases() : formatCases(p))
      if (action === 'add') {
        const input = flags.input || rest.slice(1).join(' ')
        if (!input) throw new Error('用法：aip case add "<输入>" --name 名称 --tags a,b')
        const record = p.upsertCase({
          id: flags.id,
          name: flags.name,
          input,
          tags: flags.tags ? String(flags.tags).split(',').map((s) => s.trim()).filter(Boolean) : [],
          expect: flags.expect,
        })
        return print(`已保存用例 ${record.id}（${record.name}）`)
      }
      if (action === 'remove') {
        if (!flags.id) throw new Error('用法：aip case remove --id case-id')
        p.removeCase(flags.id)
        return print(`已删除用例 ${flags.id}`)
      }
      throw new Error(`未知 case 操作：${action}`)
    }
    case 'target': {
      const p = project(flags)
      const action = rest[0] || 'list'
      if (action === 'list') {
        return print(
          flags.json
            ? p.targets()
            : p.targets().map((t) => `${t.active ? '*' : ' '} ${t.id}\t${t.type}\t${t.label || ''}`).join('\n'),
        )
      }
      if (action === 'add') {
        if (!flags.id) throw new Error('用法：aip target add --id local --json-file target.json')
        const spec = flags['json-file'] ? JSON.parse(fs.readFileSync(flags['json-file'], 'utf8')) : flags.json ? JSON.parse(flags.json) : null
        if (!spec) throw new Error('需要 --json-file 提供目标配置')
        p.putTarget(flags.id, spec, true)
        return print(`已添加目标 ${flags.id}`)
      }
      if (action === 'remove') {
        if (!flags.id) throw new Error('用法：aip target remove --id local')
        p.removeTarget(flags.id)
        return print(`已删除目标 ${flags.id}`)
      }
      if (action === 'activate') {
        if (!flags.id) throw new Error('用法：aip target activate --id local')
        const config = p.config()
        p.target(flags.id)
        p.saveConfig({ ...config, activeTarget: flags.id })
        return print(`当前目标：${flags.id}`)
      }
      if (action === 'test') {
        const run = await runSingle(p, { input: flags.input || '你好，请用一句话介绍你自己', targetId: flags.id })
        return print(formatRun(run))
      }
      throw new Error(`未知 target 操作：${action}`)
    }
    case 'prompt': {
      const p = project(flags)
      const action = rest[0] || 'show'
      if (action === 'show') return print(p.readPrompt() || '(未设置)')
      if (action === 'set') {
        const source = rest[1]
        if (!source) throw new Error('用法：aip prompt set <文件|->')
        const text = source === '-' ? fs.readFileSync(0, 'utf8') : fs.readFileSync(path.resolve(source), 'utf8')
        const info = p.savePrompt(text)
        return print(`已保存提示词（${info.hash}，${info.text.length} 字）`)
      }
      throw new Error(`未知 prompt 操作：${action}`)
    }
    case 'serve': {
      const p = project(flags)
      const handle = await startConsole(p, { port: flags.port ? Number(flags.port) : undefined })
      print(`调试台：${handle.url}\n项目：${p.projectDir}`)
      return
    }
    case 'help':
    case '--help':
    case '-h':
      return print(help)
    default:
      throw new Error(`未知命令：${command}\n\n${help}`)
  }
}

main().catch((error) => {
  console.error(`错误：${error.message}`)
  process.exitCode = 1
})
