import assert from "node:assert/strict";
import { mkdir, readFile } from "node:fs/promises";
import { chromium } from "playwright";

const origin = process.env.MODELER_URL || "http://127.0.0.1:6080";
const artifactFolder = "modeler-render-report";
for (let attempt = 0; attempt < 40; attempt++) {
  try {
    if ((await fetch(origin + "/healthz")).ok) break;
  } catch {}
  await new Promise(resolve => setTimeout(resolve, 500));
}
await mkdir(artifactFolder, { recursive: true });
const browser = await chromium.launch({ channel: process.env.MODELER_BROWSER });
try {
  const viewport = { width: 1100, height: 1150 };
  const page = await browser.newPage({ viewport, acceptDownloads: true });
  const second = await browser.newPage({ viewport });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto(origin + "/?lang=pt");
  const begin = performance.now();
  await page.getByRole("button", { name: "Iniciar sessão" }).click();
  const ready = page.getByRole("status").filter({ hasText: "Sessão conectada." });
  await ready.waitFor({ timeout: 40_000 });
  console.log("Start to Qt connection ms:", Math.round(performance.now() - begin));
  await second.goto(origin);
  await second.getByRole("button", { name: "Start session" }).click();
  await second.getByRole("status").filter({ hasText: "Another session is open." }).waitFor();
  assert.equal((await second.request.get(origin + "/session/export")).status(), 403);

  const canvas = page.locator("#display canvas");
  await canvas.waitFor();
  await page.waitForFunction(() => {
    const element = document.querySelector("#display canvas");
    if (!element || element.width < 900) return false;
    const pixel = element.getContext("2d").getImageData(85, 8, 1, 1).data;
    return pixel[3] > 0 && pixel[0] > 0 && pixel[0] < 100;
  });
  async function at(x, y) {
    const box = await canvas.boundingBox();
    return [box.x + x * box.width / 960, box.y + y * box.height / 680];
  }
  const corners = [[225, 200], [700, 200], [650, 475], [465, 395], [250, 480]];
  const before = await canvas.screenshot();
  const beginDrawing = performance.now();
  for (let i = 0; i < corners.length; i++) {
    await page.mouse.move(...await at(...corners[i]));
    await page.mouse.down();
    await page.mouse.move(...await at(...corners[(i + 1) % corners.length]), { steps: 4 });
    await page.mouse.up();
  }
  await page.waitForFunction(() => {
    const element = document.querySelector("#display canvas");
    const [red, green, blue] = element.getContext("2d").getImageData(460, 295, 1, 1).data;
    return red > 180 && green > 180 && blue > 180;
  });
  assert.ok(!(await canvas.screenshot()).equals(before));
  console.log("Pointer drawing to rendered surface ms:", Math.round(performance.now() - beginDrawing));

  await page.mouse.click(...await at(29, 20));
  await page.waitForTimeout(650);
  await page.screenshot({ path: artifactFolder + "/modelador-raio-linux.png", fullPage: true });
  await page.keyboard.press("Control+a");
  await page.keyboard.type("95");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => {
    const element = document.querySelector("#display canvas");
    const pixels = element.getContext("2d").getImageData(290, 250, 280, 110).data;
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i + 2] > 180 && pixels[i] < 30 && pixels[i + 1] < 30) return true;
    }
    return false;
  });
  await page.screenshot({ path: artifactFolder + "/modelador-linux-novnc.png", fullPage: true });
  await page.mouse.click(...await at(65, 20));
  const downloading = page.waitForEvent("download", { timeout: 10_000 });
  downloading.catch(() => {});
  const exportResponse = page.waitForResponse(response => response.url().endsWith("/session/export"));
  await page.getByRole("button", { name: "Baixar JSON" }).click();
  assert.equal((await exportResponse).status(), 200);
  const exportFile = JSON.parse(await readFile(await (await downloading).path(), "utf8"));
  assert.ok(exportFile.coords.length > 10);
  assert.equal(exportFile.coords.length, exportFile.connection_map.length);
  console.log("Nodes exported through the original model:", exportFile.coords.length);

  await page.getByRole("button", { name: "Tela cheia" }).click();
  await page.waitForFunction(() => Boolean(document.fullscreenElement));
  await page.evaluate(() => document.exitFullscreen());
  await page.getByRole("button", { name: "Encerrar sessão" }).click();
  await page.getByRole("status").filter({ hasText: "Sessão encerrada." }).waitFor();
  await second.bringToFront();
  const admission = second.waitForResponse(response => response.url().endsWith("/session/start"));
  await second.getByRole("button", { name: "Start session" }).click();
  assert.equal((await admission).status(), 201);
  const secondStatus = second.getByRole("status");
  try {
    await secondStatus.filter({ hasText: "Session connected." }).waitFor({ timeout: 30_000 });
  } catch (error) {
    console.error("Second visitor status:", await secondStatus.textContent());
    throw error;
  }
  await second.getByRole("button", { name: "Download JSON" }).click();
  await second.getByRole("status").filter({ hasText: "Generate a mesh" }).waitFor();
  await second.getByRole("button", { name: "End session" }).click();
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
