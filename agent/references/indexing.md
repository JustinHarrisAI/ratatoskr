# Indexing after a change goes live

Every run, after any change to the business's site is live (a merged and deployed PR, a site rebuild, a redirect batch, a new or retitled page), tell the search engines. the owner, 2026-12-01: "always set the indexing after done". Prevents: new or changed pages waiting weeks for a recrawl.

The queue is the Brain's `work/seo/indexing-queue.md`: one row per URL with the date added, why, and the date requested. Anyone (an orchestrator, a build session, the owner) may add rows. Create the file if it is missing.

Daily pipeline (R73, PROPOSED): `ratatoskr/indexing.py` runs after the findings PR and before the email, for every client. It resubmits that client's sitemap in Search Console, sends Indexing API URL_UPDATED for every URL whose sitemap lastmod changed since the last submit or that went live in trying.json or the recheck ledger, writes `<run-dir>/indexing.json`, and updates that client's `indexing-state.json`. The email shows one plain line. A 403 is recorded as "403 (service account not owner on the property)". An indexing error never blocks the email. The 200-per-day Indexing API quota is shared across clients. This is the default daily path.


## Steps

1. Add every URL that changed live since the last run to the queue: changed pages, new pages, and the source and target of every new redirect. Read the site repo's merged PRs since the last run to find them.
2. IndexNow: submit every queued URL not yet sent to IndexNow, using the key file the site hosts at its root. Record the HTTP status. IndexNow does not reach Google.
3. Google sitemap: if the sitemap changed, resubmit it in Search Console (Sitemaps) and record the "Last read" date and discovered count.
4. Google request indexing: in Search Console URL Inspection for the property, request indexing for queued URLs not yet requested, money-term owner pages first (`work/seo/keywords.md`), then newest first. Use a browser signed in to the business's Search Console account. Search Console allows about 10 a day: when it shows "Quota exceeded", stop, leave the rest queued, and carry them to the next run. Never retry the same URL on the same day.
5. Mark each row with the date and result (requested, quota, already indexed, error) and write the counts in the run record.

## Audit

| Check | Pass Condition |
|---|---|
| Nothing left behind | Every URL changed live since the last run is in the queue |
| Requests recorded | Every row sent today has a date and a result |
| Quota respected | No URL requested twice in one day; rows blocked by quota stay queued |
| Daily API submit | `<run-dir>/indexing.json` holds the sitemap submit status and each URL_UPDATED status code, or a recorded error. A failure does not block the email |
