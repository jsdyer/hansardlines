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
from hansard import LATEST, make_status, parse_sitting, xml_url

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


def refresh(root=ROOT):
    source = Metadata()
    source.feed(get(LATEST).decode("utf-8-sig"))
    fields = source.fields
    latest = re.fullmatch(r"Hansard - (\d+)", fields["DocumentTitle"])
    if not latest or fields["Language"] != "en" or fields["DocumentCategory"] != "Debates":
        raise ValueError("Latest official English Hansard could not be identified")
    parliament, session, last = int(fields["Parliament"]), int(fields["Session"]), int(latest[1])
    window = json.loads((root / "config.json").read_text())["sitting_window"]
    if not isinstance(window, int) or not 1 <= window <= 100:
        raise ValueError("Choose a sitting window between 1 and 100")
    with TemporaryDirectory(dir=root / "web/data") as tmp:
        stage = Path(tmp)
        sittings = []
        for number in range(max(1, last - window + 1), last + 1):
            print(f"Reading official Hansard {parliament}-{session}, sitting {number}", flush=True)
            sittings.append(parse_sitting(get(xml_url(parliament, session, number)), parliament, session, number))
        status = make_status(sittings, datetime.now(timezone.utc).date().isoformat(), parliament, session)
        if status["end"] != fields["MeetingDate"]:
            raise ValueError("Latest sitting does not match the official meeting date")
        target = root / "web/data"
        if (target / "status.json").exists() and json.loads((target / "status.json").read_text())["end"] > status["end"]:
            raise ValueError("Official source regressed to an older edition")
        for name, data in [("corpus.json", sittings), ("status.json", status)]:
            (stage / name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        for name in ("corpus.json", "status.json"):
            (stage / name).replace(target / name)
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    refresh()
