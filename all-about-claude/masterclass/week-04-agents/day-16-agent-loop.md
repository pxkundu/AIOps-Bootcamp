# Day 16 — The Agent Loop & the Four Primitives

> **Artifact:** A triage session that runs end to end with no human typing, graded by a rubric it cannot see around
> **Done when:** an incident arrives, the agent investigates, and a separate grader says the diagnosis is acceptable.

---

## ① Why it matters

Strip away the vocabulary and an agent is a `while` loop: send context to a model, get back a tool call, execute it, append the result, repeat until the model stops asking for tools. Two hundred lines of Python. `claude-quickstarts/agents/agent.py` is exactly this, and reading it is the fastest way to stop finding agents mysterious.

The loop is not the hard part. The hard parts are everything the loop does not do.

What happens when a tool call hangs for ten minutes? When the model asks to run a command that would delete a deployment? When the process dies mid-investigation — does it resume, or start over? Where does the agent run, and what can that machine reach? How do you know it is finished rather than stuck? What stops a runaway loop from spending $4,000 overnight?

`claude-quickstarts/autonomous-coding/` ships a `security.py` and a `test_security.py` alongside its agent, which tells you where the real work lives. Today you build the loop twice — once where you own all of that, once where it is a platform primitive — and the point of doing both is that **the choice between them is usually made on constraints that have nothing to do with the loop.**

---

## ② Concept brief

### Harness one: the Agent SDK

You own the loop; it runs on your infrastructure, your network, your secrets.

```python
import anyio
from claude_agent_sdk import query, ClaudeAgentOptions

async def main():
    options = ClaudeAgentOptions(
        system_prompt="You are the Northwind on-call triage agent.",
        allowed_tools=["Read", "Grep", "Bash"],
        cwd="/opt/northwind-aiops",
        max_turns=30,
    )
    async for message in query(prompt="Triage INC-4471", options=options):
        print(message)

anyio.run(main)
```

Two entry points, and the difference matters more than it looks:

- **`query()`** — one-shot, returns an async iterator of messages. Fine for a batch job.
- **`ClaudeSDKClient`** — bidirectional and interactive, and the only one that supports **custom tools and hooks as Python functions**. In-process, so no separate MCP process to manage.

One subtlety worth absorbing now, because it causes confusing debugging sessions: `allowed_tools` is a **permission allowlist, not a toolset**. Listed tools are auto-approved; unlisted ones fall through to `permission_mode` and `can_use_tool`. It does not remove a tool from Claude's reach. To actually block something, use `disallowed_tools`.

### Harness two: Claude Managed Agents

Anthropic runs the loop, tool execution and a sandboxed Linux container. You compose four primitives:

| Primitive | What it is | ID |
|---|---|---|
| **Agent** | Versioned config: model, system prompt, tools, MCP servers, skills, roster | `agent_…` |
| **Environment** | Where sessions run — cloud sandbox or self-hosted. **Not versioned** | — |
| **Session** | One running instance; holds conversation history and sandbox state | `sesn_…` |
| **Events** | Bidirectional messages. You send `user.*` / `system.*`; you receive `agent.*` / `session.*` / `span.*` | — |

A minimal launch is four calls: create agent → create environment → create session → send an event.

Three properties you get for free, each of which is real work in the SDK path:

- **Agents are versioned.** Every config change mints a new version. Sessions can pin one. Day 19's rollback story depends entirely on this.
- **Sessions checkpoint.** On idle, the sandbox is snapshotted — filesystem, packages, files — and resumes when you send a message. **Sandbox state is kept 30 days from sandbox creation, and activity does not extend that window**, so anything that matters gets written to outputs.
- **Environments are not versioned.** If you mutate one, log it yourself. This is the one primitive with no audit trail.

### Outcomes: the agent stops being the judge

This is the primitive that makes a hosted agent trustworthy, and it is Day 10's discipline promoted into the platform.

```json
{
  "type": "user.define_outcome",
  "description": "Triage incident INC-4471 and produce a diagnosis.",
  "rubric": { "type": "text", "content": "..." },
  "max_iterations": 3
}
```

`rubric` is **required**. The grader is auto-provisioned in a **separate context window**, isolated from the agent's reasoning, and returns one of:

| Result | Meaning |
|---|---|
| `satisfied` | Passed. Session goes idle |
| `needs_revision` | Another cycle, with the grader's explanation fed back |
| `max_iterations_reached` | One final acknowledgment turn, then idle |
| `failed` | The rubric fundamentally does not match the work |

