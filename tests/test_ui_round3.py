import os, unittest
ROOT=os.path.join(os.path.dirname(__file__),'..')
class Round3(unittest.TestCase):
    def test_sticky_search_and_remember_cards(self):
        ui=open(os.path.join(ROOT,'panel','ui.html'),encoding='utf-8').read()
        self.assertIn('.rail-search{position:sticky',ui)
        self.assertIn("localStorage.getItem('sc-cards')",ui)
        self.assertIn('saveCards()',ui)
if __name__=='__main__': unittest.main()
