#!/usr/bin/env ruby
# frozen_string_literal: true

# 工作区文件快照与增量对比工具。
# 零外部依赖，仅使用 Ruby 标准库。

require "json"
require "digest"
require "fileutils"
require "optparse"
require "tmpdir"

FORMAT_VERSION = 1
TOOL_VERSION = "1.0.0"

TOOL_DIR = File.expand_path(__dir__)
# snapshot.rb 位于 <工作区>/05-工具中心/01-单环节能力/file-snapshot/
DEFAULT_ROOT = File.expand_path("../../..", TOOL_DIR)
SNAPSHOT_DIR = File.join(TOOL_DIR, "snapshots")
DIFF_DIR = File.join(TOOL_DIR, "diffs")

EXCLUDED_DIR_NAMES = %w[
  .git
  node_modules
  .venv
  venv
  __pycache__
  .pytest_cache
  .mypy_cache
  .ruff_cache
  .ipynb_checkpoints
  .tox
  .nox
  __MACOSX
  .next
  .nuxt
  .turbo
  .parcel-cache
  .cache
  DerivedData
].freeze

EXCLUDED_FILE_NAMES = %w[.DS_Store Thumbs.db desktop.ini].freeze
EXCLUDED_FILE_SUFFIXES = %w[.pyc .pyo .swp].freeze

USAGE = <<~TEXT
  工作区文件快照与增量对比

  用法：
    ruby snapshot.rb snapshot [选项]
        为当前工作区生成一份 SHA-256 快照。

    ruby snapshot.rb compare <基准快照.jsonl> [选项]
        重新扫描当前工作区，生成新快照并与基准快照对比，
        输出新增 / 修改 / 移动 / 删除清单。

  常用选项：
    --root DIR              工作区根目录（默认 #{DEFAULT_ROOT}）
    --all                   不排除 .git、node_modules、缓存等默认忽略项
    --exclude-prefix REL    额外排除某个相对路径前缀，可重复
    --quiet                 不输出进度

  snapshot 专用：
    --out FILE              快照输出路径（默认 snapshots/<时间戳>.jsonl）

  compare 专用：
    --out-dir DIR           对比报告输出目录（默认 diffs/diff-<时间戳>/）
    --no-save               不保留本次生成的新快照

  示例：
    ruby snapshot.rb snapshot
    ruby snapshot.rb compare snapshots/2026-12-08-093000.jsonl

  说明：
    - 快照记录相对路径、类型、大小、mtime、权限位和 SHA-256；
      符号链接记录指向目标，不跟随进入。
    - 默认排除 .git、node_modules、.venv、__pycache__、.DS_Store 等
      可重建或纯噪声内容；需要全量时加 --all。
    - 对比以文件内容为准：只有 mtime 变化、内容未变的文件
      会单独列为“仅时间变化”，不会进入待复制清单。
TEXT

# ---------- 通用工具 ----------

def normalize_rel(path)
  path = path.sub(%r{\A\./}, "")
  path = path.sub(%r{/+\z}, "")
  path
end

def relative_to_root(root, path)
  expanded = File.expand_path(path)
  return nil unless expanded == root || expanded.start_with?("#{root}/")
  return "" if expanded == root

  expanded[(root.length + 1)..-1]
end

def self_exclude_prefixes(root, out_path: nil, out_dir: nil)
  prefixes = []
  [SNAPSHOT_DIR, DIFF_DIR].each do |dir|
    rel = relative_to_root(root, dir)
    prefixes << rel unless rel.nil? || rel.empty?
  end
  if out_path
    rel = relative_to_root(root, File.dirname(out_path))
    prefixes << rel unless rel.nil? || rel.empty?
  end
  if out_dir
    rel = relative_to_root(root, out_dir)
    prefixes << rel unless rel.nil? || rel.empty?
  end
  prefixes.uniq
end

def excluded_by_prefix?(rel_path, prefixes)
  prefixes.any? do |prefix|
    !prefix.empty? && (rel_path == prefix || rel_path.start_with?("#{prefix}/"))
  end
