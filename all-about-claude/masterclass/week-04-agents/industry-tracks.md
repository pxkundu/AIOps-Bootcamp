# Industry Tracks — The Same Agent, Five Binding Constraints

> Northwind Commerce is e-commerce, where the limit on autonomy is diagnosis accuracy. In most regulated industries it is something else entirely, and optimising accuracy will not move it an inch.
>
> Pick the track closest to your employer and run Week 4's labs against it. The five here were chosen because each one breaks a *different* assumption the Northwind labs quietly make.

---

## How to use this

Each track gives you: the scenario, **the binding constraint** (the thing that actually decides what the agent may do), what changes in the Week 4 artifacts, and a first incident to run.

The discipline worth practising is naming the binding constraint **before** designing anything. An engineer who starts from "how accurate can we get?" builds the wrong system in four of these five.

| Track | Industry | Binding constraint |
|---|---|---|
| [A](#track-a--payments-platform) | Financial services / payments | Regulatory separation of duties |
| [B](#track-b--hospital-network) | Healthcare provider | PHI and BAA eligibility |
| [C](#track-c--grid-operator) | Utilities / industrial | Physical consequence and the OT boundary |
| [D](#track-d--freight-and-logistics) | Logistics | Rare high-cost events and class imbalance |
| [E](#track-e--streaming-platform) | Media / streaming | Unforgiving, scheduled peak load |

---

## Track A — Payments platform

**Scenario.** *Meridian Pay* processes card-present and online transactions for 40,000 merchants. Authorisation latency over 1,200 ms triggers issuer timeouts and declines; a sustained decline-rate rise is a revenue event measured in tens of thousands of dollars a minute. The platform is PCI-DSS Level 1 and SOX-scoped.

**Binding constraint: regulatory separation of duties.**

Not accuracy. SOX requires that the party proposing a production change is not the party approving it, and a PCI-DSS Level 1 assessor will ask who approved each production change and on what evidence. An agent that both diagnoses *and* remediates collapses two roles a regulator requires to be separate — which makes full autonomy a **compliance** question, not a technical one, and it will be answered by someone who does not care how good your eval scores are.

This does not kill autonomy. It shapes it: the agent may own the proposing role completely, and must never hold the approving one.

**What changes in Week 4:**

| Artifact | Adaptation |
|---|---|
| Day 17 roster | Specialists map to **control domains**, not failure classes: `auth-flow`, `settlement`, `issuer-connectivity`, `fraud-scoring`. Each has a different owning team and a different approver |
| Permission policy | `always_ask` on every write, permanently. There is no tier-3 "auto" for in-scope systems — document this as a *decision*, not a gap you plan to close |
| Day 18 memory | Memory stores are SOX evidence. Enable the audit trail deliberately: every write mints an immutable `memver_…`, retained 30 days. Export before expiry if your retention policy is longer |
| Day 20 rollout | Add a fourth tier *below* shadow: **replay-only** against historical incidents, because shadow mode on a PCI system needs assessor sign-off before it reads production data |
| Change freeze | The agent must know about freeze windows. Encode them in `STACK.md`; a proposal during freeze is a finding, and the agent should say so rather than propose |

**Non-obvious trap.** The four-eyes requirement is usually implemented as "a human clicks approve." If your on-call engineer approves every agent proposal at 3 AM without reading it, you have *automated* a control into meaninglessness while keeping its paperwork. Measure approval latency — **an approval that consistently takes four seconds is not a review**, and an assessor who looks at your logs will notice before you do.

**First incident.** Decline rate rises from 2.1% to 6.8% over nine minutes, confined to one issuer BIN range. Candidate causes: issuer-side outage (not yours), a certificate rotation on the issuer connector, or a fraud-model threshold deploy. The agent must distinguish *our problem* from *their problem* before proposing anything — a wrong call here means either a needless rollback or forty minutes lost waiting on an issuer who is fine.

---

## Track B — Hospital network

**Scenario.** *Caldwell Health* runs 11 hospitals on an Epic EHR with an integration layer moving HL7 and FHIR messages between clinical systems, labs, imaging and pharmacy. When the interface engine backs up, lab results stop reaching clinicians. The failure mode is not revenue. It is a physician making a decision without a result that exists.

**Binding constraint: PHI, and the BAA that does not exist.**

Read this carefully, because it decides your architecture on day one:

> **Claude Managed Agents is not eligible for Zero Data Retention or a HIPAA BAA** — it is stateful by design.

So the entire hosted path in Days 16–20 is unavailable for any workload that touches PHI. This is not a configuration you can tighten. **Track B runs on the Agent SDK, self-hosted, inside the covered entity's boundary**, and the week's CMA labs become a comparison exercise rather than an implementation.

The second constraint is subtler and catches teams that solve the first one: an HL7 message **is** PHI. Patient name, MRN, diagnosis codes. A log line containing a failed HL7 message is PHI in your logs. Week 3's redaction hook stops being a PCI nicety and becomes the control that keeps your agent inside the BAA.

**What changes in Week 4:**

| Artifact | Adaptation |
|---|---|
| Day 16 harness | **Agent SDK, self-hosted.** Write the CMA-vs-SDK decision memo anyway — "we evaluated the hosted option and it is BAA-ineligible" is exactly what your compliance officer needs on file |
| Redaction | Promote Week 3's hook to a hard boundary: PHI never enters the model context. Segment identifiers, not patient identifiers — `ORU^R01 from LAB2, 340 queued` instead of the message |
| Day 18 memory | Memory holds **mechanisms, never message content**. "LAB2 interface backs up when the nightly batch overlaps the 02:00 index rebuild" is the lesson. The messages that taught it must not persist |
| Day 20 rollout | A permanent no-autonomy zone around anything touching clinical decision support. Queue depth and interface restarts can reach tier 3; nothing that alters what a clinician sees ever does |
| Escalation | Severity maps to **clinical** impact, not system impact. A slow interface carrying STAT lab results outranks a fully down one carrying dietary orders |

**Non-obvious trap.** De-identification is harder than the regex suggests. HIPAA Safe Harbor lists 18 identifiers, and free-text clinical notes defeat pattern matching routinely — a nurse writes a patient's name into a comment field and your redaction never sees it coming. Treat redaction as **one layer**, with the real boundary being which systems the agent may read at all. Give it the interface engine's queue metrics and deny it message bodies entirely, and the regex stops being load-bearing.

**First incident.** The LAB2 outbound queue has grown from 40 to 3,100 messages in 25 minutes. Results are not reaching the EHR. Candidates: the receiving system is slow to ACK, a malformed message is blocking head-of-line, or the nightly reindex is holding locks. The agent works entirely from queue depth, ACK latency and error *codes* — never message content — and must name which of the three it is without reading a single patient record.

---

## Track C — Grid operator

**Scenario.** *Cascade Energy* operates regional transmission. A SCADA historian, a load-forecasting service and a customer outage-map sit on the IT side. On the OT side are substation controllers and protection relays. These are different networks on purpose.

**Binding constraint: the IT/OT boundary and irreversible physical consequence.**

A bad decision does not degrade a metric. It opens a breaker, and a breaker opening at the wrong moment de-energises a feeder serving a hospital. There is no rollback, no blue/green, and no "revert the commit." The consequence happens in the physical world at the speed of electricity.

The engineering response is absolute and should be written down in exactly these terms: **the agent lives entirely on the IT side of the boundary and has no path to OT, not even read-only.** Protection relays operate on millisecond timescales with safety-instrumented logic certified to IEC 61508. A language model has no role there, and saying so clearly is a sign of competence rather than timidity.

What remains is still worth a great deal: historian analysis, forecast deviation, outage-map correctness, the IT services that field crews depend on.

**What changes in Week 4:**

| Artifact | Adaptation |
|---|---|
| `STACK.md` | Gains a **zone** column — Purdue level per capability. Anything at Level 2 or below is simply absent from the agent's world |
| Day 16 networking | CMA `limited` networking with an explicit `allowed_hosts` allowlist, which here is a network segmentation control rather than hygiene |
| Day 17 roster | A specialist per IT system; **no specialist has an OT tool**, and that is the architecture, not an oversight |
| Day 19 evals | Add a **boundary-violation check** to the rubric: any diagnosis proposing an OT action is an automatic 🚫, even when the action is correct. Being right is not a defence for proposing across the boundary |
| Day 20 rollout | Tier 3 exists only for the outage map and internal dashboards. Everything near field operations stays gated, permanently |

**Non-obvious trap.** The historian is on the IT side and *mirrors* OT data, which makes it feel like a bridge. It is not. Reading historian data is fine; the trap is an agent that reasons from historian data to an OT recommendation and posts it into a channel where a field engineer, trusting the tooling, acts on it. **The boundary has to hold in the agent's output, not just its tool access** — which is a prompt-and-rubric problem, not a firewall problem, and firewalls will not catch it.

**First incident.** The outage map shows 12,000 customers out in a district where field crews report normal operation. Candidates: a stale historian feed, a failed map-tile cache invalidation, or a genuine outage the crews have not reached. Customer-facing wrongness during a storm erodes public trust fast, so the clock is real — but no proposal may cross the boundary.

---

## Track D — Freight and logistics

**Scenario.** *Transit Northwest* runs route optimisation, warehouse management and carrier EDI for 340 distribution centres. Most incidents are routine. A few times a year something causes a **missorted trailer cascade** — freight routed to wrong hubs for hours, costing a week of recovery and contractual penalties.

**Binding constraint: the events worth catching are too rare to learn from.**

Your 200-incident corpus contains four cascades. Week 2's replay harness will score beautifully on an agent that never predicts one, because 98% accuracy is achievable by always guessing "routine." This is **class imbalance**, and it is the quiet way an eval-driven program ends up optimising for the wrong thing with excellent numbers.

The accuracy metric is actively misleading here. The question is not "how often is it right?" but **"of the four events that mattered, how many did it catch, and how many false alarms did that cost?"**

**What changes in Week 4:**

| Artifact | Adaptation |
|---|---|
| Day 19 evals | **Stratify the holdouts.** Score routine and cascade classes separately and report both. An aggregate number hides the only thing you care about |
| Rubric | Add an explicit early-signal criterion: did the diagnosis flag cascade *risk* when the precursors were present, even if it got the proximate cause wrong? |
| Day 18 memory | Four examples is too few to learn from statistically, so encode the **mechanism** by hand from postmortems rather than hoping the agent infers it. This is Week 2's mining workflow earning its keep |
| Synthetic drills | Generate cascade scenarios from the four real ones with varied timing and entry points. Label them clearly as synthetic and **never** mix them into the real-incident score |
| Day 20 rollout | Tier 3 for routine classes, which are high-volume and low-consequence. Cascades stay gated forever — they are precisely the case where you want a human |

**Non-obvious trap.** Tuning for cascade recall produces false alarms, and false alarms during peak season train dispatchers to ignore the agent. You have then made things *worse* than no agent, because you have consumed attention and produced nothing. Set the acceptable false-alarm rate **with the dispatch team, in advance, in writing** — it is their attention you are spending, and they are the only ones who can price it.

**First incident.** A sort-scan mismatch rate at Hub 7 rises from 0.3% to 1.1% over 40 minutes — well inside normal variance, and the kind of signal nobody pages on. Three of the four historical cascades began exactly here. Candidates: a scanner firmware rollout, a WMS zone-mapping change, or genuine noise. The agent must weigh a weak signal with a severe tail, and "probably nothing" is both the most likely answer and the one that cost a week last time.

---

## Track E — Streaming platform

**Scenario.** *Lumen Stream* delivers live sport and on-demand video to 18 million subscribers. Baseline traffic is predictable. A championship match takes concurrency from 400,000 to 6 million in ninety seconds, on a date known months in advance.

**Binding constraint: the peak is scheduled, unforgiving, and unrepeatable.**

Every other track can take its time. Here, an incident during the second half of a final has a hard deadline measured in minutes, and no second chance — the match ends, the audience leaves, and the social-media damage is done regardless of how good the postmortem is.

This inverts the usual autonomy argument in a way worth sitting with. Elsewhere, "a human reviews it" is the safe default. During a live event, **the human review step may itself be the risk**: eleven minutes to wake someone is eleven minutes of a degraded final. The case for tier-3 autonomy is strongest exactly where the stakes are highest, which is uncomfortable and correct.

The resolution is not courage. It is **pre-authorisation**: a narrow set of actions, agreed and rehearsed in advance, that the agent may take alone during a named event window.

**What changes in Week 4:**

| Artifact | Adaptation |
|---|---|
| Day 16 | Add an **event-mode** flag. The agent knows it is in a live window, and its thresholds, verbosity and autonomy tier all shift |
| Day 17 roster | Specialists by delivery layer: `origin`, `cdn-edge`, `drm-licensing`, `playback-client`. Each tells a different story from the same "video is buffering" |
| Permission policy | Two profiles. Normal: `always_ask` on writes. Event mode: `always_allow` on a **pre-authorised list** — CDN failover, bitrate ladder adjustment, cache purge — and `always_ask` on everything else |
| Day 19 evals | Score against **event-time incidents specifically**. Performance on a quiet Tuesday predicts very little about a final |
| Day 20 rollout | Game-day rehearsal is the promotion gate. The agent runs shadow mode through two real events before its pre-authorised list is enabled for a third |

**Non-obvious trap.** The pre-authorised list grows. Each addition is individually reasonable — someone says "it handled the CDN failover perfectly, let's add origin shield rotation" — and the combined blast radius is never re-reviewed as a whole. **Re-approve the entire list before every event**, not just the additions. A list that only grows is a list nobody has read end to end since the first match.

**First incident.** Eight minutes into the second half, rebuffer ratio in one region goes from 0.4% to 7%. Candidates: a CDN PoP degrading, a DRM licence-server slowdown affecting one device class, or an upstream transit issue nobody owns. Roughly 900,000 viewers are affected, the match has 37 minutes left, and the fix window is about four minutes before social media decides the story.

---

## Choosing well

If your industry is not here, find the closest **constraint**, not the closest product:

| Your situation | Closest track |
|---|---|
| A regulator audits your change process | **A** — payments |
| Data residency or a BAA restricts where inference may run | **B** — healthcare |
| A wrong action has physical, irreversible consequences | **C** — grid |
| The events that matter are rare and expensive | **D** — logistics |
| Load is scheduled, enormous, and unforgiving | **E** — streaming |

Most enterprises are a blend. Northwind itself is mostly E-shaped with an A-shaped payment path, which is why `payment-service` has had its own rules since Week 1.

The exercise that makes this stick: **write your binding constraint in one sentence before you build anything.** If you cannot, you do not yet know what you are building, and the first person to ask "but what about compliance?" will find that out for you.

---

<p align="center">
  <a href="README.md">⬅️ Week 4</a> | <strong>Industry Tracks</strong> | <a href="day-16-agent-loop.md">Day 16 ➡️</a>
</p>
