# Blood Playground — local Wasm editor

Compiles trusted Blood source on your local Linux machine with Blood 0.0.28, then runs a minimal WASI Preview 1 module in a browser Web Worker.

From the bundle root:

```sh
./blood-env.sh python3 playground/server.py
```

Open http://127.0.0.1:8787, run the sample, and expect `Hello from Blood Wasm`.

Requires Clang and the Wasm linker (`wasm-ld`). The browser runtime supports only `fd_write` and `proc_exit`; OS I/O, networking, environment variables and arbitrary WASI imports are not supported. Requests are limited to 100 KB, one build at a time, compiler timeout 60 seconds, Wasm artifact limit 16 MiB and browser worker timeout 5 seconds. These limits are best-effort local safety measures, not hostile-code isolation. Do not expose the service to a network or compile untrusted code. WebAssembly can still use significant memory.

Verification: from the bundle root run `./blood-env.sh sh -c 'cd playground && python3 -m unittest -v test.py test_http.py'`. Browser UI must still be tested in a real browser; Node tests exercise the actual Wasm module and WASI adapter.