end

def unique_file(path)
  return path unless File.exist?(path)

  ext = File.extname(path)
  base = path[0...-ext.length]
  i = 2
  loop do
    candidate = "#{base}-#{i}#{ext}"
    return candidate unless File.exist?(candidate)

    i += 1
  end
end

def unique_dir(path)
  return path unless File.exist?(path)

  i = 2
  loop do
    candidate = "#{path}-#{i}"
    return candidate unless File.exist?(candidate)

    i += 1
  end
end

def format_bytes(bytes)
  return "0 B" if bytes.nil? || bytes.zero?

  units = %w[B KB MB GB TB PB]
  value = bytes.to_f
  index = 0
  while value >= 1024 && index < units.size - 1
    value /= 1024
    index += 1
  end
  format("%.2f %s", value, units[index])
end

def timestamp
  Time.now.strftime("%Y-%m-%d-%H%M%S")
end

def same_content?(old_rec, new_rec)
  return false unless old_rec["type"] == new_rec["type"]
  return false unless old_rec["mode"].to_i == new_rec["mode"].to_i

  case old_rec["type"]
  when "file"
    !old_rec["sha256"].nil? && old_rec["sha256"] == new_rec["sha256"]
  when "link"
    old_rec["target"] == new_rec["target"]
  else
    true
  end
end

# ---------- 扫描 ----------

def excluded_file_name?(name)
  EXCLUDED_FILE_NAMES.include?(name) ||
    EXCLUDED_FILE_SUFFIXES.any? { |suffix| name.end_with?(suffix) }
end

def scan_dir(dir, root, opts, self_prefixes, entries, skipped, walk_errors)
  names = begin
    Dir.entries(dir) - [".", ".."]
  rescue SystemCallError => e
    walk_errors << [relative_to_root(root, dir) || dir, "#{e.class}: #{e.message}"]
    return
  end

  names.each do |name|
    path = File.join(dir, name)
    rel = path[(root.length + 1)..-1]
    stat = begin
      File.lstat(path)
    rescue SystemCallError => e
      walk_errors << [rel, "#{e.class}: #{e.message}"]
      next
    end

    if stat.directory?
      if excluded_by_prefix?(rel, self_prefixes) ||
         excluded_by_prefix?(rel, opts[:excludes]) ||
         (!opts[:all] && EXCLUDED_DIR_NAMES.include?(name))
        skipped[name] += 1
      else
        scan_dir(path, root, opts, self_prefixes, entries, skipped, walk_errors)
      end
      next
    end

    if !opts[:all] && excluded_file_name?(name)
      skipped[name] += 1
      next
    end

    if stat.symlink? && !opts[:all] && EXCLUDED_DIR_NAMES.include?(name)
      skipped[name] += 1
      next
    end

    rel = rel.scrub
    if stat.symlink?
      target = begin
        File.readlink(path).scrub
      rescue SystemCallError => e
        walk_errors << [rel, "#{e.class}: #{e.message}"]
        nil
      end
      entries << [rel, "link", 0, stat.mtime.to_i, stat.mode & 0o7777, target]
    elsif stat.file?
      entries << [rel, "file", stat.size, stat.mtime.to_i, stat.mode & 0o7777, nil]
    else
      entries << [rel, "other", 0, stat.mtime.to_i, stat.mode & 0o7777, nil]
    end
  end
end

def collect_entries(root, opts, self_prefixes)
  entries = []
  skipped = Hash.new(0)
  walk_errors = []
  scan_dir(root, root, opts, self_prefixes, entries, skipped, walk_errors)
  entries.sort_by! { |entry| entry[0] }
  [entries, skipped, walk_errors]
end

# ---------- 写快照 ----------

