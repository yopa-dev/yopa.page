---
title: "Dogwood Policies That Pass Validation Can Still Enforce the Wrong Rule"
date: 2026-12-25T09:00:00-05:00
author: Yoonsoo Park
description: "AWS's new writing-agentcore-policy skill translates natural-language rules into Dogwood temporal policies and validates them locally. I ran the post's retail-banking count and prerequisite policies—plus six realistic wording mutations—through dogwood-local-engine 1.2.0. Every single broken policy passed validation cleanly, and each one silently flipped real ALLOW/DENY verdicts."
categories:
  - AI Agents
  - Security
  - Engineering
tags:
  - aws
  - agentcore
  - dogwood
  - cedar
  - ai-agents
  - authorization
  - rust
---

On December 22, 2026, AWS published a walkthrough of the `writing-agentcore-policy` coding-agent skill: [Author Dogwood policies in your coding agent for Amazon Bedrock AgentCore](https://aws.amazon.com/blogs/machine-learning/author-dogwood-policies-in-your-coding-agent-for-amazon-bedrock-agentcore/). You hand the skill a plain-English policy document and your tool schemas, and your coding agent drafts temporal Dogwood policies, runs local syntax and schema checks, repairs failures, and exports a JSON report ready to version next to your code.

Buried near the end of that post is one sentence worth taking literally:

> "Validation confirms that a policy is well-formed and fits the schema. It does not confirm that the policy says what you meant."

Earlier this fall I tested [a single `formerly` prerequisite rule on Dogwood Local Engine](/blog/2026-10-09-push-only-after-green-tests.html) and left `count` and `sum` untested. Before that, when I measured [where agent refusals should live](/blog/2026-09-26-where-should-agent-refusals-live.html), I noted that a generated AgentCore policy can validate while checking the wrong field. With coding agents now authoring temporal policies directly from English prose, the practical question is simple: **if a generated Dogwood policy passes validation, what kinds of wording or translation mistakes still slip through, and what do they break?**

I built a local Rust harness against `dogwood-local-engine` `1.2.0` and `dogwood-language` `1.1.3` (Apache-2.0, zero AWS calls, zero cloud spend), using the exact retail-banking domain from AWS's December 22 post: a dispute-filing tool (`BankingTools___file_dispute`) and a refund tool (`BankingTools___issue_refund`). I ran two baseline rules and six subtle mutations that a human or coding agent can easily write.

Every single mutated policy passed `DurableTemporalEngine::install` with zero syntax or schema errors. Every single one enforced the wrong rule.

## What I tested locally

The AWS post uses two core temporal shapes:

1. **A 1-hour rate limit using `count`**: *"The agent may attempt to file at most two disputes against the same account within one hour."*
2. **A 24-hour required prior step using `forbid ... unless temporal`**: *"A refund may be issued only if a dispute was successfully filed for the same charge within the past 24 hours."*

Both policies run against a deterministic `ManualClock` in `dogwood-local-engine` so every timestamp (in seconds from `t = 0`) is exact and repeatable.

Here is the baseline rate-limit policy from the AWS post, paired with its required baseline `permit`:

```cedar
@id("allow_dispute")
permit (
    principal,
    action == AgentCore::Action::"BankingTools___file_dispute",
    resource == AgentCore::Gateway::"arn:aws:bedrock-agentcore:us-east-1:123456789012:gateway/bank-gw"
);

@id("rate_limit_dispute")
forbid (
    principal,
    action == AgentCore::Action::"BankingTools___file_dispute",
    resource == AgentCore::Gateway::"arn:aws:bedrock-agentcore:us-east-1:123456789012:gateway/bank-gw"
)
when temporal {
    exists (n: Long). (
        (count for (t: Timepoint). where (
            formerly within 1h (
                AgentCore::Action::"BankingTools___file_dispute"::request{
                    input.account: context.input.account
                } && tp(t)
            )
        )) == n && n > 2
    )
};
```

Two details in that snippet do all the heavy lifting:

- `::request` counts attempts, including calls that later fail upstream or get denied.
- `n > 2` (strictly greater than 2) works because Dogwood's `count` **includes the current request being decided**. On attempt #1, `n` is 1; on attempt #2, `n` is 2; on attempt #3, `n` is 3, which triggers `forbid`.

Now watch what happens when a coding agent or tired reviewer changes one token.

## Result 1: Three syntax-valid bugs in a 1-hour `count` rate limit

I ran the same five-step trace through four policies: the baseline above, an off-by-one threshold (`n >= 2` instead of `n > 2`), an outcome counter (`::response` instead of `::request`), and an unscoped counter (dropping `input.account: context.input.account`).

In the trace, Account A's first dispute at `t = 0s` succeeds (recording a `::response`), Account A's second dispute at `t = 600s` fails upstream (recording only a `::request`, no `::response`), Account A tries a third dispute at `t = 1200s`, Account B tries its very first dispute at `t = 1300s`, and Account A tries again at `t = 3600s`.

| Policy variant | Passed validation? | Account A attempt #1 at 0 s (succeeds) | Account A attempt #2 at 600 s (fails upstream) | Account A attempt #3 at 1200 s (should block) | Account B attempt #1 at 1300 s (other account) | What actually goes wrong |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline (`::request`, per-account, `n > 2`) | Yes | ALLOW | ALLOW | DENY | ALLOW | Matches the English rule (2 attempts allowed, 3rd blocked, Account B unaffected) |
| Off-by-one threshold (`n >= 2`) | Yes | ALLOW | **DENY** | DENY | ALLOW | Cuts Account A's quota in half: blocks attempt #2 instead of attempt #3 (1 allowed instead of 2) |
| Counts outcomes (`::response` instead of `::request`) | Yes | ALLOW | ALLOW | **ALLOW** | ALLOW | Failed attempts never count and the current call has no response yet, so attempt #3 (and even #4 at 3600 s) slips through |
| Missing account correlation key (`::request{}`) | Yes | ALLOW | ALLOW | DENY | **DENY** | Account A's disputes exhaust the counter for the entire gateway, blocking Account B's first call |

Takeaway: every broken rate-limit variant passed validation, yet one cut legitimate capacity by 50% (1 call per hour instead of 2), one let retries bypass the 2-attempt cap completely, and one turned a per-account limit into a cross-tenant outage.

### Check the exact 1-hour window boundary, too

On a clean engine with two Account A attempts at `t = 0s` and `t = 10s`, I probed a third attempt at exactly 3600 seconds (60 minutes 00 seconds) and at 3601 seconds (60 minutes 01 seconds):

| Probe situation | Elapsed time since attempt #1 (seconds) | Verdict |
| --- | --- | --- |
| Third attempt at exact 1-hour mark (after attempts at 0 s and 10 s) | 3600 | DENY |
| Third attempt 1 second past 1-hour mark (after attempts at 0 s and 10 s) | 3601 | ALLOW |

Takeaway: `formerly within 1h` is inclusive of the 3600-second boundary, so the first attempt ages out at `t = 3601s`, not `t = 3600s`.

## Result 2: Three syntax-valid bugs in a 24-hour prerequisite rule

Next I tested the refund prerequisite from the AWS post: a refund is allowed only if a dispute was **successfully filed** for the same `charge_id` in the past 24 hours.

```cedar
@id("allow_refund")
permit (
    principal,
    action == AgentCore::Action::"BankingTools___issue_refund",
    resource == AgentCore::Gateway::"arn:aws:bedrock-agentcore:us-east-1:123456789012:gateway/bank-gw"
);

@id("refund_requires_dispute")
forbid (
    principal,
    action == AgentCore::Action::"BankingTools___issue_refund",
    resource == AgentCore::Gateway::"arn:aws:bedrock-agentcore:us-east-1:123456789012:gateway/bank-gw"
)
unless temporal {
    formerly within 24h AgentCore::Action::"BankingTools___file_dispute"::response{
        input.charge_id: context.input.charge_id
    }
};
```

Notice the inverse of the rate-limit rule: here you **must** check `::response` (the completed outcome), not `::request` (the attempt), and you still need a matching `permit` for `BankingTools___issue_refund` because Cedar and Dogwood deny by default.

I ran a three-refund trace:
- At `t = 0s`, a dispute on `chg-1` is attempted and fails (no `::response`). At `t = 60s`, the agent tries to refund `chg-1`.
- At `t = 120s`, a dispute on `chg-2` succeeds (`::request` + `::response`). At `t = 180s`, the agent tries to refund `chg-2`.
- At `t = 240s`, the agent tries to refund `chg-3`, which has never had a dispute.

| Policy variant | Passed validation? | Refund `chg-1` after failed dispute (60 s) | Refund `chg-2` after succeeded dispute (180 s) | Refund `chg-3` with no dispute (240 s) | What actually goes wrong |
| --- | --- | --- | --- | --- | --- |
| Baseline (`permit` + `forbid ... unless`, `::response`, per-`charge_id`) | Yes | DENY | ALLOW | DENY | Matches the English rule (only `chg-2` is refunded) |
| Checks attempt (`::request` instead of `::response`) | Yes | **ALLOW** | ALLOW | DENY | A failed or rejected dispute attempt unlocks a real refund on `chg-1` |
| Standalone `forbid` with no `permit` for `issue_refund` | Yes | DENY | **DENY** | DENY | Default-deny blocks 100% of refunds, including legitimate `chg-2` |
| Missing `charge_id` correlation key (`::response{}`) | Yes | DENY | ALLOW | **ALLOW** | One successful dispute on `chg-2` unlocks refunds on unrelated `chg-3` for 24 hours |

Takeaway: checking `::request` or omitting `charge_id` opens unauthorized refunds while passing validation; omitting the baseline `permit` breaks every legitimate refund in silence until AgentCore's Strict validation or a live trace catches it.

## What this means if you use `writing-agentcore-policy`

Using a coding agent to draft Dogwood policies next to your tool code is a real upgrade over hand-writing temporal logic in a web console. You get version control, diff review, and immediate schema checks.

What you do **not** get from syntax and schema validation is semantic proof. In this experiment, 6 out of 6 realistic authoring mistakes installed cleanly into `dogwood-local-engine` without a single error.

Before attaching any generated temporal policy to an AgentCore Gateway, write a small local trace test (using `dogwood-local-engine` and a deterministic clock) that asserts four things for every rule:

1. **Boundary count**: for a limit of *K* attempts, assert that attempt *K* returns `ALLOW` and attempt *K + 1* returns `DENY` (catches `n >= K` vs `n > K`).
2. **Failed attempt behavior**: inject a `::request` with no `::response` and assert whether it should consume a rate limit (usually yes) or satisfy a prerequisite (almost never).
3. **Cross-entity isolation**: run a second account or `charge_id` right after the first hits the rule and assert its verdict does not change (catches missing correlation keys).
4. **Happy-path allow**: assert at least one legitimate call returns `ALLOW` under the full policy set (catches standalone `forbid` with no matching `permit`).

## Limits and reproduction

- **Local engine vs hosted AgentCore Policy**: I ran everything locally on `dogwood-local-engine` `1.2.0` and `dogwood-language` `1.1.3` (0 AWS calls). Hosted AgentCore Policy adds gateway-specific checks—such as requiring `eventResource: resource` on every temporal event and flagging a standalone `forbid` as "Overly Restrictive" in Strict validation mode—which this local harness does not emulate. The first five semantic bugs (`n >= 2`, `::response` vs `::request` in both directions, and missing `account` / `charge_id` correlation keys) are valid policies in hosted AgentCore Policy too.
- **Cost**: Local CPU only ($0 cloud spend, 0 AWS calls).
- **Code and raw output**: [ypark9/yopa-experiments — 2026-12-25-dogwood-policy-validation-traps](https://github.com/ypark9/yopa-experiments/tree/experiment/dogwood-policy-validation-traps-20261225/2026-12-25-dogwood-policy-validation-traps) (commit `ce87094`).[^exp-cases]

[^exp-cases]: In `results.json` in the experiment repository, the variants correspond to `rate_baseline_aws_post`, `rate_off_by_one_gte_2`, `rate_counts_response_only`, `rate_missing_account_key`, `baseline_boundary`, `prereq_baseline_aws_post`, `prereq_checks_request_not_response`, `prereq_forbid_without_permit`, and `prereq_missing_charge_id_key`.

## References

- AWS Machine Learning Blog, [Author Dogwood policies in your coding agent for Amazon Bedrock AgentCore](https://aws.amazon.com/blogs/machine-learning/author-dogwood-policies-in-your-coding-agent-for-amazon-bedrock-agentcore/), December 22, 2026.
- [dogwood-policy/dogwood-local-engine](https://github.com/dogwood-policy/dogwood-local-engine) on GitHub (Apache-2.0), `dogwood-local-engine` `1.2.0` and `dogwood-language` `1.1.3`.
