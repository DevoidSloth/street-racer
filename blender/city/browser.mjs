// Launch whichever chromium is installed: playwright's own build when present, otherwise the newest cached one.
import { chromium } from 'playwright'; import fs from 'fs'; import os from 'os'
export async function launch(opts = {}) {
  let executablePath = chromium.executablePath()
  if (!fs.existsSync(executablePath)) {
    const root = os.homedir() + '/Library/Caches/ms-playwright', d = fs.readdirSync(root).filter(f => /^chromium-\d+$/.test(f)).sort().pop(), dir = `${root}/${d}`
    const sub = fs.readdirSync(dir).find(f => f.startsWith('chrome-mac')), app = fs.readdirSync(`${dir}/${sub}`).find(f => f.endsWith('.app')); executablePath = `${dir}/${sub}/${app}/Contents/MacOS/${app.slice(0, -4)}`
  }
  return chromium.launch({ headless: true, executablePath, args: ['--headless=new', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'], ...opts })
}
