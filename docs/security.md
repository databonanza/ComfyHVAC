# Security and synchronization

This is an experimental LAN design. Review and test it before deploying on a real network.

## Access

Each node has its own PIN verifier, generated with PBKDF2-HMAC-SHA256, a random salt and 20,000 iterations. Use a long random PIN. Login attempts are rate limited in RAM. Sessions use random, secure, HttpOnly, SameSite cookies and expire after 15 minutes. State-changing browser calls require a session-specific CSRF token. PIN changes invalidate local sessions.

HTTPS uses a per-node certificate signed by your local CA. The provisioner creates an IP subject alternative name. Reserve addresses and reissue certificates if addresses change. Install the CA certificate only after verifying its fingerprint. Keep the CA key offline. Confirm the Pico firmware actually rejects an untrusted certificate and an incorrect IP before enabling peer links. Firmware and TLS implementations vary.

The server accepts clients only from configured private IPv4 CIDRs. Configure router/firewall rules to restrict access to the intended LAN and disable port forwarding and UPnP. NAT, VPNs and proxies can change the source address seen by a node. Network isolation depends on the router configuration. HTTP is not enabled.

## Pairing

UDP announcements on port 45678 reveal device names and IDs to the LAN. They are untrusted and can be spoofed. A five-minute, one-use random code authorizes enrollment over verified HTTPS. The joining device receives a group key. Linked nodes exchange HMAC-authenticated state over HTTPS. A node with the group key can modify the entire group. Each dashboard PIN therefore grants group control. The key is stored in flash and is vulnerable to physical extraction.

The group document uses a Lamport-style revision counter and device ID for deterministic last-writer-wins reconciliation. Concurrent edits can overwrite one another. Offline nodes use their last saved schedule and converge after reconnection. Edits to equipment configuration are local and never synchronized.

## Recovery and limitations

There is no remote revocation or key rotation UI. To remove a compromised member, disconnect it, reset group state on all remaining nodes through local USB access, and pair them again. Back up desired schedules first. Change affected PINs and reissue certificates if their keys were exposed. Deleting group.json while the firmware is stopped creates a fresh standalone group on next boot.

The PIN work factor is intentionally limited by the microcontroller. Benchmark login latency, control-loop timing, RAM and TLS handshakes on the actual board. A stolen verifier is susceptible to offline guessing. The design has not undergone a security audit. Protect physical access and use a dedicated trusted IoT VLAN where possible.