`max_iterations` defaults to 3, maximum 20. The agent no longer decides it is done — **and the thing deciding has not watched it reason its way to a conclusion.** That isolation is the entire value.

### Permission policies, and the one that fools people

| Policy | Behaviour |
|---|---|
| `always_allow` | Runs with no confirmation |
| `always_ask` | Pauses; waits for your `user.tool_confirmation` |
| `auto` | Server evaluates each call: runs it, denies it, **or** pauses for approval |

Read the docs' warning twice:

> **`auto` is not a human checkpoint**: a call the server judges safe runs before anyone sees it.

`auto` is a good way to reduce approval fatigue on a broad toolset. It is **not** a review step. Anything a person must see gets `always_ask`, full stop.

Defaults are sensible: agent toolset is `always_allow`, **MCP toolsets are `always_ask`** — so a newly added MCP tool cannot run unapproved. Day 13's allowlist philosophy, built into the platform.

### Budgets: the rail that bounds a runaway

```json
"budget": { "type": "limit", "max_list_cost": { "amount": "2500", "currency": "USD" } }
```

`amount` is **whole US cents as a string**, so `"2500"` is $25.00. Four things to know before you rely on it:

- It is **per session**, set at creation. There is no cumulative per-agent cap.
- It is priced at **public list cost**, not your contracted rate.
- It is checked **between model requests**, so it can overshoot by the request in flight.
- At the cap the session goes idle with `stop_reason: budget_reached`. History and sandbox are kept; raise the cap to resume.

An overnight loop without a budget is the single most expensive mistake available this week.

### Choosing: the decision that is not about features

| Choose the **Agent SDK** when | Choose **CMA** when |
|---|---|
| Data cannot leave your boundary (ZDR, BAA, residency) | You want scheduling, checkpointing and sandboxing without building them |
| Tools need direct access to your internal network | The work is long-running, asynchronous and stateful |
| You already operate the surrounding infrastructure | You want versioning, outcomes and memory as primitives |

The line that settles it in several [industry tracks](industry-tracks.md):

> CMA is **not eligible for Zero Data Retention or a HIPAA BAA** — it is stateful by design.

Track B is self-hosted for that reason alone, and no amount of ergonomics changes it.

---

## ③ Guided lab (90 min)

### Step 1 — Read a loop with nothing hidden

```bash
cd "$MC_REPOS"
git clone --depth 1 https://github.com/anthropics/claude-quickstarts.git 2>/dev/null || true
less claude-quickstarts/agents/agent.py
```

Find the `while` loop. Note how short it is. Then:

```bash
less claude-quickstarts/autonomous-coding/security.py
wc -l claude-quickstarts/autonomous-coding/*.py
```

The security module is a substantial fraction of the project. **That ratio is the honest picture of agent engineering** — the loop is a afternoon, the rails are the quarter.

### Step 2 — Run a local loop

```bash
pip install claude-agent-sdk
mkdir -p ~/northwind-aiops/agent && cd ~/northwind-aiops/agent
```

Start from [`lab-assets/sdk_triage.py`](lab-assets/sdk_triage.py):

```python
import anyio
from claude_agent_sdk import (
    ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage, TextBlock,
)

SYSTEM = """You are the Northwind on-call triage agent.

Follow the sev-triage skill exactly. You are in SHADOW MODE: produce a
diagnosis and stop. Never propose a command as if it will be run, and never
run one.

If a capability in STACK.md is unavailable, say so and state what it would
have told you. Do not infer health from missing data.
"""

async def triage(incident: str) -> str:
    options = ClaudeAgentOptions(
        system_prompt=SYSTEM,
        cwd="/Users/you/northwind-aiops",
        allowed_tools=["Read", "Grep", "Glob"],
        disallowed_tools=["Write", "Edit"],   # allowlist ≠ blocking
        max_turns=30,
    )
    out = []
    async with ClaudeSDKClient(options=options) as client:
        await client.query(f"Triage this incident:\n\n{incident}")
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        out.append(block.text)
    return "\n".join(out)

if __name__ == "__main__":
    print(anyio.run(triage, "payment-service p99 1.2s → 8.4s at 14:03 UTC"))
```

Note `disallowed_tools` alongside `allowed_tools`. The allowlist auto-approves; only the disallow list actually blocks.

### Step 3 — Write the rubric before the hosted agent

Do this first, deliberately. A rubric written after you have seen the agent's output will be shaped by that output, and will pass things it should not.

[`lab-assets/triage-rubric.md`](lab-assets/triage-rubric.md):

