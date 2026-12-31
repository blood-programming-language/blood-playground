# blood-playground — Loopback-only Blood editor with local compiler and browser Wasm worker

**Loopback-only Blood editor with local compiler and browser Wasm worker.** Independent community project maintained by [@CodesbyFebin](https://github.com/CodesbyFebin). Part of the [Blood Programming Language organization](https://github.com/blood-programming-language), not an official upstream project.

Status: experimental community project; Blood compiler 0.0.28. This v0.2.1 change is a review candidate until merged and CI passes.

## Verify

```sh
python3 -m unittest -v test.py test_http.py
```

## Open IDE

```sh
python3 server.py
```

Open http://127.0.0.1:8787 in a browser. Edit or open local Blood files, save the source, build and run output in a dedicated Web Worker with a five-second stop budget. Compiler prerequisites: Blood 0.0.28, clang/lld, Python and Node for integration tests.

## When to use

| Question | Answer |
|---|---|
| What does this project do? | Loopback-only Blood editor with local compiler and browser Wasm worker. |
| Where is the implementation? | [server.py](server.py). |
| Is this production-ready? | No. Local trusted source only, not a public hosted compiler; minimal WASI. |

## Reference

- [Extended usage guide](GUIDE.md)
- [Agent instructions](skills/blood-playground/SKILL.md)
- [Machine-readable index](llms.txt)
- [Security policy](SECURITY.md)
- [Upstream Blood](https://github.com/anomalyco/blood)
- [Support the maintainer](https://github.com/sponsors/CodesbyFebin)

MIT license; upstream vendored components keep their original notices.

## Related projects

- [Blood Programming Language community](https://github.com/blood-programming-language)
- [Documentation](https://blood-programming-language.github.io/libraries-blood-playground.html)
- [blood-mcp](https://github.com/blood-programming-language/blood-mcp)
- [blood-sandbox](https://github.com/blood-programming-language/blood-sandbox)

## Blood toolchain

Manifest: [package.blood](package.blood). Check with Blood 0.0.28: `blood check && blood test && blood lint`. The pinned shared CI also checks the build.
[example.blood](example.blood) is a small Blood-domain example, not a native rewrite of the host-language tool.
