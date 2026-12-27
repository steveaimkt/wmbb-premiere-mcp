// node frames.mjs <출력접두어> t1 t2 ...  · 활성 시퀀스의 실제 합성 화면(그래픽 · 전환 · 자막 포함)을 png 로 · export_frame 도구는 시각이 틀릴 때가 있어 이것을 쓴다
// 24fps 기준 · 찍기 전에 set_active.mjs 로 대상 시퀀스를 확인한다 (사용자이 다른 시퀀스를 열어 두었을 수 있다)
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const [,, prefix, ...ts] = process.argv;
const b = new PremiereProBridge(); await b.initialize();
const r = await b.executeScript(`app.enableQE(); var s=qe.project.getActiveSequence(); var ts=${JSON.stringify(ts.map(Number))}; var o=[];
function tc(x){ var f=Math.round(x*24); var h=Math.floor(f/86400), m=Math.floor(f/1440)%60, sec=Math.floor(f/24)%60, fr=f%24; function p(n){return (n<10?'0':'')+n;} return p(h)+':'+p(m)+':'+p(sec)+':'+p(fr); }
for (var i=0;i<ts.length;i++){ var p='${prefix}_'+ts[i]; try{ app.project.activeSequence.setPlayerPosition(String(Math.round(ts[i]*254016000000))); s.exportFramePNG(tc(ts[i]), p); o.push([ts[i], tc(ts[i]), p]); }catch(e){ o.push([ts[i], e.toString()]); } }
return JSON.stringify(o);`);
console.log(JSON.stringify(r)); process.exit(0);
