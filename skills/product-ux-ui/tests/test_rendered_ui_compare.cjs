// Optional Chrome integration for rendered geometry, density and finding diffs.
const assert = require("node:assert/strict");
const { readFileSync, writeFileSync, mkdtempSync, rmSync } = require("node:fs");
const { join } = require("node:path");
const { tmpdir } = require("node:os");
const { spawnSync } = require("node:child_process");
const { chromium } = require("playwright");

const root = join(__dirname, "..");
const src = readFileSync(join(root, "scripts/browser_ui_probe.js"), "utf8");

async function main() {
  const browser = await chromium.launch({ channel: "chrome" });
  const temporary = mkdtempSync(join(tmpdir(), "product-ux-ui-render-diff-"));
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    const capture = async () => {
      const result = await page.evaluate("(" + src + ")()");
      assert.equal(result.schema, "product-ux-ui.rendered-audit/1");
      assert.ok(result.snapshot.elements.length > 0);
      return result;
    };
    await page.setContent('<main><button id="save" style="position:absolute;left:20px;top:30px;width:120px;height:40px">保存修改</button><div style="height:2000px"></div></main>');
    const oldReport = await capture();
    assert.ok(oldReport.snapshot.elements.some(el => el.key === "control:button:id:save"));
    const stableOldPath = join(temporary, "stable-old.json");
    const stableScrolledPath = join(temporary, "stable-scrolled.json");
    writeFileSync(stableOldPath, JSON.stringify(oldReport));
    await page.evaluate(() => window.scrollTo(0, 500));
    writeFileSync(stableScrolledPath, JSON.stringify(await capture()));
    const stable = spawnSync(process.env.PYTHON || "python3", ["-B", join(root, "scripts/product_ui_audit.py"), "render-diff", stableOldPath, stableScrolledPath], { encoding: "utf8" });
    assert.equal(stable.status, 0, stable.stderr);
    assert.equal(JSON.parse(stable.stdout).layout_changes.length, 0);

    await page.setContent('<main><button id="save" style="position:absolute;left:90px;top:100px;width:100px;height:32px">保存修改</button><input id="orphan" aria-label=""><input id="secret" type="password" aria-label="密码" value="do-not-capture"></main>');
    const newReport = await capture();
    assert.ok(!JSON.stringify(newReport).includes("do-not-capture"));
    const oldPath = join(temporary, "old.json");
    const newPath = join(temporary, "new.json");
    writeFileSync(oldPath, JSON.stringify(oldReport));
    writeFileSync(newPath, JSON.stringify(newReport));
    const command = [process.env.PYTHON || "python3", "-B", join(root, "scripts/product_ui_audit.py"), "render-diff", oldPath, newPath];
    const compared = spawnSync(command[0], command.slice(1), { encoding: "utf8" });
    assert.equal(compared.status, 2, compared.stderr);
    const result = JSON.parse(compared.stdout);
    assert.equal(result.counts.new_error, 1);
    assert.ok(result.layout_changes.some(change => change.key.startsWith("control:button:id:save") && change.change === "moved_and_resized"));
    assert.ok(result.findings.some(finding => finding.check_id === "control_moved"));
    console.log("Chrome rendered diff passed: geometry, density, value redaction and new-error exit code");
  } finally {
    await browser.close();
    rmSync(temporary, { recursive: true, force: true });
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