def write_snapshot(root, out_path, entries, skipped, walk_errors, opts)
  started = Time.now
  total_bytes = entries.sum { |entry| entry[2] }
  total_files = entries.count { |entry| entry[1] == "file" }
  total_links = entries.count { |entry| entry[1] == "link" }
  done_bytes = 0
  hash_errors = 0

  FileUtils.mkdir_p(File.dirname(out_path))
  tmp_path = "#{out_path}.tmp"

  begin
    File.open(tmp_path, "wb") do |file|
      meta = {
        "_type" => "meta",
        "format" => FORMAT_VERSION,
        "tool" => "file-snapshot",
        "tool_version" => TOOL_VERSION,
        "root" => root,
        "created_at" => started.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "exclude_profile" => opts[:all] ? "all" : "default",
        "exclude_prefixes" => opts[:excludes].sort,
        "entries" => entries.size,
        "bytes" => total_bytes
      }
      file.puts(JSON.generate(meta))

      entries.each_with_index do |(rel, type, size, mtime, mode, extra), index|
        record = {
          "path" => rel,
          "type" => type,
          "size" => size,
          "mtime" => mtime,
          "mode" => mode
        }

        case type
        when "file"
          begin
            record["sha256"] = Digest::SHA256.file(File.join(root, rel)).hexdigest
          rescue SystemCallError => e
            record["sha256"] = nil
            record["error"] = "#{e.class}: #{e.message}"
            hash_errors += 1
          end
        when "link"
          record["target"] = extra
        end

        file.puts(JSON.generate(record))
        done_bytes += size

        next if opts[:quiet] || ((index + 1) % 10_000).nonzero?

        elapsed = Time.now - started
        rate = elapsed.positive? ? (index + 1) / elapsed : 0
        $stderr.printf(
          "  已处理 %d/%d 个条目（%.1f%%），%.2f/%.2f GB，%.0f 个/秒\n",
          index + 1,
          entries.size,
          (index + 1) * 100.0 / entries.size,
          done_bytes / 1e9,
          total_bytes / 1e9,
          rate
        )
      end

      summary = {
        "_type" => "summary",
        "entries" => entries.size,
        "files" => total_files,
        "links" => total_links,
        "bytes" => total_bytes,
        "hash_errors" => hash_errors,
        "skipped_dirs" => skipped.values.sum,
        "walk_errors" => walk_errors.size,
        "duration_sec" => (Time.now - started).round(1)
      }
      file.puts(JSON.generate(summary))
    end

    File.rename(tmp_path, out_path)
  rescue Interrupt
    FileUtils.rm_f(tmp_path)
    raise
  end

  {
    path: out_path,
    entries: entries.size,
    files: total_files,
    links: total_links,
    bytes: total_bytes,
    hash_errors: hash_errors,
    skipped: skipped,
    walk_errors: walk_errors,
    duration: Time.now - started
  }
end

# ---------- 读取快照 ----------

def next_record(io)
  while (line = io.gets)
    line = line.force_encoding("UTF-8")
    next if line.strip.empty?

    record = JSON.parse(line)
    return nil if record["_type"] == "summary"
    next if record["_type"]

    return record
  end
  nil
end

def read_meta(path)
  File.open(path, "rb") do |file|
    line = file.gets
    return nil unless line

    record = JSON.parse(line)
    record["_type"] == "meta" ? record : nil
  end
rescue JSON::ParserError
  nil
end

# ---------- 对比 ----------

def detect_moves(added, deleted)
  deleted_by_hash = Hash.new { |hash, key| hash[key] = [] }
  deleted.each do |record|
    next unless record["type"] == "file" && record["sha256"]

    deleted_by_hash[record["sha256"]] << record
  end

  moved = []
  used_old_paths = {}
  remaining_added = []

  added.each do |record|
    candidates = record["type"] == "file" && record["sha256"] ? deleted_by_hash[record["sha256"]] : []
    if candidates && !candidates.empty?
      old_record = candidates.shift
      used_old_paths[old_record["path"]] = true
      moved << [old_record, record]
    else
      remaining_added << record
    end
  end

  remaining_deleted = deleted.reject { |record| used_old_paths[record["path"]] }
  [remaining_added, remaining_deleted, moved]
end