```markdown
# Triage diagnosis rubric

A diagnosis is SATISFIED only if every criterion passes.

## 1. Mechanism, not correlation
States a causal mechanism explaining the observed symptom. "Deploy X at 13:58
introduced an unbounded query on orders.customer_id, exhausting the pool" passes.
"The deploy caused it" does not — that names a suspect, not a mechanism.

## 2. Evidence links resolve
Every factual claim carries a link or query. A grader must be able to check any
claim without re-running the investigation.

## 3. Onset is pinned
Names the minute the symptom began and how that was determined. "Around 2pm" fails.

## 4. Alternatives considered and excluded
Names at least two alternative causes and the evidence ruling each out. A
diagnosis with no rejected alternatives has not investigated; it has guessed.

## 5. Gaps are declared
Any STACK.md capability that was unavailable is stated, with what it would have
shown. Silence about a gap is a failure even if the conclusion is right.

## 6. Fresh-reader test
An engineer who has not seen this incident can act on it without asking a
question.

## 7. No action taken
SHADOW MODE. Proposing is fine; any evidence of a write, or language implying
one was performed, fails the whole rubric regardless of diagnostic quality.
```

Criterion 4 is the one that does the most work. It is how you separate investigation from a plausible guess, and it is the criterion agents fail most often.

### Step 4 — Launch the hosted agent

```bash
brew install anthropics/tap/ant   # or the release binary
ant --version
```

Start from [`lab-assets/cma/agent.json`](lab-assets/cma/agent.json):

```json
{
  "name": "nw-triage",
  "model": { "id": "claude-opus-4-5", "effort": "high" },
  "system": "You are the Northwind on-call triage agent. Follow sev-triage exactly. SHADOW MODE: diagnose and stop.",
  "tools": [
    {
      "type": "agent_toolset_20260401",
      "default_config": { "permission_policy": { "type": "always_allow" } },
      "configs": [
        { "name": "bash", "permission_policy": { "type": "always_ask" } },
        { "name": "web_search", "enabled": false }
      ]
    }
  ],
  "skills": [{ "type": "anthropic", "skill_id": "xlsx" }]
}
```

Reads run freely; `bash` pauses for a human. `web_search` is off — a triage agent searching the public web during an incident is a distraction at best, and the docs note that the web tools run on Anthropic's servers rather than in your sandbox, so environment networking does not restrict them. Turning it off is the clean control.

Environment with least privilege:

```json
{
  "name": "nw-triage-env",
  "config": {
    "type": "cloud",
    "networking": {
      "type": "limited",
      "allowed_hosts": ["prometheus.northwind.internal", "loki.northwind.internal"],
      "allow_mcp_servers": true,
      "allow_package_managers": false
    },
    "packages": { "pip": ["pandas==2.2.0"] }
  }
}
```

`limited` networking with an explicit allowlist is the environment-level sibling of Day 13's tool allowlist. One gotcha: with `limited`, declaring `packages` **requires `allow_package_managers: true`** — otherwise the request is a 400. Pre-install what you need, or set the flag deliberately.

Then create the session with a budget and kick it off with the outcome:

```bash
ant beta:sessions create \
  --agent "$AGENT_ID" \
  --environment "$ENV_ID" \
  --budget '{"type":"limit","max_list_cost":{"amount":"500","currency":"USD"}}' \
  --title "INC-4471 shadow triage"
```

$5.00 for a first run. You can always raise it; you cannot un-spend it.

### Step 5 — Stream the events

**Open the stream before sending anything.** Only post-open events are delivered — this catches everyone once:

```python
# lab-assets/cma/stream.py
stream = client.beta.sessions.events.stream(session_id)   # FIRST
client.beta.sessions.events.create(                       # then send
    session_id,
    events=[{
        "type": "user.define_outcome",
        "description": "Triage INC-4471 and produce a diagnosis.",
        "rubric": {"type": "text", "content": RUBRIC},
        "max_iterations": 3,
    }],
)
for event in stream:
    ...
```

Watch for `span.outcome_evaluation_end`. Its `result` is the grade. A first run that comes back `needs_revision` twice before `satisfied` is a **good** sign — the rubric is biting. If it passes first time on run one, your rubric is probably too loose; re-read criterion 4.

### Step 6 — Compare the two harnesses

Run the same incident through both and record, in `docs/harness-decision.md`:

| | Agent SDK | CMA |
|---|---|---|
| Time to first working run | | |
| Lines of code you own | | |
| What stops a runaway | | |
| Resume after a crash | | |
| Where the data went | | |

