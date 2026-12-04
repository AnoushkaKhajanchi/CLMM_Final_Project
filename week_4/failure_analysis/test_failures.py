"""Meaningful CPU checks for evidence labels and support-map integrity."""
import unittest
from analyze_failures import normalize_fact, score, support_evidence, wrong_disposition, analyze


class UnitTests(unittest.TestCase):
    def test_scoring_does_not_promote_partial_or_empty_answers(self):
        self.assertEqual(score('The Rome.', ['Rome']),1)
        self.assertEqual(score('Rome and Paris',['Rome']),0)
        self.assertEqual(score('', ['Rome']),0)

    def test_prefix_suffix_and_sensitivity_are_distinct(self):
        self.assertEqual(normalize_fact('[source_fact_id=3] Ada is a citizen of Italy.'),
                         normalize_fact('3. Ada is a citizen of Italy. [source_fact_id=3]'))
        self.assertNotEqual(normalize_fact('The univeristy is Pisa.'),normalize_fact('The university is Pisa.'))
        self.assertEqual(normalize_fact('The univeristy is Pisa.',True),normalize_fact('The university is Pisa.',True))

    def test_historical_qualifier_not_removed(self):
        self.assertNotEqual(normalize_fact('Historically, Ada is a citizen of Italy.'),normalize_fact('Ada is a citizen of Italy.'))

    def test_wrong_tag_is_distinct_from_missing_fact(self):
        rows=[{'kind':'semantic','memory_id':'abc','line':'Ada is a citizen of Italy. [source_fact_id=9]'}]
        s=support_evidence(1,{1:'Ada is a citizen of Italy.'},rows,rows[0]['line'])
        self.assertEqual(s['status'],'exact')
        self.assertTrue(s['attribution'][0]['wrong_tag'])

    def test_missing_whole_fact_is_unverified_not_proven_absent(self):
        s=support_evidence(1,{1:'Ada is a citizen of Italy.'},[], 'Ada has Italian citizenship.')
        self.assertEqual(s['status'],'not_verified')
        self.assertIn('paraphrases',s['warning'])

    def test_ambiguity_is_not_forced_into_reader_chain_label(self):
        c={'correct':False,'capped':False,'missing_final':False,'support_gaps':[],
           'question_ambiguity':'wording issue','visible_obsolete_answer_paths':[{}]}
        self.assertEqual(wrong_disposition(c),'question_ambiguous')

    def test_end_to_end_saved_evidence_coverage(self):
        s,c,q=analyze()
        self.assertEqual((len(c),len(q),s['incorrect_count']),(160,40,99))
        self.assertEqual(sum(x['capped'] and x['missing_final'] and not x['correct'] for x in c),18)
        self.assertEqual(sum(not x['correct'] and bool(x['support_gaps']) for x in c),1)
        self.assertEqual({(x['variant'],x['question_key']) for x in c if x['support_gaps']}, {('qwen_baseline','MH:88')})
        self.assertEqual(len({(x['variant'],x['question_key']) for x in c}),160)
        for x in c:
            if 'multihop_incorrect_with_chain_available' in x['labels']:
                self.assertFalse(x['question_ambiguity'])
                self.assertFalse(x['support_gaps'])
        for qu in q:
            self.assertEqual(len(qu['variants']),4)


if __name__=='__main__':unittest.main()
