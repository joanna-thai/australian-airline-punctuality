---
name: analyze
description: Answer an ad-hoc business question about Australian airline punctuality, cancellations, market share or routes, end to end, with SQL, result, interpretation, caveats and machine-checked claims, saved to analyses/. Use for any data question ("who is most punctual", "how did X change", "which routes...").
argument-hint: "<business question>"
---

# /analyze <question>

Delegate to **data-analyst-specialist**; it consults reviewers. You integrate and report.

1. **Frame**: rewrite the question as metric + population + period + comparison. If it is
   ambiguous (e.g. "best airline": punctuality? cancellations? raw or mix-adjusted?),
   pick the most defensible reading, state it, and mention the alternative.
2. **Query** with `/write-query` conventions via `uv run bench sql "..."`.
3. **Check**: rankable sample, partial year flag, COVID years, intervals for close calls.
   Comparing airlines? Report raw AND mix-adjusted.
4. **Review**: `statistical-methods-reviewer` (comparisons/trends) and
   `aviation-domain-expert` (interpretation) in parallel.
5. **Write** `analyses/<YYYY-MM-DD>_<slug>.md` using [template.md](template.md).
   Every number in the prose must have a matching entry in `claims:` (SQL + expected value
   + tolerance). Use rounding consistent with the prose (e.g. `round(x*100, 1)`).
6. **Chart** (optional): `/create-viz` if a picture helps; embed the PNG.
7. **Validate**: `uv run bench validate` must pass, including the new claims.

Reply with: the answer in 2-3 sentences, the file path, and the validation line.