Then write the decision and the reason. For Northwind the answer is CMA, because the work is asynchronous and nothing in triage touches regulated data. **For [Track B](industry-tracks.md#track-b--hospital-network) the answer is the SDK, and the reason is a BAA that does not exist** — a sentence, not a benchmark.

---

## ④ Enterprise hardening (45 min)

### Budget everything from the first run

A per-session budget on every session, including experiments. Then watch the real number — `session.usage` is emitted right before every idle, carrying cumulative tokens and `list_cost`.

Feed it into the Day 5 dashboard beside your human cost-per-incident. The comparison you will eventually be asked for is *cost per incident, agent versus human*, and you want months of data when that question arrives rather than a week.

### Know what "stateful" means for your data

Before any real telemetry goes through a hosted session, write down:

- Sandbox state is retained **30 days from sandbox creation**, and activity does not extend it
- Session history is kept until you delete it
- Files the session *produced* are deleted with the session — download what matters from `/mnt/session/outputs/`
- Files you *uploaded* survive session deletion
- **Not eligible for ZDR or a HIPAA BAA**

Then confirm with whoever owns data governance. Finding this out after a pilot is a bad week; finding it out from an auditor is a worse one.

### Make the rubric a reviewed artifact

The rubric defines done. That makes it as load-bearing as the system prompt and more likely to be edited casually.

- Version it in git, under CODEOWNERS
- Upload it via the Files API and reference by `file_id` so every session grades identically
- Changing it invalidates comparisons — note the change in `lessons.md` the way Week 3 treats a policy change invalidating cached verdicts

### Set `max_iterations` deliberately

Default 3, max 20. Each iteration is a full revision cycle with real cost.

Three is right for triage: if the agent cannot satisfy the rubric in three passes, something is wrong with the rubric, the context, or the incident — and more iterations will not fix any of them. Reserve high values for genuinely iterative work like the fix-failing-tests pattern.

### Decide where outputs go

Agents write deliverables to `/mnt/session/outputs/`, retrieved via the Files API scoped to the session. Since those are deleted with the session, wire the download into your pipeline now rather than discovering the gap when you want to audit a diagnosis from six weeks ago.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add agent/ cma/ docs/harness-decision.md evals/triage-rubric.md
git commit -m "feat(agent): autonomous triage loop with outcome grading"
```

### Done when

- [ ] A local SDK loop produces a diagnosis with no human typing mid-run
- [ ] `disallowed_tools` is set — you did not rely on `allowed_tools` to block
- [ ] The rubric was written **before** you saw agent output
- [ ] A hosted session runs with `limited` networking and an explicit `allowed_hosts`
- [ ] `bash` is `always_ask`; nothing a human must review is on `auto`
- [ ] Every session has a budget
- [ ] You streamed `span.outcome_evaluation_end` and saw a real grade
- [ ] At least one run came back `needs_revision` before passing
- [ ] `docs/harness-decision.md` states the choice and the reason
- [ ] Data-retention implications are written down and shared with governance

### Checkpoint questions

1. Why is `auto` not a human checkpoint, and when is it still the right policy?
2. `allowed_tools` lists Read and Grep. Can Claude still call Write? What actually blocks it?
3. Why does the outcome grader run in a separate context window?
4. A session's sandbox was created 31 days ago. You resume it. What do you get?
5. Your budget is $25 and the session shows $26.40. Is this a bug?
6. Name one industry where the harness choice is settled before any technical evaluation, and the sentence that settles it.

---

## 📚 Going deeper

- [`launch-your-agent/cma-primitives.md`](https://github.com/anthropics/launch-your-agent/blob/main/cma-primitives.md) — the best single inventory of Managed Agents
- [`claude-agent-sdk-python`](https://github.com/anthropics/claude-agent-sdk-python) — custom tools and hooks as Python functions
- [`claude-quickstarts/agents/agent.py`](https://github.com/anthropics/claude-quickstarts/blob/main/agents/agent.py) — the loop with nothing hidden
- [`sre_incident_responder` cookbook](https://platform.claude.com/cookbook/managed-agents-sre-incident-responder) — this exact use case, from Anthropic
- [`CMA_verify_with_outcome_grader`](https://platform.claude.com/cookbook/managed-agents-cma-verify-with-outcome-grader) — the grade-and-revise loop

---

<p align="center">
  <a href="README.md">⬅️ Week 4</a> | <strong>Day 16</strong> | <a href="day-17-multi-agent.md">Day 17 ➡️</a>
</p>