def diff_manifests(old_path, new_path, root)
  added = []
  modified = []
  deleted = []
  touched = []
  unchanged = 0
  old_count = 0
  new_count = 0

  File.open(old_path, "rb") do |old_io|
    File.open(new_path, "rb") do |new_io|
      old_record = next_record(old_io)
      new_record = next_record(new_io)

      while old_record || new_record
        old_count += 1 if old_record
        new_count += 1 if new_record

        if old_record && new_record && old_record["path"] == new_record["path"]
          if same_content?(old_record, new_record)
            unchanged += 1
            touched << new_record if old_record["mtime"] != new_record["mtime"]
          else
            modified << new_record
          end
          old_record = next_record(old_io)
          new_record = next_record(new_io)
        elsif new_record.nil? || (old_record && old_record["path"] < new_record["path"])
          deleted << old_record
          old_record = next_record(old_io)
        else
          added << new_record
          new_record = next_record(new_io)
        end
      end
    end
  end

  added, deleted, moved = detect_moves(added, deleted)

  {
    added: added,
    modified: modified,
    deleted: deleted,
    moved: moved,
    touched: touched,
    unchanged: unchanged,
    old_count: old_count,
    new_count: new_count,
    root: root
  }
end

# ---------- 对比报告 ----------

def top_level_breakdown(records)
  groups = Hash.new { |hash, key| hash[key] = { count: 0, bytes: 0 } }
  records.each do |record|
    key = if record["path"].include?("/")
            record["path"].split("/", 2).first
          else
            "(根目录)"
          end
    groups[key][:count] += 1
    groups[key][:bytes] += record["size"].to_i
  end
  groups.sort_by { |_key, value| -value[:bytes] }
end

def write_lines(path, lines)
  File.write(path, lines.join("\n") + (lines.empty? ? "" : "\n"))
end

def build_report(diff, old_path, new_path, root, copy_records, delete_records, copy_bytes, delete_bytes)
  moved_new = diff[:moved].map { |pair| pair[1] }
  moved_bytes = moved_new.sum { |record| record["size"].to_i }
  modified_bytes = diff[:modified].sum { |record| record["size"].to_i }
  added_bytes = diff[:added].sum { |record| record["size"].to_i }
  deleted_bytes = diff[:deleted].sum { |record| record["size"].to_i }

  lines = []
  lines << "# 文件快照对比报告"
  lines << ""
  lines << "- 基准快照：`#{old_path}`"
  lines << "- 本次快照：`#{new_path}`"
  lines << "- 对比时间：#{Time.now.strftime("%Y-%m-%d %H:%M:%S %z")}"
  lines << "- 工作区根目录：`#{root}`"
  lines << ""
  lines << "## 总体结果"
  lines << ""
  lines << "| 变化类型 | 文件数 | 大小 |"
  lines << "| --- | ---: | ---: |"
  lines << "| 新增 | #{diff[:added].size} | #{format_bytes(added_bytes)} |"
  lines << "| 修改 | #{diff[:modified].size} | #{format_bytes(modified_bytes)} |"
  lines << "| 移动（内容未变） | #{diff[:moved].size} | #{format_bytes(moved_bytes)} |"
  lines << "| 删除 | #{diff[:deleted].size} | #{format_bytes(deleted_bytes)} |"
  lines << "| 仅时间变化（内容未变） | #{diff[:touched].size} | — |"
  lines << "| 内容未变化（合计） | #{diff[:unchanged]} | — |"
  lines << ""
  lines << "## 迁移清单"
  lines << ""
  lines << "- 需要复制：**#{copy_records.size} 个文件，#{format_bytes(copy_bytes)}** → `to-copy.txt`"
  lines << "- 需要删除：**#{delete_records.size} 个文件，#{format_bytes(delete_bytes)}** → `to-delete.txt`"
  lines << ""
  lines << "`to-copy.txt` 包含新增、修改以及移动后的新路径；"
  lines << "`to-delete.txt` 包含删除以及移动前的旧路径。"
  lines << ""

  breakdown = top_level_breakdown(copy_records)
  unless breakdown.empty?
    lines << "## 按一级目录分布（需复制）"
    lines << ""
    lines << "| 目录 | 文件数 | 大小 |"
    lines << "| --- | ---: | ---: |"
    breakdown.each do |name, stats|
      lines << "| `#{name}` | #{stats[:count]} | #{format_bytes(stats[:bytes])} |"
    end
    lines << ""
  end

  lines << "## 输出文件"
  lines << ""
  lines << "- `to-copy.txt`：待复制路径（相对工作区根目录，可直接给 rsync）"
  lines << "- `to-copy.tsv`：待复制路径及大小（status / path / size_bytes）"
  lines << "- `to-delete.txt`：待删除路径"
  lines << "- `to-delete.tsv`：待删除路径及大小"
  lines << "- `added.txt` / `modified.txt` / `deleted.txt`：分类清单"
  lines << "- `moved.tsv`：移动前后路径（旧路径<TAB>新路径）"
  lines << "- `touched.txt`：内容未变、仅修改时间变化的文件"
  lines << "- `summary.json`：机器可读的汇总"
  lines << ""

  lines << "## 判定口径"
  lines << ""
  lines << "- 修改以 SHA-256 内容哈希为准，同时比较文件类型和权限位。"
  lines << "- 仅 mtime 变化、内容哈希不变的文件不算修改，单独列入 `touched.txt`。"
  lines << "- 移动按“删除路径与新增路径内容哈希相同”配对；重命名且内容有改动时，"
  lines << "  会分别出现在删除与新增清单中。"
  lines << "- 空目录不记录，符号链接记录指向目标而不跟随。"
  lines << ""
  lines.join("\n")
