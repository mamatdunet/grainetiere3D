// Draws the two pictures of the interactive map from the coloured model of the site itself: the abbey today, rebuilt, and with the Projet 2030.
//   node minimap_color.mjs <address of the built site> <folder> [today rebuilt projet: only these]
// Seen from the south-west, along the axes of the buildings; the projection is written next to the pictures for the
// page. Without the trees, which would hide the buildings: only what grows low or on the walls. Then minimap_cut.py.
import { writeFileSync, mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';

const { chromium } = createRequire('/opt/node22/lib/node_modules/')('playwright');
const [, , site, folder, ...only] = process.argv;
mkdirSync(folder, { recursive: true });
const MAP = { width: 880, height: 640, scale: 6.9152, left: -72.865, high: -55.4, pad: 18, axis: -0.3316 };
const SHARP = 2;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--ignore-gpu-blocklist', '--disable-web-security'] });
const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
page.setDefaultTimeout(180_000);
page.on('pageerror', (error) => console.log('ERREUR', error.message.slice(0, 300)));
await page.route('**/assets/color-*.js', async (route) => {
  const answer = await route.fetch();
  let code = await answer.text();
  const change = (from, to) => {
    if (!from.test(code)) throw new Error(`plus rien à changer : ${from}`);
    code = code.replace(from, to);
  };
  // No haze: the eye is very far.
  change(/vec3 brume\(vec3 c,vec3 p\)\{[^}]*\}/, 'vec3 brume(vec3 c,vec3 p){return c;}');
  // No crowns: what is left grows on the ground or on the walls.
  change(/if\(cache\(c\)\|\|vide\(c\)\)\{gl_Position/, 'if(cache(c)||vide(c)||c.z>GROWTH||enUV(c.xy).x<-27.||enUV(c.xy).y<-19.){gl_Position');
  code = code.replaceAll('GROWTH', '3.2');
  await route.fulfill({ response: answer, body: code });
});
await page.addInitScript(() => {
  localStorage.setItem('guideSeen', '1');
  const wait = setInterval(() => {
    const scene = window.__nuage?.color.scene;
    if (scene) { clearInterval(wait); scene.draw = () => false; }
  }, 20);
});
await page.goto(`${site}/?detail=1&drone=1`);
await page.waitForFunction(() => window.__nuage?.cloud);
await page.evaluate(() => document.getElementById('enter-drone').click());
await page.waitForFunction(() => __nuage.color.scene?.church);
await page.evaluate(() => __nuage.color.scene.wantProject());
await page.waitForFunction(() => __nuage.color.scene.project);
for (const state of only.length ? only : ['today', 'rebuilt', 'projet']) {
  for (const ground of [true, false]) {
    const url = await page.evaluate(({ state, ground, MAP, SHARP }) => {
      const { renderer, drone, color: { scene: model } } = window.__nuage;
      drone.held = true;
      drone.lap = state;
      model.raiseChurch({ today: null, rebuilt: 'all', projet: 'projet' }[state]);
      model.castShadows();
      const [W, H] = [MAP.width * SHARP, MAP.height * SHARP];
      const target = new model.target.constructor(W, H, { samples: 4 });
      // Shades kept to the near ground, the buildings and the low plants.
      const hidden = [];
      const box = model.churchParts.box.lo.value;
      model.scene.traverse((object) => {
        if (!object.isMesh) return;
        const { geometry, material } = object;
        const near = [material].flat()[0].uniforms?.lo?.value === box;
        const isGround = geometry.boundingBox && geometry.boundingBox.min.x === -50 && geometry.boundingBox.max.y === 55;
        if (!near || (isGround && !ground)) { if (object.visible) { hidden.push(object); object.visible = false; } }
      });
      const shop = model.openRooms.get('boutique');
      if (shop) shop.group.visible = state !== 'rebuilt';
      const eye = model.camera.clone();
      // Along the abbey's axes, the eye looks towards (1, 1, -1): a true isometric view.
      const DISTANCE = 500;
      const [c, s] = [Math.cos(MAP.axis), Math.sin(MAP.axis)];
      const world = (u, v, z) => [u * c - v * s, u * s + v * c, z];
      eye.up.set(0, 0, 1);
      eye.position.set(...world(-DISTANCE, -DISTANCE, DISTANCE));
      eye.lookAt(0, 0, 0);
      eye.updateMatrixWorld();
      // On the map, a metre upwards measures 1; in an orthographic view, cos(35.26°).
      const k = Math.sqrt(2 / 3);
      const [x0, x1] = [MAP.left - MAP.pad / MAP.scale, MAP.left + (MAP.width - MAP.pad) / MAP.scale].map((n) => n * k);
      const [y0, y1] = [-(MAP.high - MAP.pad / MAP.scale), -(MAP.high + (MAP.height - MAP.pad) / MAP.scale)].map((n) => n * k);
      const [n, f] = [1, 2000];
      eye.projectionMatrix.set(2 / (x1 - x0), 0, 0, -(x1 + x0) / (x1 - x0), 0, 2 / (y0 - y1), 0, -(y0 + y1) / (y0 - y1), 0, 0, -2 / (f - n), -(f + n) / (f - n), 0, 0, 0, 1);
      eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert();
      model.camera.position.copy(eye.position);
      model.uniforms.expo.value = 0.66;
      model.uniforms.pas0.value = (x1 - x0) / W / (DISTANCE * Math.sqrt(3));
      renderer.setRenderTarget(target);
      renderer.setClearColor(0, 0);
      renderer.clear();
      renderer.render(model.scene, eye);
      const bytes = new Uint8Array(W * H * 4);
      renderer.readRenderTargetPixels(target, 0, 0, W, H, bytes);
      target.dispose();
      for (const object of hidden) object.visible = true;
      const canvas = document.createElement('canvas');
      [canvas.width, canvas.height] = [W, H];
      const picture = new ImageData(W, H);
      for (let y = 0; y < H; y++) picture.data.set(bytes.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
      canvas.getContext('2d').putImageData(picture, 0, 0);
      return canvas.toDataURL('image/png');
    }, { state, ground, MAP, SHARP });
    writeFileSync(`${folder}/${state}-${ground ? 'ground' : 'walls'}.png`, Buffer.from(url.split(',')[1], 'base64'));
  }
}
writeFileSync(`${folder}/minimap.json`, JSON.stringify(MAP));
await browser.close();
