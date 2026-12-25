/**
 * TalentMatrix Playwright Browser Regression Suite
 * Usage: node frontend/e2e/qa_browser_regression.mjs [BASE_URL]
 * Expects frontend running at BASE_URL (default http://localhost:3000) and backend seeded.
 */
import fs from "fs";
import path from "path";
import { createRequire } from "module";

const require = createRequire(import.meta.url);

function loadPlaywright() {
  try {
    return require("playwright");
  } catch {
    const npxRoot = path.join(process.env.LOCALAPPDATA || "", "npm-cache", "_npx");
    if (fs.existsSync(npxRoot)) {
      for (const dir of fs.readdirSync(npxRoot)) {
        const cand = path.join(npxRoot, dir, "node_modules", "playwright");
        if (fs.existsSync(cand)) return require(cand);
      }
    }
    throw new Error("Playwright not found. Install via `npm i -D playwright`.");
  }
}

function findExecutablePath() {
  if (process.env.PLAYWRIGHT_EXECUTABLE_PATH) return process.env.PLAYWRIGHT_EXECUTABLE_PATH;
  const msRoot = path.join(process.env.LOCALAPPDATA || "", "ms-playwright");
  if (fs.existsSync(msRoot)) {
    const dirs = fs.readdirSync(msRoot).filter((d) => d.startsWith("chromium-")).sort().reverse();
    for (const d of dirs) {
      const exe = path.join(msRoot, d, "chrome-win64", "chrome.exe");
      if (fs.existsSync(exe)) return exe;
    }
  }
  return undefined;
}

const { chromium } = loadPlaywright();
const BASE_URL = process.argv[2] || "http://localhost:3000";

async function run() {
  const executablePath = findExecutablePath();
  const launchOpts = { headless: true, args: ["--no-proxy-server"] };
  if (executablePath) launchOpts.executablePath = executablePath;

  const browser = await chromium.launch(launchOpts);
  const results = [];

  try {
    // 1. Anonymous redirect checks
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 768 } });
    const page = await ctx.newPage();
    for (const r of ["/", "/student", "/institute", "/recruiter", "/admin"]) {
      await page.goto(`${BASE_URL}${r}`, { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(1500);
      const landed = new URL(page.url()).pathname;
      results.push({ test: `Anon redirect ${r}`, pass: landed === "/login", detail: landed });
    }

    // 2. Responsive check on /login (360x800, 390x844, 768x1024, 1366x768, 1920x1080)
    for (const [w, h] of [[360, 800], [390, 844], [768, 1024], [1366, 768], [1920, 1080]]) {
      await page.setViewportSize({ width: w, height: h });
      await page.goto(`${BASE_URL}/login`, { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(500);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      results.push({ test: `Responsive /login ${w}x${h}`, pass: !overflow, detail: `overflow=${overflow}` });
    }
    await ctx.close();

    // 3. Role Login Tests
    for (const [label, tab, id, pw, expectedPath] of [
      ["Student", "Student Portal", "EN101", "password123", "/student"],
      ["Institute Admin", "Institute Admin", "inst_admin@technology.edu", "password123", "/institute"],
      ["Super Admin", "Institute Admin", "admin@talentmatrix.com", "password123", "/admin"],
    ]) {
      const rCtx = await browser.newContext({ viewport: { width: 1366, height: 768 } });
      const rPage = await rCtx.newPage();
      await rPage.goto(`${BASE_URL}/login`, { waitUntil: "domcontentloaded" });
      await rPage.waitForTimeout(800);
      await rPage.getByRole("button", { name: tab }).click();
      await rPage.locator("form input").first().fill(id);
      await rPage.locator('input[type="password"]').first().fill(pw);
      await rPage.locator('button[type="submit"]').click();
      await rPage.waitForURL((u) => u.pathname === expectedPath, { timeout: 12000 }).catch(() => {});
      const landed = new URL(rPage.url()).pathname;
      results.push({ test: `${label} UI Login`, pass: landed === expectedPath, detail: landed });
      await rCtx.close();
    }
  } finally {
    await browser.close();
  }

  console.table(results);
  const failed = results.filter((r) => !r.pass);
  if (failed.length > 0) {
    process.exitCode = 1;
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
