from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from attributions import collect, prepare

class MatchTests(unittest.TestCase):
    def test_session_seat_and_document(self):
        data = {'members':{'7':['A','Town']},'bills':{'3':'C-1'},'session':'46-1'}
        xml = """<Hansard><HansardBody><Intervention id="42">
        <PersonSpeaking><Affiliation Type="2" DbId="89">Ms. A (Town, Lib.)</Affiliation></PersonSpeaking>
        <Content><ParaText>Bill <Document DbId="3" Type="3">C-1</Document> and C-2</ParaText></Content>
        </Intervention></HansardBody></Hansard>"""
        sample = [{'turns':[{'id':'42','speaker':'A'}]}]
        self.assertEqual(collect(data,[xml],sample)['turns'],{'42':[7,'C-1']})
        self.assertEqual(collect(data,[xml.replace('Town','Elsewhere')],sample)['turns'],{})
        self.assertEqual(collect(data,[xml.replace('DbId="3"','DbId="99"')],sample)['turns'],{'42':[7]})

    def test_stale_session_is_never_reused(self):
        def fail(_): raise OSError()
        prior={'session':'45-1','members':{'7':['A','Town']},'membersChecked':'2026-10-01'}
        self.assertEqual(prepare('46-1','today',fail,prior)['members'],{})
        self.assertEqual(prepare('45-1','today',fail,prior)['membersChecked'],'2026-10-01')
