import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { chromium } from 'playwright';

const base = new URL('./docs/', import.meta.url);
const types = {
  'index.html':'text/html',
  'style.css':'text/css',
  'favicon.svg':'image/svg+xml',
  'app.mjs':'text/javascript',
  'mesh.mjs':'text/javascript',
  'presets.json':'application/json',
};
const fileRoot = '/Modelador_Geometrico/';
const captures = process.env.MODELER_CAPTURE_DIR;

test('the browser explorer works at desktop and mobile sizes', async () => {
  const server = createServer(async (request, response) => {
    const path = request.url.split('?')[0];
    const file = path === fileRoot ? 'index.html' : path.slice(fileRoot.length);
    if (!path.startsWith(fileRoot) || !Object.hasOwn(types,file)) {
      response.writeHead(404).end();
      return;
    }
    try {
      response.writeHead(200, { 'Content-Type':types[file] + '; charset=utf-8' });
      response.end(await readFile(new URL(file,base)));
    } catch { response.end(); }
  });
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const url = process.env.MODELER_URL || `http://127.0.0.1:${server.address().port}${fileRoot}`;
  let browser;

  async function open(options) {
    const context = await browser.newContext(options);
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    page.on('response', response => { if (response.status() >= 400) errors.push(String(response.status())); });
    await page.goto(url);
    await page.getByText('Mesh ready to inspect or export.').waitFor();
    return { context, page, errors };
  }

  try {
    browser = await chromium.launch({ channel:process.env.MODELER_BROWSER });
    const options = {viewport:{width:1440,height:1050}};
    if (process.env.MODELER_VIDEO_DIR) {
      options.recordVideo = {dir:process.env.MODELER_VIDEO_DIR,size:{width:1440,height:1050}};
    }
    const desktop = await open(options);
    const { page } = desktop;
    const video = page.video();
    const canvas = page.locator('canvas');
    const picture = () => canvas.evaluate(element => element.toDataURL());
    assert.equal(await page.locator('#vertices').textContent(),'240');
    assert.equal(await page.locator('#edges').textContent(),'448');
    if (captures) await page.screenshot({path:join(captures,'Modeler-web.png')});
    if (video) await page.waitForTimeout(1500);
    const initial = await picture();
    await page.getByLabel('Outline').selectOption('concave');
    assert.equal(await page.locator('#vertices').textContent(),'220');
    await page.getByLabel('Show surface triangles').check();
    assert.notEqual(initial,await picture());
    const beforeOrbit = await picture();
    const box = await canvas.boundingBox();
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2 + 75, box.y + box.height / 2 + 45,{steps:18});
    await page.mouse.up();
    assert.notEqual(beforeOrbit,await picture());
    await canvas.press('ArrowLeft');
    await page.getByRole('button',{name:'Zoom in'}).click();
    await page.getByRole('button',{name:'Reset view'}).click();
    if (video) await page.waitForTimeout(1300);
    await page.getByLabel('Grid spacing').fill('0.25');
    await page.getByRole('button',{name:'Generate mesh'}).click();
    assert.equal(await page.locator('#vertices').textContent(),'880');
    if (video) await page.waitForTimeout(1300);
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button',{ name:'Export mesh JSON' }).click(),
    ]);
    const json = JSON.parse(await readFile(await download.path(),'utf8'));
    assert.equal(json.coords.length,880);
    assert.equal(json.connection_map.length,880);
    assert.equal(download.suggestedFilename(),'concave-mesh.json');
    if (video) await page.waitForTimeout(1000);
    await page.getByLabel('Grid spacing').fill('0');
    await page.getByRole('button',{name:'Generate mesh'}).click();
    await page.getByText('Enter a finite spacing greater than zero.').waitFor();
    assert.equal(await page.locator('#vertices').textContent(),'880');
    await page.getByLabel('Grid spacing').fill('0.075');
    await page.getByRole('button',{name:'Generate mesh'}).click();
    assert.ok(Number((await page.locator('#vertices').textContent()).replaceAll(',','')) > 9000);
    await page.getByRole('button',{name:'Top view'}).click();
    await page.getByLabel('Outline').selectOption('custom');
    const points = page.getByLabel('Polygon coordinates');
    await points.fill('0,0\n2,0\n2,2\n0,2');
    await page.getByLabel('Grid spacing').fill('0.5');
    await page.getByRole('button',{name:'Generate mesh'}).click();
    assert.equal(await page.locator('#vertices').textContent(),'16');
    await points.fill('0,0\n2,2\n2,0\n0,2');
    await page.getByRole('button',{name:'Generate mesh'}).click();
    await page.getByText('The polygon edges must not cross or touch each other.').waitFor();
    assert.equal(await page.locator('#vertices').textContent(),'16');
    await page.getByLabel('Show vertices and connections').uncheck();
    assert.deepEqual(desktop.errors,[]);
    await desktop.context.close();
    if (video) await video.saveAs(join(captures,'Modeler-demo.webm'));

    for (const width of [320,390,768,1280,1920]) {
      const mobile = await open({viewport:{width,height:900},hasTouch:width < 500});
      assert.equal(await mobile.page.evaluate(() => document.documentElement.scrollWidth),width);
      await mobile.page.getByLabel('Outline').selectOption('split');
      assert.equal(await mobile.page.locator('#faces').textContent(),'2');
      assert.equal(await mobile.page.locator('#vertices').textContent(),'240');
      if (width === 390 && captures) await mobile.page.screenshot({path:join(captures,'Modeler-mobile.png'),fullPage:true});
      assert.deepEqual(mobile.errors,[]);
      await mobile.context.close();
    }
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
});
