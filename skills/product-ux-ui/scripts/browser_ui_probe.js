// Zero-dependency rendered DOM probe for product-ux-ui (R01-R10 + WCAG 2.2).
// Usage:
//   - Chrome DevTools MCP `evaluate_script`: pass this function expression directly.
//   - Playwright (Node): const src = fs.readFileSync("browser_ui_probe.js", "utf8");
//     const result = await page.evaluate("(" + src + ")()");
() => {
  const SCHEMA = "product-ux-ui.rendered-audit/1";
  const NORMAL_STATUS = new Set([
    "正常", "完成", "已完成", "在线", "已启用", "成功",
    "active", "complete", "completed", "success", "healthy", "enabled", "normal",
  ]);
  const INTERACTIVE_SEL = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, [role="button"], [role="link"]';
  const findings = [];

  const norm = (v) => String(v || "").replace(/\s+/g, " ").trim();
  const keyText = (v) => norm(v).toLowerCase().replace(/^[。.!！?？:：\s]+|[。.!！?？:：\s]+$/g, "");

  const isVisible = (el) => {
    if (!el || el.nodeType !== 1) return false;
    if (el.checkVisibility && !el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };

  const describeEl = (el) => {
    if (!el || el.nodeType !== 1) return "document";
    const tag = el.tagName.toLowerCase();
    const uxId = norm(el.getAttribute("data-ux-id"));
    const id = el.id ? "#" + el.id : (uxId ? `[data-ux-id="${uxId}"]` : "");
    const cls = typeof el.className === "string" && el.className.trim()
      ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".")
      : "";
    const label = keyText(el.getAttribute("aria-label") || el.getAttribute("name") ||
      (el.matches("button, a, summary") ? el.innerText : "")).slice(0, 32);
    return `${tag}${id || cls}${label ? `("${label}")` : ""}`;
  };

  const accessibleName = (el) => {
    if (!el) return "";
    const ariaLabel = norm(el.getAttribute("aria-label"));
    const labelledBy = norm(el.getAttribute("aria-labelledby"));
    if (labelledBy) {
      const text = labelledBy.split(/\s+/).map((id) => {
        const ref = document.getElementById(id);
        return ref ? norm(ref.textContent) : "";
      }).filter(Boolean).join(" ");
      if (text) return text;
    }
    if (ariaLabel) return ariaLabel;
    const title = norm(el.getAttribute("title"));
    if (el.labels && el.labels.length) {
      const text = Array.from(el.labels).map((l) => {
        const clone = l.cloneNode(true);
        clone.querySelectorAll("input,select,textarea,option,script,style,[hidden],[aria-hidden='true']").forEach((n) => n.remove());
        return norm(clone.textContent);
      }).filter(Boolean).join(" ");
      if (text) return text;
    }
    if (el.tagName === "INPUT" && ["submit", "button", "reset"].includes((el.type || "").toLowerCase())) {
      if (!el.hasAttribute("value") && el.type !== "button") return el.type;
      return norm(el.value) || title;
    }
    if (el.tagName === "INPUT" && (el.type || "").toLowerCase() === "image") {
      return norm(el.alt) || title;
    }
    // Option text and textarea contents are values, never field labels.
    if (el.matches("input, select, textarea")) return title;
    const clone = el.cloneNode(true);
    clone.querySelectorAll('[aria-hidden="true"], [hidden], script, style').forEach((n) => n.remove());
    let text = norm(clone.textContent);
    if (!text) {
      const img = clone.querySelector("img[alt]");
      if (img) text = norm(img.getAttribute("alt"));
    }
    return text || title;
  };

  const parseRgbSaturation = (colorStr) => {
    const m = String(colorStr || "").match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?\s*\)/i);
    if (!m) return { sat: 0, alpha: 0 };
    const r = parseFloat(m[1]) / 255;
    const g = parseFloat(m[2]) / 255;
    const b = parseFloat(m[3]) / 255;
    const alpha = m[4] === undefined ? 1 : parseFloat(m[4]);
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const d = max - min;
    const l = (max + min) / 2;
    const sat = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1));
    return { sat, alpha };
  };

  const add = (ruleId, checkId, severity, el, message, suggestion, metrics = null) => {
    findings.push({
      rule_id: ruleId,
      check_id: checkId,
      severity,
      target: describeEl(el),
      message,
      suggestion,
      ...(metrics ? { metrics } : {}),
    });
  };

  // 1. Viewport horizontal overflow (WCAG 2.2 Reflow / 320px check)
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const sw = document.documentElement.scrollWidth;
  const overflowPx = Math.max(0, Math.round(sw - vw));
  if (overflowPx > 1) {
    const offenders = [];
    for (const el of document.querySelectorAll("body *")) {
      if (!isVisible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.right <= vw + 1) continue;
      // Ignore elements safely inside a locally scrollable container (e.g. responsive table wrapper)
      let inLocalScroller = false;
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const ox = getComputedStyle(p).overflowX;
        if ((ox === "auto" || ox === "scroll") && p.getBoundingClientRect().right <= vw + 1) {
          inLocalScroller = true;
          break;
        }
      }
      if (!inLocalScroller) {
        offenders.push({ target: describeEl(el), right: Math.round(r.right), overflow: Math.round(r.right - vw) });
        if (offenders.length >= 5) break;
      }
    }
    add(
      "REFLOW",
      "horizontal_overflow",
      "error",
      document.documentElement,
      `视口 ${vw}px 下存在 ${overflowPx}px 整页横向溢出。`,
      "检查撑破容器的元素，二维表格改由局部 overflow-x: auto 容器承载。",
      { viewport_width: vw, scroll_width: sw, overflow_px: overflowPx, offenders }
    );
  }

  // 2. Interactive controls: accessible names, target size, nested interactive
  let smallComfortCount = 0;
  for (const el of document.querySelectorAll(INTERACTIVE_SEL)) {
    if (!isVisible(el) || el.closest("[inert]")) continue;
    const tag = el.tagName.toLowerCase();
    const rect = el.getBoundingClientRect();
    const name = accessibleName(el);

    if (!name) {
      const isForm = (tag === "input" && !["submit", "button", "reset"].includes(el.type)) || tag === "select" || tag === "textarea";
      add(
        "A11Y",
        isForm ? "input_label" : "control_name",
        "error",
        el,
        isForm ? "渲染态表单控件缺少可访问标签。" : "渲染态交互控件缺少可访问名称。",
        isForm ? "绑定持久 label 或 aria-label / aria-labelledby。" : "补充可见文案或 aria-label。"
      );
    }

    // Nested interactive check
    const parentInteractive = el.parentElement ? el.parentElement.closest(INTERACTIVE_SEL) : null;
    if (parentInteractive && parentInteractive !== el) {
      add(
        "A11Y",
        "nested_interactive",
        "error",
        el,
        `检测到渲染态嵌套交互元素（位于 ${describeEl(parentInteractive)} 内部）。`,
        "移除嵌套，整行点击改用 stretched link + 次操作独立 z-index。"
      );
    }

    // Target size check (WCAG 2.2 AA 24x24 min; exempt inline links inside running text)
    const isInlineProseLink = tag === "a" && getComputedStyle(el).display === "inline" && Boolean(el.closest("p, li, dd, blockquote"));
    if (!isInlineProseLink && !el.matches(":disabled")) {
      const w = Math.round(rect.width * 10) / 10;
      const h = Math.round(rect.height * 10) / 10;
      if (w < 24 || h < 24) {
        add(
          "R08",
          "target_size_min",
          "warning",
          el,
          `交互目标尺寸 ${w}×${h}px 小于 24×24 CSS px，需复核实际热区和例外。`,
          "核对关联标签、间距、行内和浏览器默认控件等情形，再决定是否扩大热区。",
          { width: w, height: h }
        );
      } else if (h < 36 && smallComfortCount < 8) {
        smallComfortCount += 1;
        add(
          "R08",
          "target_size_comfort",
          "warning",
          el,
          `交互控件高度 ${h}px 偏紧（桌面舒适目标约 40px，触控约 44px）。`,
          "若为高频主操作或触控目标，适当增大 padding 或点击热区。",
          { width: w, height: h }
        );
      }
    }
  }

  // 3. Runtime stacked/nested dialogs (R03)
  const openDialogs = Array.from(document.querySelectorAll('dialog[open], [role="dialog"], [role="alertdialog"]'))
    .filter((el) => isVisible(el) && (el.getAttribute("aria-modal") === "true" ||
      (CSS.supports("selector(:modal)") && el.matches(":modal"))));
  if (openDialogs.length > 1) {
    add(
      "R03",
      "stacked_dialogs",
      "error",
      openDialogs[openDialogs.length - 1],
      `当前同时存在 ${openDialogs.length} 层可见模态框。`,
      "遵循 R03 默认单层弹窗：改为原位展开、非模态浮层、替换当前内容或独立页面。",
      { open_dialog_count: openDialogs.length, dialogs: openDialogs.map(describeEl) }
    );
  }

  // 4. Computed left decorative border on list/row/card (R01)
  let r01Count = 0;
  for (const el of document.querySelectorAll('li, tr, [class*="row"], [class*="item"], [class*="card"]')) {
    if (!isVisible(el) || r01Count >= 8) continue;
    const cs = getComputedStyle(el);
    const blw = parseFloat(cs.borderLeftWidth) || 0;
    const brw = parseFloat(cs.borderRightWidth) || 0;
    const { sat, alpha } = parseRgbSaturation(cs.borderLeftColor);
    if (blw >= 2 && cs.borderLeftStyle !== "none" && brw < blw && alpha > 0.1) {
      r01Count += 1;
      add(
        "R01",
        "computed_left_border",
        "warning",
        el,
        `检测到列表/卡片左侧 ${blw}px 边框候选（饱和度 ${Math.round(sat * 100)}%），需确认是否纯装饰。`,
        "若无状态或分组含义，删除色条并改用间距、对齐或文字表达。",
        { border_left_width: blw, border_left_color: cs.borderLeftColor }
      );
    }
  }

  // 5. Computed loud badges on normal status (R06)
  let r06Count = 0;
  for (const el of document.querySelectorAll('[class*="badge"], [class*="pill"], [class*="tag"], [class*="chip"], [class*="status"], [class*="lozenge"]')) {
    if (!isVisible(el) || r06Count >= 8) continue;
    const txt = keyText(el.innerText);
    if (!NORMAL_STATUS.has(txt)) continue;
    const cs = getComputedStyle(el);
    const { sat, alpha } = parseRgbSaturation(cs.backgroundColor);
    if (sat >= 0.35 && alpha >= 0.2) {
      r06Count += 1;
      add(
        "R06",
        "computed_loud_normal_status",
        "warning",
        el,
        `正常状态「${norm(el.innerText)}」使用了高饱和标签背景。`,
        "正常状态改为正文或中性低强调样式，醒目标签只留给异常。",
        { background_color: cs.backgroundColor, saturation: Math.round(sat * 100) / 100 }
      );
    }
  }

  // 6. Media integrity & layout reservation (R07)
  for (const img of document.querySelectorAll("img")) {
    if (!isVisible(img)) continue;
    if (!img.complete) {
      if (img.loading !== "lazy" || img.getBoundingClientRect().top < vh) {
        add("R07", "pending_media", "warning", img, "图片仍在加载，结果待确认。", "等待加载结束再检查。");
      }
      continue;
    }
    if (img.naturalWidth === 0) {
      add("R07", "broken_media", "error", img, "图片加载结束后无可用尺寸，需检查资源。", "检查图片路径并提供稳定占位与失败恢复态。");
      continue;
    }
    const cs = getComputedStyle(img);
    const hasDims = Boolean(img.getAttribute("width") && img.getAttribute("height"));
    const hasRatio = cs.aspectRatio && cs.aspectRatio !== "auto";
    if (!hasDims && !hasRatio) {
      add("R07", "media_dimensions", "warning", img, "可见图片未声明 width/height 或 aspect-ratio。", "补全真实尺寸或容器 aspect-ratio，防止加载推移。");
    }
  }

  // 7. Loading consistency (R10)
  const visibleSkeletons = Array.from(document.querySelectorAll('[class*="skeleton"], .animate-pulse'))
    .filter((el) => isVisible(el) && !norm(el.innerText));
  const visibleSpinners = Array.from(document.querySelectorAll('[class*="spinner"], [role="progressbar"]'))
    .filter((el) => isVisible(el));
  if (visibleSkeletons.length && visibleSpinners.length) {
    add("R10", "mixed_loading", "warning", visibleSkeletons[0], "渲染态同时显示骨架与 spinner/progressbar。", "同页主加载只用一套同构骨架，进度指示器仅用于独立操作。");
  }
  if (visibleSkeletons.length && !document.querySelector('[role="status"], [role="alert"], [aria-live]')) {
    add("R10", "loading_status", "warning", visibleSkeletons[0], "渲染态存在骨架但缺少程序可读加载状态。", "补充 role=status 或 aria-live 通知辅助技术。");
  }

  // 8. Active focus visibility & sticky obstruction
  const active = document.activeElement;
  if (active && active !== document.body && active !== document.documentElement && isVisible(active)) {
    const ar = active.getBoundingClientRect();
    const acs = getComputedStyle(active);
    if (active.matches(":focus-visible") && (acs.outlineStyle === "none" || parseFloat(acs.outlineWidth) === 0) && acs.boxShadow === "none") {
      add("A11Y", "active_focus_invisible", "warning", active, "当前聚焦元素未见 outline 或 box-shadow 焦点样式。", "为 :focus-visible 提供高对比焦点环。");
    }
    const cx = ar.left + ar.width / 2;
    const cy = ar.top + ar.height / 2;
    if (ar.bottom <= 0 || ar.right <= 0 || ar.left >= vw || ar.top >= vh) {
      add("A11Y", "focus_offscreen", "error", active, "当前焦点位于视口外。", "聚焦时将目标滚动到可见区域。");
    } else {
      const hit = document.elementFromPoint(cx, cy);
      for (let layer = hit; layer && !active.contains(layer) && !layer.contains(active); layer = layer.parentElement) {
        if (["fixed", "sticky"].includes(getComputedStyle(layer).position)) {
          add("A11Y", "focus_obscured", "warning", active, "固定或粘性元素命中焦点中心，需复核遮挡范围。",
            "键盘复测焦点可见性，必要时增加 scroll-margin 或调整层级。", { overlay: describeEl(layer) });
          break;
        }
      }
    }
  }

  // 9. Stable, value-free snapshot for before/after geometry and density diffs.
  const round = (value) => Math.round(value * 10) / 10;
  const snapshotElements = [];
  const snapshotElement = (el, kind) => {
    const rect = el.getBoundingClientRect();
    const name = kind === "control" ? accessibleName(el).slice(0, 120) : norm(el.getAttribute("aria-label")).slice(0, 120);
    const uxId = norm(el.getAttribute("data-ux-id"));
    const domId = norm(el.id);
    const fieldName = kind === "control" ? norm(el.getAttribute("name")) : "";
    const identity = uxId ? `ux:${uxId}` : (domId ? `id:${domId}` : (fieldName ? `name:${fieldName}` : `text:${keyText(name).slice(0, 80)}`));
    snapshotElements.push({
      key: `${kind}:${el.tagName.toLowerCase()}:${identity}`,
      kind,
      tag: el.tagName.toLowerCase(),
      role: norm(el.getAttribute("role")) || null,
      name: name || null,
      rect: { x: round(rect.left + window.scrollX), y: round(rect.top + window.scrollY), width: round(rect.width), height: round(rect.height) },
    });
  };
  const renderedControls = Array.from(document.querySelectorAll(INTERACTIVE_SEL)).filter((el) => isVisible(el) && !el.closest("[inert]"));
  const renderedRegions = Array.from(document.querySelectorAll('header, nav, main, aside, footer, section, article, [role="main"], [role="navigation"], [role="region"]')).filter(isVisible);
  renderedControls.forEach((el) => snapshotElement(el, "control"));
  renderedRegions.forEach((el) => snapshotElement(el, "region"));
  const textBlocks = new Set();
  let visibleTextChars = 0;
  if (document.body) {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const parent = node.parentElement;
      if (!parent || parent.closest("script, style, template, noscript, [aria-hidden='true']") || !isVisible(parent)) continue;
      const text = norm(node.nodeValue);
      if (!text) continue;
      visibleTextChars += text.length;
      textBlocks.add(parent);
    }
  }
  const pageHeight = Math.max(vh, document.documentElement.scrollHeight);
  const contentArea = Math.max(1, vw * pageHeight);
  const viewportCount = Math.max(1, pageHeight / vh);
  const metrics = {
    visible_text_chars: visibleTextChars,
    visible_text_blocks: textBlocks.size,
    visible_controls: renderedControls.length,
    visible_regions: renderedRegions.length,
    page_height: pageHeight,
    text_chars_per_100k_px: round(visibleTextChars / contentArea * 100000),
    text_blocks_per_viewport: round(textBlocks.size / viewportCount),
    controls_per_viewport: round(renderedControls.length / viewportCount),
  };
  const maxSnapshotElements = 300;

  const errors = findings.filter((f) => f.severity === "error").length;
  const warnings = findings.filter((f) => f.severity === "warning").length;
  return {
    schema: SCHEMA,
    url: location.href.split(/[?#]/)[0],
    viewport: { width: vw, height: vh, scroll_width: sw, horizontal_overflow_px: overflowPx },
    verdict: errors ? "FAIL" : "UNPROVEN",
    rendered_verdict: errors ? "FAIL" : (warnings ? "PASS_WITH_GAP" : "PASS"),
    counts: { error: errors, warning: warnings },
    findings,
    snapshot: {
      coordinate_space: "document",
      metrics,
      elements: snapshotElements.slice(0, maxSnapshotElements),
      truncated: snapshotElements.length > maxSnapshotElements,
      total_elements: snapshotElements.length,
    },
    boundary: "Rendered DOM & geometry probe only. Complete task flow, keyboard cycle, slow-network CLS and human design judgment remain required.",
  };
}
