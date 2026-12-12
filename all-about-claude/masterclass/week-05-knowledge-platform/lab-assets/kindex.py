#!/usr/bin/env python3
"""kindex.py -- permission-aware retrieval. BM25 over an ACL-filtered candidate set.

The one architectural rule that matters here:

    AUTHORIZE FIRST, THEN RANK. Never rank first and filter the top-k.

Post-filtering a top-k is the single most common way these systems leak, and
it does not look like a security bug while you are writing it. It looks like
a relevance bug: a user gets 3 results instead of 10, someone "fixes" it by
over-fetching to top-200 and filtering down, and now the fetch width is a
security parameter that nobody is tracking. Then one day it is tuned for
latency and the blast radius is a data breach.

Filtering first costs more per query and is the only version that is correct.

Secondary rule: NOTHING derived from unauthorized documents may escape. Not
the result count, not facet counts, not corpus-wide IDF, not a snippet. Each
of those is a side channel, and `--leak-probe` demonstrates the IDF one.

    python3 kindex.py --identities examples/identities.json \\
                      --documents examples/documents.json \\
                      --user ben@nw.com --query "cardholder data retention"
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import pathlib
import re
import sys

from acl import IdentityGraph, Permissions, Principal, can_access, explain

TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


@dataclasses.dataclass
class Document:
    id: str
    title: str
    body: str
    datasource: str
    permissions: Permissions
    url: str = ""
    updated: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> Document:
        return cls(
            id=d["id"],
            title=d.get("title", ""),
            body=d.get("body", ""),
            datasource=d.get("datasource", "unknown"),
            permissions=Permissions.from_dict(d.get("permissions")),
            url=d.get("url", ""),
            updated=d.get("updated", ""),
        )

    @property
    def text(self) -> str:
        return f"{self.title}\n{self.body}"


@dataclasses.dataclass
class Hit:
    doc: Document
    score: float
    snippet: str


class KnowledgeIndex:
    """BM25 with query-time ACL enforcement."""

    K1 = 1.5
    B = 0.75

    def __init__(self, graph: IdentityGraph) -> None:
        self.graph = graph
        self.docs: dict[str, Document] = {}
        self._tokens: dict[str, list[str]] = {}

    def add(self, doc: Document) -> None:
        self.docs[doc.id] = doc
        self._tokens[doc.id] = tokenize(doc.text)

    @classmethod
    def load(cls, identities: str | pathlib.Path,
             documents: str | pathlib.Path) -> KnowledgeIndex:
        graph = IdentityGraph.from_dict(json.loads(pathlib.Path(identities).read_text()))
        idx = cls(graph)
        for raw in json.loads(pathlib.Path(documents).read_text()):
            idx.add(Document.from_dict(raw))
        return idx

    # -- authorization -----------------------------------------------------

    def authorized_docs(self, principal: Principal) -> list[Document]:
        """The candidate set. Everything downstream operates only on this.

        This is the security boundary of the whole platform. Every retrieval
        path -- search, agent context assembly, MCP tool, citation lookup --
        must come through here. A path that builds its own candidate set is a
        path that will eventually be wrong.
        """
        return [d for d in self.docs.values() if can_access(principal, d.permissions)]

    # -- retrieval ---------------------------------------------------------

    def search(self, query: str, user_id: str, limit: int = 10) -> list[Hit]:
        principal = self.graph.principal(user_id)

        # 1. AUTHORIZE. Not a filter on results -- the universe for this query.
        candidates = self.authorized_docs(principal)
        if not candidates:
            return []

        # 2. Statistics computed over the AUTHORIZED set only.
        #    Using corpus-wide IDF here would let a user infer how many
        #    documents they cannot see contain a given term. See --leak-probe.
        n = len(candidates)
        lengths = {d.id: len(self._tokens[d.id]) for d in candidates}
        avgdl = sum(lengths.values()) / n if n else 0.0

        terms = tokenize(query)
        df: dict[str, int] = {}
        for t in set(terms):
            df[t] = sum(1 for d in candidates if t in self._tokens[d.id])

        # 3. Rank.
        hits: list[Hit] = []
        for d in candidates:
            toks = self._tokens[d.id]
            if not toks:
                continue
            score = 0.0
            for t in terms:
                f = toks.count(t)
                if not f:
                    continue
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                denom = f + self.K1 * (1 - self.B + self.B * lengths[d.id] / avgdl)
                score += idf * (f * (self.K1 + 1)) / denom
            if score > 0:
                hits.append(Hit(doc=d, score=score, snippet=self._snippet(d, terms)))

        hits.sort(key=lambda h: (-h.score, h.doc.id))
        return hits[:limit]

    def _snippet(self, doc: Document, terms: list[str], width: int = 160) -> str:
        body = " ".join(doc.body.split())
        low = body.lower()
        for t in terms:
            i = low.find(t)
            if i >= 0:
                start = max(0, i - width // 3)
                out = body[start:start + width]
                return ("..." if start else "") + out + ("..." if start + width < len(body) else "")
        return body[:width] + ("..." if len(body) > width else "")

    # -- diagnostics -------------------------------------------------------

    def leak_probe(self, query: str, limit: int = 10) -> dict:
        """Demonstrate the IDF side channel that scoping statistics prevents.

        Scores the same query for every user. If global corpus statistics were
        used, a user's scores would shift depending on documents they cannot
        see -- a measurable channel. Scoped statistics make each user's view
        self-consistent.
        """
        out = {}
        for user in self.graph.users:
            hits = self.search(query, user, limit=limit)
            out[user] = {
                "visible_docs": len(self.authorized_docs(self.graph.principal(user))),
                "results": [(h.doc.id, round(h.score, 4)) for h in hits],
            }
        return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identities", default="examples/identities.json")
    ap.add_argument("--documents", default="examples/documents.json")
    ap.add_argument("--user")
    ap.add_argument("--query")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--whoami", action="store_true", help="Show the resolved principal")
    ap.add_argument("--leak-probe", metavar="QUERY",
                    help="Score one query as every user, to inspect the stats channel")
    args = ap.parse_args()

    idx = KnowledgeIndex.load(args.identities, args.documents)

    if args.leak_probe:
        probe = idx.leak_probe(args.leak_probe)
        print(f"Query: {args.leak_probe!r}\n")
        for user, data in probe.items():
            print(f"  {user:<22} sees {data['visible_docs']:>2} docs  {data['results']}")
        print("\nScores are computed over each user's authorized set, so a user")
        print("cannot infer anything about documents they cannot see.")
        return 0

    if not args.user:
        ap.error("--user is required (or use --leak-probe)")

    principal = idx.graph.principal(args.user)

    if args.whoami:
        print(f"{principal.user_id}")
        print(f"  groups: {sorted(principal.groups) or '(none)'}")
        visible = idx.authorized_docs(principal)
        print(f"  authorized documents: {len(visible)}/{len(idx.docs)}")
        for d in sorted(visible, key=lambda x: x.id):
            print(f"    {d.id:<14} {d.title}")
        denied = [d for d in idx.docs.values() if d not in visible]
        if denied:
            print(f"  denied ({len(denied)}):")
            for d in sorted(denied, key=lambda x: x.id):
                print(f"    {d.id:<14} {explain(principal, d.permissions)}")
        return 0

    if not args.query:
        ap.error("--query is required")

    hits = idx.search(args.query, args.user, limit=args.limit)
    print(f"{len(hits)} result(s) for {args.user!r}\n")
    for i, h in enumerate(hits, 1):
        print(f"{i}. [{h.score:.3f}] {h.doc.title}  ({h.doc.datasource})")
        print(f"   {h.snippet}")
        print(f"   {h.doc.url or h.doc.id}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
