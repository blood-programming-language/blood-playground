import base64
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from server import HERE, build

class PlaygroundTests(unittest.TestCase):
    def test_real_wasm(self):
        code = re.search(r'<textarea[^>]*>(.*?)</textarea>', (HERE / "index.html").read_text(), re.S).group(1)
        result = build(code)
        self.assertTrue(result["ok"], result["log"])
        with tempfile.TemporaryDirectory() as d:
            artifact = Path(d)/"out.wasm"
            artifact.write_bytes(base64.b64decode(result["wasm"]))
            js = 'const run=require(process.argv[1]);run(require("fs").readFileSync(process.argv[2])).then(v=>{ if(v.exit!==0)process.exitCode=1;process.stdout.write(v.output);}).catch(e=>{console.error(e);process.exitCode=1;})'
            run = subprocess.run(["node", "-e", js, str(HERE/"wasi.js"), str(artifact)], capture_output=True, text=True, timeout=20, check=True)
            self.assertEqual(run.stdout, "Hello from Blood Wasm\n")
    def test_invalid_source(self):
        self.assertFalse(build("namespace play\nnot blood")["ok"])
    def test_empty(self):
        self.assertFalse(build("")["ok"])

if __name__ == "__main__":
    unittest.main()
