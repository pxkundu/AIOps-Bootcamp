# Drift Watch — the weekly ritual

> **Template.** Day 32. The output of this file is a fifteen-minute meeting
> that happens every week whether or not anything is wrong, and a dashboard
> with exactly one owner.
>
> INC-5082 was preceded by a canary failing for a full week. The detection
> worked. Nobody had opened the dashboard since week 3. Everything below is
> an attempt to make that specific failure impossible rather than unlikely.

**Owner:** `<one name, not a team>` · **Deputy:** `<one name>`
**Reviewed:** `<day of week, time>` · **Dashboard:** `<link>`

---

## 1. What gets watched

Four unlabelled proxies and one labelled signal. Run:

```bash
python3 drift.py --proxies --baseline 1-4 --recent <last three weeks>
python3 drift.py --canaries
```

| Signal | Baseline | Tolerance | Direction | Why it moves |
|---|---|---|---|---|
| Override rate | `<N%>` | `<±5pp>` | up is bad | a human read it and disagreed |
| Evidence resolution | `<N%>` | `<−4pp>` | down is bad | citations stopped pointing at real things |
| Time to first action | `<N min>` | `<±25%>` | up is bad | they needed longer to believe it |
| Escalation rate | `<N%>` | `<±6pp>` | up is bad | the diagnosis did not settle the question |
| **Canary pass rate** | 8/8 | **any failure** | — | the only labelled signal you get free |

Fill the baseline column from your own first four weeks. Borrowed thresholds
are worse than none, because they produce alerts nobody believes.

> **The tolerance column is a judgement call and will be wrong at first.**
> Write down the reasoning next to each number so the first false alarm is an
> argument about a stated assumption rather than about whether to keep the
> dashboard.

---

## 2. What is not watched, and why

**Sealed-set accuracy.** It is reported monthly, it has not moved, and it
will not move — it is a frozen corpus describing a frozen world. Keep it for
regression detection on the model, not for drift detection on reality.

`python3 drift.py --canaries` prints the two side by side for exactly this
reason: thirteen weeks of 0.80 next to a canary suite that fell apart in
week 6.

**Aggregate confidence.** Rises when the agent is wrong about things it has
never seen. It is a measure of the model's fluency, not of its coverage.

---

## 3. New entities

```bash
python3 drift.py --report | tail -8
```

Any service, datastore, queue or vendor appearing in production that is
absent from the reference material. This is the cheapest check in the file
and it would have flagged `search-service` in week 6.

| Entity | First seen | In STACK.md? | In the graph? | In the corpus? | Owner notified |
|---|---|---|---|---|---|
| `<...>` | `<week>` | `<y/n>` | `<y/n>` | `<y/n>` | `<name, date>` |

A new service is not a drift *symptom*. It is a drift *cause*, and it arrives
with a pull request, a Slack announcement and a launch review — all of which
are places you could have hooked this check instead of waiting to notice.

---

## 4. Escalation

| Condition | Response | Who decides |
|---|---|---|
| One canary fails | Investigate within 1 working day | owner |
| Two canaries fail, or one fails twice | Demote one tier pending diagnosis | owner |
| Any proxy outside tolerance for 2 weeks | Drift review; write it up | owner + eng manager |
| A new entity unmapped for 2 weeks | Demote to gated | owner |
| Override rate above `<N%>` for 3 weeks | Treat as an AGENT-SEV-3 and open [`postmortem-agent.md`](postmortem-agent.md) | eng manager |

The demotions are deliberately automatic. A rule that requires a meeting to
fire will not fire on the week everyone is busy, which is reliably the week
you need it.

---

## 5. The meeting

Fifteen minutes, same time weekly, cancelled never.

1. Canary board. Any red, name it and name the owner. (3 min)
2. The four proxies against baseline. (3 min)
3. New entities since last week. (2 min)
4. Open drift reviews. (5 min)
5. One question: **what changed in production this week that the agent has
   not been told about?** (2 min)

Item 5 is the one that catches the next `search-service`, and it is the one
that will be dropped first. It is also the only item on the list that cannot
be automated, because the answer lives in people's heads for about a week
before it reaches any system you could query.

---

## 6. Monthly: re-seal something

A holdout decays by being measured against. Once a month, seal twenty recent
incidents that have never informed a prompt change and keep them for the next
model comparison ([Day 33](../day-33-model-migration.md)).

```bash
<your sealing command — see Day 27's score.py --seal>
```

Record the date and the sha256. A holdout whose sealing date you cannot state
is not a holdout.
