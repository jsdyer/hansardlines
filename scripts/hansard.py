"""Source parsing and phrase counts shared by collection and publication."""
from datetime import date
import re
import xml.etree.ElementTree as ET

HOUSE = "https://www.ourcommons.ca"
LATEST = HOUSE + "/DocumentViewer/en/house/latest/hansard"
TERMS = HOUSE + "/en/important-notices"
UNLISTED = "Party not stated"
WORDS = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
PARTIES = {"CPC": "Conservative", "Lib.": "Liberal", "BQ": "Bloc Québécois", "NDP": "NDP",
           "GP": "Green", "Ind.": "Independent", "BQ.": "Bloc Québécois"}


def words(text):
    return [word.lower().replace("’", "'") for word in WORDS.findall(text)]


def count_phrase(tokens, phrase):
    size = len(phrase)
    if not size:
        return 0
    return sum(tokens[i:i + size] == phrase for i in range(len(tokens) - size + 1))


def text_of(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def sitting_url(parliament, session, number):
    return f"{HOUSE}/DocumentViewer/en/{parliament}-{session}/house/sitting-{number}/hansard"


def xml_url(parliament, session, number):
    return f"{HOUSE}/Content/House/{parliament}{session}/Debates/{number:03d}/HAN{number:03d}-E.XML"


def parse_sitting(raw, parliament, session, number):
    root = ET.fromstring(raw)
    meta = {e.get("Name"): text_of(e) for e in root.findall("ExtractedInformation/ExtractedItem")}
    identity = (int(meta["ParliamentNumber"]), int(meta["SessionNumber"]), int(meta["MetaNumberNumber"]))
    if root.tag != "Hansard" or root.get("{http://www.w3.org/XML/1998/namespace}lang") != "EN" or identity != (parliament, session, number):
        raise ValueError(f"Unexpected Hansard edition for sitting {number}")
    day = date(*(int(meta[k]) for k in ["MetaDateNumYear", "MetaDateNumMonth", "MetaDateNumDay"])).isoformat()
    turns, ids = [], set()
    for intervention in root.findall(".//HansardBody//Intervention"):
        paragraphs = [text_of(p) for p in intervention.findall("Content/ParaText")]
        paragraphs = [p for p in paragraphs if p and WORDS.search(p)]
        if not paragraphs:
            continue
        ident = intervention.get("id", "")
        if not ident.isdecimal() or ident in ids:
            raise ValueError(f"Invalid or duplicate intervention ID at sitting {number}: {ident}")
        ids.add(ident)
        person = intervention.find("PersonSpeaking/Affiliation")
        attribution = text_of(person) or text_of(intervention.find("PersonSpeaking"))
        speaker = re.split(r"\s*\(", attribution, maxsplit=1)[0].rstrip(": ").strip()
        speaker = re.sub(r"^(?:(?:Right|Rt\.) )?Hon\.\s+|^(?:Mr\.|Ms\.|Mrs\.)\s+", "", speaker)
        party = re.search(r",\s*([^(),]+)\)\s*:?\s*$", attribution)
        turns.append({"id": ident, "speaker": speaker or "Unattributed", "party": PARTIES.get(party[1], UNLISTED) if party else UNLISTED,
                      "paragraphs": paragraphs})
    # Short opening/adjournment sittings can legitimately contain little spoken text.
    if not turns:
        raise ValueError(f"No searchable interventions in sitting {number}")
    return {"date": day, "number": number, "url": sitting_url(*identity), "turns": turns}


def make_status(sittings, checked, parliament, session):
    dates = [s["date"] for s in sittings]
    if not dates or dates != sorted(dates) or any(b["number"] != a["number"]+1 for a,b in zip(sittings,sittings[1:])):
        raise ValueError("Expected a chronological sequence of complete numbered sitting records")
    return {"checked_at": checked, "start": dates[0], "end": dates[-1], "parliament": parliament, "session": session,
            "sittings": len(sittings), "interventions": sum(len(s["turns"]) for s in sittings),
            "words": sum(len(words(p)) for s in sittings for turn in s["turns"] for p in turn["paragraphs"])}
