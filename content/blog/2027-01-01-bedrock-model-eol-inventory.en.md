---
title: "Your Bedrock Fallback Model Can Expire Before You Need It"
date: 2027-01-01T09:00:00-05:00
author: Yoonsoo Park
description: "Amazon Bedrock models go Active, Legacy, then End-of-Life, and a Legacy model can cut off an account after 15 days without calls. I scanned 1,780 model-ID references in 8 public AWS sample repos against the lifecycle docs and simulated the 15-day rule for a fallback that only runs on failover days. One in five references pointed at a model past its EOL date, 84% were literals in code, and a fallback used about once a week lost access in 64% to 74% of simulated 45-day Legacy periods."
categories:
  - AWS
  - Bedrock
tags:
  - Amazon Bedrock
  - Model Lifecycle
  - Disaster Recovery
  - Reliability
  - measured
---

Every model on Amazon Bedrock, AWS's service for calling foundation models from many providers through one API, moves through three states: Active, Legacy, and End-of-Life (EOL). AWS's machine learning blog [walked through the operational side](https://aws.amazon.com/blogs/machine-learning/design-for-fast-changing-models-managing-foundation-model-end-of-life-on-amazon-bedrock/) on 2026-12-28, and one sentence in it is the reason I wrote this post:

> Existing workloads can lose access after 15 days of inactivity. This is a real problem for a fallback or disaster-recovery model you only call occasionally.

The primary model is not the problem. Production traffic keeps it active, and a Legacy notice lands on someone's desk. The fallback model is the problem: the one your code switches to when the primary times out, or the one configured for the standby Region. It gets called only when something else is already broken. If it goes Legacy and stays idle for 15 days, the failover you tested last year can fail on the day you need it.

The vendor post explains the rules and gives a checklist. I wanted numbers a team can act on:

1. **How often does sample code point at models that are already retiring?** Sample code is where many model IDs in production come from.
2. **How often is that ID a literal you have to find, edit and redeploy?**
3. **How likely is a rarely called fallback to hit the 15-day rule**, and what keeps it alive?

I did not call AWS for any of this. I scanned 8 public repos against a saved copy of the Bedrock docs, and ran the 15-day rule as a local simulation. The short version:

- **One in five model-ID references in the sample repos (353 of 1,780) pointed at a model the docs list as past its EOL date.** Another 205 (11.5%) pointed at Legacy models. One big repo carries most of the past-EOL ones. Without it, the numbers are 7.3% past EOL and 15.5% Legacy.
- **84% of references (1,487 of 1,780) were literals in code.** Of the ones that were configurable, some had a retired model as the default value, so "we read it from an environment variable" only helps if someone sets the variable.
- **A fallback called on about 4 days a month lost access in 64% to 74% of simulated 45-day Legacy periods, and in over 99% of 6-month ones.** A scheduled call every 7 days prevented every loss in the simulation.
- **A monthly review is too slow for this rule.** With a 45-day Legacy period and a 30-day review, you can learn about the Legacy state with 16 days left, and an idle fallback may already be cut off.

Code and raw output: [yopa-experiments `experiment/bedrock-model-eol-inventory-20270101`](https://github.com/ypark9/yopa-experiments/tree/experiment/bedrock-model-eol-inventory-20270101/2027-01-01-bedrock-model-eol-inventory) (commit [`a47d647`](https://github.com/ypark9/yopa-experiments/commit/a47d6477676cf0a6e0045b9f2053f0d843ea85f4)).

## Terms

| Term | Meaning here |
|---|---|
| Model ID | The string your code passes to Bedrock, for example `anthropic.claude-sonnet-4-5-20250929-v1:0` |
| Inference profile ID | A model ID with a routing prefix, for example `us.`, `eu.` or `global.`, that lets Bedrock serve the call from more than one Region |
| Active | The provider still maintains the model |
| Legacy | Scheduled for retirement. It still answers, but new customers can't start using it, and existing customers "may lose access after 15 days of inactivity" |
| EOL | After the EOL date, requests fail |
| Fallback model | A second model your code calls when the primary fails, or the model configured in a standby Region. It is called rarely by design |

## The rules, and which version of them applies

There are two lifecycle pages, and which one applies depends on when the model launched.

**Models launched on or after 2026-09-07** follow the [Model lifecycle](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle.html) page:

> There are two Legacy periods: 6 months and 45 days. Most models have a 6-month Legacy period.

**Models launched before 2026-09-07** follow the [Model lifecycle (Legacy)](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle-legacy.html) page:

> A model will be in the Legacy state for at least 6 months before the EOL date.

Both pages carry the same inactivity sentence, the one that matters for fallbacks: "existing customers may lose access after 15 days of inactivity." Neither page says how inactivity is counted: per account, per Region, or per inference profile.

**45 days is not hypothetical.** I parsed all 153 model cards linked from [Models at a glance](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html). 28 of them launched on or after 2026-09-07, so the new policy applies to them. Six of those 28 say "Legacy period: at least 45 days": Kimi K3, GLM 5.3, Pegasus v1.5, Kimi K3.1 Pro - Highspeed, GLM 5.4 and Kimi K3.2 Flash. All six launched in the last few months, between 2026-09-18 and 2026-12-30. Of the other 22, 12 say "at least 6 months", 7 say "6 months", and 3 don't state a Legacy period. No card in the whole set says 45 days for a model launched before 2026-09-07.

Two of the six 45-day models are already Legacy. [Kimi K3](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-moonshot-ai-kimi-k3.html) launched on 2026-09-18, went Legacy on 2026-12-16, and has an EOL date of 2027-01-30. That is 134 days from launch to EOL, and 45 days from the Legacy notice to EOL. GLM 5.3 has the same Legacy and EOL dates and launched on 2026-10-05. The old-policy page promised more: a model "will remain on Amazon Bedrock for at least 12 months before the EOL date."

### Where the sources disagree: one date or one per Region?

The sources don't agree on whether EOL happens everywhere at once:

- The new-policy page: "After the EOL date, the model is removed from all AWS Regions and requests made to it will fail".
- The AWS blog: "After a model's EOL date in a Region, AWS removes the model from that Region and requests to it there fail. EOL dates can differ by Region".
- The old-policy page says both. It says a model is "no longer available for use in all AWS Regions" after the EOL date. Then it says "Model lifecycle state can differ by AWS Region" and that its Regions column "lists only the Regions covered by a model's announced EOL date."

The table on that page supports the per-Region reading. Five models in it have more than one EOL date across Regions. Claude Sonnet 4.5, for example, has EOL on 2027-04-08 in 31 Regions and on 2027-04-27 in the two GovCloud Regions. For planning, I'd treat the EOL date as per Region, and check each Region you run in. That costs nothing extra if you check anyway.

## Check 1: what the sample code points at

I took 8 public repos that people copy Bedrock code from, cloned them on 2027-01-01, and extracted every Bedrock model ID from code, notebook code cells, config files and infrastructure-as-code templates. I skipped READMEs, notebook text, commented-out lines, and partial strings like `anthropic.claude-3` used as filters. Each ID was looked up in the docs snapshot after stripping any `us.`/`eu.`/`global.` prefix. Commit SHAs are in the experiment's `repos.txt`.

"Past EOL date" means the docs list an EOL date on or before 2027-01-01, in the Regions the docs name. It does not mean I watched a call fail. I made no API calls.

| Repo | References (count) | Past EOL date (count, share) | Legacy (count, share) | Literal in code (count, share) |
|---|---|---|---|---|
| aws-samples/amazon-bedrock-samples | 786 | 280 (35.6%) | 51 (6.5%) | 733 (93.3%) |
| awslabs/amazon-bedrock-agentcore-samples | 506 | 38 (7.5%) | 76 (15.0%) | 313 (61.9%) |
| strands-agents/samples | 325 | 6 (1.8%) | 63 (19.4%) | 288 (88.6%) |
| awslabs/generative-ai-cdk-constructs | 52 | 13 (25.0%) | 8 (15.4%) | 52 (100%) |
| aws-samples/amazon-bedrock-workshop | 51 | 9 (17.6%) | 7 (13.7%) | 47 (92.2%) |
| aws-samples/aws-genai-llm-chatbot | 42 | 1 (2.4%) | 0 | 42 (100%) |
| aws-samples/bedrock-access-gateway | 16 | 5 (31.2%) | 0 | 12 (75.0%) |
| aws-samples/serverless-pdf-chat | 2 | 1 (50.0%) | 0 | 0 |
| **All 8** | **1,780** | **353 (19.8%)** | **205 (11.5%)** | **1,487 (83.5%)** |
| All except amazon-bedrock-samples | 994 | 73 (7.3%) | 154 (15.5%) | 754 (75.9%) |

Takeaway: one in five model IDs in this sample code is already past its EOL date on the docs, and more than four in five are literals that need a code change.

Another 188 references (10.6%) use IDs that appear on no current model card and not on the lifecycle page, such as `anthropic.claude-v2` and `anthropic.claude-instant-v1`. I did not count them as retired, because the docs no longer say anything about them. I would not copy them either.

Put as a workload: if you copy 10 model references from these repos, about 2 point at a model past its EOL date (10 × 19.8% = 1.98), and about 1 points at a Legacy model (10 × 11.5% = 1.15). Leave out the largest repo, which is mostly older notebooks, and it's about 0.7 past EOL and 1.6 Legacy per 10. The Legacy share is higher in the newer agent samples. That fits: their IDs were current when they were written, and Claude Sonnet 4.5 (93 references) went Legacy on 2026-10-08.

Two caveats on the "literal" column. It comes from a pattern match, and I checked it by hand on a random sample of 40 rows (drawn from an earlier run with 1,776 references, before I added CloudFormation `.template` files): 3 labels were wrong, and 8 literals were entries in a list of models (embedding sizes, a model picker) rather than the model the program calls. Read it as "a literal in code," and expect about one in five of those to be a list entry. Also, sample code is not production code. It's what production code is copied from.

### The configurable default that points at a retired model

Moving the ID into configuration is the blog's second recommendation, and it's right. But the scan found the trap next to it. This is from `bedrock-access-gateway`, an OpenAI-compatible proxy in front of Bedrock:

```python
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "anthropic.claude-3-sonnet-20240229-v1:0")
```

The CloudFormation template that deploys it has the same value as the parameter default:

```yaml
  DefaultModelId:
    Type: String
    Default: anthropic.claude-3-sonnet-20240229-v1:0
```

The ID is configurable. If nobody overrides it, though, the deployed value is Claude 3 Sonnet. Claude 3 Sonnet no longer has a card on Models at a glance, and the lifecycle page lists an EOL date of November 2026 for the five Regions it names. And this default really is a fallback path, because the chat route swaps in the default for any OpenAI model name a client sends:

```python
    if chat_request.model.lower().startswith("gpt-"):
        chat_request.model = DEFAULT_MODEL
```

A client that sends `gpt-4o` out of habit ends up on that default. Whether it still answers depends on the Region you deploy to. The five Regions listed don't include `us-east-1` or `us-west-2`, so for those I can't tell from the docs alone. One read-only `GetFoundationModel` call would tell you (see below). I didn't make it. The lesson holds either way: an environment variable whose default is a retired model only moves the problem somewhere less visible.

### Inference-profile prefixes make exact matching miss

Almost half the references (857 of 1,780, 48.1%) used a routing prefix, like `us.anthropic.claude-3-haiku-20240307-v1:0` or `global.anthropic.claude-sonnet-4-5-20250929-v1:0`. The lifecycle table lists base IDs without the prefix. An inventory that compares whole strings misses half of these. Matching the base ID as a substring catches both forms, and the script below does that.

## Check 2: how quickly an idle fallback hits the 15-day rule

The simulation takes the docs' sentence in its strictest reading: after 15 full days without a call during Legacy, access is gone for good. The fallback is called only on days the primary fails, and those days are random at a given average rate. I ran 20,000 Legacy periods per case, for both Legacy lengths, in two variants. In the strict variant, idle days before the Legacy notice also count toward the 15. In the lenient variant, the count starts at the Legacy date.

| How often the fallback runs | Lost access in a 45-day Legacy (% of 20,000 runs, lenient to strict) | Lost access in a 6-month Legacy (% of 20,000 runs) | At least one real failover call failed, 45-day Legacy (% of 20,000 runs) |
|---|---|---|---|
| Never (standby Region, untested) | 100% (day 15, or day 0 if already idle) | 100% | 0% (nothing called it yet; the first real call fails) |
| About once every 2 months (0.5 days per 30) | 99.8% to 100% | 100% | 37.6% to 50.8% |
| About once a month | 98.5% to 99.7% | 100% | 56.4% to 72.1% |
| About once a week (4 days per 30) | 63.6% to 73.5% | 99.4% to 99.6% | 53.5% to 66.6% |
| About twice a week (8 days per 30) | 17.7% to 22.2% | 64.0% to 66.6% | 16.1% to 20.6% |
| Every other day (15 days per 30) | 1.1% to 1.2% | 6.1% | 1.1% to 1.2% |
| Any rate, plus a scheduled call every 7 or 14 days | 0% | 0% | 0% |

Takeaway: in the simulation, a fallback that runs about once a week or less lost access in over 99% of 6-month Legacy periods, and even twice a week lost it in about two runs out of three. What keeps it alive in the simulation is a scheduled call every 7 or 14 days.

For the "about once a week" row, the arithmetic: with 4 failover days per 30, the chance that a given 15-day stretch has no failover day is e^(−4/30 × 15) = e^(−2) ≈ 13.5%. A 45-day Legacy period has 31 overlapping 15-day stretches (45 − 15 + 1), so one quiet stretch is more likely than not. In the lenient variant, 63.6% of runs had one. A 6-month period has 168 stretches, and 99.4% of runs had one.

The keep-warm row is zero by construction, because the rule in the simulation is a 15-day gap. I'd still pick 7 days over 14. A 14-day cadence leaves one day of margin on a rule whose counting AWS doesn't document. The blog recommends the same move ("If any rarely called model (fallback) enters Legacy, keep it warm with synthetic traffic"), but it gives no cadence.

**What keep-warm costs, in tokens (example, not measured):** one call a week with a 20-token prompt and a 5-token answer is about 4.3 × 25 ≈ 110 tokens a month, per model per Region. A single ordinary request of 1,200 input and 350 output tokens is 1,550 tokens. So a month of keep-warm costs less than a tenth of one real request. The expensive part is remembering to run it, and running it the same way a failover would: the same account, Region and model or inference profile ID. I don't know whether a call through a `global.` profile counts as activity in the Region you care about. The docs don't say.

### How often to look

The blog suggests reviewing the model-by-Region inventory monthly. Here is what the review interval does when Legacy is 45 days and the inactivity rule is 15:

| Review every (days) | Worst-case days left of a 45-day Legacy when you notice | Worst-case days left of a 6-month Legacy | Possible notice delays of 15 days or more (share, count) |
|---|---|---|---|
| 30 | 16 | 153 | 50% (15 of 30) |
| 14 | 32 | 169 | 0% (0 of 14) |
| 7 | 39 | 176 | 0% (0 of 7) |
| 1 | 45 | 182 | 0% (0 of 1) |

Takeaway: review at least every 14 days, or use an alert. A monthly review can leave you 16 days to migrate, and in half of the possible timings an idle fallback has already passed 15 days, even in the lenient reading.

That last column uses the lenient reading. If idle days before the notice count too, an idle fallback is already cut off when Legacy starts, and no review interval saves it. Only keep-warm does. The blog's own checklist has the better answer: "Pull `modelLifecycle` state on a schedule and alert on any transition to Legacy or any newly published EOL date." That's an alert, not a monthly meeting.

## What to run on your own repos

This is the script I ran on the clones. It only reads. It takes a directory and a file with one retiring model ID per line (build it from the lifecycle page and the model cards; the experiment's `out/retiring-ids.txt` has the 80 IDs listed as Legacy or EOL on 2027-01-01). It exits 0 when nothing matches and 1 when something does, so it can gate CI.

```bash
#!/usr/bin/env bash
# Read-only: lists references to retiring Amazon Bedrock model IDs in a directory tree.
set -eu
repo="${1:?usage: find-retiring-model-ids.sh <repo-dir> <retiring-ids.txt>}"
ids="${2:?usage: find-retiring-model-ids.sh <repo-dir> <retiring-ids.txt>}"
test -d "$repo" || { echo "not a directory: $repo" >&2; exit 2; }
test -s "$ids" || { echo "missing or empty ID list: $ids" >&2; exit 2; }

# -F: fixed strings, so dots and colons are not regex.
# A base ID also matches its us./eu./global. profile form, because it is a substring.
set +e
hits=$(grep -rnF --exclude-dir=.git --exclude-dir=node_modules -f "$ids" -- "$repo")
rc=$?
set -e
if [ "$rc" -gt 1 ]; then echo "grep failed with exit $rc" >&2; exit "$rc"; fi
if [ -z "$hits" ]; then echo "no references to retiring model IDs"; exit 0; fi
printf '%s\n' "$hits"
echo "references found: $(printf '%s\n' "$hits" | wc -l)"
exit 1
```

What I ran and what came back:

- **The bedrock-access-gateway clone:** exit 1, 40 matching lines. That includes README and docs lines, which the Check 1 counts skip. The two template defaults and the `setting.py` line above are among them.
- **An empty directory:** exit 0, "no references to retiring model IDs".
- **A path that doesn't exist:** exit 2, "not a directory".

The grep finds what the code says. It can't see what the running system calls. For that, the blog's read-only loop asks Bedrock directly, per Region. This is docs-based, not run (I made no AWS calls). `get-foundation-model` reads metadata and changes nothing. Use the base model ID, not the `us.`/`global.` profile ID, and list only the Regions you actually use:

```bash
set -eu
MODEL="anthropic.claude-sonnet-4-5-20250929-v1:0"
QUERY='modelDetails.modelLifecycle.{status:status,legacy:legacyTime,eol:endOfLifeTime}'
for region in us-east-1 us-west-2; do
  echo "== $region =="
  aws bedrock get-foundation-model --region "$region" --model-identifier "$MODEL" \
    --query "$QUERY" --output json
done
```

According to the blog, an EOL model makes even this call fail with `ResourceNotFoundException`, and `set -eu` stops the loop at that Region. That stop is your answer for that Region.

For the "when was the fallback last called" half, you may already have the data. If you turned on model invocation logging for cost attribution, as in [Per-Request Cost Attribution on Amazon Bedrock](/blog/2026-06-01-bedrock-request-level-usage-attribution.html), each log record carries the model ID and a timestamp. The query you want is the latest call per model ID per Region. Any fallback with no call in the last 7 days is one the 15-day rule can reach. The same post's point about logging being per Region applies here too: a Region without logging will look idle.

## What this does not show

- **No call failed in front of me.** Every lifecycle label comes from the 2027-01-01 docs, not from the API. For models like Claude 3 Sonnet, the docs name EOL Regions and say nothing about the others.
- **The 15-day rule is simulated, not observed.** AWS says access "may" be lost and does not define how inactivity is counted. The strict and lenient variants bracket two readings. They are not the only ones.
- **Sample repos are not your production code.** They show what gets copied. Most of the past-EOL references are in one repo, and the table shows the numbers without it too.
- **The wiring label is a pattern match** with a hand-checked error rate (3 of 40 wrong, 8 of 40 list entries).
- **Failovers in the simulation are independent random days.** Real failovers cluster around incidents. For the same average rate, clustering tends to make long quiet gaps more likely, so I would not read these numbers as a worst case.

## What to do

- **Today:** run the grep on every repo that calls Bedrock, including infrastructure templates and `.env` examples. A retired default in a template counts as a hard-coded ID.
- **For every fallback and standby-Region model:** check the lifecycle state in each Region it serves. If it's Legacy, either move the fallback to an Active model with a later "EOL no sooner than" date than your primary, or add a scheduled call every 7 days that goes the same way a real failover would.
- **Monitoring:** alert on any change in `modelLifecycle` within a day or a week. A monthly review doesn't fit a 45-day Legacy period with a 15-day inactivity rule.
- **Defaults:** if you read the model ID from configuration, don't ship a default that can retire. Fail at startup when the variable is missing, instead of quietly using last year's model.

## References

- [Design for fast-changing models: Managing foundation model end-of-life on Amazon Bedrock](https://aws.amazon.com/blogs/machine-learning/design-for-fast-changing-models-managing-foundation-model-end-of-life-on-amazon-bedrock/) (AWS Machine Learning Blog, 2026-12-28): "Existing workloads can lose access after 15 days of inactivity."
- [Amazon Bedrock User Guide: Model lifecycle](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle.html) (models launched on or after 2026-09-07): "There are two Legacy periods: 6 months and 45 days."
- [Amazon Bedrock User Guide: Model lifecycle (Legacy)](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle-legacy.html) (models launched before 2026-09-07): "Model lifecycle state can differ by AWS Region."
- [Amazon Bedrock User Guide: Models at a glance](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html) and the [Kimi K3 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-moonshot-ai-kimi-k3.html) ("Legacy period: at least 45 days")
- [aws-samples/bedrock-access-gateway](https://github.com/aws-samples/bedrock-access-gateway) at commit `144c4bc`, the source of the quoted default
