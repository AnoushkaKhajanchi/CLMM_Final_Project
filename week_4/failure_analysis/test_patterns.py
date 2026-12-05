import unittest
from analyze_patterns import relation, family, band, evidence, aggregate


class PatternTests(unittest.TestCase):
    def test_terminal_relation_is_not_question_keyword_guess(self):
        self.assertEqual(relation('John Keats died in the city of Leipzig.'),'death city')
        self.assertEqual(family(relation('Colin Irwin is a citizen of Israel.')),'geography or citizenship')
        self.assertEqual(relation('The headquarters of Fordham University is located in the city of New York City.'),'headquarters city')

    def test_band_boundaries(self):
        self.assertEqual(band(99),'0–99 source positions')
        self.assertEqual(band(100),'100–199 source positions')
        self.assertEqual(band(200),'200+ source positions')

    def test_features_and_repeated_question_denominators(self):
        _,features,rows=evidence()
        self.assertEqual((len(features),len(rows)),(40,160))
        f=features['MH:30']
        self.assertEqual(f['conflict_position'],'upstream only')
        self.assertEqual(f['terminal_relation'],'headquarters city')
        self.assertEqual(f['hops'],3)
        self.assertEqual(features['SH:8']['source_gap_max'],199)
        self.assertEqual(features['SH:8']['oldest_update_age'],15)
        self.assertEqual(features['SH:3']['conflict_count'],0)
        sh=[r for r in rows if r['features']['task']=='SH']
        a={x['category']:x for x in aggregate(sh,'conflict_count')}
        self.assertEqual((a['0']['unique_questions'],a['0']['responses'],a['0']['incorrect']),(7,28,1))
        self.assertEqual((a['1']['unique_questions'],a['1']['responses'],a['1']['incorrect']),(13,52,25))
        unamb=[r for r in rows if r['features']['task']=='MH' and not r['features']['question_ambiguity']]
        a={x['category']:x for x in aggregate(unamb,'conflict_position')}
        self.assertEqual((a['upstream and terminal']['unique_questions'],a['upstream and terminal']['incorrect']),(9,36))
        self.assertEqual(sum(x['responses'] for x in a.values()),68)


if __name__=='__main__':unittest.main()
