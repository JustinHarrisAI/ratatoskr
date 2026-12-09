# Stage 01 step 2d: directory gap check

Run from `stages/01-onsite-audit/CONTEXT.md` step 2d. Do steps 2d.1 to 2d.6 in order. Every step records exactly one result code; a step with no code is a skipped step. Check only the listing pages this step names; never search the web or the site for more. Never propose from this step a new page, a title, H1, first-sentence or hero change, a link purchase, a press release, a guest post or any outreach (R4). This step never signs up, claims, submits or pays.

The client's domain is the value of the `Website` row in `factory/facts.md`.

## Steps

2d.1 Name, address and phone lock, once per site. Read exactly three rows of `factory/facts.md`: `Public business name`, `Business phone` and `Business address`. Never use any other row for these fields. Check the client's home page and contact page against those rows as follows. A value appears on a page when it is in the visible text, not only in JSON-LD. Split `Business address` on commas and trim each part. With two or more commas: city is the second-to-last part, state is the last part, and street is everything before those two. With fewer than two commas: there is no street, and the whole value is the city and state.
- `factory/facts.md` lacks one of the three rows: `nap:<site> UNVERIFIED: facts.md lacks <row>`. Every term then records `dir:<term> held: NAP not locked`. Stop step 2d.
- Name: `Public business name` must appear on both pages, character for character.
- Phone: the digits of `Business phone`, in order, must appear on both pages.
- City and state: the city must appear on both pages; the state matches when the page shows its abbreviation or its full US state name. A page that writes the state in the other form is not a difference.
- Street: if a page contains the street, the street must appear on that page character for character. If a page does not contain the street, that is not a difference. This step never proposes adding the street to the site.
- All of those hold on both pages: `nap:<site> none`.
- Any name, phone, city and state, or shown-street difference: a finding with fix type `nap-lock` and dedupe key `nap:<site>`, naming each difference. Every term then records `dir:<term> held: NAP not locked`. Stop step 2d. A listing filed with a wrong value spreads it. The fix never adds the street to the site.

2d.2 Eligibility, per money term in `work/seo/keywords.md`. A term is named only when the brief says to check that term; the daily keyword list does not name a term. (superseded by R18 once approved)
- The term has no owner in `keywords.md`: `dir:<term> not-applicable: no owner in keywords.md`. Next term.
- Step 2a recorded `strike:<term> none` (position 1 to 3), the brief does not name the term, and steps 2b and 2c passed no candidate for it: `dir:<term> not-applicable: position 1 to 3`. Next term.
- When the brief names every money term (the daily run under R18, and the full run), the position 1 to 3 exemption is off: every term goes on to 2d.3, as R18 requires. Prevents: a top-ranked term never checked for directory gaps, and an undocumented difference between the full audit and the daily run. **PROPOSED (the owner, 2026-11-30, blind audit gap report)**
- Otherwise go to 2d.3.

2d.3 Listing pages. Take, for the exact term: the page 1 results step 2c used (or, if 2c did not run for this term, the brief's page 1 results, or one Google organic live advanced call under R5's exception with depth 10, desktop and the location rule of step 2c.2), plus every candidate step 2b or 2c passed for the term. Read each result's `url` field, never its breadcrumb label. Keep a URL only if it is a listing page: a page that lists 3 or more businesses, or a business profile page on a site that hosts profiles for many businesses (the same test as step 2b.8).
- No page 1 results and no candidates: `dir:<term> UNVERIFIED: no SERP data`. Next term.
- No listing page kept: `dir:<term> none`. Next term.

2d.4 Listed or not, per listing page. Fetch the page. The client is listed when the page shows the `Public business name` value, or links to the client's domain, or shows the digits of the `Business phone` value.
- The page does not answer with status 200: that page records `UNVERIFIED: listing page returned <status>`.
- Listed: that page records `listed`.
- Not listed: go to 2d.5 for that page.

2d.5 Closeable or not, per unlisted page. Look only at the listing site's own public add, submit or claim page, reached from a link on the listing page or the site's home page. Never create an account to find out.
- No such page: that page records `not-closeable`.
- The page shows a price or a paid plan as the only way to be listed: that page records `paid`, with the price, or "price UNVERIFIED".
- The page shows a free way to be listed and the client fits the listing's category: that page records `free`, with the add, submit or claim URL.
- The price cannot be seen without an account: that page records `UNVERIFIED: fee unknown`.

2d.6 Result, per money term, taking the first rule that matches:
- Any page is `free`: a finding with fix type `directory-listing` and dedupe key `dir:<term>`, listing every `free` page with its rank, its add, submit or claim URL, and the `factory/facts.md` rows the listing asks for. The fix is off the site: stage 02 never picks it, and the orchestrator names who claims it. The finding also lists any `paid`, `not-closeable` and `UNVERIFIED` pages.
- Any page is `paid`: `dir:<term> paid-opportunity`, with each page, its rank and its price or "price UNVERIFIED". Only the owner approves that spend (R5); this step does not ask. Prevents: spending money.
- Any page is `UNVERIFIED`: `dir:<term> UNVERIFIED: <count> listing pages unchecked`.
- Any page is `not-closeable`: `dir:<term> not-closeable`, in the opportunity report.
- Every page is `listed`: `dir:<term> none`.

sameAs: a `directory-listing` finding names the Organization or LocalBusiness schema `sameAs` entry to add once the listing is live. If that schema sits in a shared layout, the finding says so, and no shared-component change is made unless the brief names it.

A step that records an UNVERIFIED code makes the run report say "degraded" with the missing input (R2), never "ok". Method built for JHAI from the Nov 17 audit. Listing and name, address and phone rules from the `jhai-seo` skill's `seo-citations` reference and `jhai-seo-live`'s `jhai-local-presence` 6.5 and 6.8 (adapted from garrettjsmith/localseoskills, MIT).

## Audit

The stage 01 `Directory gap` row passes only when all of these hold:
- `nap:<site>` is a finding, `none` or `UNVERIFIED`, and a `nap` finding or `UNVERIFIED` makes every term record `dir:<term> held: NAP not locked`.
- Every money term in `work/seo/keywords.md` records exactly one of: `dir:<term>` as a finding (each `free` page with its rank and add, submit or claim URL); `dir:<term> paid-opportunity`; `dir:<term> UNVERIFIED:` with its reason (no SERP data, or listing pages unchecked); `dir:<term> not-closeable`; `dir:<term> none` (healthy, not a miss); `dir:<term> held: NAP not locked`; or `dir:<term> not-applicable:` with its reason.
- Every listing page checked in 2d.4 records `listed`, `free`, `paid`, `not-closeable` or `UNVERIFIED`.
- `paid-opportunity`, `not-closeable`, `held`, `not-applicable` and `UNVERIFIED` are never written as `none`.
- Any `UNVERIFIED` code with a run report that says "ok" instead of "degraded" fails.
- A name, address or phone value read from any `factory/facts.md` row other than the three in 2d.1 fails.
- A listing page that was not on the dated page 1 results and not a step 2b or 2c candidate fails.
- Any sign-up, claim, submission, payment, outreach, new page, title, H1, first-sentence or hero proposal from step 2d fails. A `directory-listing` finding picked by stage 02 fails.
- A missing code fails.
