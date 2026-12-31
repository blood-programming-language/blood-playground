# Security policy

Local trusted source only, not a public hosted compiler; minimal WASI.

Treat inputs, model output and traces as untrusted data. Do not run untrusted code on the host. Use containers or micro-VMs, scoped credentials and restricted network access. No runtime telemetry is added by this project. Report vulnerabilities privately through GitHub private reporting if enabled, or contact [@CodesbyFebin](https://github.com/CodesbyFebin) to arrange disclosure. Do not publish exploit details or secrets.
