// node set_active.mjs [sequenceId]  · 인자 없으면 지금 활성 시퀀스만 알려 준다 · QE(전환 · 프레임)는 활성 시퀀스에만 걸린다
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const b = new PremiereProBridge(); await b.initialize();
const id = process.argv[2] || '';
const r = await b.executeScript(`var id='${id}', ok=false; if (id) for (var i=0;i<app.project.sequences.numSequences;i++){ var s=app.project.sequences[i]; if (s.sequenceID===id){ app.project.activeSequence=s; ok=true; } } var a=app.project.activeSequence; return JSON.stringify({set:ok, active:a.sequenceID, name:a.name});`);
console.log(JSON.stringify(r)); process.exit(0);
