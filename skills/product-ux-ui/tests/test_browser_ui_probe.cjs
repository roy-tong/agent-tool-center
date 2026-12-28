// Optional integration test. Run with Node.js, Playwright and local Chrome.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { chromium } = require("playwright");
const src = readFileSync(join(__dirname, "../scripts/browser_ui_probe.js"), "utf8");

async function main() {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const page = await browser.newPage({ viewport: { width: 320, height: 700 } });
    const probe = async () => {
      const result = await page.evaluate("(" + src + ")()");
      assert.equal(result.schema, "product-ux-ui.rendered-audit/1");
      return result;
    };
    await page.setContent(`
      <select id="region"><option>CN</option></select>
      <textarea id="notes">private-text</textarea>
      <label>地区<select id="city"><option>上海</option></select></label>
      <input type="submit"><input type="reset">
      <button aria-label="关闭" data-ux-id="close-dialog" style="width:16px;height:16px;padding:0">×</button>
      <dialog open>普通窗口 A</dialog><dialog open>普通窗口 B</dialog>
      <div style="opacity:0"><button></button></div>`);
    const form = await probe();
    const hits = (report, check) => report.findings.filter(f => f.check_id === check);
    assert.equal(hits(form, "input_label").length, 2);
    assert.equal(hits(form, "control_name").length, 0);
    assert.equal(hits(form, "stacked_dialogs").length, 0);
    assert.equal(form.counts.error, 2);
    assert.ok(hits(form, "target_size_min").some(f => f.severity === "warning" && f.target.includes('data-ux-id="close-dialog"')));
    assert.equal(form.snapshot.coordinate_space, "document");
    assert.ok(form.snapshot.elements.some(el => el.key === "control:button:ux:close-dialog"));
    assert.ok(!JSON.stringify(form).includes("private-text"));

    await page.setContent('<dialog>A</dialog><dialog>B</dialog>');
    await page.locator("dialog").evaluateAll(ds => ds.forEach(d => d.showModal()));
    assert.equal(hits(await probe(), "stacked_dialogs").length, 1);

    await page.route("https://probe.invalid/delayed.png", route => route.abort());
    await page.setContent(`
      <button style="width:100px;height:40px">保存草稿</button>
      <div style="position:fixed;inset:0 0 auto;height:60px"><div style="height:100%">导航</div></div>
      <div style="overflow:auto"><div style="width:800px">表格</div></div>
      <div class="card" style="border-left:4px solid red">项目</div>
      <span class="badge" style="background:green">正常</span>
      <img alt="图" width="32" height="32" src="data:image/png,broken">
      <img alt="图" loading="lazy" width="32" height="32" style="display:block;margin-top:9000px" src="https://probe.invalid/delayed.png">`);
    await page.keyboard.press("Tab");
    assert.equal(await page.locator("img[loading=lazy]").evaluate(img => img.complete), false);
    const layout = await probe();
    for (const check of ["focus_obscured", "computed_left_border", "computed_loud_normal_status", "broken_media"]) {
      assert.equal(hits(layout, check).length, 1, check);
    }
    assert.equal(hits(layout, "horizontal_overflow").length, 0);
    await page.setContent('<div style="width:600px">宽内容</div>');
    assert.equal(hits(await probe(), "horizontal_overflow").length, 1);
    await page.setViewportSize({width: 1280, height: 800});
    assert.equal((await probe()).rendered_verdict, "PASS");
    console.log("Chrome probe passed at 320 and 1280 CSS px");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
