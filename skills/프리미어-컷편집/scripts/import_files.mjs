// node import_files.mjs <파일1> <파일2> ...  · 프로젝트에 가져오고 projectItemId 를 돌려준다 (MCP 에 import 도구가 없을 때)
const BR = process.env.PREMIERE_MCP_DIR || decodeURIComponent(new URL('../../..', import.meta.url).pathname).replace(/\/$/, ''); process.env.PREMIERE_TEMP_DIR ||= '/tmp/premiere-mcp-bridge';
const { PremiereProBridge } = await import(BR + '/dist/bridge/index.js');
const files = process.argv.slice(2);
const b = new PremiereProBridge(); await b.initialize();
const r = await b.executeScript(`var files=${JSON.stringify(files)}; app.project.importFiles(files, true, app.project.rootItem, false); var out=[];
function walk(it){ for (var i=0;i<it.children.numItems;i++){ var c=it.children[i]; if (c.type===2) walk(c); else { var p=''; try{p=c.getMediaPath();}catch(e){} for (var j=0;j<files.length;j++) if (p===files[j]) out.push({name:c.name, id:c.nodeId}); } } }
walk(app.project.rootItem); return JSON.stringify(out);`);
console.log(JSON.stringify(r)); process.exit(0);
