// node add_transitions.mjs <spec.json 경로 | json 문자열>
// spec = {list:[{t:63.25, name:'크로스 디졸브(레거시)', frames:12}], audio:[{t:8.917, frames:2}], dry:false}
//   t = V1 에서 뒤 클립의 시작 시각(초) · 편집점 가운데에 붙는다 · 활성 시퀀스에만 걸린다 (set_active.mjs 먼저)
// ⚠️ 한국어판은 영문 이름(Cross Dissolve)을 넣으면 오류 없이 빈 전환이 붙는다 · 이름은 qe.project.getVideoTransitionList() 의 한국어 이름
//   쓴 것: 크로스 디졸브(레거시) · 검정으로 물들이기(레거시) · 오디오 지속 가감속
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
import fs from 'fs';
const arg = process.argv[2]; const spec = JSON.parse(fs.existsSync(arg) ? fs.readFileSync(arg, 'utf8') : arg);
const b = new PremiereProBridge(); await b.initialize();
const r = await b.executeScript(`
var spec = ${JSON.stringify(spec)}; var o = {items: [], done: [], err: []};
app.enableQE(); var s = qe.project.getActiveSequence(); o.seq = s.name;
function tcf(f){ var fr=f%24; return '00:00:00:'+(fr<10?'0':'')+fr; }
var vt = s.getVideoTrackAt(0), at = s.getAudioTrackAt(0);
function findItem(tr, t){ for (var i=0;i<tr.numItems;i++){ var it=tr.getItemAt(i); if (it.type!='Empty' && Math.abs(it.start.secs - t) < 0.03) return it; } return null; }
if (spec.listItems){ for (var i=0;i<Math.min(vt.numItems,6);i++){ var it=vt.getItemAt(i); o.items.push([it.type, it.name, it.start.secs, it.end.secs]); } }
for (var k=0;k<(spec.list||[]).length;k++){ var L=spec.list[k];
  try { var it = findItem(vt, L.t); if(!it){ o.err.push(['noitem',L.t]); continue; }
    var tr = qe.project.getVideoTransitionByName(L.name);
    if (!spec.dry) it.addTransition(tr, true, tcf(L.frames), '00;00;00;00', 0.5, false, true);
    o.done.push([L.t, L.name, L.frames]); } catch(e){ o.err.push([L.t, e.toString()]); } }
for (var k=0;k<(spec.audio||[]).length;k++){ var L=spec.audio[k];
  try { var it = findItem(at, L.t); if(!it){ o.err.push(['noaitem',L.t]); continue; }
    var tr = qe.project.getAudioTransitionByName('지속 가감속');
    if (!spec.dry) it.addTransition(tr, true, tcf(L.frames), '00;00;00;00', 0.5, false, true);
    o.done.push(['A', L.t, L.frames]); } catch(e){ o.err.push(['A',L.t, e.toString()]); } }
return JSON.stringify(o);`);
console.log(JSON.stringify(r)); process.exit(0);
