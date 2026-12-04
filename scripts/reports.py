"""Generate indexable phrase reports with authoritative, anchored source links."""
from datetime import date
from html import escape
import json
import re
from urllib.parse import quote
from xml.etree import ElementTree as ET

from history_pages import generate
from hansard import LATEST, TERMS, make_status, words, count_phrase


def period(info):
    return (f'{info["sittings"]} sittings from {info["start"]} to {info["end"]} · '
            f'Parliament {info["parliament"]}, session {info["session"]} · English edition')


def label(text):
    return text[:1].upper() + text[1:]


def template(title, description, url, depth, body, tool):
    path = "../" * depth
    canonical = "https://coolcode.ca" + tool["url"] + url
    return f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Hansard Lines · CoolCode</title>
<meta name="description" content="{escape(description, quote=True)}">
<link rel="canonical" href="{escape(canonical, quote=True)}"><meta property="og:title" content="{escape(title,quote=True)}">
<link rel="stylesheet" href="{path}style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body data-tool-id="hansardlines"><a class="skip" href="#main">Skip to content</a>
<header><a href="{path}">← Hansard Lines</a><a href="https://coolcode.ca/">CoolCode.ca</a></header>
<main id="main"><h1>{escape(title)}</h1><p class="intro">{escape(description)}</p>
<p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p>
{body}</main><footer>Unofficial analysis of the House of Commons English Hansard · <a href="{TERMS}">Speaker’s permission</a> · <a href="https://coolcode.ca/report/?tool=hansardlines">Report an issue</a></footer></body></html>"""


def reports(root, stage, tool, page):
    settings = json.loads((root / "config.json").read_text())
    data = stage / "data"
    sittings = json.loads((data / "corpus.json").read_text())
    status = json.loads((data / "status.json").read_text())
    date.fromisoformat(status["checked_at"])
    if status != make_status(sittings, status["checked_at"],status["parliament"],status["session"]):
        raise ValueError("Hansard corpus and coverage metadata disagree")
    phrases = settings["phrases"]
    slugs = ["-".join(words(p)) for p in phrases]
    if not phrases or len(slugs) != len(set(slugs)) or not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", s) for s in slugs):
        raise ValueError("Define distinct English phrases with safe result paths")
    corpus = [[(turn,[words(p) for p in turn["paragraphs"]]) for turn in day["turns"]] for day in sittings]
    totals = [sum(len(p) for _, parts in turns for p in parts) for turns in corpus]
    sources = (f'<a href="{sittings[-1]["url"]}">Official Hansard for {status["end"]}</a> · '
               f'<a href="{LATEST}">Latest House of Commons Hansard</a>')
    coverage = f'{period(status)}. Last checked {status["checked_at"]}.'
    paths = ["phrases/"]
    archive = {}
    if settings.get("history"):
        current = status["parliament"],status["session"],sittings[-1]["number"]
        historical,archive = generate(stage,tool,template,settings["history"],current,status["checked_at"])
        paths.extend(historical)
    entries = []
    pairs = settings.get("comparisons", [phrases[:2]])
    if not pairs or any(not isinstance(pair,list) or not 1 <= len(pair) <= 2 or any(q not in phrases for q in pair) for pair in pairs):
        raise ValueError("Each comparison needs one or two directory phrases")
    preview = dict(history=archive,pairs=pairs, days=[dict(number=d["number"], date=d["date"], url=d["url"], words=w)
                                     for d,w in zip(sittings,totals)], series={})
    directory = stage / "phrases"
    directory.mkdir()
    for phrase,slug in zip(phrases,slugs):
        path = f"phrases/{slug}/"
        paths.append(path)
        needle = words(phrase)
        examples = []
        day_rows = []
        points = []
        mentions, interventions, positive_days = 0, 0, 0
        for day, turns, day_words in reversed(list(zip(sittings,corpus,totals))):
            day_hits = 0
            first = None
            for turn, parts in turns:
                hits = sum(count_phrase(p,needle) for p in parts)
                if hits:
                    if first is None:
                        first = [turn["speaker"], turn["id"]]
                    interventions += 1
                    if len(examples) < 6:
                        link = f'{day["url"]}#Int-{turn["id"]}'
                        examples.append(f'<li><a href="{link}">{escape(turn["speaker"])}</a> · {day["date"]} · {escape(turn["party"])} · {hits} mention{"s" if hits != 1 else ""}</li>')
                    day_hits += hits
            points.append([day_hits, first])
            mentions += day_hits
            positive_days += bool(day_hits)
            rate = day_hits * 10000 / day_words
            day_rows.append(f'<tr><td><a href="{day["url"]}">{day["date"]}</a></td><td>{day_hits:,}</td><td>{day_words:,}</td><td>{rate:.2f}</td></tr>')
        preview["series"][phrase] = points[::-1]
        title = f'“{phrase}” in Canadian House of Commons debates'
        summary = (f'The phrase “{phrase}” appeared {mentions:,} times in {interventions:,} interventions '
                   f'across {positive_days} of the {len(sittings)} sittings indexed from {status["start"]} to {status["end"]}.')
        action = f'<a class="action" href="../../#q={quote(phrase)}">Explore “{escape(phrase)}” by speaker or party →</a>'
        if phrase in archive:
            action += f' · <a href="../../history/{archive[phrase]}/">Compare earlier years</a>'
            if phrase == "tariffs":
                action += ' · <a href="../../history/tariffs/">Compare tariff and tariffs together</a>'
        source_section = ('<h2>Read the recent exchanges</h2><ul>'+''.join(examples)+'</ul>' if examples else
                          '<p>Try a related word in the full index to see whether members used a different expression.</p>')
        body = f"""<p>{escape(coverage)}</p><p>{action}</p>
