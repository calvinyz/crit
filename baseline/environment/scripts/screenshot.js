const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

async function screenshot(htmlPath, outputPath) {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });

  const page = await browser.newPage();

  // Standard UI-Bench viewport
  await page.setViewportSize({ width: 1440, height: 900 });

  // Load local HTML file
  const absolutePath = path.resolve(htmlPath);
  await page.goto(`file://${absolutePath}`, {
    waitUntil: 'networkidle',
    timeout: 30000
  });

  // Wait for fonts and animations to settle
  await page.waitForTimeout(2000);

  // Full page screenshot
  await page.screenshot({
    path: outputPath,
    fullPage: true,
    type: 'png'
  });

  // Also capture above-the-fold separately for quick review
  const aboveTheFold = outputPath.replace('.png', '_atf.png');
  await page.screenshot({
    path: aboveTheFold,
    fullPage: false,
    type: 'png'
  });

  await browser.close();
  console.log(`Screenshot saved: ${outputPath}`);
}

const [,, htmlPath, outputPath] = process.argv;
if (!htmlPath || !outputPath) {
  console.error('Usage: node screenshot.js <html_path> <output_path>');
  process.exit(1);
}

screenshot(htmlPath, outputPath).catch(err => {
  console.error('Screenshot failed:', err);
  process.exit(1);
});
