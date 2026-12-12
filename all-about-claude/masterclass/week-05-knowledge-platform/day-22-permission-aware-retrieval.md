# Day 22 — Permission-Aware Retrieval

> **Artifact:** Search that authorizes before it ranks, with per-user scoped statistics
> **Done when:** two users run the same query and neither can infer anything about the other's corpus.

---

## ① Why it matters

Yesterday's ACL evaluator answers one question: may this principal see this document? Today you wire it into retrieval, and the wiring is where the leaks are.

The decision is correct and the system still leaks, through a path nobody reviewed:

- A snippet quoting a denied document inside an allowed one
- A result count that changes depending on content you cannot see
- Relevance scores shifted by corpus-wide term statistics
- A cache keyed on the query but not the user
- An autocomplete trained on everyone's documents

Each of these is a side channel. Individually they look like minor leaks of metadata rather than content, and the usual reaction is that it does not matter much. It matters more than it looks: *"does a document containing the phrase 'acquisition of Brightline' exist?"* is often the entire secret, and a result count answers it.

---

## ② Concept brief

### The one rule: authorize, then rank

```python
def search(self, query, user_id, limit=10):
    principal = self.graph.principal(user_id)

    # 1. AUTHORIZE -- this is the universe for this query, not a filter on results
    candidates = self.authorized_docs(principal)

    # 2. Statistics over the AUTHORIZED set only
    # 3. Rank
```

The inverse — rank the corpus, then drop unauthorized results from the top-k — is the single most common architecture in homegrown versions, because it is what every vector database tutorial does and it performs better.

What makes it dangerous is that it does not fail like a security bug. It fails like a **relevance** bug. The user asks for 10 results and gets 3, because 7 of the top 10 were filtered. Someone fixes it by fetching top-100 and filtering down. Then top-500 for users with narrow access. **Fetch width is now a security parameter**, nobody has written that down, and the next person to tune it for latency will not know.

Authorize-first costs more per query. It is the only version where the width of your candidate fetch is not load-bearing for correctness.

### Scope your statistics, not just your results

BM25 scores depend on corpus statistics — document frequency, average document length, corpus size. Compute them over the whole corpus and a user's *scores* become a function of documents they cannot see.

That is measurable. Issue a query, observe the score, and you can infer how many documents in the full corpus contain a term. For a well-chosen term, that is a meaningful disclosure — "how many internal documents mention 'Brightline'" is an answer someone would pay for.

```python
n = len(candidates)                          # not len(self.docs)
df[t] = sum(1 for d in candidates if ...)    # not corpus-wide
```

See it:

```bash
python3 kindex.py --leak-probe "cardholder data retention"
```

Each user's scores are internally consistent and reveal nothing about anyone else's corpus.

**The honest caveat:** this costs real performance. Per-user statistics defeat the caching that makes BM25 fast, and at scale production systems do precompute global statistics and accept the channel as a modelled risk. The point is not that global statistics are forbidden — it is that this is a **decision with a named tradeoff**, and most teams make it by accident in the direction of leaking.

### Everything flows through one gate

```python
def authorized_docs(self, principal) -> list[Document]:
    return [d for d in self.docs.values() if can_access(principal, d.permissions)]
```

Every retrieval path — search, agent context assembly, the MCP tool, citation resolution, "related documents," autocomplete — must come through here.

A path that builds its own candidate set is a path that will eventually be wrong, and it will be wrong quietly. The architectural discipline is to make this function the only way to obtain documents, so a new feature has to go through it to get anything at all.

### Snippets are content

A snippet is document text. If it comes from a denied document, you have leaked that document regardless of whether its title appeared in the list.

The subtle version: highlighting a query term in an allowed document is fine. Generating a snippet that *summarises across* retrieved context, where the context included a denied document, is not. This is why context assembly for an agent must use the same authorized set — it is the same problem one layer up, and it is the layer where people forget.

### Ranking signals from the graph

Beyond text relevance, Glean's Enterprise Graph contributes signals: recency, authorship, engagement, whether a document is authoritative, proximity to the user's team.

