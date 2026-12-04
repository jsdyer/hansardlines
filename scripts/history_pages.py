"""Indexable, source-linked historical comparisons with an adjustable browser view."""
from collections import defaultdict
from datetime import date
from html import escape
import json
import re
from urllib.parse import quote

from archive import validate
from hansard import sitting_url, words

TIMELINE = "https://www.canada.ca/en/privy-council/corporate/transparency/briefing-documents/prime-minister-2025/implementing-agenda.html"


def stats(rows):
    mentions = sum(r[1] for r in rows)
    size = sum(r[2] for r in rows)
    return mentions, size, mentions*10000/size if size else None


def split(rows,cutoff,limit):
    earlier = [r for r in rows if r[0]<cutoff]
    later = [r for r in rows if r[0]>=cutoff]
    n = min(limit,len(earlier),len(later))
    if not n:
        raise ValueError("Choose a cutoff with sittings on both sides")
    return earlier[-n:],later[:n]


def bars(groups):
    peak = max(stats(group)[2] for _,group in groups) or 1
    out = []
    for label,group in groups:
        mentions,size,rate = stats(group)
        out.append(f'<div class="era"><b>{label} · {rate:.3f} per 10,000</b>'
                   f'<span class="track"><i style="width:{100*rate/peak:.4f}%"></i></span>'
                   f'<small>{group[0][0]} to {group[-1][0]} · {len(group)} sittings · '
                   f'{mentions:,} mentions in {size:,} words</small></div>')
    return ''.join(out)


def detail(rows):
    out = []
    for day,count,size,p,s,n,anchor in rows:
        link = sitting_url(p,s,n)+(f'#Int-{anchor}' if anchor else '')
        out.append(f'<li><a href="{link}">{day}</a> · {count:,} mentions · {size:,} words</li>')
    return ''.join(out)


