import unittest
from solver import parser, optimize, UNITS, TRAITS

def solve(*args):
    a=parser().parse_args(list(args)); a.slots=a.level if a.slots is None else a.slots
    return optimize(a)

class SolverTests(unittest.TestCase):
    def test_data(self):
        self.assertEqual(len(UNITS),94)
        self.assertEqual(len(TRAITS),27)
        self.assertEqual(sum(t['emblem'] for t in TRAITS.values()),22)
    def test_zeri_rell(self):
        r=solve('--carry','Zeri','--tank','Rell','--emblems','Hitmaker@Zeri','--items','Zeri=2,Rell=3','--require-core-traits')[0]
        self.assertTrue(r['optimal']); self.assertEqual(r['trait_count'],10)
        self.assertEqual(len(r['units']),9); self.assertTrue(r['smeech_unlock_eligible'])
        self.assertIn('Goth',r['unique_traits']); self.assertNotIn('Goth',[t['name'] for t in r['traits']])
        self.assertFalse(any(u['locked'] for u in r['units']))
    def test_kda_stars(self):
        base=('--level','3','--require','Neeko,Leona,Rell','--tank','Rell','--min-tanks','2')
        r=solve(*base,'--default-stars','1')[0]
        self.assertNotIn('K/DA',[t['name'] for t in r['traits']])
        r=solve(*base,'--default-stars','1','--stars','Neeko=2')[0]
        self.assertIn('K/DA',[t['name'] for t in r['traits']])
    def test_invalid_emblems(self):
        for emblem in ('EDM','Hitmaker@Bard','Hitmaker@Lucian'):
            with self.subTest(emblem=emblem), self.assertRaises(ValueError):
                solve('--emblems',emblem)
    def test_slot_limit(self):
        with self.assertRaises(ValueError): solve('--emblems','Hitmaker@Zeri','--items','Zeri=3')
    def test_unlocked(self):
        with self.assertRaises(ValueError): solve('--require','Smeech')
        r=solve('--carry','Zeri','--tank','Rell','--emblems','Hitmaker@Zeri','--require','Smeech','--unlocked','Smeech')[0]
        self.assertIn('Smeech',[u['name'] for u in r['units']])
    def test_top(self):
        r=solve('--carry','Zeri','--tank','Rell','--emblems','Hitmaker@Zeri','--top','2')
        self.assertEqual(len(r),2)
        self.assertNotEqual({u['name'] for u in r[0]['units']},{u['name'] for u in r[1]['units']})
    def test_jazz_preference(self):
        base=('--carry','Zeri','--tank','Rell','--emblems','Hitmaker@Zeri','--require-core-traits')
        off=solve(*base,'--jazz-mode','off')[0]
        prefer=solve(*base,'--jazz-mode','prefer')[0]
        self.assertTrue(off['optimal'] and prefer['optimal'])
        self.assertEqual(off['trait_count'],prefer['trait_count'])
        self.assertGreaterEqual(prefer['jazz_tier'],off['jazz_tier'])
        self.assertGreaterEqual(prefer['jazz_tier'],2)
    def test_jazz_required(self):
        r=solve('--carry','Zeri','--tank','Rell','--emblems','Hitmaker@Zeri','--jazz-mode','require','--top','2')
        self.assertEqual(len(r),2)
        self.assertTrue(all(b['jazz_tier']>=2 for b in r))
        with self.assertRaises(ValueError):
            solve('--level','2','--require','Zeri,Rell','--min-tanks','1','--jazz-mode','require')
    def test_jhin_three_emblems(self):
        base=('--level','9','--carry','Jhin','--emblems','Hitmaker@Jhin,Slayer,Classical','--ban','Alune','--require-core-traits')
        r=solve(*base,'--items','Jhin=2')[0]
        self.assertTrue(r['optimal']); self.assertEqual(r['trait_count'],12)
        self.assertGreaterEqual(r['jazz_tier'],2)
        self.assertEqual(next(u for u in r['units'] if u['name']=='Jhin')['emblems'],['Hitmaker'])
        with self.assertRaisesRegex(ValueError,r'Jhin: 3 đồ thường \+ 1 ấn.*tối đa 2'):
            solve(*base,'--items','Jhin=3')
    def test_pinned_emblem_errors(self):
        with self.assertRaisesRegex(ValueError,r'Jhin: 2 đồ thường \+ 2 ấn.*tối đa 1'):
            solve('--carry','Jhin','--items','Jhin=2','--emblems','Hitmaker@Jhin,Slayer@Jhin')
        with self.assertRaisesRegex(ValueError,'Jhin đã có sẵn hệ Classical'):
            solve('--carry','Jhin','--emblems','Classical@Jhin')
        with self.assertRaisesRegex(ValueError,'Bard không phải tướng sát thương vật lý'):
            solve('--emblems','Hitmaker@Bard')
    def test_multi_emblem(self):
        r=solve('--carry','Zeri','--tank','Rell','--emblems','Hitmaker@Zeri,Jazz,Manager,Prodigy','--items','Zeri=2,Rell=3','--unlocked','Smeech','--require','Smeech')[0]
        u={u['name']:u for u in r['units']}
        self.assertEqual(u['Zeri']['emblems'],['Hitmaker']); self.assertEqual(u['Rell']['emblems'],[])
        self.assertEqual(sum(len(x['emblems']) for x in u.values()),4)
if __name__=='__main__': unittest.main()