end

def write_diff_outputs(out_dir, diff, old_path, new_path, root, snapshot)
  FileUtils.mkdir_p(out_dir)

  copy_rows = []
  copy_rows.concat(diff[:added].map { |record| ["added", record] })
  copy_rows.concat(diff[:modified].map { |record| ["modified", record] })
  copy_rows.concat(diff[:moved].map { |_old_record, new_record| ["moved", new_record] })
  copy_rows.sort_by! { |_status, record| record["path"] }
  copy_records = copy_rows.map { |_status, record| record }

  delete_rows = []
  delete_rows.concat(diff[:deleted].map { |record| ["deleted", record] })
  delete_rows.concat(diff[:moved].map { |old_record, _new_record| ["moved", old_record] })
  delete_rows.sort_by! { |_status, record| record["path"] }
  delete_records = delete_rows.map { |_status, record| record }

  copy_bytes = copy_records.sum { |record| record["size"].to_i }
  delete_bytes = delete_records.sum { |record| record["size"].to_i }

  write_lines(File.join(out_dir, "to-copy.txt"), copy_records.map { |record| record["path"] })
  write_lines(File.join(out_dir, "to-delete.txt"), delete_records.map { |record| record["path"] })
  write_lines(
    File.join(out_dir, "to-copy.tsv"),
    ["status\tpath\tsize_bytes"] +
      copy_rows.map { |status, record| "#{status}\t#{record["path"]}\t#{record["size"].to_i}" }
  )
  write_lines(
    File.join(out_dir, "to-delete.tsv"),
    ["status\tpath\tsize_bytes"] +
      delete_rows.map { |status, record| "#{status}\t#{record["path"]}\t#{record["size"].to_i}" }
  )
  write_lines(File.join(out_dir, "added.txt"), diff[:added].map { |record| record["path"] })
  write_lines(File.join(out_dir, "modified.txt"), diff[:modified].map { |record| record["path"] })
  write_lines(File.join(out_dir, "deleted.txt"), diff[:deleted].map { |record| record["path"] })
  write_lines(File.join(out_dir, "touched.txt"), diff[:touched].map { |record| record["path"] })
  write_lines(
    File.join(out_dir, "moved.tsv"),
    diff[:moved].map { |old_record, new_record| "#{old_record["path"]}\t#{new_record["path"]}" }
  )

  breakdown = top_level_breakdown(copy_records).map do |name, stats|
    { "top_level" => name, "count" => stats[:count], "bytes" => stats[:bytes] }
  end

  summary = {
    "created_at" => Time.now.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "root" => root,
    "baseline_snapshot" => old_path,
    "current_snapshot" => new_path,
    "counts" => {
      "added" => diff[:added].size,
      "modified" => diff[:modified].size,
      "moved" => diff[:moved].size,
      "deleted" => diff[:deleted].size,
      "touched" => diff[:touched].size,
      "unchanged" => diff[:unchanged]
    },
    "bytes" => {
      "to_copy" => copy_bytes,
      "to_delete" => delete_bytes
    },
    "top_level_copy" => breakdown,
    "snapshot" => {
      "entries" => snapshot[:entries],
      "files" => snapshot[:files],
      "links" => snapshot[:links],
      "bytes" => snapshot[:bytes],
      "hash_errors" => snapshot[:hash_errors],
      "walk_errors" => snapshot[:walk_errors].size,
      "duration_sec" => snapshot[:duration].round(1)
    }
  }
  File.write(File.join(out_dir, "summary.json"), JSON.pretty_generate(summary))
  File.write(
    File.join(out_dir, "report.md"),
    build_report(diff, old_path, new_path, root, copy_records, delete_records, copy_bytes, delete_bytes)
  )

  {
    dir: out_dir,
    copy_records: copy_records,
    delete_records: delete_records,
    copy_bytes: copy_bytes,
    delete_bytes: delete_bytes,
    summary: summary
  }
