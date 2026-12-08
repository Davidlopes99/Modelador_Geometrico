import assert from "node:assert/strict";
import { chromium } from "playwright";

const origin = "http://127.0.0.1:6080";
await poll(async () => (await fetch(origin + "/vnc_lite.html")).ok);
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1100, height: 800 } });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const begin = performance.now();
  await page.goto(origin + "/vnc_lite.html?autoconnect=1&resize=scale");
  const canvas = page.locator("canvas");
  await canvas.waitFor({ timeout: 45000 });
  await poll(async () => canvas.evaluate(element => {
    if (element.width < 900) return false;
    const rgba = element.getContext("2d").getImageData(85, 8, 1, 1).data;
    // The untouched OpenGL canvas is black. The Qt toolbar above it is charcoal.
    return rgba[3] > 0 && rgba[0] > 0 && rgba[0] < 100;
  }));
  console.log("Qt framebuffer ready after ms:", Math.round(performance.now() - begin));
  const before = await canvas.screenshot();
  const box = await canvas.boundingBox();
  const beginDrag = performance.now();
  await page.mouse.move(box.x + box.width * 0.25, box.y + box.height * 0.35);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.60, box.y + box.height * 0.64, { steps: 8 });
  await page.mouse.up();
  await poll(async () => !(await canvas.screenshot()).equals(before));
  console.log("Browser mouse input to changed framebuffer ms:", Math.round(performance.now() - beginDrag));
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}

async function poll(probe) {
  let lastError;
  for (let attempt = 0; attempt < 45; attempt++) {
    try {
      if (await probe()) return;
    } catch (error) {
      lastError = error;
    }
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  throw new Error("The original Qt window did not respond in the browser", { cause: lastError });
}