These are genuine quality wins, and each one is also a potential channel. "Documents your team engages with" computed over engagement you cannot see is a disclosure about your colleagues' reading habits.

The safe formulation is to compute graph signals **within the authorized set**. You lose some ranking quality. You keep the property that a user's results are a pure function of what they may see, which is the property that lets you reason about the system at all.

### Caching

Cache keys must include the principal, or at minimum the resolved group set.

A cache keyed on query text alone will serve one user's authorized results to another. This is such a direct leak that it feels obvious, and it still happens constantly — because caching is usually added later, by someone optimising latency, who is not thinking about authorization.

Keying on the **group set** rather than the user ID is the useful middle ground: users with identical group membership share cache entries safely, which recovers most of the hit rate.

---

## ③ Guided lab (90 min)

### Step 1 — Trace a query end to end

```bash
cd lab-assets
python3 kindex.py --user ana@northwind.com --query "cardholder data retention"
python3 kindex.py --user ben@northwind.com --query "cardholder data retention"
```

Ana gets the PCI runbook. Ben gets `0 result(s)` — not a filtered list, not a "you lack permission" message. The document is not in his universe.

Open [`kindex.py`](lab-assets/kindex.py) and find the comment block in `search()`. Three numbered steps, in that order, and the order is the lesson.

### Step 2 — Break it the way real systems break

Rewrite `search()` to rank first and filter after:

```python
# THE BUG -- do not keep this
def search_wrong(self, query, user_id, limit=10):
    principal = self.graph.principal(user_id)
    scored = self._score_all(query)                     # entire corpus
    scored.sort(key=lambda h: -h.score)
    top = scored[:limit]                                # rank first
    return [h for h in top                              # filter after
            if can_access(principal, h.doc.permissions)]
```

Now run Ben's query. He gets zero results — correct output. Then run a broad query where several denied documents rank highly, and watch him get 2 results where Ana gets 10.

**No data leaked.** That is what makes this instructive: the bug is invisible from a security test and loud from a user. The next ticket says "search is broken for the support team," and the fix that gets shipped under pressure is to widen the fetch.

Write down what happens when `limit` is raised to 200 and the fetch width becomes the thing standing between a user and someone else's documents.

### Step 3 — Find the statistics channel

```bash
python3 kindex.py --leak-probe "cardholder data retention"
```

```
  ana@northwind.com      sees  7 docs  [('wiki-002', 6.674)]
  ben@northwind.com      sees  5 docs  []
  eve@northwind.com      sees  2 docs  []
```

Now make the statistics global — in `search()`, change `n = len(candidates)` to `n = len(self.docs)` and compute `df` over `self.docs.values()`. Re-run.

Scores shift for users whose authorized set differs from the corpus. The shift is small, deterministic, and a function of documents the user cannot see. With enough queries it is an oracle.

Revert, then write two sentences in `docs/retrieval-decisions.md` on whether you would accept global statistics at your scale, and what you would do to bound the channel if you did.

### Step 4 — Check the snippet path

```bash
python3 leak_test.py --verbose
```

Layer 2 checks something easy to miss: for every denied document, it pulls distinctive terms from that document's body and asserts those terms do not appear in **any snippet or title** returned to that user.

Find the check in [`leak_test.py`](lab-assets/leak_test.py):

```python
echoed = [t for t in terms if t in blob and t not in tokenize(h.doc.text)]
```

Content from a denied document appearing in an allowed document's snippet is a leak, even though the document itself never appeared. This is the assertion that catches a summarisation layer that was handed unauthorized context.

### Step 5 — Build the MCP bridge

The platform's value is agents consuming it, which means an MCP server exposing permission-aware search — the same way Glean's MCP results respect the authenticated user's permissions.

The critical detail is the identity:

```python
# mcp_knowledge.py (sketch)
@server.tool()
async def knowledge_search(query: str, limit: int = 10) -> list[dict]:
    """Search Northwind knowledge. Returns only documents the CALLING USER
    can already open in the source system."""
    user_id = session.authenticated_user     # NOT a configured service identity
    hits = index.search(query, user_id, limit=limit)
    return [{"title": h.doc.title, "url": h.doc.url,
             "snippet": h.snippet, "source": h.doc.datasource} for h in hits]
```

