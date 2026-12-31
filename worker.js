'use strict';
importScripts('wasi.js');
onmessage = async event => {
  try { postMessage({ok:true, ...(await runWasm(event.data))}); }
  catch (err) { postMessage({ok:false, error:String(err.message || err)}); }
};