def generate(stage,tool,template,config,current,checked):
    data = json.loads((stage/'data/history.json').read_text())
    validate(data,config,current)
    cutoff,limit = config['cutoff'],config['window']
    date.fromisoformat(cutoff)
    if limit not in (10,20,50,100):
        raise ValueError("Unsupported comparison window")
    terms = data['phrases']
    topics = [('tariffs','tariff or tariffs',['tariff','tariffs'])]
    topics.extend([('tariffs-only' if t=='tariffs' else '-'.join(words(t)),t,[t]) for t in terms])
    slugs = [k for k,_,_ in topics]
    if len(set(slugs))!=len(slugs) or not all(re.fullmatch('[a-z0-9-]+',k) for k in slugs):
        raise ValueError("Duplicate or unsafe historical topic")
    paths = ['history/']
    links = []
    start,end = data['rows'][0][0],data['rows'][-1][0]
    coverage = f'{len(data["rows"]):,} sittings · {start} to {end} · Latest edition checked {checked}'
    cards = {}
    for slug,name,match in topics:
        ids = [terms.index(t) for t in match]
        rows = []
        for day,p,s,n,size,hits in data['rows']:
            examples = [(count,anchor) for i,count,anchor in hits if i in ids]
            rows.append([day,sum(c for c,_ in examples),size,p,s,n,examples[0][1] if examples else None])
        before,after = split(rows,cutoff,limit)
        a,b = stats(before),stats(after)
        years = defaultdict(list)
        for row in rows:
            years[row[0][:4]].append(row)
        path = f'history/{slug}/'
        paths.append(path)
        title = ('How often did Canada’s MPs mention tariffs?' if slug=='tariffs'
                 else f'“{name}” in Canadian House debates since {start[:4]}')
        desc = (f'In the {len(before)} House sittings before {cutoff}, “{match[0]}”'
                + (' and “tariffs”' if len(match)>1 else '')
                + f' appeared {a[0]:,} times ({a[2]:.3f} per 10,000 words). In the next {len(after)} sittings the count was {b[0]:,} ({b[2]:.3f} per 10,000).')
        if a[2] and b[2]/a[2]>=1.05:
            desc += f' The later rate was {b[2]/a[2]:.1f} times the earlier rate.'
        context = ''
        if slug in ('tariffs','tariff','tariffs-only'):
            context = f'''<p>On <a href="{TIMELINE}">March 4, 2025</a>, new U.S. tariffs on Canadian goods took effect under Donald Trump. The House last sat on December 17, 2024 and resumed on May 26, 2025 after an election. The gap has no floor debates to count. The comparison spans different Parliaments and cannot isolate the effect of the tariffs.</p>
<p>Count <a href="../tariffs/">both forms</a> · <a href="../tariff/">tariff only</a> · <a href="../tariffs-only/">tariffs only</a>. The words can refer to any tariff. Explore <a href="/exportneighbours/">Canadian export destinations</a>.</p>'''
        opts = ''.join(f'<option value="{key}"{" selected" if key==slug else ""}>{escape(label)}</option>' for key,label,_ in topics)
        windows = ''.join(f'<option{" selected" if n==limit else ""}>{n}</option>' for n in (10,20,50,100))
        payload = json.dumps(rows,separators=(',',':'))
        recent = ' · '.join(f'<a href="../../#q={quote(t)}">Recent speeches mentioning “{escape(t)}”</a>' for t in match)
        history = ''.join(f'<details><summary>{year} · {len(group)} sittings</summary><ul>{detail(group)}</ul></details>' for year,group in reversed(years.items()))
        body = f'''<p><a href="../">All historical phrases</a> · {coverage}</p>
<section class="long-view"><h2>Compare the sittings around a date</h2>
<form id="compare-history" hidden>
<label>Count<select id="topic">{opts}</select></label>
<label>First day on the later side<input id="cut" type="date" value="{cutoff}" required max="{end}"></label>
<label>Sittings each side<select id="window">{windows}</select></label>
<button>Compare</button></form>
<p id="comparison-note" role="status">Each side uses {len(before)} sittings. Longer debates contribute more words.</p>
<div id="comparison">{bars([('Before',before),('From that date',after)])}</div>
<p><a id="permalink" hidden>Link to this comparison</a> <a id="download" hidden>Download both periods as CSV</a></p>
{context}</section>
<section class="long-view"><h2>How often did “{escape(name)}” come up?</h2>
<p>Each bar shows mentions per 10,000 indexed words. <span id="period-note">Years include only the sittings shown. The first and latest years may be partial.</span></p>
<div id="timeline">{bars(list(years.items()))}</div>
<p id="granularity" hidden><button type="button" id="year" aria-pressed="true">By year</button> <button type="button" id="month" aria-pressed="false">By month</button></p>
<h3>Read the official debates</h3><p>Expand a year. A date with mentions links to an example in the transcript. Dates with zero mentions open the full sitting.</p>{history}</section>
<p>{recent} · <a href="/voterecord/#q={quote(match[0])}">Find related House votes</a> · <a href="/civiclookup/">Find your MP</a></p>
<p>Vote Record searches motion descriptions in its own date range. A speech mention alone cannot tell you how someone voted.</p>
<p>Counts include repeated exact whole words within English Hansard speech paragraphs, including translated remarks and quotations. The word count uses the same paragraphs. A short sitting can have a high rate from very few mentions. Older figures are saved counts and may predate transcript corrections.</p>
<script id="history-data" type="application/json">{payload}</script><script type="module" src="../../history.mjs"></script>'''
        folder = stage/path
        folder.mkdir(parents=True)
        (folder/'index.html').write_text(template(title,desc,path,2,body,tool).replace('class="intro"','class="intro" id="historical-summary"'))
        count = stats(rows)[0]
        links.append(f'<li><a href="{slug}/">{escape(name)}</a><small>{count:,} mentions</small></li>')
        cards[name] = slug
    (stage/'history/index.html').write_text(template('Canadian House debate history by phrase',
        'Choose a topic, compare the same number of sittings on either side of a date and follow individual mentions into Hansard.',
        'history/',1,f'<p>{coverage}</p><ul class="tiles">{"".join(links)}</ul>',tool))
    return paths,cards
