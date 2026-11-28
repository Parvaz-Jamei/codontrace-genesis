# Security policy

## Scope

The core library (`import codontrace`) has no runtime dependencies and does
not open network connections.

Two optional components are network services:

- the local console (`python -m codontrace.console`), an HTTP server. It binds
  to `0.0.0.0` unless `--host` is given. Only loopback clients are trusted
  unless `CODONTRACE_CONSOLE_TRUSTED_NETWORKS` lists wider networks. Use
  `--host 127.0.0.1` if the machine is on an untrusted network.
- the MQTT sensor-swarm bridge (`pip install "codontrace[swarm]"`).

## Reporting a vulnerability

Please do not report suspected vulnerabilities in public issues.

GitHub private vulnerability reporting is not enabled on this repository at
the moment. TODO(owner): enable it under Settings > Code security and update
this section, or add a private contact address. Until then, open a public
issue that says only that you have a security report and asks for a private
channel; do not include details of the vulnerability in it.

This is a single-maintainer project, so there is no guaranteed response time;
reports are handled on a best-effort basis.