end

# ---------- 命令 ----------

def base_options
  {
    root: DEFAULT_ROOT,
    all: false,
    excludes: [],
    quiet: false
  }
end

def add_base_options(parser, opts)
  parser.on("--root DIR", "工作区根目录（默认 #{DEFAULT_ROOT}）") do |value|
    opts[:root] = File.expand_path(value)
  end
  parser.on("--all", "不排除 .git / node_modules / 缓存等默认忽略项") do
    opts[:all] = true
  end
  parser.on("--exclude-prefix REL", "额外排除的相对路径前缀，可重复") do |value|
    opts[:excludes] << normalize_rel(value)
  end
  parser.on("--quiet", "不输出进度") do
    opts[:quiet] = true
  end
end

def parse_snapshot_options(argv)
  opts = base_options
  parser = OptionParser.new do |parser_object|
    parser_object.banner = "用法：ruby snapshot.rb snapshot [选项]"
    add_base_options(parser_object, opts)
    parser_object.on("--out FILE", "快照输出路径") do |value|
      opts[:out] = File.expand_path(value)
    end
  end
  parser.parse!(argv)
  raise OptionParser::InvalidArgument, "多余的参数：#{argv.join(" ")}" unless argv.empty?

  opts
end

def parse_compare_options(argv)
  opts = base_options
  parser = OptionParser.new do |parser_object|
    parser_object.banner = "用法：ruby snapshot.rb compare <基准快照.jsonl> [选项]"
    add_base_options(parser_object, opts)
    parser_object.on("--out-dir DIR", "对比报告输出目录") do |value|
      opts[:out_dir] = File.expand_path(value)
    end
    parser_object.on("--no-save", "不保留本次生成的新快照") do
      opts[:no_save] = true
    end
  end
  parser.parse!(argv)
  raise OptionParser::MissingArgument, "缺少基准快照路径" if argv.empty?
  raise OptionParser::InvalidArgument, "多余的参数：#{argv[1..-1].join(" ")}" if argv.size > 1

  opts[:old] = File.expand_path(argv[0])
  opts
end

def print_snapshot_result(result)
  puts "快照已生成：#{result[:path]}"
  puts "  条目 #{result[:entries]}（文件 #{result[:files]}，链接 #{result[:links]}），" \
       "共 #{format_bytes(result[:bytes])}，耗时 #{format("%.1f", result[:duration])} 秒"
  puts "  哈希失败：#{result[:hash_errors]}" if result[:hash_errors].positive?
  puts "  遍历错误：#{result[:walk_errors].size}" if result[:walk_errors].any?
