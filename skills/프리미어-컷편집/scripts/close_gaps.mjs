// node close_gaps.mjs <seqId> [v|a|both] [limit]
// V1 · A1 빈칸을 왼쪽부터 닫는다 (2026-12-26 인터뷰 편 · apply_timeline_removals 리플 실패 대응)
// 왼쪽부터 쌓인 빈칸만큼만 당기므로 늘 빈 곳으로만 옮긴다 (순서를 거꾸로 하면 겹친다 · 3-3 사고)
// limit: 처음 몇 개만 옮긴다 (시험용) · 끝나면 dump_tracks 로 재조회해 판정
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const b = new PremiereProBridge(); await b.initialize();
const [id, which='both', limit='100000'] = process.argv.slice(2);
const r = await b.executeScript(`
var seq=null; for (var i=0;i<app.project.sequences.numSequences;i++){ if(app.project.sequences[i].sequenceID==='${id}') seq=app.project.sequences[i]; }
if(!seq) return JSON.stringify({error:'no seq'});
var TPS=254016000000, out=[], lim=${Number(limit)};
function run(track,label){ var n=track.clips.numItems, items=[]; for(var k=0;k<n;k++) items.push(track.clips[k]);
  items.sort(function(a,b){return Number(a.start.ticks)-Number(b.start.ticks)});
  var prevEnd=0, moved=0;
  for(var k=0;k<items.length && moved<lim;k++){ var c=items[k], st=Number(c.start.ticks), en=Number(c.end.ticks);
    var gap=st-prevEnd; if(gap>TPS/1000){ var t=new Time(); t.ticks=String(-gap); c.move(t); moved++; out.push(label+' '+c.name.substr(0,6)+' -'+(gap/TPS).toFixed(3)); }
    prevEnd=Number(c.end.ticks); }
  return moved; }
var res={};
if('${which}'!=='a') res.v=run(seq.videoTracks[0],'V1');
if('${which}'!=='v') res.a=run(seq.audioTracks[0],'A1');
return JSON.stringify({res:res, log:out.slice(0,20), n:out.length});`);
console.log(JSON.stringify(r)); process.exit(0);
