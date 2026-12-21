// Fetch FCC filing pages (Cloudflare-challenged for curl) with real Chrome; save HTML + list exhibit links.
// usage: npm i playwright-core && node tools/fcc.mjs [FCC-ID]
import { chromium } from 'playwright-core'
import { writeFileSync, mkdirSync } from 'node:fs'
const id = process.argv[2] || '2BSR6-SR116'
mkdirSync('docs/fcc', { recursive: true })
const browser = await chromium.launch({ channel: 'chrome', headless: false, args: ['--window-position=3000,3000'] })
const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } })
const page = await ctx.newPage()
for (const url of [`https://fccid.io/${id}`, `https://fcc.report/FCC-ID/${id}`]) {
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 })
    for (let i = 0; i < 12; i++) { const t = await page.title(); if (!/just a moment|attention/i.test(t)) break; await page.waitForTimeout(2500) }
    const html = await page.content()
    const host = new URL(url).host
    writeFileSync(`docs/fcc/${host}.html`, html)
    const links = await page.$$eval('a', as => as.map(a => ({ t: a.textContent.trim().slice(0, 80), h: a.href })).filter(l => /photo|manual|schematic|block|report|attestation|label|letter|pdf/i.test(l.t + l.h)))
    console.log(JSON.stringify({ url, title: await page.title(), links: links.slice(0, 40) }, null, 1))
  } catch (e) { console.log('ERR', url, e.message) }
}
await browser.close()
