# Security policy

## Scope

The core library (`import codontrace`) has no runtime dependencies, and
importing it does not open network connections.

These shipped components do use the network:

- the local console (`python -m codontrace.console`), an HTTP server. It binds
  to `0.0.0.0` unless `--host` is given. Only loopback clients are trusted
  unless `CODONTRACE_CONSOLE_TRUSTED_NETWORKS` lists wider networks. Use
  `--host 127.0.0.1` if the machine is on an untrusted network.
- the MQTT sensor-swarm bridge (`pip install "codontrace[swarm]"`).
- the preregistration tools (`python -m codontrace.preregistration`), which make
  outbound HTTPS requests to a time-stamp authority, Zenodo or OSF only when
  the caller passes `allow_network=True` or sets `CODONTRACE_ALLOW_NETWORK=1`.

The console can also make outbound requests: to local model servers, to the
GitHub releases API, and, when the user configures an API key, to cloud model
providers.

## Reporting a vulnerability

Please do not report suspected vulnerabilities in public issues.

Report privately through GitHub private vulnerability reporting on this
repository (Security tab, "Report a vulnerability"):
https://github.com/Parvaz-Jamei/codontrace-genesis/security/advisories/new

If that form is unavailable, e-mail the maintainer at
parvaz.jamie@gmail.com instead.

This is a single-maintainer project, so there is no guaranteed response time;
reports are handled on a best-effort basis.
