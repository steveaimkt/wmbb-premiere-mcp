// node seq_delete.mjs <sequenceId> [<sequenceId> ...]
// 검증을 통과한 백업 시퀀스만 지운다 (사용자 허락을 받은 뒤에)
// 안전장치: 이름에 「 · 백업 · 」 이 없거나, 지금 열린(활성) 시퀀스면 지우지 않는다 · 시퀀스만 지우고 미디어 · 렌더 파일은 건드리지 않는다
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const ids = process.argv.slice(2);
if (!ids.length) { console.log('사용법: seq_delete.mjs <sequenceId> ...'); process.exit(1); }
const b = new PremiereProBridge(); await b.initialize();
const r = await b.executeScript(`var ids=${JSON.stringify(ids)}, out=[];
var act = app.project.activeSequence ? app.project.activeSequence.sequenceID : '';
for (var k=0;k<ids.length;k++){ var id=ids[k], hit=null;
  for (var i=0;i<app.project.sequences.numSequences;i++){ var s=app.project.sequences[i]; if (s.sequenceID===id) hit=s; }
  if (!hit){ out.push({id:id, result:'없음'}); continue; }
  if (hit.name.indexOf(' · 백업 · ')<0){ out.push({id:id, name:hit.name, result:'거부: 백업 이름 아님'}); continue; }
  if (id===act){ out.push({id:id, name:hit.name, result:'거부: 지금 열린 시퀀스'}); continue; }
  var ok=false; try { ok = app.project.deleteSequence(hit); } catch(e){ out.push({id:id, name:hit.name, result:'오류 '+e}); continue; }
  out.push({id:id, name:hit.name, result: ok ? '지움' : '실패'});
}
return JSON.stringify(out);`);
console.log(typeof r === 'string' ? r : JSON.stringify(r)); process.exit(0);
