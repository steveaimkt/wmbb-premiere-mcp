// node seq_name.mjs list                       · 시퀀스 전체 (ID · 이름 · 길이초) 목록
// node seq_name.mjs rename <sequenceId> "<새 이름>" · 그 ID 시퀀스의 이름만 바꾼다 (내용은 건드리지 않음)
// 이유: backup_sequence 가 붙이는 라벨이 프리미어에 반영되지 않아 백업이 전부 「○○ 복사」로 쌓인다 (2026-12-19 · 3-3 편 복사본 6개)
// 백업 이름 규칙: 「<편> · 백업 · <단계>전 · <길이>」 예: 「3-3 · 백업 · 그래픽전 · 7m35s」 · 작업본은 원래 이름 유지
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const [,, mode, id = '', name = ''] = process.argv;
const b = new PremiereProBridge(); await b.initialize();
const esc = s => s.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
let r;
if (mode === 'rename') {
  if (!id || !name) { console.log('사용법: rename <sequenceId> "<새 이름>"'); process.exit(1); }
  r = await b.executeScript(`var id='${esc(id)}', nm='${esc(name)}', o={found:false};
for (var i=0;i<app.project.sequences.numSequences;i++){ var s=app.project.sequences[i];
  if (s.sequenceID===id){ o.found=true; o.before=s.name; s.name=nm; o.after=s.name; } }
return JSON.stringify(o);`);
} else {
  r = await b.executeScript(`var o=[]; for (var i=0;i<app.project.sequences.numSequences;i++){ var s=app.project.sequences[i];
  o.push({id:s.sequenceID, name:s.name, sec:Math.round(s.end/254016000000*100)/100}); } return JSON.stringify(o);`);
}
console.log(typeof r === 'string' ? r : JSON.stringify(r)); process.exit(0);
