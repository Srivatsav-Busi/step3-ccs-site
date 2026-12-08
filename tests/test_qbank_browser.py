"""Integration checks against the real static site and imported data.
Run with a server at http://127.0.0.1:8000.
"""
import json
from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright


class QbankBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(Path('qbank-data.json').read_text())
        cls.engine = sync_playwright().start()
        cls.browser = cls.engine.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.engine.stop()

    def setUp(self):
        self.context = self.browser.new_context(viewport={'width':1280,'height':900})
        self.page = self.context.new_page()
        self.errors = []
        self.page.on('pageerror', lambda e:self.errors.append(str(e)))
        self.page.goto('http://127.0.0.1:8000/qbank.html')
        self.page.locator('#question-title').wait_for()

    def tearDown(self):
        self.assertEqual(self.errors, [])
        self.context.close()

    def test_answer_reveal_navigation_and_reload_persistence(self):
        q = next(q for q in self.data['questions'] if q['status']=='ready')
        self.assertFalse(self.page.locator('#answer-panel').is_visible())
        self.assertEqual(self.page.locator('img').count(),0)
        self.page.locator(f'input[name=answer][value="{q["answer"]}"]').check()
        self.page.locator('#check-answer').click()
        self.assertEqual(self.page.locator('.verdict').inner_text(),'Correct')
        self.assertIn('1 answered',self.page.locator('#stats').inner_text())
        self.page.locator('#next').click()
        self.assertFalse(self.page.locator('#answer-panel').is_visible())
        self.assertEqual(self.page.locator('input[name=answer]:checked').count(),0)
        self.page.reload()
        self.page.locator('#question-title').wait_for()
        self.assertIn('1 answered',self.page.locator('#stats').inner_text())

    def test_filters_bookmark_empty_state_and_unscored_reveal(self):
        self.page.get_by_role('button',name='Bookmark',exact=True).click()
        self.page.locator('#practice').select_option('bookmarked')
        self.assertEqual(self.page.locator('#jump option').count(),1)
        self.page.locator('#reveal-answer').click()
        self.assertIn('not scored',self.page.locator('.verdict').inner_text())
        self.assertIn('0 answered',self.page.locator('#stats').inner_text())
        self.page.locator('#search').fill('zzzz-no-match-zzzz')
        self.page.get_by_text('No questions match these filters').wait_for()
        self.page.locator('#clear-filters').click()
        self.page.locator('#question-title').wait_for()
        self.page.locator('#availability').select_option('review')
        self.page.locator('.notice').wait_for()
        self.assertTrue(self.page.locator('#check-answer').is_disabled())

    def test_crossout_keyboard_shortcuts_and_objective_box(self):
        q = next(q for q in self.data['questions'] if q['status']=='ready')
        # Cross out choice A via button
        self.page.locator('.strike-btn').first.click()
        self.assertIn('struck', self.page.locator('.choice').first.get_attribute('class'))
        # Bookmark via keyboard shortcut M
        self.page.keyboard.press('m')
        self.assertEqual(self.page.locator('#bookmark-btn').inner_text(), 'Bookmarked')
        # Select correct answer via keyboard letter and press Enter to check
        self.page.keyboard.press(q['answer'].lower())
        self.page.keyboard.press('Enter')
        self.assertEqual(self.page.locator('.verdict').inner_text(), 'Correct')
        self.page.screenshot(path='/tmp/qbank-desktop.png', full_page=True)

    def test_mobile_and_corrupt_storage(self):
        self.page.set_viewport_size({'width':390,'height':844})
        self.assertFalse(self.page.evaluate('document.documentElement.scrollWidth > innerWidth'))
        self.page.evaluate("localStorage.setItem('ccs-qbank-progress-v1', '{broken')")
        self.page.reload()
        self.page.locator('#question-title').wait_for()
        self.assertIn('0 answered',self.page.locator('#stats').inner_text())
        self.page.screenshot(path='/tmp/qbank-mobile.png',full_page=True)


if __name__ == '__main__':
    unittest.main()
