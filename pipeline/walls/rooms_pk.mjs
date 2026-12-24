import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder as E } from '../../app/node_modules/meshoptimizer/meshopt_encoder.js';
await E.ready;const M='../../app/src/color';const plans=JSON.parse(readFileSync('ro/salles.json'));
for (const r of plans) if (['saint-benoit','boutique','entree-boutique','salle-capitulaire','meubles-capitulaire','passage'].includes(r.f)) {
 const v=E.encodeVertexBuffer(new Uint8Array(readFileSync(`ro/${r.f}.v`)),r.v,12),i=E.encodeIndexBuffer(new Uint8Array(readFileSync(`ro/${r.f}.i`)),r.i,4);r.t=[v.length,i.length];writeFileSync(`${M}/${r.f}.bin`,Buffer.concat([v,i])); }
writeFileSync(`${M}/salles.json`,JSON.stringify(plans));
