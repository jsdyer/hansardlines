"""Collect the latest numbered sittings of the current parliamentary session."""
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time
from urllib.request import Request, urlopen
from urllib.error import URLError
from archive import update, write
import attributions
from hansard import LATEST, make_status, parse_sitting, sitting_url, xml_url

ROOT = Path(__file__).resolve().parents[1]


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and attrs.get("name"):
            self.fields[attrs["name"]] = attrs.get("content")


def get(url):
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "CoolCode Hansard Lines (+https://coolcode.ca/hansardlines/)"})
            with urlopen(request, timeout=30) as response:
                raw = response.read(16_000_001)
                if len(raw) > 16_000_000:
                    raise ValueError(f"Oversized response from {url}")
                return raw
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def latest_sitting():
    # Discover the edition using a small index rather than a multi-megabyte debate page.
    index = "https://api.openparliament.ca"
    try:
        latest = json.loads(get(index + "/debates/?limit=1&format=json"))["objects"][0]
        path = latest["url"]
        if not re.fullmatch(r"/debates/[0-9]{4}/[0-9]{1,2}/[0-9]{1,2}/", path):
            raise ValueError("Unexpected debate index link")
        entry = json.loads(get(index + path + "?format=json"))
        session = re.fullmatch(r"(\d+)-(\d+)", entry["session"])
        number = int(entry["number"])
        if not session or entry["document_type"] != "Debate":
            raise ValueError("Unexpected indexed document")
        parliament, session = map(int, session.groups())
        if (entry["source_url"] != sitting_url(parliament,session,number)
                or entry["date"] != latest["date"] or number != int(latest["number"])):
            raise ValueError("Indexed debate identity mismatch")
        return parliament, session, number, entry["date"]
    except (IndexError, KeyError, ValueError, URLError, TimeoutError) as error:
        print(f"Debate index unavailable ({type(error).__name__}). Reading the House’s latest-edition page.", flush=True)
    source = Metadata()
    source.feed(get(LATEST).decode("utf-8-sig"))
    fields = source.fields
    latest = re.fullmatch(r"Hansard - (\d+)", fields["DocumentTitle"])
    if not latest or fields["Language"] != "en" or fields["DocumentCategory"] != "Debates":
        raise ValueError("Latest official English Hansard could not be identified")
    parliament, session, last = int(fields["Parliament"]), int(fields["Session"]), int(latest[1])
    return parliament, session, last, fields["MeetingDate"]


def refresh(root=ROOT):
    parliament, session, last, edition_date = latest_sitting()
    window = json.loads((root / "config.json").read_text())["sitting_window"]
    if not isinstance(window, int) or not 1 <= window <= 100:
        raise ValueError("Choose a sitting window between 1 and 100")
    with TemporaryDirectory(dir=root / "web/data") as tmp:
        stage = Path(tmp)
        sittings, xmls = [], []
        for number in range(max(1, last - window + 1), last + 1):
            print(f"Reading official Hansard {parliament}-{session}, sitting {number}", flush=True)
            xmls.append(get(xml_url(parliament, session, number)))
            sittings.append(parse_sitting(xmls[-1], parliament, session, number))
        status = make_status(sittings, datetime.now(timezone.utc).date().isoformat(), parliament, session)
        if status["end"] != edition_date:
            raise ValueError("Latest sitting does not match the official meeting date")
        target = root / "web/data"
        if (target / "status.json").exists() and json.loads((target / "status.json").read_text())["end"] > status["end"]:
            raise ValueError("Official source regressed to an older edition")
        for name, data in [("corpus.json", sittings), ("status.json", status)]:
            (stage / name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        old = target / "attributions.json"
        previous = json.loads(old.read_text()) if old.is_file() else {}
        mapping = attributions.prepare(f"{parliament}-{session}", status["checked_at"], get, previous)
        attributions.collect(mapping, xmls, sittings)
        (stage / old.name).write_text(json.dumps(mapping, ensure_ascii=False, separators=(",",":"))+"\n")
        names = ["corpus.json", "status.json", old.name]
        config = json.loads((root / "config.json").read_text()).get("history")
        if config:
            history = update(config,json.loads((target/"history.json").read_text()),
                             (parliament,session,last),sittings,get)
            write(stage/"history.json",history)
            names.append("history.json")
        for name in names:
            (stage / name).replace(target / name)
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    refresh()
