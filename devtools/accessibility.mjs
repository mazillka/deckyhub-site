// Audits a few representative pages of the built website, served on port 8765.
import { chromium } from "playwright";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const browser = await chromium.launch({ headless: true });
try {
  // The desktop size and the Steam Deck's browser (1280x800, touch): the same pages, and tap targets of 44px or more.
  const sizes = {
    desktop: { viewport: { width: 1440, height: 900 } },
    deck: { viewport: { width: 1280, height: 800 }, hasTouch: true },
  };
  for (const [size, options] of Object.entries(sizes))
    for (const path of [
      "/",
      "/help.html",
      "/contribute/",
      "/plugins/",
      "/plugins/css-loader.html",
      "/plugins/author/mwgih.html",
      "/registry-api.html",
    ]) {
      const page = await (await browser.newContext({ ...options, bypassCSP: true })).newPage();
      await page.goto(`http://127.0.0.1:8765${path}`, { waitUntil: "networkidle" });
      await page.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
      const result = await page.evaluate(() =>
        window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa"] } }),
      );
      const errors = result.violations.filter((v) => ["critical", "serious"].includes(v.impact));
      if (errors.length)
        throw new Error(
          `${path}: ${JSON.stringify(errors.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.map((n) => n.target) })))}`,
        );
      if (size === "deck") {
        const small = await page.evaluate(() =>
          [...document.querySelectorAll("button, summary, input, .btn, nav a, footer a")]
            .filter((e) => e.offsetParent && e.getBoundingClientRect().height < 44)
            .map((e) => `${e.tagName} ${(e.textContent || "").trim().slice(0, 30)}`),
        );
        if (small.length) throw new Error(`${path}: tap targets under 44px: ${JSON.stringify(small)}`);
      }
      console.log(`${size} ${path}: no serious or critical WCAG 2 A/AA violations`);
      await page.context().close();
    }
} finally {
  await browser.close();
}
