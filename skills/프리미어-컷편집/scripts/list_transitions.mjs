// node list_transitions.mjs <seqId> [remove <v|a> <idx>]  · V1 · A1 전환 목록 (시작 · 끝 · 이름) · 지우기
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const b = new PremiereProBridge(); await b.initialize();
const [id, op='', tr='', idx='-1'] = process.argv.slice(2);
const r = await b.executeScript(`
var seq=null; for (var i=0;i<app.project.sequences.numSequences;i++){ if(app.project.sequences[i].sequenceID==='${id}') seq=app.project.sequences[i]; }
function L(t){ var o=[]; if(!t.transitions) return 'none'; for(var k=0;k<t.transitions.numItems;k++){ var x=t.transitions[k]; o.push([k, x.name, Math.round(x.start.seconds*1000)/1000, Math.round(x.end.seconds*1000)/1000]); } return o; }
var msg='';
if('${op}'==='remove'){ var T=('${tr}'==='v'?seq.videoTracks[0]:seq.audioTracks[0]); var x=T.transitions[${idx}]; msg=x.name+' '+x.start.seconds; try{ x.remove(true,true); msg+=' removed'; }catch(e){ msg+=' ERR '+e; } }
return JSON.stringify({msg:msg, v:L(seq.videoTracks[0]), a:L(seq.audioTracks[0])});`);
console.log(JSON.stringify(r)); process.exit(0);
