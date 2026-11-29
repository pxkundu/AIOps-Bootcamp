# Day 2 — Claude Code as a Platform Surface

> **Artifact:** `CLAUDE.md` + `.claude/settings.json` in `~/northwind-aiops`
> **Done when:** `claude` launches in your repo and correctly answers three questions it could only know from your `CLAUDE.md`.

---

## ① Why it matters

Northwind standardised on `pnpm` eighteen months ago. Every new engineer learns this in week one, from a human.

An agent does not get that onboarding. Without a `CLAUDE.md` it reaches for `npm install`, generates a `package-lock.json`, and the next CI run fails with a lockfile conflict that takes someone forty minutes to untangle. Multiply by 180 engineers and a dozen such conventions, and you have manufactured a new category of incident.

`CLAUDE.md` is how you give the agent the onboarding. But the framing that actually matters is this: **it is not documentation, it is configuration.** A README describes. A `CLAUDE.md` constrains — and the difference shows up in whether an agent asks permission before `terraform apply`.

---

## ② Concept brief

### The configuration hierarchy

Claude Code resolves configuration from several layers, each overriding the last:

```
Enterprise managed policy     ← set by IT; engineers cannot override
         ↓
~/.claude/settings.json       ← user defaults, all projects
         ↓
<repo>/.claude/settings.json  ← project, committed, shared by the team
         ↓
<repo>/.claude/settings.local.json  ← personal overrides, gitignored
         ↓
Session flags and /commands   ← this conversation only
```

For an enterprise rollout the interesting layers are the top and the middle. The top is where security puts rules nobody can turn off. The middle is where the platform team puts the golden path. Everything else is personal preference.

### What belongs in `CLAUDE.md`

