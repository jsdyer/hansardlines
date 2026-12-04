import json
from pathlib import Path
import tempfile
import unittest
import sys
from unittest.mock import patch
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "scripts"))
from hansard import parse_sitting, count_phrase, words, make_status
from reports import reports
from refresh import refresh, latest_sitting

RAW = b'''<Hansard xml:lang="EN"><ExtractedInformation>
<ExtractedItem Name="ParliamentNumber">45</ExtractedItem><ExtractedItem Name="SessionNumber">1</ExtractedItem>
<ExtractedItem Name="MetaNumberNumber">001</ExtractedItem><ExtractedItem Name="MetaDateNumYear">2025</ExtractedItem>
<ExtractedItem Name="MetaDateNumMonth">05</ExtractedItem><ExtractedItem Name="MetaDateNumDay">26</ExtractedItem></ExtractedInformation>
<HansardBody><OrderOfBusiness><Intervention id="11"><PersonSpeaking><Affiliation>Ms. A (Town, Lib.)</Affiliation></PersonSpeaking>
<Content><ParaText>The <I>rent</I> rose. Rent rose.</ParaText><ProceduralText>rent rose again</ProceduralText></Content>
</Intervention></OrderOfBusiness></HansardBody></Hansard>'''
TOOL = {"url":"/hansardlines/"}

class HansardTests(unittest.TestCase):
    def test_attribution_text_and_edition_identity(self):
        sitting = parse_sitting(RAW,45,1,1)
        self.assertEqual(sitting["turns"],[dict(id="11",speaker="A",party="Liberal",paragraphs=["The rent rose. Rent rose."])])
        with self.assertRaises(ValueError):
            parse_sitting(RAW,45,1,2)
        self.assertEqual(count_phrase(words("go go go"),words("go go")),2)

    def test_new_report_has_anchors_counts_handoff_and_real_sitemap(self):
        sitting = parse_sitting(RAW,45,1,1)
        status = make_status([sitting],"2025-05-27",45,1)
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            data = root / "data"
            data.mkdir()
            (data / "corpus.json").write_text(json.dumps([sitting]))
            (data / "status.json").write_text(json.dumps(status))
            (root / "config.json").write_text('{"phrases":["rent rose"]}')
            homepage = reports(root,root,TOOL,"<!-- preview -->|<!-- featured --><!-- coverage -->")
            chart = json.loads(homepage.split("|")[0])
            self.assertEqual(chart["pairs"],[["rent rose"]])
            self.assertEqual(chart["series"]["rent rose"],[[2,["A","11"]]])
            self.assertEqual(chart["days"][0]["words"],5)
            self.assertIn("2 mentions · 1 sitting",homepage)
            html = (root / "phrases/rent-rose/index.html").read_text()
            self.assertIn("#Int-11",html)
            self.assertIn("../../#q=rent%20rose",html)
            self.assertIn("4000.00 mentions per 10,000",html)
            sitemap = ET.parse(root / "sitemap.xml")
            self.assertEqual([n.text for n in sitemap.findall(".//{*}loc")],["https://coolcode.ca/hansardlines/phrases/","https://coolcode.ca/hansardlines/phrases/rent-rose/"])

    def test_lightweight_discovery_crosschecks_official_link(self):
        path = "/debates/2026/11/27/"
        index = {"objects":[{"url":path, "number":"174", "date":"2026-11-27"}]}
        detail = {"number":"174","date":"2026-11-27","document_type":"Debate","session":"45-1",
                  "source_url":"https://www.ourcommons.ca/DocumentViewer/en/45-1/house/sitting-174/hansard"}
        with patch("refresh.get", side_effect=[json.dumps(index).encode(),json.dumps(detail).encode()]):
            self.assertEqual(latest_sitting(), (45,1,174,"2026-11-27"))

    def test_failed_source_preserves_previous_edition(self):
        with tempfile.TemporaryDirectory() as path, patch("refresh.get",return_value=b"<html></html>"):
            root = Path(path)
            data = root / "web/data"
            data.mkdir(parents=True)
            (data / "corpus.json").write_text("last good edition")
            with self.assertRaises((KeyError,ValueError)):
                refresh(root)
            self.assertEqual((data / "corpus.json").read_text(),"last good edition")
