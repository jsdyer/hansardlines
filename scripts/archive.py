"""Compact historical exact-phrase counts. Keep only counts and first intervention IDs."""
from collections import defaultdict
from datetime import date
import json
from pathlib import Path

from hansard import parse_sitting, words, xml_url


def keywords(phrases):
    index = defaultdict(list)
    for i, phrase in enumerate(phrases):
        token = words(phrase)
        if not token:
            raise ValueError("An archive phrase is empty")
        index[token[0]].append((i, token))
    return index


def summarize(sitting, parliament, session, index):
    total, hits = 0, {}
    for turn in sitting["turns"]:
        for paragraph in turn["paragraphs"]:
            tokens = words(paragraph)
            total += len(tokens)
            for pos, word in enumerate(tokens):
                for i, needle in index.get(word, ()):
                    if tokens[pos:pos+len(needle)] == needle:
                        hits.setdefault(i, [0, int(turn["id"])])[0] += 1
    return [sitting["date"], parliament, session, sitting["number"], total,
            [[i, *hit] for i, hit in sorted(hits.items())]]


def sequence(config, current):
    sessions = config["closed_sessions"] + [list(current)]
    if any(b <= a for a,b in zip(sessions,sessions[1:])) or len({tuple(s[:2]) for s in sessions}) != len(sessions):
        raise ValueError("Historical sessions must be distinct and ordered")
    return [(p,s,n) for p,s,last in sessions for n in range(1,last+1)]


def validate(data, config, current):
    rows = data["rows"]
    if data["phrases"] != config["phrases"] or [tuple(r[1:4]) for r in rows] != sequence(config,current):
        raise ValueError("Historical phrases or sitting coverage differ. Rebuild the archive.")
    previous = date.min
    for day,p,s,n,total,hits in rows:
        if date.fromisoformat(day) < previous or not isinstance(total,int) or total < 1:
            raise ValueError(f"Invalid archive date or word count at {p}-{s}/{n}")
        previous = date.fromisoformat(day)
        if (len({h[0] for h in hits}) != len(hits) or
            any(not all(isinstance(i,int) for i in (idx,count,anchor)) or
                not (0 <= idx < len(data["phrases"]) and 0 < count <= total and anchor > 0)
                for idx,count,anchor in hits)):
            raise ValueError(f"Invalid archive count at {p}-{s}/{n}")


def update(config, existing, current, recent, fetch):
    from_recent = {(current[0],current[1],d["number"]):d for d in recent}
    saved = {}
    if existing:
        last = existing["rows"][-1]
        # Require explicit closure of an outgoing session before moving on.
        old = tuple(last[1:4])
        if old[:2] == current[:2]:
            validate(existing,config,old)
        elif not any((p,s)==old[:2] and n>=old[2] for p,s,n in config["closed_sessions"]):
            raise ValueError("Add the previous session and final sitting to history.closed_sessions")
        if existing["phrases"] != config["phrases"]:
            raise ValueError("Historical phrases changed. Rebuild the archive.")
        saved = {tuple(r[1:4]):r for r in existing["rows"]}
    index = keywords(config["phrases"])
    result = dict(phrases=config["phrases"],rows=[])
    expected = sequence(config,current)
    if set(saved)-set(expected):
        raise ValueError("Historical coverage would shrink")
    for key in expected:
        if key in saved and key not in from_recent:
            row = saved[key]
        else:
            day = from_recent.get(key) or parse_sitting(fetch(xml_url(*key)), *key)
            row = summarize(day,*key[:2],index)
        result["rows"].append(row)
    validate(result,config,current)
    return result


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')


if __name__ == '__main__':
    from refresh import ROOT, get
    path = ROOT/'web/data'
    config = json.loads((ROOT/'config.json').read_text())['history']
    status = json.loads((path/'status.json').read_text())
    recent = json.loads((path/'corpus.json').read_text())
    current = (status['parliament'],status['session'],recent[-1]['number'])
    result = update(config,None,current,recent,get)
    write(path/'history.tmp',result)
    (path/'history.tmp').replace(path/'history.json')
