---
title: "AWS SDK v3 Is Adding Default Socket Timeouts. Bedrock Runtime Still Has None."
date: 2026-12-18T09:00:00-05:00
author: Yoonsoo Park
description: "AWS SDK for JavaScript v3 adds per-service default socket timeouts in 2027 (opt-in today via AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026=true). Measured on v3.1193.0: Bedrock Runtime stays exempt with no default, constructing new NodeHttpHandler(...) silently wipes the default out, and default retries multiply a silent hang by 3x."
categories:
  - Engineering
tags:
  - aws
  - aws-sdk
  - nodejs
  - bedrock
  - agentcore
  - timeouts
  - reliability
---

On December 11, 2026, AWS [announced default socket timeouts](https://aws.amazon.com/blogs/developer/announcing-default-socket-timeouts-for-aws-sdks-and-tools/) for six SDKs and tools (Go v2, JavaScript v3, Java 2.x, PHP, .NET, and PowerShell), rolling out as the default in four waves starting in February 2027 and available for opt-in today via `AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026=true`.

If you run a Node.js backend that talks to AWS—especially an AI service calling Amazon Bedrock and AgentCore—it is tempting to set that environment variable, wait for Wave 3, and assume hung sockets are solved. They are not.

I installed `@aws-sdk/client-sts`, `@aws-sdk/client-bedrock-agentcore`, and `@aws-sdk/client-bedrock-runtime` at `3.1193.0` (above the `3.1162.0` opt-in minimum) on Node.js `v24.22.3` and ran them against local loopback HTTP/1.1 and HTTP/2 servers—zero AWS calls, zero cloud spend. Three practical traps stood out immediately:

1. **`BedrockRuntimeClient` is exempt and gets no default socket timeout**, even when `AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026=true` is set. Neither do `Lambda` or `S3`.
2. **Constructing `new NodeHttpHandler(...)` yourself silently erases the default timeout**, even if you only passed `connectionTimeout` or a custom `httpAgent` for connection pooling. Passing a plain options object keeps the default.
3. **A socket timeout triggers the SDK's retry loop (`maxAttempts: 3` by default)** on non-streaming requests. A 5-minute default timeout becomes a 15-minute stall plus backoff; a 15-minute AgentCore default becomes a 45-minute stall plus backoff.

All measurements and loopback probe scripts are in [`ypark9/yopa-experiments` (branch `experiment/aws-sdk-default-socket-timeouts-20261218`, commit `8af7593`)](https://github.com/ypark9/yopa-experiments/tree/experiment/aws-sdk-default-socket-timeouts-20261218/experiments/2026-12-18-aws-sdk-default-socket-timeouts).

## Why the three-tier defaults matter for AI and backend services

Until this change, AWS SDK for JavaScript v3 applied no socket timeout unless you configured one. If a NAT gateway or intermediate load balancer silently dropped an idle TCP connection without sending a reset packet, an in-flight Node.js request could wait indefinitely.

The new defaults divide AWS services into three tiers:

- **5 minutes (300,000 ms)** for most services, including STS, DynamoDB, Secrets Manager, and EventBridge.
- **15 minutes (900,000 ms)** for 67 services whose operations legitimately wait a long time before sending response bytes, including `Bedrock`, `Bedrock Agent`, `Bedrock Agent Runtime`, `Bedrock AgentCore`, `Bedrock AgentCore Control`, `SQS`, `Athena`, and `SageMaker Runtime`.
- **No default (infinite wait)** for 16 services with streaming request bodies or bidirectional streams, including **`Bedrock Runtime`**, **`Lambda`**, and **`S3`**.

If you built a multi-agent stack like the one in [A Team of Bots on AgentCore: Start With 20 Resources, Budget for Tokens](/blog/2026-11-22-agentcore-bot-team-start-to-production.html), your process likely holds clients from all three buckets at once: `STSClient` (5 minutes), `BedrockAgentCoreClient` (15 minutes), and `BedrockRuntimeClient` (no default at all). Relying on the global rollout leaves your direct model-invocation client unprotected.

## What the SDK code actually checks

Reading the published `3.1193.0` package explains both the environment-variable strictness and the custom-handler trap in ten lines. Inside `@aws-sdk/core/dist-es/submodules/client/getDefaultSocketTimeout.js`:

```javascript
const isDefaultSocketTimeoutEnabled = () =>
  typeof process === "object" &&
  process?.env?.AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026 === "true";

export const getDefaultSocketTimeout = (requestHandler, timeoutMs) => {
  if (!isDefaultSocketTimeoutEnabled()) {
    return undefined;
  }
  if (typeof requestHandler?.handle === "function") {
    return undefined;
  }
  return timeoutMs;
};
```

Two lines do all the work:

- **Strict string equality**: `process?.env?.AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026 === "true"`. Any other truthy-looking value (`"1"`, `"TRUE"`, `"yes"`) silently evaluates to `false` and leaves socket timeouts disabled.
- **Handler instance check**: `typeof requestHandler?.handle === "function"`. If you pass a plain configuration object such as `{ connectionTimeout: 3000 }`, it has no `handle` method, so `getDefaultSocketTimeout` returns the service default (`300_000` for STS, `900_000` for Bedrock AgentCore). If you instantiate `new NodeHttpHandler({ connectionTimeout: 3000 })`, the instance *does* have a `handle` method, so `getDefaultSocketTimeout` returns `undefined`.

In `@aws-sdk/client-sts/dist-es/runtimeConfig.js`, the client wires in `300_000`:

```javascript
defaultSocketTimeout: getDefaultSocketTimeout(config?.requestHandler, 300_000),
```

In `@aws-sdk/client-bedrock-agentcore/dist-es/runtimeConfig.js`, it wires in `900_000`:

```javascript
defaultSocketTimeout: getDefaultSocketTimeout(config?.requestHandler, 900_000),
```

In `@aws-sdk/client-bedrock-runtime/dist-es/`, `getDefaultSocketTimeout` does not appear anywhere—and the client defaults to `NodeHttp2Handler`, not `NodeHttpHandler`.

Finally, inside `@smithy/node-http-handler/dist-es/node-http-handler.js`, the handler applies the default only when `config.socketTimeout` is `undefined`:

```javascript
const defaultSocketTimeout =
  config.socketTimeout === undefined ? resolveDefaultSocketTimeout(config) : undefined;
if (defaultSocketTimeout) {
  setSocketTimeout(req, reject, defaultSocketTimeout, true);
} else {
  setSocketTimeout(req, reject, config.socketTimeout);
}
```

That is why passing `requestHandler: { socketTimeout: 0 }` cleanly disables the default: `0` is not `undefined`, so `defaultSocketTimeout` becomes `undefined` and `setSocketTimeout` turns the timer off.

## Measurement 1: Environment variable values across three clients

I constructed `STSClient`, `BedrockAgentCoreClient`, and `BedrockRuntimeClient` (`v3.1193.0`) under six values of `AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026` and resolved each client's effective socket timeout from its `requestHandler.configProvider`.

| Environment variable value | STSClient effective timeout (ms) | BedrockAgentCoreClient effective timeout (ms) | BedrockRuntimeClient effective timeout (ms) | Default HTTP handler (BedrockRuntime) |
| --- | --- | --- | --- | --- |
| Unset | None | None | None | NodeHttp2Handler |
| `"true"` | 300,000 (5 min) | 900,000 (15 min) | None | NodeHttp2Handler |
| `"false"` | None | None | None | NodeHttp2Handler |
| `"1"` | None | None | None | NodeHttp2Handler |
| `"TRUE"` | None | None | None | NodeHttp2Handler |
| `"yes"` | None | None | None | NodeHttp2Handler |

*Takeaway: Only the exact lowercase string `"true"` activates defaults in JavaScript v3, and `BedrockRuntimeClient` still has no socket timeout even when the flag is on.*

## Measurement 2: Plain options object vs `new NodeHttpHandler(...)`

Just as [Use AWS Temporary Credentials Without Reading Cache Files](/blog/2026-08-01-use-aws-temporary-credentials-without-reading-cache-files.html) showed that SDK plumbing defaults break when you bypass the provider chain by hand, the same pattern appears with HTTP handlers. Many production Node.js services pass `new NodeHttpHandler({ httpAgent })` to raise `maxSockets` or enable `keepAlive`, or pass `new NodeHttpHandler({ connectionTimeout: 3000 })` to fail fast on TCP setup.

With `AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026="true"`, here is the effective socket timeout measured for seven common client configurations:

| Client `requestHandler` configuration | STSClient effective timeout (ms) | BedrockAgentCoreClient effective timeout (ms) | BedrockRuntimeClient effective timeout (ms) |
| --- | --- | --- | --- |
| Default (no `requestHandler` passed) | 300,000 (5 min) | 900,000 (15 min) | None |
| Plain object: `{ connectionTimeout: 3000 }` only | 300,000 (5 min) | 900,000 (15 min) | None |
| Plain object: `{ socketTimeout: 30000 }` | 30,000 (30 s) | 30,000 (30 s) | 30,000 (30 s) |
| Plain object: `{ socketTimeout: 0 }` (explicit disable) | 0 (disabled) | 0 (disabled) | 0 (disabled) |
| `new NodeHttpHandler({ connectionTimeout: 3000 })` | None | None | None |
| `new NodeHttpHandler({ httpAgent: keepAlive, maxSockets: 100 })` | None | None | None |
| `new NodeHttpHandler({ socketTimeout: 45000 })` | 45,000 (45 s) | 45,000 (45 s) | 45,000 (45 s) |

*Takeaway: Constructing `new NodeHttpHandler(...)` without an explicit `socketTimeout` silently opts the client out of the 2027 default, whereas passing the exact same `connectionTimeout` as a plain object preserves the default.*

## Measurement 3: Loopback wire test and the 3x retry multiplier

To verify what happens on the wire when a socket goes completely silent, I pointed the SDK clients at two local `127.0.0.1` loopback servers: an HTTP/1.1 server for `STSClient` and an HTTP/2 cleartext (`h2c`) server for `BedrockRuntimeClient`. To keep the test fast instead of waiting 15 to 45 minutes in real time, the timeout wire checks used `socketTimeout: 400` ms, and the exempt `BedrockRuntimeClient` check used an external 2,000 ms `AbortController`.

| Loopback scenario (input and action) | HTTP attempts received by server (count) | Observed wall time (ms) | Observed error |
| --- | --- | --- | --- |
| `STSClient` `GetCallerIdentity` against silent server, `socketTimeout: 400` ms, default `maxAttempts: 3` | 3 | 1,294 | `TimeoutError` |
| `STSClient` `GetCallerIdentity` against silent server, `socketTimeout: 400` ms, `maxAttempts: 1` | 1 | 403 | `TimeoutError` |
| `BedrockRuntimeClient` `InvokeModel` against silent HTTP/2 server, `AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026=true`, no explicit `socketTimeout`, external 2,000 ms abort | 1 | 2,005 | `AbortError` (external abort fired; SDK did not time out) |
| `BedrockRuntimeClient` `InvokeModelWithResponseStream` over `NodeHttpHandler({ socketTimeout: 400 })`, server sends HTTP 200 headers + 4 incomplete bytes then stalls, default `maxAttempts: 3` | 3 | 1,309 | `TimeoutError` (deserialization failed before stream handoff, so SDK retried) |

*Takeaway: Non-streaming socket timeouts trigger the SDK's full retry count (3 attempts by default), and `BedrockRuntimeClient` hangs until an external abort even with the 2026 flag turned on.*

Now scale that 3x multiplier from the 400 ms loopback test to the real defaults and compare it against the dominant deadlines in a real AWS workload:

- **Standard service (5-minute default, `maxAttempts: 3`)**: 3 attempts × 5 minutes = **15 minutes** of socket wait time plus retry backoff. If your Node.js service sits behind API Gateway (29-second hard integration timeout), or runs inside a 30-second Lambda function, or holds a worker slot in an ECS task with a 60-second health-check budget, the caller gives up 30 times sooner than the SDK does.
- **Long-wait service like `BedrockAgentCoreClient` (15-minute default, `maxAttempts: 3`)**: 3 attempts × 15 minutes = **45 minutes** plus retry backoff—three times longer than AWS Lambda's 15-minute maximum execution limit.
- **Exempt service like `BedrockRuntimeClient` (no default)**: 1 attempt × **infinite wait**. A single dropped connection pins a Node.js worker promise until the container restarts or an outer `AbortSignal` cancels it.

Notice the fourth loopback row as well: AWS's blog post notes that if a timeout fires *while your code is reading a streaming response*, the SDK does not retry. In our loopback test, when the server sent HTTP 200 headers plus 4 incomplete event-stream bytes and stalled before the SDK could return the async iterable from `send()`, the SDK treated it as a deserialization/socket timeout inside `send()` and still retried all 3 times (1,309 ms). Do not assume "streaming endpoint" automatically means "at most 1 attempt" if the stall happens before the first valid event frame arrives.

## What to audit and change in your Node.js codebase

Before flipping `AWS_ENABLE_DEFAULT_SOCKET_TIMEOUT_2026=true` or upgrading to Wave 3 in 2027, run a read-only check on your repository to find every place where a custom handler would silently bypass the default or where an exempt client (`BedrockRuntimeClient`, `S3Client`, `LambdaClient`) has no explicit timeout:

```bash
set -eu
# Read-only audit: find custom NodeHttpHandler instances and exempt clients
grep -rnE "new NodeHttpHandler|BedrockRuntimeClient|S3Client|LambdaClient" src/ || true
```

Then apply three concrete rules:

1. **Prefer a plain `requestHandler` object over `new NodeHttpHandler(...)`** when you only need `connectionTimeout` or `socketTimeout`. That way, services covered by the 2027 rollout keep their per-service defaults automatically:

```javascript
import { STSClient } from "@aws-sdk/client-sts";

// Plain object: preserves the 300,000 ms (5 min) default when the 2026 flag is enabled
const sts = new STSClient({
  region: "us-east-1",
  requestHandler: {
    connectionTimeout: 3_000,
  },
});
```

2. **If you must instantiate `new NodeHttpHandler(...)` (for custom `httpAgent` pooling), always pass `socketTimeout` explicitly**—otherwise you silently revert to infinite waits.
3. **Always set an explicit `socketTimeout` (and an outer `AbortSignal.timeout(...)` deadline) on exempt clients like `BedrockRuntimeClient`**, sized to your actual upstream budget rather than 15 or 45 minutes:

```javascript
import { BedrockRuntimeClient, ConverseCommand } from "@aws-sdk/client-bedrock-runtime";

const bedrock = new BedrockRuntimeClient({
  region: "us-east-1",
  maxAttempts: 2,
  requestHandler: {
    connectionTimeout: 3_000,
    socketTimeout: 60_000, // 60 s inactivity cap; BedrockRuntime has no SDK default
  },
});

// Outer total-call deadline across all retry attempts
const response = await bedrock.send(
  new ConverseCommand({
    modelId: "anthropic.claude-sonnet-5-5-v1:0",
    messages: [{ role: "user", content: [{ text: "Summarize this diff." }] }],
  }),
  { abortSignal: AbortSignal.timeout(90_000) }
);
```

## Scope and caveats

- Measured on Node.js `v24.22.3` with `@aws-sdk/client-sts@3.1193.0`, `@aws-sdk/client-bedrock-agentcore@3.1193.0`, and `@aws-sdk/client-bedrock-runtime@3.1193.0` against local loopback servers (zero AWS API calls).
- Go v2 (`v1.45.0+`), Java 2.x (`2.55.0+`, AWS CRT clients only), and PHP (`3.400.0+`, `ext-curl` only) were not executed locally; their rules above are docs-based from the December 11, 2026 AWS announcement.
- The 5-minute and 15-minute defaults are *inactivity* windows (any byte sent or received resets the timer), not end-to-end deadlines. Even after the 2027 default rollout completes, you still need an outer `AbortSignal.timeout` if you want a hard ceiling on total latency across retries and slow trickle responses.