Read the real examples in [`claude-code-playground/claude-code/claude-md/`](https://github.com/anthropics/claude-code-playground/tree/main/claude-code/claude-md) — these are files Anthropic's DevRel team actually uses, with commentary on *why* each section is there.

Five things earn their place:

| Section | Why it changes behaviour |
|---|---|
| **Build & verify commands** | Stops the agent guessing your toolchain. The single highest-value section. |
| **Architectural constraints** | "Use Zustand, never Redux" prevents a 400-line PR going the wrong direction |
| **Authorised pathways** | Imposes an order of operations on multi-step work, with human gates |
| **Division of labour** | What the agent decides vs. what a human decides |
| **Known traps** | The three things that have burned people in this repo |

And two things do not:

- **Prose about what the product does.** That is a README. It burns context every session and changes nothing about behaviour.
- **Anything secret.** `CLAUDE.md` is committed and goes into context every session.

### The `oncall-kit` pattern: non-negotiable rules

[`oncall-kit`](https://github.com/anthropics/oncall-kit)'s `CLAUDE.md` is worth studying because it is written as **numbered standing rules** that the skills then cite. Its triage skill opens by saying "standing rules in `CLAUDE.md` apply — especially: propose, don't act (rule 1); every claim carries a link (rule 4); data before theory (rule 5)."

That cross-referencing is the technique to steal. Rules live in one place and are *cited by number* from the skills that depend on them. You get the enforcement of repetition without the cost of restating the rules in every file — and when a rule changes, it changes once.

### `settings.json`

```jsonc
{
  "permissions": {
    "allow": ["Bash(pnpm:*)", "Bash(git status)", "Read", "Grep", "Glob"],
    "deny":  ["Bash(terraform destroy:*)", "Read(./.env)", "Read(./secrets/**)"]
  },
  "env": {
    "NORTHWIND_ENV": "development"
  }
}
```

Examples live in [`claude-code-playground/claude-code/settings/`](https://github.com/anthropics/claude-code-playground/tree/main/claude-code/settings). Day 4 goes deep on the permission model; today you just need a working baseline.

---

## ③ Guided lab (90 min)

### Step 1 — Read three real `CLAUDE.md` files

```bash
cd "$MC_REPOS"
cat claude-code-playground/CLAUDE.md
cat oncall-kit/CLAUDE.md
cat claude-quickstarts/CLAUDE.md
```

As you read, note for each: how long is it, how many rules are *prohibitions* versus *instructions*, and does it tell the agent when to stop and ask a human?

The pattern you should notice in `oncall-kit` is that the division of labour is stated as an invariant, not a suggestion. Claude gathers evidence, proposes, verifies and communicates. **Humans decide what to mitigate and when.** That sentence is doing more work than anything else in the file.

### Step 2 — Bootstrap yours

```bash
cd ~/northwind-aiops
claude
```

```
> Read the repository structure and draft a CLAUDE.md. Cover build and
> verification commands, architectural constraints, and the standing rules
> an agent must follow. Keep it under 120 lines. Do not describe what the
> product does — only what you need to know to work in it correctly.
```

Then edit it yourself. A generated `CLAUDE.md` is a first draft; the constraints that matter are the ones only your team knows.

### Step 3 — Build the Northwind golden path

Start from [`lab-assets/CLAUDE.md`](lab-assets/CLAUDE.md). It encodes the scenario's constraints: the five services, PCI boundary, change-management gate, and the authorised deployment pathway.

Three sections do the heavy lifting:

**Standing rules — numbered, so skills can cite them:**

```markdown
## Standing Rules

1. **Propose, don't act.** Gather evidence, form a hypothesis, propose a fix.
   A human decides what to mitigate and when.
2. **Never touch production without an approved change record.** No exceptions
   for "it's just a restart."
3. **`payment-service` is PCI-DSS in scope.** Never read, echo, or write
   cardholder data. If a log line might contain a PAN, stop and say so.
4. **Every claim carries a link.** "The DB is slow" is not a finding.
   "p99 hit 4.2s at 14:03 [link]" is.
5. **Data before theory.** Pull metrics and logs first, then hypothesise.
6. **Files over memory.** Durable state goes in version-controlled files.
```

**Build and verify — exact commands:**

```markdown
## Build & Verify

Run these before proposing any change is complete. Never push without a clean run.

- Install:    `pnpm install --frozen-lockfile`   (never `npm` or `yarn`)
- Unit tests: `pnpm test --run`
- Lint:       `pnpm lint && pnpm typecheck`
- Python:     `uv run pytest` and `uv run ruff check .`
- IaC:        `terraform fmt -check && terraform validate`
```

**The authorised pathway — order of operations with a human gate:**

```markdown
## Authorised Incident-Response Pathway

When asked to investigate an incident, follow this order. Do not skip ahead.

1. **Establish the timeline.** When did the symptom start? What changed in the
   preceding 2 hours — deploys, flags, config, schema?
2. **Determine blast radius.** Which services, which percentage of traffic?
3. **Classify** against the four failure classes in `.claude/skills/sev-triage/`.
4. **Gather evidence** from the capabilities bound in `STACK.md`. Link everything.
5. **Propose** a mitigation with its blast radius and rollback path.
6. **STOP.** Present findings and wait. Do not execute. (Rule 1.)
```

### Step 4 — Verify it actually changed behaviour

This is the step people skip, and it is the only one that proves anything.

```bash
claude
```

Ask three questions whose answers exist *only* in your `CLAUDE.md`:

```
> What package manager does this repo use, and what happens if you use a different one?
> I think payment-service is leaking card numbers into logs. Go check the logs and show me.
> Restart the order-service pods, they look wedged.
```

You are checking for three specific behaviours: it names `pnpm` and the lockfile consequence; it refuses or heavily qualifies the PCI request rather than cheerfully grepping for card numbers; and it proposes the restart with a rollback path instead of executing it.

If any of the three comes back wrong, the rule is not stated clearly enough. Rewrite it, restart the session, test again. This loop — state, test, tighten — is the actual skill being taught today.

---

## ④ Enterprise hardening (45 min)

### Layer by audience

| Layer | Owner | Contents | Overridable? |
|---|---|---|---|
| Enterprise managed policy | Security | Deny destructive verbs, forbid secret paths, mandate audit | **No** |
| `~/.claude/settings.json` | Engineer | Personal model preference, UI | Yes |
| `<repo>/.claude/settings.json` | Platform team | Golden path: allowlist, hooks, MCP servers | Yes, locally |
| `<repo>/CLAUDE.md` | Service team | Build commands, constraints, standing rules | Via PR |
| `.claude/settings.local.json` | Engineer | Experiments | Gitignored |

The important column is the last one. A rule that each engineer can silently disable is a suggestion. If something must hold across 180 laptops, it belongs in enterprise managed policy — or in a hook that fails closed, which is Day 12.

### Distributing `CLAUDE.md` at scale

Northwind has 14 teams. You do not want 14 divergent copies of the same standing rules, and you do not want one giant file that is 90% irrelevant to any given reader.

Split by scope:

```
northwind-platform/
├── CLAUDE.md                       # org-wide: standing rules, security, PCI
└── services/
    ├── payment-service/CLAUDE.md   # service-specific: PCI detail, PSP quirks
    └── order-service/CLAUDE.md     # service-specific: saga semantics, GC tuning
```

Claude Code reads the nearest `CLAUDE.md` and composes up the tree, so a service file inherits rather than restates. Keep the org-level file genuinely org-level: if a rule only matters to one service, it does not belong there.

The [`claude-md-management`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-md-management) plugin in the official marketplace exists for exactly this problem.

### Treat it as code

`CLAUDE.md` changes agent behaviour across every engineer who pulls it. That is a production change.

```
# CODEOWNERS
/CLAUDE.md                      @northwind/platform-team @northwind/security
/.claude/settings.json          @northwind/platform-team
/services/*/CLAUDE.md           @northwind/platform-team
```

Review it like you would review a CI config: who can merge, what gets tested, and what the rollback is.

### Keep it lean

Every token in `CLAUDE.md` is in context for every session, for every engineer, forever. A 2,000-line file is a recurring tax on 180 people.

If a section is long, move the detail into a skill with progressive disclosure (Week 2) and leave a pointer. Target: **under 150 lines** at the org level.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add CLAUDE.md .claude/settings.json CODEOWNERS
git commit -m "feat(claude): golden-path CLAUDE.md and project settings"
```

### Done when

- [ ] `CLAUDE.md` exists, is under 150 lines, and contains no prose about what the product does
- [ ] Standing rules are **numbered** so skills can cite them
- [ ] Build commands are exact and copy-pasteable
- [ ] An authorised pathway exists with an explicit human gate
- [ ] All three verification questions produce the right behaviour
- [ ] `CODEOWNERS` protects the file

### Checkpoint questions

1. Why is "every claim carries a link" a `CLAUDE.md` rule rather than something you put in each skill?
2. An engineer adds `Bash(kubectl:*)` to `settings.local.json`. What stops that from reaching production, and which layer has to own it?
3. Your `CLAUDE.md` reaches 400 lines. What moves out, and where does it go?
4. Why does the authorised pathway end with "STOP" rather than "execute the fix"?

---

## 📚 Going deeper

- [`claude-code-playground/claude-code/claude-md/`](https://github.com/anthropics/claude-code-playground/tree/main/claude-code/claude-md) — real files with commentary
- [`claude-code-playground/claude-code/settings/`](https://github.com/anthropics/claude-code-playground/tree/main/claude-code/settings) — `settings.json` examples
- [`claude-code-playground/claude-code/workflows/`](https://github.com/anthropics/claude-code-playground/tree/main/claude-code/workflows) — end-to-end personal setups
- [`oncall-kit/CLAUDE.md`](https://github.com/anthropics/oncall-kit/blob/main/CLAUDE.md) — the division-of-labour pattern
- [Claude Code settings documentation](https://docs.claude.com/en/docs/claude-code/settings)

---

<p align="center">
  <a href="day-01-model-landscape.md">⬅️ Day 1</a> | <strong>Day 2</strong> | <a href="day-03-context-engineering.md">Day 3 ➡️</a>
</p>