<section><h2>How often did it come up?</h2><p>Across {status["words"]:,} indexed words, the rate was <strong>{mentions*10000/status["words"]:.2f} mentions per 10,000 words</strong>. The table includes sitting dates with zero mentions.</p>
<table><thead><tr><th>Sitting &amp; transcript</th><th>Mentions</th><th>Words</th><th>Per 10,000</th></tr></thead><tbody>{''.join(day_rows)}</tbody></table></section>
<section>{source_section}<p>A mention can be part of a question or quotation. Use the official transcript to see who was addressing whom and what they said next.</p></section>
<p>Counts use consecutive whole words inside an attributed paragraph of the English edition, including translated remarks. Compare other topics in <a href="../">all phrase reports</a>.</p>"""
        destination = stage / path
        destination.mkdir()
        (destination / "index.html").write_text(template(title,summary,path,2,body,tool), encoding="utf-8")
        entries.append((phrase,slug,mentions,positive_days))
    def tiles(prefix, items):
        return '<ul class="tiles">'+''.join(f'<li><a href="{prefix}{slug}/">{escape(label(phrase))}</a>'
             f'<small>{hits:,} mention{"s" if hits != 1 else ""} · {days} sitting{"s" if days != 1 else ""}</small></li>' for phrase,slug,hits,days in items)+'</ul>'
    title = "Phrases in recent Canadian House debates"
    desc = "Choose a topic to compare mentions by sitting date, then follow the links into the official House of Commons exchanges."
    body = f'<p>{escape(coverage)}</p>{tiles("",entries)}<p><a href="../">Search your own phrase</a> · {sources}</p>'
    if archive:
        body = '<p><a href="../history/">Explore earlier years by phrase</a></p>' + body
    (directory / "index.html").write_text(template(title,desc,"phrases/",1,body,tool), encoding="utf-8")
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in paths:
        ET.SubElement(ET.SubElement(sitemap,"url"),"loc").text = "https://coolcode.ca" + tool["url"] + path
    ET.ElementTree(sitemap).write(stage/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    payload = json.dumps(preview,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    page = page.replace("<!-- preview -->", payload)
    return page.replace("<!-- coverage -->",escape(coverage)).replace("<!-- featured -->",tiles("phrases/",entries[:4])).replace("<!-- source-links -->",sources)
