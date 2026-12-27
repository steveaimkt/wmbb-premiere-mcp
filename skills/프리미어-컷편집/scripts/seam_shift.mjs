// node seam_shift.mjs <seqId> <이음새 타임라인초> <프레임수> [dry]
// 길이를 바꾸지 않고 이음새를 옮긴다: 앞 클립 끝을 N프레임 늘리고 뒤 클립(들) 머리를 N프레임 줄인다 (V1 · A1 둘 다)
// 뒤 클립 머리 N프레임은 소리가 없어야 한다 (먼저 잰다) · 1프레임짜리 잔여 클립은 지우고 그만큼 다음 클립에서 덜어낸다
// 2026-12-26 인터뷰 편 인트로 「되었다고」 꼬리 잘림 수정에서 만듦
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const b = new PremiereProBridge(); await b.initialize();
const [id, at, nf, dry] = process.argv.slice(2);
const r = await b.executeScript(`
var seq=null; for (var i=0;i<app.project.sequences.numSequences;i++){ if(app.project.sequences[i].sequenceID==='${id}') seq=app.project.sequences[i]; }
var TPS=254016000000, FR=Number(seq.timebase), N=${Number(nf)}, AT=${Number(at)}, DRY=${dry?'true':'false'}, log=[];
function T(t){ var x=new Time(); x.ticks=String(t); return x; }
function fix(track,label){
  var it=[]; for(var k=0;k<track.clips.numItems;k++) it.push(track.clips[k]);
  it.sort(function(a,b){return Number(a.start.ticks)-Number(b.start.ticks)});
  var pi=-1; for(var k=0;k<it.length;k++){ if(Math.abs(Number(it[k].end.ticks)/TPS-AT)<0.02){ pi=k; break; } }
  if(pi<0){ log.push(label+' no seam'); return; }
  var need=N*FR, prev=it[pi], k=pi+1, removed=[];
  // 뒤쪽에서 need 만큼 덜어낸다
  var take=need;
  while(take>0 && k<it.length){ var c=it[k], len=Number(c.end.ticks)-Number(c.start.ticks);
    if(len<=take){ removed.push(c.name+' whole '+(len/TPS).toFixed(3)); if(!DRY) c.remove(false,false); take-=len; k++; }
    else { log.push(label+' trim head '+(take/TPS).toFixed(3)+' in '+(Number(c.inPoint.ticks)/TPS).toFixed(3));
      if(!DRY){ c.inPoint=T(Number(c.inPoint.ticks)+take); c.start=T(Number(c.start.ticks)+take); } take=0; } }
  log.push(label+' removed '+removed.join(','));
  log.push(label+' extend '+prev.name.substr(0,6)+' out '+(Number(prev.outPoint.ticks)/TPS).toFixed(3)+' +'+(need/TPS).toFixed(3));
  if(!DRY){ prev.outPoint=T(Number(prev.outPoint.ticks)+need); prev.end=T(Number(prev.end.ticks)+need); }
}
fix(seq.videoTracks[0],'V1'); fix(seq.audioTracks[0],'A1');
return JSON.stringify(log);`);
console.log(JSON.stringify(r)); process.exit(0);
