// node add_caption.mjs "<SRT 절대경로>" <시퀀스 전체 ID>  · 새 캡션 트랙 하나를 넣는다 (옛 트랙은 지우지 못한다)
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const { PremiereProTools } = await import(BR + '/dist/tools/index.js');
const [,, srt, seq] = process.argv;
const b = new PremiereProBridge(); await b.initialize();
const t = new PremiereProTools(b);
const imp = await t.importMedia(srt);
console.log('import', JSON.stringify(imp));
const id = imp?.id || imp?.nodeId;
if (!imp?.success || !id) process.exit(1);
const r = await t.createCaptionTrack(seq, String(id), 0, 'subtitle');
console.log('caption', typeof r === 'string' ? r : JSON.stringify(r));
process.exit(0);
