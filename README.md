# Hansard Lines

[Search House of Commons debates on CoolCode.ca](https://coolcode.ca/hansardlines/). Look up your own phrase, compare dates, filter by speaker or recorded party, and open the exact intervention in the official parliamentary record. The opening chart compares housing and groceries without downloading the speech index. Try [Halifax and Vancouver](https://coolcode.ca/hansardlines/#q=Halifax&with=Vancouver&preview=1) or choose More pairs. The [phrase directory](https://coolcode.ca/hansardlines/phrases/) also works without JavaScript.

<!-- coolcode:guide -->
Try tariff and tariffs together around March 4, 2025. Compare equal numbers of House sittings on each side, change the cutoff, or switch the trend from years to months. Expand a year to read the official debates. The historical topics span all speakers in the English edition, including translations. Search any wording by speaker or party in the latest 20 sittings. Open a linked MP to compare recent interventions and follow a tagged bill to the same member’s votes.
<!-- /coolcode:guide -->

## Coverage and sources

The weekly collector uses the [OpenParliament debate index](https://openparliament.ca/api/) to discover the latest indexed sitting and its official House of Commons URL. It checks the returned identity and fetches every included English XML transcript directly from Parliament, verifying the newest document date against the listing. The index may lag a newly published sitting. When it is unavailable, discovery falls back to the [official latest English Hansard](https://www.ourcommons.ca/DocumentViewer/en/house/latest/hansard). The beginning of a session may have fewer than the configured number of sittings. Sitting dates and source check dates are shown separately. Historical commits preserve earlier editions. The full-text corpus is a rolling window within the current session. The historical comparison retains earlier counts.

The index includes text in attributed intervention paragraphs, including quotation text, questions and responses by the Chair. It omits stage directions, procedural blocks outside those paragraphs, committees and the French edition. Search matches exact sequences of whole tokens within a paragraph, case insensitively, preserving accents and treating straight and curly apostrophes alike. Punctuation between words is ignored. Overlapping mentions count. The denominator is the word count after applying the same filters to every included intervention, including those without a match. Party labels come from the attribution on the turn itself. A role or a name without an explicit recognized party label goes under “Party not stated”. Mentions alone do not establish a speaker’s views.

The House of Commons supplies the debates under the [Speaker’s Permission](https://www.ourcommons.ca/en/important-notices). This non-commercial tool is an unofficial index. For full context and the authoritative text, follow each link to the official transcript. Search inputs and filters are processed locally. Shareable selections use URL fragments.

## Finding phrases used together

Choose **Both in one turn** to [find interventions mentioning both housing and groceries](https://coolcode.ca/hansardlines/#q=housing&with=groceries&show=both), or enter another pair. The two phrases can occur in separate paragraphs of the same turn. Each matching turn counts once in the results and speaker ranking. The chart still counts mentions of each phrase separately. Its arrows skip sittings with no mentions of either phrase. Select a sitting to narrow the results, or choose **Read all sittings** to remove the date filter.

## Historical comparisons

[Tariff talk over time](https://coolcode.ca/hansardlines/history/tariffs/) combines two whole words. Separate pages cover each spelling and the other configured phrases. The default cutoff is March 4, 2025, when new US tariffs on Canadian goods took effect. The House sat on December 17, 2024 and next on May 26, 2025. The comparison therefore spans an election and a change of Parliament. It measures word frequency across all subjects and speakers, and cannot establish what caused a change.

Each side uses the same number of sitting records, shortened to the smaller available sample when necessary. The later side includes the cutoff. Rates divide total mentions by total indexed words and multiply by 10,000. Months without sittings are omitted. A zero is a real sitting with no matching phrase. Select a transcript for an example, then follow the same search into recent House motion descriptions in Vote Record. Motion descriptions use a separate collection and different matching rules.

The weekly refresh recomputes the rolling window, fills gaps since the last check and preserves earlier counts. Older summaries can predate House corrections. Each history row holds the sitting date, Parliament, session, sitting number, word count and sparse triples of phrase index, count and example intervention ID. No full historical transcripts are bundled. All historical pages, year tables and links are generated offline and listed in the project sitemap.

## Expand or customize

Edit `history.cutoff` or `history.window` (10, 20, 50 or 100) and rebuild to change the opening comparison. To add a historical phrase or recheck all transcripts, edit `history.phrases` as needed, retain tariff and tariffs, run `python3 scripts/archive.py` and then run the checks and build below. A full rebuild downloads every included XML sitting. The usual weekly run only downloads recent and missing sittings. When the session changes, append the outgoing Parliament number, session number and verified final sitting number as a triple to `history.closed_sessions` before refreshing. An unconfirmed transition stops publication to protect coverage. Commit `web/data/history.json` with the configuration. Historical counts are independent of the recent phrase directory.


The default comparison is the first entry in `comparisons` in `config.json`. Add a pair such as `["rent", "housing"]` using exact entries from `phrases`. A single-entry comparison is also valid. Rebuild to regenerate the compact chart index, static reports and sitemap. The preview links to the first matching intervention for each phrase and sitting. It selects the tallest bar initially, taking the earliest sitting in a tie. If every value is zero it selects the first sitting. Both series share the same scale. In the full search, party and speaker filters affect both series and their denominators. Picking a date narrows the excerpts while keeping the other dates on the chart. Speaker bars rank up to five names by mentions in the selected results. A dash indicates that the filtered sitting contains no indexed words. Copy the page URL to share a selection. The rolling window can change when the weekly edition is replaced.

Edit `config.json` to change the number of sittings or add an English word group to the phrase directory. Use distinct phrases that generate different lowercase ASCII directory names. Interactive searches accept arbitrary words independently of the curated list. Run the collector for changes to the corpus window. A failed collection or validation stops publication and keeps the previous live snapshot. Adding a curated report only needs the offline build.

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

Push to main to deploy through GitHub Pages. The Saturday collector at 10:47 UTC can also be dispatched manually via `refresh.yml`. It validates the complete edition, commits it with the Actions bot’s noreply identity and dispatches `pages.yml`. The separate weekly guard monitors the scheduled workflow. The hub can probe `data/status.json` for check date, sitting range and intervention count. Static result URLs are listed in the project `sitemap.xml`.

## From a speech to the division

[Follow Bill C-39](https://coolcode.ca/hansardlines/#mp=30552&bill=C-39&session=45-1)
or open [the member’s recent remarks](https://coolcode.ca/hansardlines/#mp=30552).
Only the House PersonId, session and bill code travel between tools. Results
change as sittings leave the window. An empty list cannot establish silence,
absence, or support for any measure.

The normal refresh builds `web/data/attributions.json` from the same sitting
XML, [House directory](https://www.ourcommons.ca/members/en/search/xml) and
[LEGISinfo session records](https://www.parl.ca/legisinfo/en/bills/json?parlsession=45-1).
An ordinary speaker must match the directory name and riding. An abbreviated
turn uses the same House affiliation ID and exact name. Some role attributions
omit the riding. To verify a new role in session 45-1, check its
`PersonSpeaking/Affiliation@DbId` and the official profile link at
`https://apps.ourcommons.ca/ParlDataWidgets/en/intervention/INTERVENTION_ID`.
Store that affiliation ID as the key with [PersonId, intervention ID] in
`scripts/roles-45-1.json`. Keep different sessions separate. Ambiguous or
unmatched speakers remain searchable by text.

Only explicit House Document Type 3 IDs matched to that session in LEGISinfo
produce bill links. The mention can be part of a quotation or another debate.
Read the linked transcript for context. The linked votes are individual motions.
The member and bill lists carry separate check dates. On a failed lookup the
last available same-session reference list is reused. No membership or motion
is inferred from a free-text search.
