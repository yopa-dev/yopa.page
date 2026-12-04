---
title: "Your TLS client already speaks post-quantum. Test what sits in front of your server."
date: 2026-12-04T09:00:00-05:00
author: Yoonsoo Park
description: "OpenSSL 3.5, Node 24 and Go 1.24+ already send a post-quantum key share by default, which pushes the TLS ClientHello past one 1,500-byte packet. I ran five clients through a correct and a one-read SNI proxy on loopback. Every client that sent the post-quantum key share broke on the one-read proxy over a 1,500-byte path, and none broke on plain loopback. Here is a split-ClientHello check to run before you upgrade, and what each fix costs in round trips."
categories:
  - Security
  - DevOps
tags:
  - TLS
  - Post-Quantum Cryptography
  - OpenSSL
  - Go
  - Node.js
  - measured
---

On December 2, 2026, the U.S. Office of the National Cyber Director, the NSA and CISA put out a [joint statement](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities). They said AI companies had disclosed findings that affect some of the cryptography in use today. The findings "do not present an immediate and widespread threat", but the agencies want the move to post-quantum cryptography to go faster. Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle backed the statement ([Anthropic's copy](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography) lists Meta too). The same day, AWS [wrote](https://aws.amazon.com/blogs/security/accelerating-the-adoption-of-post-quantum-cryptography/) that it has "already migrated a significant majority of our API endpoints to support post-quantum cryptography".

A lot of the client side has already moved. You may not have noticed, because nothing asked you to opt in:

- The [OpenSSL 3.5 manual](https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/) says: "The DEFAULT list selects X25519MLKEM768 as one of the predicted keyshares."
- The [Go `crypto/tls` docs](https://pkg.go.dev/crypto/tls) say: "From Go 1.24, the default includes the [X25519MLKEM768] hybrid post-quantum key exchange."

X25519MLKEM768 combines the classic X25519 key exchange with ML-KEM, NIST's post-quantum key exchange. Its key share is big. In my runs it added 1,216 bytes to the first message the client sends, the ClientHello. That pushed the ClientHello to about 1.5 KB, which is more than fits in one TCP segment on a normal 1,500-byte-MTU path. The OpenSSL manual warns about this in the same paragraph: "the resulting larger TLS Client Hello message may no longer fit in a single TCP segment and firewall software may erroneously disrupt the TLS handshake." [tldr.fail](https://tldr.fail/) explains the usual cause. Some code reads the ClientHello with a single `read()` and assumes the whole message arrived. The site also keeps a list of products that were reported to break.

This post is the check I would run before bumping a base image, a Go version or a Node version behind a TLS-inspecting proxy, an SNI router or a security appliance. All code and raw output are in [`ypark9/yopa-experiments`, branch `experiment/pq-tls-big-clienthello-20261204`](https://github.com/ypark9/yopa-experiments/tree/experiment/pq-tls-big-clienthello-20261204/pq-tls-big-clienthello) (commit `3f209ec`). Everything ran on loopback on one Linux box, with no cloud calls.

## The setup

```
client ──► "network path" relay ──► SNI peeker ──► openssl s_server (OpenSSL 3.5.9)
```

- **Clients:** curl 8.14.1, `openssl s_client`, Python 3.13 `ssl`, Node 24.22.1 `tls` (all four on OpenSSL 3.5.9), and Go 1.27.3 `crypto/tls`. I ran each one in its default setting and in a "classic only" setting.
- **Path relay:** either passes bytes straight through, like loopback, or cuts client-to-server bytes into 1,448-byte segments sent 5 ms apart. The second mode mimics a 1,500-byte-MTU path, where the kernel can deliver the second segment in a separate `recv()`.
- **SNI peeker:** a tiny router that reads the ClientHello, pulls out the server name and forwards the connection. The correct version keeps reading until it has the whole TLS record, using the length in the 5-byte record header. The one-read version trusts its first `recv()` and resets the connection if the record is incomplete. That is the bug class on tldr.fail, modeled in a few dozen lines of Python, not any vendor's product.

The peeker also parses the key shares in the ClientHello and the group the server picked in its ServerHello, so every client is measured the same way.

## Which clients already send the big ClientHello

| Client (library) | Default ClientHello (bytes) | Default key shares | Server picked | Classic-only setting I used | Classic ClientHello (bytes) |
|---|---|---|---|---|---|
| curl 8.14.1 (OpenSSL 3.5.9) | 1,577 | X25519MLKEM768 + X25519 | X25519MLKEM768 | `--curves X25519:P-256` | 517 |
| `openssl s_client` 3.5.9 | 1,559 | X25519MLKEM768 + X25519 | X25519MLKEM768 | `-groups X25519:P-256` | 327 |
| Python 3.13.5 `ssl` (OpenSSL 3.5.9) | 1,559 | X25519MLKEM768 + X25519 | X25519MLKEM768 | `ctx.set_ecdh_curve('X25519')` | 517 |
| Node 24.22.1 `tls` (OpenSSL 3.5.9) | 1,594 | X25519MLKEM768 + X25519 | X25519MLKEM768 | `ecdhCurve: 'X25519:P-256'` | 362 |
| Go 1.27.3, `go.mod` says `go 1.24` | 1,521 | X25519MLKEM768 + X25519 | X25519MLKEM768 | `GODEBUG=tlsmlkem=0` | 299 |
| Go 1.27.3, `go.mod` says `go 1.23` | 299 | X25519 only | X25519 | (already classic) | 299 |

**Takeaway:** every default client here sent a ClientHello between 1,521 and 1,594 bytes, which is larger than one 1,448-byte segment. Each classic-only setting brought it down to 299–517 bytes.

The last two rows are the same source code built with the same Go 1.27.3 toolchain. The only change is the `go` line in `go.mod`. Go ties some `GODEBUG` defaults to that line, so the post-quantum key share turns on when someone bumps `go 1.23` to `go 1.24` or later, even if nobody upgrades a library. Look for that change in your diff.

## What breaks, and why the laptop test passes

| Path | Peeker | Default clients that connected (Go built with `go 1.24`) | Classic-only clients that connected |
|---|---|---|---|
| Loopback (no segmenting) | correct | 5 of 5 | 5 of 5 |
| Loopback (no segmenting) | one-read | 5 of 5 | 5 of 5 |
| 1,500-byte path (1,448-byte segments) | correct | 5 of 5 | 5 of 5 |
| 1,500-byte path (1,448-byte segments) | one-read | **0 of 5** | 5 of 5 |

The Go build with `go 1.23` in `go.mod` sends the small ClientHello by default, so it connected in all four cases. It is left out of the counts.

**Takeaway:** the bug showed up only when two things were true at once: the path split the ClientHello, and the peeker read once. On loopback, the whole 1.5 KB arrived in one `recv()`, so even the buggy peeker passed. That is why the same request can work in a local test and fail in staging.

On the failing path, the peeker log was the same for every client: `reset: first recv() held 1448 of 1577 bytes` (the byte count varies by client). Here is what each client printed. None of the messages mention size or post-quantum:

| Client | Error the developer sees |
|---|---|
| curl | `curl: (35) TLS connect error: error:0A000126:SSL routines::unexpected eof while reading` |
| `openssl s_client` | `error:0A000126:SSL routines::unexpected eof while reading` |
| Python | `SSLEOFError: [SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol` |
| Node | `ECONNRESET: Client network socket disconnected before secure TLS connection was established` |
| Go | `EOF` |

**Takeaway:** if a client upgrade suddenly gives you EOF or reset errors during the handshake, and only through one network path, check the ClientHello size before you check certificates.

## The check to run before you upgrade

[`check_split.py`](https://github.com/ypark9/yopa-experiments/blob/experiment/pq-tls-big-clienthello-20261204/pq-tls-big-clienthello/check_split.py) follows tldr.fail's suggestion: send part of the ClientHello, wait, then send the rest. It builds a normal ClientHello with your Python's OpenSSL. OpenSSL 3.5 or later gives you the ~1.5 KB version. The script sends it twice, once in a single write and once as 100 bytes, a pause, then the rest. Then it reports whether a ServerHello came back. It never finishes a handshake and sends no application data. Point it only at servers you run or are allowed to test.

```
python3 check_split.py your-endpoint.internal 443 --sni your-endpoint.internal
```

Run against the three local targets, it printed:

| Target | One write | Split: 100 bytes, 0.5 s pause, rest |
|---|---|---|
| `openssl s_server` directly | ServerHello received | ServerHello received |
| Correct SNI peeker | ServerHello received | ServerHello received |
| One-read SNI peeker | ServerHello received | **connection reset** |

**Takeaway:** the single write passed even through the buggy peeker on loopback. Only the split send caught it. The split forces the second-segment case on any path, including one with a large MTU, so it is the result to trust.

Run it from where your real clients sit, through the real middlebox, and with the server name the middlebox routes on.

## If the check fails: three fixes, and what each costs

I measured handshake time with curl on a path with 40 ms of round-trip time (20 ms each way), 1,448-byte segments and the correct peeker. I used curl's `time_appconnect` minus `time_connect`, which covers the TLS handshake only, and took the median of 15 runs per row.

| Server groups | Client setting | ClientHello (bytes) | HelloRetryRequest? | Group used | Median handshake (ms) |
|---|---|---|---|---|---|
| OpenSSL 3.5 default | default | 1,577 | no | X25519MLKEM768 | 49.7 |
| OpenSSL 3.5 default | classic only (`X25519:P-256`) | 517 | no | X25519 | 44.5 |
| OpenSSL 3.5 default | `?X25519MLKEM768:DEFAULT` | 517, then 1,541 | **yes** | X25519MLKEM768 | **91.0** |
| pinned to `X25519:P-256` | default | 1,577 | no | X25519 | 49.5 |
| pinned to `X25519:P-256` | classic only | 517 | no | X25519 | 44.6 |
| pinned to `X25519:P-256` | `?X25519MLKEM768:DEFAULT` | 517 | no | X25519 | 44.4 |

**Takeaway:** the workaround from the OpenSSL manual keeps post-quantum but adds one full round trip (about 41 ms here) whenever the server wants post-quantum. Against a classic-only server, it costs nothing. The roughly 5 ms gap between the default rows and the classic rows comes from my relay's 5 ms pause between segments. It is not the cost of the cryptography.

In order of preference:

1. **Fix the middlebox.** This is the only fix that keeps the one-round-trip post-quantum handshake. Check your product and version against the [tldr.fail list](https://tldr.fail/). The list includes Zscaler, Cisco, Palo Alto, Broadcom ProxySG, Apache Traffic Server, ingress-nginx TLS passthrough and an Envoy configuration case. Its table says it was last updated in April 2025, so confirm the current status with your vendor.
2. **Keep post-quantum but stop predicting it.** On OpenSSL-based clients, use the group list `?X25519MLKEM768:DEFAULT` (for example `curl --curves '?X25519MLKEM768:DEFAULT'`). The first ClientHello was 517 bytes and passed the one-read peeker in 15 of 15 runs. But when the server asks for post-quantum, the client's second ClientHello is 1,541 bytes. My peeker only inspects the first message, so it let that through. A middlebox that inspects every handshake message would still break. You also pay the extra round trip shown above.
3. **Turn post-quantum off on the client.** Use `GODEBUG=tlsmlkem=0` for Go, `ecdhCurve` for Node, a classic group list for curl or OpenSSL, or `set_ecdh_curve` for Python 3.13. This is fast and always worked here. It also gives up protection against "harvest now, decrypt later" recording of your traffic, which is the point of the December 2 statement. Treat it as a dated, tracked exception, not a setting.

## What I did not test

- Real products. The one-read peeker is a model of the bug, not Zscaler or any other listed vendor.
- AWS endpoints. AWS says most of its API endpoints support post-quantum, but this run made no AWS calls. I did not check which OpenSSL version the AWS Lambda runtimes ship with.
- TLS servers other than `openssl s_server`, and clients on macOS or Windows, which may use other TLS stacks.
- Real-world segment timing. The 5 ms gap in my relay is synthetic.

If you run behind a TLS-inspecting proxy, as in my [Docker build behind Zscaler](/blog/2026-05-30-docker-build-ssl-zscaler-cert.html) post, run the split check through that proxy before the next base-image bump, not after.
