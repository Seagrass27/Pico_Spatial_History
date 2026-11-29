import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import crypto from 'node:crypto';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const packages=process.argv[2] || process.env.ICON_NODE_MODULES;
if(!packages)throw new Error('Pass a node_modules directory containing sharp');
const sharp=createRequire(import.meta.url)(path.join(packages,'sharp'));
const assert=(condition,message)=>{if(!condition)throw new Error(message)};
const res=path.join(root,'app/src/main/res');
const images={};
for(const file of ['drawable/icon_launcher_background.png','drawable/icon_3d_layer_0.png',
    'drawable/icon_3d_layer_1.png','drawable/icon_3d_sdf_0.png','drawable/icon_3d_sdf_1.png',
    'mipmap-anydpi/ic_spatial_launcher.png']){
    const bytes=await fs.readFile(path.join(res,file));
    const metadata=await sharp(bytes).metadata();
    assert(metadata.width===1024&&metadata.height===1024,`Invalid size: ${file}`);
    assert(bytes.length<=4*1024*1024,`Icon exceeds 4MB: ${file}`);
    images[file]=await sharp(bytes).ensureAlpha().raw().toBuffer();
}
const base=images['drawable/icon_3d_layer_0.png'];
const face=images['drawable/icon_3d_layer_1.png'];
const flat=images['drawable/icon_launcher_background.png'];
const sdf=images['drawable/icon_3d_sdf_1.png'];
const original=await sharp(path.join(root,'assets/app_icon/source-base.png')).ensureAlpha().raw().toBuffer();
let opaqueBase=0,transparentFace=0,solidFace=0,protectedPixels=0;
for(let y=0;y<1024;y++)for(let x=0;x<1024;x++){
    const i=(y*1024+x)*4;
    opaqueBase+=base[i+3]===255;
    transparentFace+=face[i+3]===0;
    solidFace+=face[i+3]===255;
    assert((sdf[i]>=128)===(face[i+3]>=128),'SDF silhouette differs from foreground');
    assert(sdf[i]===sdf[i+1]&&sdf[i]===sdf[i+2]&&sdf[i]===sdf[i+3],'SDF must match template RGBA encoding');
    if(Math.hypot(x-511.5,y-511.5)>=490||(x>=96&&x<144&&y>=646&&y<734)){
        protectedPixels++;
        for(let c=0;c<4;c++)assert(flat[i+c]===original[i+c],`Protected pixel changed: ${x},${y}`);
    }
    if(Math.hypot(x-511.5,y-511.5)>489)assert(face[i+3]===0,'Foreground exceeds safe circle');
    if(x>=229&&x<=366&&y>=755&&y<=902)assert(face[i+3]===0,'Removed inset diagram or label remains');
}
assert(opaqueBase===1024*1024,'Base is not opaque');
assert(transparentFace>600000&&solidFace>230000,'Invalid map cutout or undersized China subject');
assert(flat.equals(images['mipmap-anydpi/ic_spatial_launcher.png']),'Flat compatibility icon differs');
const xml=await fs.readFile(path.join(res,'values/drawables_3d.xml'),'utf8');
for(const id of ['icon_3d_layer_0','icon_3d_layer_1','icon_3d_sdf_0','icon_3d_sdf_1'])assert(xml.includes(`@drawable/${id}`),`Missing layer registration: ${id}`);
assert(xml.indexOf('@drawable/icon_3d_layer_1')<xml.indexOf('@drawable/icon_3d_layer_0'),'Foreground must precede opaque base (official template order)');
assert(xml.indexOf('@drawable/icon_3d_sdf_1')<xml.indexOf('@drawable/icon_3d_sdf_0'),'SDF order must match foreground-first layer order');
const report=JSON.parse(await fs.readFile(path.join(root,'assets/app_icon/icon-build-report.json'),'utf8'));
const geo=await fs.readFile(path.join(root,'assets/basemap/中国_省.geojson'));
assert(report.sourceSha256===crypto.createHash('sha256').update(geo).digest('hex'),'Icon is based on stale China geometry');
assert(report.provinceCount===34&&report.hasTaiwan,'China coverage is incomplete');
assert(report.southSeaInsetOmitted===true,'Removed inset was reintroduced');
assert(report.fit.mainlandWidthPixels>=850,'China subject is too small compared with original icon');
console.log(JSON.stringify({result:'PASS',layers:2,provinceCount:34,protectedPixels,opaqueBase,transparentFace,solidFace}));