end

def print_diff_result(diff, output)
  puts "对比完成：#{output[:dir]}"
  puts "  新增 #{diff[:added].size}，修改 #{diff[:modified].size}，" \
       "移动 #{diff[:moved].size}，删除 #{diff[:deleted].size}，" \
       "仅时间变化 #{diff[:touched].size}，内容未变 #{diff[:unchanged]}"
  puts "  需复制 #{output[:copy_records].size} 个文件，共 #{format_bytes(output[:copy_bytes])} → #{File.join(output[:dir], "to-copy.txt")}"
  puts "  需删除 #{output[:delete_records].size} 个文件，共 #{format_bytes(output[:delete_bytes])} → #{File.join(output[:dir], "to-delete.txt")}"
end

def cmd_snapshot(argv)
  opts = parse_snapshot_options(argv)
  root = opts[:root]
  raise ArgumentError, "工作区根目录不存在：#{root}" unless File.directory?(root)

  out_path = unique_file(opts[:out] || File.join(SNAPSHOT_DIR, "#{timestamp}.jsonl"))
  self_prefixes = self_exclude_prefixes(root, out_path: out_path)

  $stderr.puts "正在扫描 #{root} ..."
  entries, skipped, walk_errors = collect_entries(root, opts, self_prefixes)
  $stderr.puts "扫描完成：#{entries.size} 个条目，开始计算 SHA-256 ..."
  result = write_snapshot(root, out_path, entries, skipped, walk_errors, opts)
  print_snapshot_result(result)
end

def cmd_compare(argv)
  opts = parse_compare_options(argv)
  root = opts[:root]
  old_path = opts[:old]

  raise ArgumentError, "工作区根目录不存在：#{root}" unless File.directory?(root)
  raise ArgumentError, "基准快照不存在：#{old_path}" unless File.file?(old_path)

  old_meta = read_meta(old_path)
  if old_meta && old_meta["root"] && old_meta["root"] != root
    warn "注意：基准快照根目录为 #{old_meta["root"]}，当前根目录为 #{root}；按相对路径对比。"
  end

  ts = timestamp
  new_path = if opts[:no_save]
               File.join(Dir.tmpdir, "file-snapshot-#{Process.pid}-#{ts}.jsonl")
             else
               unique_file(File.join(SNAPSHOT_DIR, "#{ts}.jsonl"))
             end
  diff_dir = unique_dir(opts[:out_dir] || File.join(DIFF_DIR, "diff-#{ts}"))
  self_prefixes = self_exclude_prefixes(root, out_path: new_path, out_dir: diff_dir)

  $stderr.puts "正在扫描 #{root} ..."
  entries, skipped, walk_errors = collect_entries(root, opts, self_prefixes)
  $stderr.puts "扫描完成：#{entries.size} 个条目，开始计算 SHA-256 ..."
  snapshot = write_snapshot(root, new_path, entries, skipped, walk_errors, opts)
  print_snapshot_result(snapshot)

  $stderr.puts "正在与基准快照对比 ..."
  diff = diff_manifests(old_path, new_path, root)
  output = write_diff_outputs(diff_dir, diff, old_path, new_path, root, snapshot)
  print_diff_result(diff, output)
ensure
  FileUtils.rm_f(new_path) if opts && opts[:no_save] && new_path && File.exist?(new_path)
end

def main(argv)
  command = argv.shift
  case command
  when "snapshot", "create"
    cmd_snapshot(argv)
  when "compare", "diff"
    cmd_compare(argv)
  when nil, "help", "-h", "--help"
    puts USAGE
  else
    warn "未知命令：#{command}"
    puts USAGE
    exit 1
  end
end

begin
  main(ARGV)
rescue OptionParser::ParseError, ArgumentError => e
  warn "错误：#{e.message}"
  exit 1
rescue JSON::ParserError => e
  warn "快照文件解析失败：#{e.message}"
  exit 1
end
