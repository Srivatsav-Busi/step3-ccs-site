import unittest
from scripts.import_qbank import parse_header, parse_choices, merge_pages, build_questions, infer_answer_from_explanation, apply_curation, is_non_question_page


class ImportTests(unittest.TestCase):
    def test_header_distinguishes_question_and_item_ids(self):
        self.assertEqual(parse_header('Item: 1 of 40\nQ. Id: 6178'), ('6178', 1))
        self.assertEqual(parse_header('Item: 3 of 40\nQ. 1d: 10920'), ('10920', 3))
        self.assertEqual(parse_header('Item: 4 of 40'), (None, 4))
        self.assertEqual(parse_header('ltem: 9 of 33\nQ.1d:6022'), ('6022', 9))
        self.assertEqual(parse_header('em: 4 ot5\n. Id:9928'), ('9928', 4))

    def test_smudged_last_digit_groups_by_item_without_merging_distinct_items(self):
        records = [
            dict(source='q10.png', block=17, role='question', qid='1000', item=10, text='Patient ten has symptoms requiring evaluation?\nA. One\nB. Two', correct=[], visual=False),
            dict(source='a10.png', block=17, role='answer', qid='10005', item=10, text='Explanation:\nBecause one.', correct=['A'], visual=False),
            dict(source='q11.png', block=17, role='question', qid='1000', item=11, text='Patient eleven has different findings altogether?\nA. Three\nB. Four', correct=[], visual=False),
            dict(source='a11.png', block=17, role='answer', qid='10006', item=11, text='Explanation:\nBecause four.', correct=['B'], visual=False),
        ]
        qs = build_questions(records)
        self.assertEqual(len(qs), 2)
        self.assertEqual([(q['item'], q['questionId'], q['answer'], q['status']) for q in qs], [
            (10, '10005', 'A', 'ready'),
            (11, '10006', 'B', 'ready'),
        ])

    def test_choices_remove_percentages_and_radio_artifacts(self):
        stem, choices = parse_choices('Clinical question?\nO A. First option [5%]\nB. Second option\ncontinued line\nC. Third option [51%]')
        self.assertEqual(stem, 'Clinical question?')
        self.assertEqual(choices, [{'key':'A','text':'First option'}, {'key':'B','text':'Second option continued line'}, {'key':'C','text':'Third option'}])

    def test_continuation_merges_overlap_without_losing_repeated_words(self):
        self.assertEqual(merge_pages(['First paragraph.\nSecond paragraph.', 'Second paragraph.\nLast paragraph.']), 'First paragraph.\nSecond paragraph.\nLast paragraph.')

    def test_overlap_keeps_newly_recovered_line_between_anchors(self):
        self.assertEqual(merge_pages(['Use drug A or\nNext paragraph.', 'Use drug A or\ndrug B.\nNext paragraph.\nMore detail.']), 'Use drug A or\ndrug B.\nNext paragraph.\nMore detail.')

    def test_answer_stem_continuation_is_not_dropped(self):
        records=[
            dict(source='a1.png',block=14,role='answer',qid='5223',item=1,text='A patient has symptoms. Which factor may be responsible for this',correct=[],visual=False),
            dict(source='a2.png',block=14,role='answer',qid='5223',item=1,text='condition?\nA. First\nB. Second\nExplanation:\nBecause second.',correct=['B'],visual=False),
        ]
        q=build_questions(records)[0]
        self.assertIn('A patient has symptoms.',q['question'])
        self.assertTrue(q['question'].endswith('condition?'))

    def test_vision_bullets_and_tight_choice_spacing(self):
        stem, choices = parse_choices('Question?\n• A. First\n©B.Second\n✓ C. Third [29%]')
        self.assertEqual(stem, 'Question?')
        self.assertEqual([c['key'] for c in choices], ['A','B','C'])
        self.assertEqual(choices[1]['text'], 'Second')

    def test_temperature_line_is_not_an_answer_choice(self):
        stem, choices = parse_choices('Temperature is 38 C (100\nF), with normal pulse. Which treatment?\nA. First\n/ • B. Second [70%]')
        self.assertIn('F), with normal pulse.',stem)
        self.assertEqual([c['key'] for c in choices],['A','B'])

    def test_wrapped_choice_does_not_reveal_source_percentage(self):
        _, choices = parse_choices('Question?\nA. A long\nfirst choice [75%]\nB. Second choice (25%]')
        self.assertEqual(choices,[{'key':'A','text':'A long first choice'},{'key':'B','text':'Second choice'}])

    def test_explanation_bleed_after_percentage_does_not_append_to_last_choice(self):
        _, choices = parse_choices('Question?\nA. Thrombosis [2%]\nB. Hypernatremia [10%]\nsymptoms such as fever.\n(Choice A) Not thrombosis.')
        self.assertEqual(choices, [{'key': 'A', 'text': 'Thrombosis'}, {'key': 'B', 'text': 'Hypernatremia'}])

    def test_missing_explanation_label_skips_question_recap_answer_page(self):
        records = [
            dict(source='q1.png', block=9, role='question', qid='5039', item=4, text='A 55-year-old man presents with hematemesis. What is best?\nA. Ascites\nB. Creatinine', correct=[], visual=False),
            dict(source='a1.png', block=9, role='answer', qid='5039', item=4, text='A 55-year-old man presents with hematemesis. What is best?\nA. Ascites [11%]\nB. Creatinine [89%]', correct=['B'], visual=False),
            dict(source='a2.png', block=9, role='answer', qid='5039', item=4, text='The MELD score includes bilirubin, INR, and creatinine.', correct=[], visual=False),
        ]
        q = build_questions(records)[0]
        self.assertEqual(q['explanation'], 'The MELD score includes bilirubin, INR, and creatinine.')
        self.assertNotIn('[11%]', q['explanation'])

    def test_cyrillic_homoglyph_choice_and_distractor_elimination_and_curation(self):
        _, choices = parse_choices('Risk by age 45?\n\u0410. <10%\nB. >95% Media Exhibit')
        self.assertEqual(choices, [{'key': 'A', 'text': '<10%'}, {'key': 'B', 'text': '>95%'}])
        self.assertEqual(infer_answer_from_explanation(choices, 'FAP risk is near 100%. (Choice A) Much higher than 10%.'), 'B')
        self.assertTrue(is_non_question_page({'qid': None, 'item': None, 'text': 'U.S. Food and Drug Administration https://www.fda.gov'}))
        qs = build_questions([dict(source='q.png', block=13, role='question', qid='5000', item=1, text='A 60-year-old man presents with urinary retention and BPH. Best step?\nA. Watch\nB. Foley', correct=[], visual=False)])
        self.assertEqual(qs[0]['status'], 'review')
        apply_curation(qs, {'b13-q5000': {'answer': 'B', 'explanation': 'Immediate Foley catheterization.', 'note': 'Reconstructed'}})
        self.assertEqual(qs[0]['status'], 'ready')
        self.assertEqual(qs[0]['answer'], 'B')

    def test_shared_vignette_context_is_carried_to_followup(self):
        records = [
            dict(source='q1.png',block=7,role='question',qid='1',item=1,text='The following vignette applies to the next 2 items\nItem 1 of 2\nA patient presents with difficulty swallowing. What is the first test?\nA. First\nB. Second',correct=[],visual=False),
            dict(source='q2.png',block=7,role='question',qid='2',item=2,text='Item 2 of 2\nFollow-up findings identify a mass. Which diagnosis?\nA. First\nB. Second',correct=[],visual=False),
        ]
        qs=build_questions(records)
        self.assertIn('difficulty swallowing',qs[1]['context'])

    def test_missing_header_is_preserved_but_not_guessed(self):
        records = [dict(source='unknown.png', block=7, role='question', qid=None, item=None, text='Unknown question', correct=[], visual=False)]
        questions = build_questions(records)
        self.assertEqual(len(questions), 1)
        self.assertEqual(questions[0]['status'], 'review')
        self.assertIn('unknown.png', questions[0]['sources'])

    def test_answer_matches_id_not_file_order(self):
        records = [
            dict(source='q.png', block=7, role='question', qid='6178', item=1, text='Which of the following choices answers this practice question?\nA. Alpha\nB. Beta', correct=[], visual=False),
            dict(source='a.png', block=7, role='answer', qid='6178', item=1, text='Which of the following choices answers this practice question?\nA. Alpha\nB. Beta\nExplanation:\nBecause beta.', correct=['B'], visual=False),
            dict(source='other.png', block=7, role='answer', qid='999', item=2, text='Explanation:\nOther.', correct=['A'], visual=False),
        ]
        questions = build_questions(records)
        q = next(q for q in questions if q['questionId']=='6178')
        self.assertEqual(q['answer'], 'B')
        self.assertEqual(q['explanation'], 'Because beta.')
        self.assertEqual(q['status'], 'ready')
        self.assertEqual(len(questions), 2)


if __name__ == '__main__':
    unittest.main()
