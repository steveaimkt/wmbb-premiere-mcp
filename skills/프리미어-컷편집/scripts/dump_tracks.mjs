// node dump_tracks.mjs <sequenceId> <out.json>  · list_sequence_tracks(compact:false) 전체를 파일로 (자막 · 전환 · 그래픽 전에 매번 다시 뽑는다)
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const { PremiereProTools } = await import(BR + '/dist/tools/index.js');
import fs from 'fs';
const b = new PremiereProBridge(); await b.initialize();
const t = new PremiereProTools(b);
const r = await t.executeTool('list_sequence_tracks', { sequenceId: process.argv[2], includeSourceTimes: true, compact: false });
const j = typeof r === 'string' ? JSON.parse(r) : r;
fs.writeFileSync(process.argv[3], JSON.stringify(j));
console.log(JSON.stringify(j.verify), j.videoTracks?.[0]?.clipCount);
process.exit(0);
