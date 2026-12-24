import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { MeshoptDecoder as D } from '../../app/node_modules/meshoptimizer/meshopt_decoder.mjs';
await D.ready;const M='../../app/src/color';mkdirSync('rm',{recursive:true});
for (const r of JSON.parse(readFileSync(`${M}/salles.json`))) { const b=new Uint8Array(readFileSync(`${M}/${r.f}.bin`));const [x,y]=r.t;
 const v=new Uint8Array(r.v*12),i=new Uint8Array(r.i*4);D.decodeVertexBuffer(v,r.v,12,b.subarray(0,x));D.decodeIndexBuffer(i,r.i,4,b.subarray(x,x+y));writeFileSync(`rm/${r.f}.v`,v);writeFileSync(`rm/${r.f}.i`,i);console.log(r.f,b.length,x+y); }
