import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import crypto from 'node:crypto';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const arg = (key, fallback) => args.includes(key) ? args[args.indexOf(key) + 1] : fallback;
const nodeModules = arg('--node-modules', process.env.ICON_NODE_MODULES);
if (!nodeModules) throw new Error('Pass --node-modules <directory containing sharp>');
const require = createRequire(import.meta.url);
const sharp = require(path.join(nodeModules, 'sharp'));
const python = arg('--python', process.env.ICON_PYTHON || 'python3');
const output = path.resolve(arg('--out', path.join(root, 'artifacts/app_icon')));
await fs.mkdir(output, {recursive: true});
const work = await fs.mkdtemp(path.join(os.tmpdir(), 'spatial-history-icon-'));
const geometryPath = path.join(work, 'geometry.json');
execFileSync(python, [path.join(root, 'tools/app_icon_geometry.py'), 'geometry', geometryPath]);
const geo = JSON.parse(await fs.readFile(geometryPath, 'utf8'));
const originalPath = path.join(root, 'assets/app_icon/source-base.png');
const cleanPath = path.join(root, 'assets/app_icon/parchment-inpaint.png');
const original = await sharp(originalPath).ensureAlpha().raw().toBuffer();
const clean = await sharp(cleanPath).resize(1024, 1024).ensureAlpha().raw().toBuffer();
const plate = Buffer.alloc(1024 * 1024 * 4);
let preservedPixels = 0;
for (let y = 0; y < 1024; y++) for (let x = 0; x < 1024; x++) {
    const i = (y * 1024 + x) * 4;
    const r = Math.hypot(x - 511.5, y - 511.5);
    const seal = x >= 96 && x < 144 && y >= 646 && y < 734;
    const mix = seal ? 0 : Math.max(0, Math.min(1, (490 - r) / 2));
    if (mix === 0) preservedPixels++;
    for (let c = 0; c < 3; c++) plate[i+c] = Math.round(original[i+c]*(1-mix) + clean[i+c]*mix);
    plate[i+3] = 255;
}
const platePng = await sharp(plate, {raw:{width:1024,height:1024,channels:4}}).png().toBuffer();
const svg = content => Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">${content}</svg>`);
const maskSvg = svg(`<path d="${geo.chinaPath}" fill="white" fill-rule="evenodd" stroke="white" stroke-width="2.2" stroke-linejoin="round"/><path d="${geo.auxiliaryPath}" fill="none" stroke="white" stroke-width="1.8"/>`);
const mask = await sharp(maskSvg).png().toBuffer();
const ink = svg(`<path d="${geo.chinaPath}" fill="none" stroke="#62451f" stroke-width="2.2" stroke-linejoin="round"/><path d="${geo.provincePath}" fill="none" stroke="#836437" stroke-opacity="0.82" stroke-width="0.9" stroke-linejoin="round"/><path d="${geo.auxiliaryPath}" fill="none" stroke="#62451f" stroke-width="1.8"/>`);
const face = await sharp(platePng).modulate({brightness:1.045,saturation:1.08})
    .composite([{input:ink}]).png().toBuffer();
const foreground = await sharp(face).composite([{input:mask,blend:'dest-in'}]).png().toBuffer();
const flat = await sharp(platePng).composite([{input:foreground}]).png().toBuffer();
const alphaFile = path.join(work, 'alpha.raw');
await fs.writeFile(alphaFile, await sharp(foreground).extractChannel('alpha').raw().toBuffer());
const sdfFile = path.join(work, 'sdf.raw');
execFileSync(python, [path.join(root, 'tools/app_icon_geometry.py'), 'sdf', sdfFile, '--alpha', alphaFile]);
// The official 0.13 template stores the same distance value in R, G, B and A.
const distance = await fs.readFile(sdfFile);
const sdfPixels = Buffer.alloc(1024*1024*4);
for(let i=0;i<distance.length;i++)sdfPixels.fill(distance[i],i*4,i*4+4);
const sdf = await sharp(sdfPixels, {raw:{width:1024,height:1024,channels:4}}).png().toBuffer();
for (const [name, image] of Object.entries({
    'icon_3d_layer_0.png':platePng, 'icon_3d_layer_1.png':foreground,
    'icon_3d_sdf_1.png':sdf, 'icon_launcher_background.png':flat,
    'ic_spatial_launcher.png':flat,
})) await fs.writeFile(path.join(output, name), image);
await fs.copyFile(path.join(root,'app/src/main/res/drawable/icon_3d_sdf_0.png'), path.join(output,'icon_3d_sdf_0.png'));
await fs.writeFile(path.join(output, 'china-source-geometry.svg'), svg(`<path d="${geo.chinaPath}" fill="#e4ca8b" fill-rule="evenodd" stroke="#62451f" stroke-width="1.8"/><path d="${geo.provincePath}${geo.auxiliaryPath}" fill="none" stroke="#62451f" stroke-width="0.8"/>`));
const sha = buffer => crypto.createHash('sha256').update(buffer).digest('hex');
const {chinaPath, provincePath, auxiliaryPath, ...provenance} = geo;
await fs.writeFile(path.join(output, 'icon-build-report.json'), JSON.stringify({
    ...provenance, originalSha256:sha(await fs.readFile(originalPath)),
    inpaintSha256:sha(await fs.readFile(cleanPath)), preservedPixels,
    inpaintMethod:'Built-in image_gen removes old artwork only. China outline/provinces/islands/auxiliary lines are generated from source GeoJSON, never AI geography.',
    layers:'Opaque original-style plate + transparent geographic cutout; system-owned shadows/highlights/parallax, no baked effects.',
    sdf:{zeroLevel:0.5,rangePixels:64,channels:'R=G=B=A, matching official 0.13 template'},
    arrayOrder:['foreground_1','background_0'],
}, null, 2));
if (args.includes('--apply')) {
    const drawable = path.join(root, 'app/src/main/res/drawable');
    for (const name of ['icon_3d_layer_0.png','icon_3d_layer_1.png','icon_3d_sdf_1.png','icon_launcher_background.png']) {
        await fs.copyFile(path.join(output,name), path.join(drawable,name));
    }
    await fs.copyFile(path.join(output,'ic_spatial_launcher.png'), path.join(root,'app/src/main/res/mipmap-anydpi/ic_spatial_launcher.png'));
    await fs.copyFile(path.join(output,'icon-build-report.json'), path.join(root,'assets/app_icon/icon-build-report.json'));
}
console.log(JSON.stringify({output,provinceCount:geo.provinceCount,sourceSha256:geo.sourceSha256,preservedPixels}));
await fs.rm(work,{recursive:true,force:true});