`session.authenticated_user` is the whole design. An MCP server configured with a service identity that can read everything would hand every connected agent a bypass of the layer you spent two days building — and it would work perfectly in testing, because the developer testing it has broad access.

Wire it into a Week 4 agent and verify: the same agent, invoked by Ana and by Ben, returns different grounding.

---

## ④ Enterprise hardening (45 min)

### Decide the deletion story

A document is deleted at the source. Until the next sync, your index still has it and still serves it.

For most content that is acceptable. For a document deleted *because* it was posted in error — the compensation spreadsheet in the wrong channel — it is not, and that is exactly the case where someone will ask what your system did.

You need a **tombstone path**: an out-of-band way to remove a document immediately without waiting for a sync. Build it before you need it, because you will need it during an incident when nobody wants to be reading code.

### Instrument the authorization rate

Log, per query: how many documents were in the corpus, how many were authorized, how many were returned.

The ratio is a health signal nobody thinks to watch. A sudden rise in the authorized fraction across many users means an ACL change, an identity sync problem, or a regression — and it shows up here days before anyone reports it. A sudden fall means content has gone dark, usually from a dangling group reference.

### Budget for the cost

Authorize-first is more expensive. Be honest about where it goes:

- Group resolution per query — cache aggressively, keyed on user, invalidated on identity sync
- ACL evaluation per document — cheap individually, linear in corpus size
- Per-user statistics — the real cost, and the one that defeats caching

At a few thousand documents, none of this matters. At millions, the standard answer is to push ACL filtering into the search engine itself as an indexed filter — a pre-filter on the posting list rather than a post-filter on results. That is still authorize-first. It is the same architecture, implemented where it is fast.

### Keep citations inside the boundary

Every claim an agent makes should cite a document, and **every cited document must be one the user can open**. A citation to a document the user cannot access is both a dead end and a disclosure that it exists.

Resolve citations through `authorized_docs()` like everything else. If a citation does not resolve, drop the claim rather than citing nothing — an uncited claim in a grounded system is worse than no claim, because users have learned to trust the citations.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/kindex.py docs/retrieval-decisions.md
git commit -m "feat(platform): authorize-before-rank retrieval with scoped statistics"
```

### Done when

- [ ] `search()` authorizes before ranking
- [ ] Statistics are computed over the authorized set
- [ ] All retrieval paths route through `authorized_docs()`
- [ ] You built the rank-then-filter version and saw how it fails as a *relevance* bug
- [ ] `--leak-probe` shows per-user consistency
- [ ] Snippets are checked for content echo from denied documents
- [ ] Cache keys include the principal or group set
- [ ] An MCP tool uses the **calling user's** identity
- [ ] A tombstone path exists for immediate removal
- [ ] Authorization-rate metrics are instrumented

### Checkpoint questions

1. Why does rank-then-filter present as a relevance bug, and why is that worse than presenting as a security bug?
2. How can corpus-wide BM25 statistics disclose information, and when might you accept that?
3. A snippet of an allowed document quotes a denied one. Has anything leaked?
4. Your cache is keyed on query text. What is the first thing that goes wrong?
5. Why must an MCP knowledge server use the calling user's identity rather than a service account?
6. Authorized-fraction jumps from 40% to 90% across all users overnight. What do you check?

---

## 📚 Going deeper

- [Glean: core security principles](https://docs.glean.com/security/security-principles) — enforcement across search, answers, agents and MCP
- [Glean: connector refresh rates](https://docs.glean.com/connectors/crawling-refresh-rates.md) — permission-change propagation
- [Week 4 Day 16](../week-04-agents/day-16-agent-loop.md) — the agent that will consume this

---

<p align="center">
  <a href="day-21-identity-and-acls.md">⬅️ Day 21</a> | <strong>Day 22</strong> | <a href="day-23-agent-spec.md">Day 23 ➡️</a>
</p>
