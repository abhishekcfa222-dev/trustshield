import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const BASE = "http://127.0.0.1:8080";
const OUT = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/b6473f86-719d-43e7-a92e-d8ce36b8eace/screenshots";
fs.mkdirSync(OUT, { recursive: true });

const routes = [
  { name: "pay", path: "/" },
  { name: "analyst", path: "/ts/analyst" },
  { name: "intel", path: "/ts/intel" },
  { name: "insights", path: "/ts/insights" },
];

const errors = [];
const failedResponses = [];

const browser = await chromium.launch({ headless: true });
try {
  // Desktop (1280x800) Light & Dark
  for (const theme of ["light", "dark"]) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(`[desktop-${theme}] pageerror: ${e.message}`));
    page.on("response", (r) => {
      if (r.status() >= 400) failedResponses.push(`[desktop-${theme}] ${r.status()} ${r.url()}`);
    });
    await page.addInitScript((t) => localStorage.setItem("ts-theme", t), theme);
    for (const rt of routes) {
      await page.goto(BASE + rt.path, { waitUntil: "networkidle" });
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(OUT, `desktop_${theme}_${rt.name}.png`), fullPage: false });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      if (overflow) errors.push(`[desktop-${theme}] horizontal overflow on ${rt.path}`);
    }
    await ctx.close();
  }

  // Mobile (iPhone 390x844) Light & Dark
  for (const theme of ["light", "dark"]) {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(`[mobile-${theme}] pageerror: ${e.message}`));
    page.on("response", (r) => {
      if (r.status() >= 400) failedResponses.push(`[mobile-${theme}] ${r.status()} ${r.url()}`);
    });
    await page.addInitScript((t) => localStorage.setItem("ts-theme", t), theme);
    for (const rt of routes) {
      await page.goto(BASE + rt.path, { waitUntil: "networkidle" });
      await page.waitForTimeout(350);
      await page.screenshot({ path: path.join(OUT, `mobile_${theme}_${rt.name}.png`), fullPage: false });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      if (overflow) errors.push(`[mobile-${theme}] horizontal overflow on ${rt.path}`);
    }
    await ctx.close();
  }
} finally {
  await browser.close();
}

console.log(JSON.stringify({ screenshotsDir: OUT, totalScreenshots: 16, errors, failedResponses }, null, 2));
if (errors.length || failedResponses.length) process.exit(1);
