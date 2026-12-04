import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from archive import summarize,keywords,update,validate
from history_pages import stats,split


class ArchiveTests(unittest.TestCase):
    def test_phrase_and_singular_are_independent_and_anchored(self):
        day=dict(number=1,date='2024-12-17',turns=[dict(id='12',paragraphs=['New tariff, tariffs!','tariffs rise'])])
        row=summarize(day,44,1,keywords(['tariff','tariffs','tariffs tariffs','tariffs rise']))
        self.assertEqual(row[4:],[5,[[0,1,12],[1,2,12],[3,1,12]]])

    def test_append_preserves_old_sittings_and_catches_omissions(self):
        config=dict(phrases=['rent'],closed_sessions=[[44,1,1]])
        old=dict(phrases=['rent'],rows=[['2024-12-17',44,1,1,200,[]]])
        day=dict(number=1,date='2025-05-26',turns=[dict(id='2',paragraphs=['rent'])])
        result=update(config,old,(45,1,1),[day],self.fail)
        self.assertEqual(result['rows'][0],old['rows'][0])
        with self.assertRaises(ValueError):
            validate(result,config,(45,1,2))
        with self.assertRaises(ValueError):
            update(dict(config,closed_sessions=[]),old,(45,1,1),[day],self.fail)

    def test_symmetric_sittings_and_pooled_word_rate(self):
        rows=[['2024-11-01',0,900],['2024-12-17',2,100],['2025-05-26',4,100],['2025-05-27',0,900]]
        self.assertEqual([stats(g)[2] for g in split(rows,'2025-03-04',50)],[20,40])
        self.assertEqual(split(rows,'2025-05-26',1),([rows[1]],[rows[2]]))
