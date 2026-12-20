---
title: "Your Ambition Is Your Agent's Bottleneck: A Solo Developer's Playbook for Addy Osmani's Essay"
date: 2026-12-19T09:00:00-05:00
author: Yoonsoo Park
description: "Addy Osmani argues that today's coding agents can often do the 10x or 100x version of a goal, and that what stops us is our own ambition, then verification, decisions and killing what doesn't work. I read the full X Article, including the tables that live only in its images. This post pulls out what he actually wrote and turns it into something a solo developer can run on a personal repo: a bigger task brief, a revert log, a divide-by-30 worksheet, keep/kill rules with expiry dates, and a copy-pasteable IMPOSSIBLE.md."
categories:
  - AI Agents
  - Architecture
tags:
  - AI Agents
  - coding-agents
  - developer-workflow
  - verification
  - claude-code
---

On December 2, 2026, Addy Osmani published an X Article called ["Your Ambition is your Agent's Bottleneck."](https://x.com/addyosmani/status/2128026328871952420) His site describes him as "a Member of Technical Staff at Anthropic, where he works on Claude Code." The essay opens with a blunt claim:

> The 10-100x more ambitious version of your goals may be more achievable with today's models than you think. You may be holding yourself back.

I read the whole thing, including the 18 images, because several of his tables exist only as images. Then I tried to answer a narrower question: **what does this change for one person working on their own projects with a coding agent?**

Here is why I think that question matters. At work, many of us have already reached the verification stage. CI runs on every agent branch, someone reviews the diff, and a revert is visible to the team. On personal projects the same person often behaves differently. The agent gets small, safe chores: rename this, fix that test, add a flag. The big rewrite or the tool you have wanted for a year stays on a someday list. Nobody writes down what "good" means, prototypes pile up half-finished, and when the agent fails at something hard, the failure disappears with the chat session. None of that is laziness. It is the old workflow, kept because it used to be the sensible one.

This post is not an experiment. I did not measure any of Osmani's claims, and I say so where it matters. It is a translation: his argument first, then five concrete habits for a solo repo, then a checklist and the places where the advice can go wrong.

## Short answer

- **The core claim:** if you hand an agent a bigger goal, with boundaries and a clear definition of done, today's models can often get further than you or the model expect. After that, the limit is rarely the agent's ability to produce work. It is your ability to **verify** the work, **decide** whether to ship it, and **kill** it when it isn't worth keeping.
- **The small-task trap:** "Your agent is only 'good for small stuff' because that's all you've asked it to do." The task you give is the ceiling on what you can learn about the agent.
- **Divide by 30:** take an estimate, divide it by about 30, and ask what would have to be true to hit that date. Sort the answers into real constraints, inherited constraints, and missing checks.
- **100x has a maintenance bill:** cheap to build is not cheap to keep. Every experiment gets a keep rule and a kill date, written before launch, and by default it gets killed.
- **IMPOSSIBLE.md:** a file in the repo listing what the agent tried and failed at, with the task, the prompt, the context and the check that failed. Rerun it when models change, with a better input and a better check.
- **For a solo developer:** the templates below are meant to be copied into a personal repo this week. Start with one project you have been putting off because it seems too big.

## What Osmani actually argued

### The engine and the motor

The essay starts with factories. Around 1900, US factories began replacing steam engines with electric motors, but many kept the old layout: line shafts and belts running through the building, with machines placed close to a shaft. Productivity "didn't change much." Only in the 1920s were factories widely built around the motor, one per machine, on single stories laid out for the workflow. Osmani cites the economic historian Paul David's 1990 paper *The Dynamo and the Computer*, which used this story to explain why computers were slow to show up in productivity statistics.

His point for agents: teams say "We'll get a 3x speedup, this is going to take 30 days instead of 90," then keep "the same plan, same three features, but faster." They give the agent "the same small task they'd give an intern, and judge it by its performance on that." He borrows from Astro Teller, who runs X, Alphabet's moonshot factory, the idea that a 10x improvement is often easier than a 10% one, because 10% stays inside the same framework while 10x forces a different one.

One sentence sets up the rest of the essay:

> 10x production is easy these days, but I'd say 10x validated production is the goal now. By validation, I mean doing well on three things: verifying that the work is right, deciding whether it's worth shipping and killing it when it isn't.

### You're usually the limiting factor

The pattern he describes will sound familiar: someone gives an agent a small, bounded task, it does well, they give it another small task, and six months later they call the agent "good for small stuff." His answer is that the job you give an agent is the ceiling on what you can discover about it.

He adds a second limit that is easy to miss: the model's own estimate. Models learned about work from human writing, so "at times they just recite our memory of how long things take," and the same inheritance "makes models modest about scope." So there are two estimates to get past, yours and the model's. His instruction: "Give the agent the bigger goal, guardrails, and a clear definition of done. Don't script the steps. Let a real thought out check help decide."

### Slop also scales

Cheaper production cuts both ways. Osmani writes that anything that reduces the cost of getting things right also reduces the cost of getting things wrong, "and, actually, more than reduces it, because no one is validating anything." He states, without a cited source in the essay, that "slop is now 1000x cheaper to build than it was two years ago." Treat that as his claim, not a measured figure.

His comparison is the printing press: books became cheap, confident gibberish became cheap at the same time, and it took centuries to build editors, publishers and peer review. The bottleneck moved from production to validation.

For product teams, he lists four layers of validation in one of the image tables:

| Layer | What it looks like |
| --- | --- |
| Automated rejection | Tests, evals, type systems, visual diffs, performance budgets |
| Safe exposure | Preview environments, feature flags, staged rollouts, a kill switch |
| Real signal | Telemetry you trust, a short feedback loop to real users |
| A spec written down first | What "good" means, agreed before anything is built (the part teams usually skip) |

Many "AI just produces slop" complaints, he says, come from organizations that never wrote a spec for what "good" is, so the model has nothing to check against and guesses. His test of real speed:

> If an agent wrote fifty reasonable-looking features for you, how many of those would you be able to ship to production this Friday and say "this is my product, I stand by it"? Not fifty. That's your real velocity.

### The ladder: 2x, 5x, 10x, 100x

He asks people to pick a multiplier, not as a productivity target but as a question: if this were 2x, 5x, 10x or 100x cheaper to make, what would I do? The table (again, an image) shows why the rungs differ:

| Multiplier | What you're really doing | What has to change | Where the bottleneck moves | The question to ask |
| --- | --- | --- | --- | --- |
| 2x | The same thing, faster. The agent does the work you would have done. | Your tools | From typing to reviewing | "What can I delegate?" |
| 5x | Things differently. Several streams in parallel, no waiting on handoffs. | Your process | From reviewing to coordinating | "What am I waiting on?" |
| 10x | Different things. The next ten features instead of the next three; a quarter's roadmap in weeks. | Your verification | From coordinating to checking | "What would we build if building cost a tenth?" |
| 100x | Different questions. Twenty experiments instead of one argument; the product you weren't sure about; the next product. | Your decisions | From checking to judgment and taste | "What would we try if trying were nearly free?" |

Takeaway: each extra zero moves the bottleneck somewhere new, and the thing that has to change moves from your tools to your decisions. In his words, "Every zero is a new bottleneck to go hunt. Ambition is the habit of finding the bottleneck."

He adds that most people he talks to "are at 2x but they think they're at 10x," and that this matters because a team that thinks it is at 10x will never build the verification 10x needs, then conclude that AI just produces slop. And: "Start with the hardest version you can check. You can skip rungs, but you can't skip the checks."

### Why not tomorrow? Divide the estimate by 30

Estimates, he argues, are memories: "Everything you've ever heard about 'how long something takes' is a series of stories based on how many sprints it took to do the same thing before, which were based on how long it takes a human to type." When building gets cheaper, estimates get discounted, not rebuilt.

The exercise: take an estimate and divide it by 30, so three months becomes three days and three weeks becomes tomorrow. Do not commit to the new date. Ask "what would it take to make this happen by (date)?", write down every answer, and sort them into three piles:

| Pile | Sounds like | What to do with it |
| --- | --- | --- |
| Real constraints | "Legal has to review it." "The migration takes 40 hours to run." "Enterprise customers need two weeks' notice." | This is your actual plan. Start these today, in parallel, before anything is built. |
| Inherited constraints | "We always do a design review first." "QA needs a week." "That's a sprint's worth of work." "The agent said it would take a week." | Question each one. Many were sized for human-speed work and quietly disappear. |
| Verification constraints | "We wouldn't know if it worked." "Nobody could review that much in a day." | Invest here. This is the real ceiling on how fast you can go. |

Takeaway: the exercise is a sorting tool. It separates what really takes time from what only used to, and shows which missing checks cap your speed.

His example is adding single sign-on (SSO) for enterprise customers, scoped for a quarter. Divided by 30, development is not the constraint, because an agent can have a working integration with a test identity provider (IdP) in a day. The real constraints are security review and coordination with customers' IT admins. The inherited constraint is a two-round design doc process. The missing verification is automated tests against real IdP sandboxes. His conclusion: "It might take two weeks instead of three days, but it definitely isn't a quarter, and now you know why."

He is careful about what speed is for: "Speed isn't the point. It gets you evidence sooner, so you can decide sooner what to keep and what to kill."

### Four kinds of product ambition

The middle of the essay applies this to product teams:

1. **Clear out the backlog.** Instead of "which three can we do next?", ask what it would take to ship the top fifty backlog items in a month. The blockers turn out to be fifty code reviews, vague specs and conflicting requirements, not writing code. He suggests sorting backlog items by risk and by how easy they are to verify, so automated checks carry the routine ones and human judgment goes to the few that need it.
2. **Experiment 20 times, don't argue once.** "When build time < meeting time, don't have the meeting." He cites Ronny Kohavi, who ran personalization at Amazon and Microsoft, saying more than half of the changes Amazon tested did not move the metrics they targeted. Without enough traffic for many A/B tests, he proposes a funnel: build ten real prototypes, dogfood all ten for a day, run five-user tests on the survivors, test the final two or three with a fake door or small cohort, then A/B test the winner.
3. **Build what you don't know.** Discovery used to cost almost as much as commitment. Now it is cheap to build a guess, show it to the users who asked, and know within a week.
4. **The next product.** The 100x question, told through Intel's 1985 exit from memory chips: what would a new team in your market build if it started today?

### Cheap to build is not cheap to maintain

The third kind carries the part I think solo developers most need. Osmani writes: "being cheap to build does not mean being cheap to maintain," and "Code is cheap. Promises aren't." His path separates building to learn from building to maintain:

- **Put your metrics upfront:** "If 15% of requesters are actively using this weekly after 30 days, we'll keep it." Document the metric. Date it. Before you launch.
- **Put a kill date on it:** "If we don't keep it by [date], it gets killed." And by default, it gets killed.
- **Minimize blast radius:** mark it experimental, limit it to a cohort.
- **Celebrate the kill.**

Note the exact wording of the 15% rule: it counts the people who **requested** the feature, not all users.

### What stops you, and earning each zero

As building gets cheaper, he says, the constraint moves to verifying, deciding and killing, and "people still own the judgment." He suggests tracking one signal per constraint: **revert rate** for verification, **time from evidence to decision** for deciding, and **the share of missed-threshold experiments you actually kill on time** for killing. "Revert rate is your slop meter, so watch it first." And: "Only add zeros as fast as your checks can keep up."

### Keep an impossible list

> Keep an IMPOSSIBLE.md in your repo: what your agent tried and failed at, with the task, the prompt, the context and the check that failed.

His reasoning: models change every few months, so a confident "this agent can't do X" is likely to be wrong in three months. And when you rerun the list, "try a better input and a better check, because many things that are impossible are simply underspecified." The list tests both estimates, yours and the model's, against what actually happened.

The closing advice: pick a project you have been putting off because it seems too big, divide the estimate by about 30, write down everything in the way, drop the steps that exist only because building used to be slow, build the missing checks first, then give the agent the goal with guardrails, a definition of done and a way to check its work. He ends with a note about token budgets: he is not suggesting you burn through them, but that you pick one ambitious task that would teach you the most about what your agent can do.

## Terms, plainly

| Term | Meaning in this post |
| --- | --- |
| Coding agent | An AI tool such as Claude Code, Codex or Cursor that reads your repo, edits files and runs commands, not just a chat that answers questions. |
| Slop | Output that looks plausible but is wrong, unnecessary, or not what you wanted, produced faster than anyone checks it. |
| Verification | Checking that the work is actually right, with tests, scripts, screenshots or a careful read, instead of trusting that it looks right. |
| Definition of done | A written list of conditions that must be true before a task counts as finished. |
| Guardrails | Boundaries the agent must not cross: files it may not touch, services it may not call, money it may not spend. |
| Revert | Undoing a change after it was merged or shipped because it broke something or was wrong. |
| Kill criteria | A rule, written in advance, that says when an experiment gets removed. |
| IMPOSSIBLE.md | Osmani's name for a repo file that records tasks the agent failed at, so you can retry them later. |

## Why the solo case is different

Osmani writes mostly for product teams: backlogs, cohorts, A/B tests, design reviews. A solo developer has none of those, and that cuts both ways.

**What gets easier.** There are no meetings, no approval queue, no handoffs. The inherited constraints of a company ("we always do a design review first") are mostly absent. If the bottleneck really has moved to verification and decisions, one person who owns both should be able to move fast.

**What gets harder.** The same person is the builder, the reviewer, the product owner and the only user for a while. At work, verification is partly enforced by other people and by CI that someone else set up. On a personal repo, nothing forces you to write a definition of done, record a revert, or delete a prototype. The default is whatever is easiest that evening, and the easiest thing is a small task the agent finishes in five minutes.

There is also no traffic. "15% of requesters use it weekly" assumes requesters exist. A personal tool has one user, you, so the keep rule has to be about your own use. His "15% of requesters are actively using this weekly after 30 days" becomes something like "I used it in at least three of the four weeks after I built it."

So the rest of this post rewrites his five ideas for that setting.

## 1. Move past small tasks: a bigger brief with boundaries

Osmani's recipe is short: give the bigger goal, guardrails and a clear definition of done, and don't script the steps. For a solo repo, a brief can look like this:

~~~markdown
# Task: <the outcome, not the steps>

## Goal
What should be true when this is done, in one or two sentences.
Example: "The blog's broken-link check runs in CI and fails the build
when any internal link returns 404."

## Why this size
What the 10x version of this task would be, and why I'm asking for it
instead of the small version.

## Guardrails (do not)
- Do not push to main, deploy, or change CI secrets.
- Do not edit files outside: <paths>
- Do not add paid services or call paid APIs.
- Ask before deleting anything.

## Definition of done (all must be true)
- [ ] <observable behavior 1>
- [ ] <observable behavior 2>
- [ ] Existing tests pass: <command>
- [ ] New check added that would fail if the behavior regressed

## How the work will be checked
The command, script or manual check that decides pass or fail,
and who runs it (the agent first, then me).

## Out of scope
Things the agent should not "helpfully" do along the way.
~~~

Three habits make this work:

- **Write the outcome, not the route.** If you list the steps, you cap the agent at your plan. Osmani's line is "Don't script the steps."
- **Write the check before the work.** The spec written down first is the layer he says teams usually skip. On a personal project it is skipped even more often, because the only stakeholder is you and you feel you already know what you want.
- **Pick one ambitious task, not ten.** His own caveat about token budgets applies twice over to a personal subscription.

A useful test for whether you are still in the small-task trap: look at the last ten things you asked your agent to do on a personal project. If all ten could have been done by hand in under an hour, you have not learned much about what the agent can do.

## 2. Verification and revert discipline when nobody else is watching

Osmani calls revert rate "your slop meter." A team sees reverts in its Git history and incident log. A solo developer has to decide to count them.

A minimal log costs almost nothing:

~~~markdown
# REVERTS.md

| Date | Change (plain words) | How I noticed | Why it was wrong | Check that would have caught it |
| --- | --- | --- | --- | --- |
| 2026-12-19 | Agent "fixed" the search box; results stopped updating | Used the site the next day | It removed a listener while renaming | A browser test that types a query and checks results |
~~~

How to read it, in solo terms:

- **Count agent changes you merged, and how many you later undid or fixed.** For example, if you merged 20 agent changes in a month and later undid or patched 4 of them, that is 4 out of 20, or 1 in 5. The absolute counts matter more than the ratio, because 4 out of 20 and 1 out of 5 can hide very different amounts of rework.
- **Watch the direction over time.** Osmani's rule is that if you raise ambition and reverts climb, go back and build the checks you skipped before adding another zero.
- **Fill the last column first.** Each revert names a missing check. Add that check before the next ambitious task.

For the checks themselves, his ladder table gives prerequisites per level, written for teams. Translated for one person:

| Level | What a solo repo needs before going further |
| --- | --- |
| 2x | Clear tasks, local tests, and you read the diffs. |
| 5x | CI on every agent branch, a preview or local run per change, small commits, and review based on evidence (test output, screenshots) rather than on the agent's summary. |
| 10x | Automated checks that do not need you: tests, visual diffs, performance budgets, plus written success criteria. |
| 100x | Experiments with thresholds and kill dates set in advance, and features removed as a routine. |

If you want a concrete starting point for verification on agent work, I covered one version of it in [pstack is a harness of skill files](/blog/2026-11-22-pstack-is-a-harness-of-skill-files.html), where the skill worth stealing was the one that builds a project-specific verification skill. For keeping a gate in code instead of in a sentence, see [Push only after green tests](/blog/2026-10-09-push-only-after-green-tests.html). And if you run several agents in parallel on the same personal repo, [Give every agent its own worktree](/blog/2026-08-24-give-every-agent-its-own-worktree.html) covers the collisions that creates.

One caution: an agent grading its own work is weak evidence. Felix Rieseberg, whose essay Osmani links, writes "Do not ask the model to judge itself" and recommends outside validation, ideally a tool the model can run. A test or script that exits non-zero is a better judge than the agent's own "done."

## 3. Divide your personal timeline by 30

The divide-by-30 exercise works well alone, because you can be honest about which steps exist only out of habit.

Take a personal project you estimate at three weeks of evenings and weekends, say a small tool that turns your reading list into a weekly digest. Divided by 30, three weeks (21 days) becomes about half a day (21 ÷ 30 = 0.7 days). Now write down every reason it can't be done in an afternoon, and sort them:

| Reason it can't be done this afternoon | Pile | What to do |
| --- | --- | --- |
| The source site needs an API key that takes a day to approve | Real constraint | Request the key today, before building. |
| "I should design the database schema properly first" | Inherited constraint, maybe | Ask whether a file or SQLite is enough for a prototype. |
| "I'll need to check the output by reading every digest" | Verification constraint | Write a check: every item in the digest must link to a source item, and no item appears twice. |
| "The agent said this is a multi-day project" | Inherited constraint (the model's estimate) | Ignore the estimate; judge by the result. |

Takeaway: the rows that survive as real constraints become your plan, the inherited ones are candidates to drop, and the verification rows are what to build first.

Then do what the closing section says: start the real constraints today, try the project without the inherited steps, build the missing checks first, and give the agent the goal with guardrails and a definition of done.

Osmani's own SSO example shows the likely outcome: not the divided date, but far less than the original estimate, with a clear reason for the difference.

## 4. Prototypes need keep rules and expiry dates

This is where personal projects quietly rot. An agent makes it easy to try an idea in an evening. Nothing makes it easy to remove the idea later. Each abandoned experiment stays in the repo: a dependency to update, a config flag to remember, a script that breaks on the next runtime upgrade.

Osmani's four rules, rewritten for one person:

1. **Write the keep rule before you start.** For a personal tool, the "requesters" are you. Example: "Keep it if I use it at least once a week for three of the four weeks after launch." Pick a threshold you would actually defend.
2. **Write the kill date.** Example: "Review on 2027-01-18. If the keep rule is not met, delete it." Default is delete.
3. **Limit the blast radius.** Put the experiment behind a flag, in a separate branch, or in its own folder, so removing it is one change.
4. **Make killing cheap and normal.** Record what you learned before deleting, so the deletion feels like a result, not a loss.

A tiny experiment record:

~~~markdown
# experiments/2026-12-19-reading-digest.md
Status: experimental
Started: 2026-12-19
Review date: 2027-01-18
Keep if: I open the digest at least once a week in 3 of the 4 weeks.
Kill by default: yes. If the keep rule is not met on the review date, remove
  the folder, its cron entry and its dependencies.
How I track use: a line appended to usage.log each time the digest is opened.
Learned (fill in at review):
~~~

The usage log is the solo replacement for telemetry. Without some record, "did I actually use this?" becomes a guess, and guesses tend to favor keeping things.

## 5. A copy-pasteable IMPOSSIBLE.md for a solo repo

Osmani lists four things to record: the task, the prompt, the context and the check that failed. For a solo repo I would add the model and date, because the whole point is to compare across model releases, and the diagnosis, because he says many impossible things are underspecified. Here is a template:

~~~markdown
# IMPOSSIBLE.md

Tasks my coding agent tried and failed. Rerun when a new model is released,
or when I have a better prompt or a better check.

Rules:
- Record the exact prompt, not a summary.
- "Failed" means the check below failed, not that I disliked the style.
- On rerun, improve the input and the check before blaming the model.
- Move an entry to "Solved" with the date and model when it passes.

## Open

### <short name of the task>
- Date tried: YYYY-MM-DD
- Agent and model: <tool> / <model name and version>
- Task: <what I wanted, as an outcome>
- Prompt (exact):
  ```
  <paste the prompt>
  ```
- Context given: <files, docs, examples, tools the agent had>
- Check that failed: <command or manual check, and the observed failure>
- Failure mode: <wrong output / gave up / said it was impossible /
  passed its own check but failed mine / ran out of context>
- Diagnosis: [ ] goal vague  [ ] missing context  [ ] missing or weak check
  [ ] model limitation
- What I changed for next time: <better prompt, more context, better check>
- Retry trigger: next model release, or <date>

## Solved

### <short name>
- First failed: YYYY-MM-DD with <model>
- Passed: YYYY-MM-DD with <model>
- What changed: <model / prompt / context / check>
~~~

A rerun workflow that fits in an hour:

1. **When a new model comes out,** pick the open entries, starting with the one that would matter most if it worked.
2. **Rerun in a clean branch or worktree,** with the same prompt and context first, so the comparison is fair.
3. **If it still fails,** apply the diagnosis: clarify the goal, add context, or fix the check, then try once more.
4. **Run the recorded check,** not the agent's own report.
5. **Update the entry.** If it passes, move it to Solved and consider whether a bigger task that depended on it is now worth trying. That is how, in Osmani's words, your ambition rises with the results.

Keep secrets out of it. If a prompt contained keys, tokens or private URLs, replace them with placeholders before pasting.

## What to change or decide this week

1. **List your last ten agent tasks** on personal projects. Count how many were small chores. If most were, pick one bigger task.
2. **Pick one project you have put off** because it seems too big. Write a brief with goal, guardrails, definition of done and the check.
3. **Divide its estimate by 30** and sort the reasons into real constraints, inherited constraints and verification constraints. Build the missing checks first.
4. **Start a REVERTS.md** and log every agent change you later undid. Add the check that would have caught each one.
5. **Give every unfinished prototype a review date** and a keep rule. Anything past its date without meeting the rule gets removed.
6. **Create IMPOSSIBLE.md** and add the last hard thing your agent failed at, with the exact prompt.

## Unknowns and caveats

- **No measurements.** The essay is an argument from experience and analogy. It gives no data on how often agents succeed at 10x or 100x tasks, and I did not run any experiment for this post.
- **The 1000x slop figure is unsourced in the essay.** Don't quote it as a measured number.
- **Some content is only in images.** The tables above are transcribed from the essay's images. If the images change, the text of the post would not show it.
- **Verification is not free.** Automated checks take time to write, and for subjective work (design, writing quality) a check may not exist. There, "verified" still means a person looking carefully.
- **Solo revert logs are noisy.** With few changes per month, one bad week swings the count. Look at the reasons, not only the count.
- **Kill rules can kill too early.** A personal tool may become useful only after your habits change. A review date can be extended, but write down why.
- **Bigger tasks cost more tokens.** Osmani acknowledges token budgets. A failed ambitious run on a personal plan is not free in time or quota.
- **The model may be right.** Sometimes the task really is beyond the current model. That is what IMPOSSIBLE.md is for: record it and retry later, instead of forcing it.

## Verdict

The essay's most useful idea for a solo developer is not "be 100x more ambitious." It is that the limit has moved. If producing work is cheap, the scarce things are a clear idea of what "good" means, a check that can tell, and the willingness to delete what doesn't earn its place. Personal projects are where those are easiest to skip, because nobody else is checking. The five habits above are small files and short rituals, and together they make the bigger task less of a gamble.

## Related posts

- [pstack Is Not a Stack. It Is a Harness Made of Markdown, and One Skill in It Is Worth Stealing.](/blog/2026-11-22-pstack-is-a-harness-of-skill-files.html): verification as a written, repeatable step for coding agents.
- [Push Only After Green Tests: Where Should My Agent's Gate Keep the History?](/blog/2026-10-09-push-only-after-green-tests.html): putting an agent's check in code instead of in a sentence.
- [Give Every Agent Its Own Worktree](/blog/2026-08-24-give-every-agent-its-own-worktree.html): isolation when several agents work in parallel.

## References

- Addy Osmani, ["Your Ambition is your Agent's Bottleneck."](https://x.com/addyosmani/status/2128026328871952420), X Article, December 2, 2026.
- Felix Rieseberg, [How to be more ambitious: A tutorial for humans with models](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/), October 13, 2026 (linked from Osmani's essay).
- Addy Osmani's site, [addyosmani.com](https://addyosmani.com/) (feed description of his role).
