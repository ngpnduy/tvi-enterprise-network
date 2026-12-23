# Lab security

Use the configurations only on an isolated lab network. The archived snapshots omit passwords and pre-shared keys. Supply fresh credentials locally and keep a console session available before changing access policy.

Verify each SSH host fingerprint through an independent console. Never commit private keys, rendered configuration, GNS3 credentials, unfiltered captures, backups or environment files. A live backup can contain secrets even when the reference snapshot is sanitized.

Treat the GNS3 API and console endpoints as privileged management services. Keep them on a private network. Review host-specific paths, network interfaces and firewall rules before using the optional host scripts.

If a secret enters Git, rotate it immediately and notify the repository owner privately. Removing a file from the current branch leaves older commits and existing clones intact.
