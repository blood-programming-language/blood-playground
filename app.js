'use strict';
const $ = id => document.getElementById(id);
const original = $('code').value;
let worker, timer;
function finish(text, status) {
  clearTimeout(timer);
  if (worker) worker.terminate();
  worker = null;
  $('out').textContent = text;
  $('status').textContent = status;
  $('run').disabled = false;
  $('stop').disabled = true;
}
$('reset').onclick = () => { $('code').value = original; };
$('stop').onclick = () => finish('Execution stopped.', 'Stopped');
$('run').onclick = async () => {
  $('run').disabled = true;
  $('out').textContent = 'Compiling source locally…';
  $('status').textContent = 'Compiling';
  try {
    const response = await fetch('/build', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:$('code').value})});
    const result = await response.json();
    if (!response.ok || !result.ok) return finish(result.log || 'Compilation failed.', 'Build failed');
    $('status').textContent = 'Running WebAssembly';
    $('out').textContent = 'Compilation succeeded. Starting worker…';
    worker = new Worker('/worker.js');
    $('stop').disabled = false;
    timer = setTimeout(() => finish('Execution stopped after 5 seconds.', 'Timeout'), 5000);
    worker.onmessage = e => {
      if (!e.data.ok) return finish(e.data.error, 'Runtime error');
      finish(e.data.output || '(No output)', 'Exited with code ' + e.data.exit);
    };
    worker.onerror = e => finish(e.message || 'Worker error', 'Runtime error');
    const bytes = Uint8Array.from(atob(result.wasm), c=>c.charCodeAt(0));
    worker.postMessage(bytes, [bytes.buffer]);
  } catch(e) { finish(String(e), 'Request failed'); }
};
$('open').onclick=()=> $('file').click();
$('file').onchange=async()=>{
 const f=$('file').files[0]; if(!f)return;
 if(f.size>100000){$('status').textContent='File exceeds 100 KB';return;}
 try{$('code').value=await f.text();$('status').textContent='Opened local file';}
 catch(e){$('status').textContent=String(e);}
 $('file').value='';
};
$('save').onclick=()=>{
 const url=URL.createObjectURL(new Blob([$('code').value],{type:'text/plain'}));
 const a=document.createElement('a');a.href=url;a.download='main.blood';a.click();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
};
