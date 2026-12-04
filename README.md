# Hansard Lines

[Search House of Commons debates on CoolCode.ca](https://coolcode.ca/hansardlines/). Look up your own phrase, compare dates, filter by speaker or recorded party, and open the exact intervention in the official parliamentary record. The opening chart compares housing and groceries without downloading the speech index. Try [Halifax and Vancouver](https://coolcode.ca/hansardlines/#q=Halifax&with=Vancouver&preview=1) or choose More pairs. The [phrase directory](https://coolcode.ca/hansardlines/phrases/) also works without JavaScript.

<!-- coolcode:guide -->
Start with housing and groceries, or compare Halifax and Vancouver. Each group of bars represents a House of Commons sitting. Choose a date for links to the exact remarks. Switch to mentions per 10,000 words to account for debates of different lengths. Search your own phrases to rank speakers and read excerpts. The English edition includes translations.
<!-- /coolcode:guide -->

## Coverage and sources

The weekly collector uses the [OpenParliament debate index](https://openparliament.ca/api/) to discover the latest indexed sitting and its official House of Commons URL. It checks the returned identity and fetches every included English XML transcript directly from Parliament, verifying the newest document date against the listing. The index may lag a newly published sitting. When it is unavailable, discovery falls back to the [official latest English Hansard](https://www.ourcommons.ca/DocumentViewer/en/house/latest/hansard). The beginning of a session may have fewer than the configured number of sittings. Sitting dates and source check dates are shown separately. Historical commits preserve earlier editions. The live corpus is a rolling window within the current session.

The index includes text in attributed intervention paragraphs, including quotation text, questions and responses by the Chair. It omits stage directions, procedural blocks outside those paragraphs, committees and the French edition. Search matches exact sequences of whole tokens within a paragraph, case insensitively, preserving accents and treating straight and curly apostrophes alike. Punctuation between words is ignored. Overlapping mentions count. The denominator is the word count after applying the same filters to every included intervention, including those without a match. Party labels come from the attribution on the turn itself. A role or a name without an explicit recognized party label goes under “Party not stated”. Mentions alone do not establish a speaker’s views.

The House of Commons supplies the debates under the [Speaker’s Permission](https://www.ourcommons.ca/en/important-notices). This non-commercial tool is an unofficial index. For full context and the authoritative text, follow each link to the official transcript. Search inputs and filters are processed locally. Shareable selections use URL fragments.

## Expand or customize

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
