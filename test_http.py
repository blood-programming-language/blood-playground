"""Loopback service checks. Uses a real compiler for a successful POST."""
import http.client
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest

HERE=Path(__file__).resolve().parent
PORT=8787

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proc=subprocess.Popen([sys.executable,str(HERE/"server.py")],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                if cls.proc.poll() is not None: raise RuntimeError("playground server could not bind; ensure port 8787 is unused")
                try:
                    c=http.client.HTTPConnection("127.0.0.1",PORT,timeout=1)
                    c.request("GET","/")
                    r=c.getresponse();r.read();c.close()
                    if r.status==200: return
                except OSError: time.sleep(.1)
            raise RuntimeError("playground server did not start")
        except BaseException:
            cls.tearDownClass()
            raise
    @classmethod
    def tearDownClass(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            cls.proc.wait(timeout=10)
    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",PORT,timeout=70)
        try:
            c.request(method,path,body=body,headers=headers or {})
            r=c.getresponse()
            return r.status,r.read()
        finally:c.close()
    def test_page(self):
        status,body=self.request("GET","/")
        self.assertEqual(status,200)
        self.assertIn(b"Blood Playground",body)
    def test_cross_origin(self):
        status,_=self.request("POST","/build",b'{"code":"x"}',{"Content-Type":"application/json","Origin":"https://untrusted.example"})
        self.assertEqual(status,403)
    def test_untrusted_host(self):
        status,_=self.request("GET","/",headers={"Host":"untrusted.example:8787"})
        self.assertEqual(status,404)
    def test_invalid_request(self):
        status,_=self.request("POST","/build",b'{}',{"Content-Type":"application/json","Origin":"http://127.0.0.1:8787"})
        self.assertEqual(status,400)
    def test_compile_request(self):
        source='namespace play\n\npub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {\n    std.sys.Stdio.write_out("hello\\n")?\n}\n'
        status,body=self.request("POST","/build",json.dumps({"code":source}),{"Content-Type":"application/json","Origin":"http://127.0.0.1:8787"})
        self.assertEqual(status,200)
        result=json.loads(body)
        self.assertTrue(result["ok"],result["log"])
        self.assertTrue(result["wasm"].startswith("AGFzbQ"))
if __name__=="__main__":
    unittest.main()
