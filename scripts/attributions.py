"""Match explicit House affiliations and tagged bill documents to their public IDs."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import re

ROSTER = "https://www.ourcommons.ca/members/en/search/xml"
BILLS = "https://www.parl.ca/legisinfo/en/bills/json?parlsession="


def roster(raw):
    out = {}
    for row in ET.fromstring(raw).findall("MemberOfParliament"):
        name = " ".join(row.findtext("PersonOfficial"+key+"Name") for key in ("First","Last"))
        out[row.findtext("PersonId")] = [name, row.findtext("ConstituencyName")]
    if len(out) < 100 or any(not (key.isdecimal() and all(row)) for key,row in out.items()):
        raise ValueError("Incomplete member directory")
    return out


def bills(raw, session):
    out = {str(b['Id']): b["NumberCode"] for b in json.loads(raw)
           if f"{b['ParliamentNumber']}-{b['SessionNumber']}" == session and re.fullmatch("[CS]-[0-9]+",b["NumberCode"])}
    if not out:
        raise ValueError("No session bills")
    return out


def prepare(session, checked, get, previous):
    data = {"session":session, "turns":{}}
    for key, url, parse in [('members',ROSTER,roster),('bills',BILLS+session,lambda raw:bills(raw,session))]:
        try:
            data[key] = parse(get(url))
            data[key+'Checked'] = checked
        except (OSError, KeyError, TypeError, ValueError, ET.ParseError) as err:
            print(f"Using dated {key} where available: {type(err).__name__}")
            fallback = previous if previous.get("session")==session else {}
            data[key] = fallback.get(key,{})
            data[key+'Checked'] = fallback.get(key+'Checked')
    return data


def collect(data, xmls, sittings):
    # A role's Affiliation DbId and its public PersonId are different identifiers.
    roles = json.loads(Path(__file__).with_name("roles-45-1.json").read_text()) if data["session"]=="45-1" else {}
    members = data['members']
    data['turns'] = {}
    by_seat = {(name,seat):pid for pid,(name,seat) in members.items()}
    tagged = {}
    for xml,day in zip(xmls,sittings,strict=True):
        speakers = {t['id']:t['speaker'] for t in day['turns']}
        for turn in ET.fromstring(xml).findall(".//HansardBody//Intervention"):
            ident = turn.get('id')
            p = turn.find("PersonSpeaking/Affiliation")
            if p is None or ident not in speakers or not p.get("DbId"): continue
            key = p.get('DbId')
            name = speakers[ident]
            if p.get('Type')=='2':
                text = ''.join(p.itertext()).strip()
                seat = re.search(r"\((.*),\s*[^,()]+\)\s*:?\s*$",text)
                if seat and (name,seat[1]) in by_seat:
                    roles[key] = [int(by_seat[name,seat[1]]),ident]
            docs = [doc for doc in turn.findall("Content/ParaText//Document") if doc.get("Type")=="3"]
            codes = data["bills"]
            tagged[ident] = key,name,sorted({codes[d.get("DbId")] for d in docs if d.get('DbId') in codes})
    for ident,(key,name,numbers) in tagged.items():
        if key in roles and members.get(str(roles[key][0]),[''])[0]==name:
            data['turns'][ident]=[roles[key][0],*numbers]
    return data
