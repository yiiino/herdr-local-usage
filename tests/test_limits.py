import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mods/local-usage'))
from limits import parse, window


class LimitsTest(unittest.TestCase):
    def test_codex(self):
        data = {'primary': {'windowDurationMins': 300, 'usedPercent': 43},
                'secondary': {'windowDurationMins': 10080, 'usedPercent': 0}}
        for reply in ({'rateLimits': data}, {'rateLimitsByLimitId': {'codex': data}}):
            result = parse('codex', reply)
            self.assertEqual(result['short']['left'], 57)
            self.assertEqual(result['week']['left'], 100)

    def test_fable(self):
        rows = [{'kind': 'session', 'percent': 100},
                {'kind': 'weekly_all', 'percent': 3},
                {'kind': 'weekly_scoped', 'scope': {'model': {'display_name': 'Fable 5'}},
                 'percent': 84, 'resets_at': '2026-01-01T00:00:00Z'}]
        result = parse('claude', {'rate_limits': {'limits': rows}})
        self.assertEqual(result['short']['left'], 0)
        self.assertEqual(result['week']['left'], 97)
        self.assertEqual(result['fable'], {'left': 16, 'reset': 1767225600})

    def test_legacy(self):
        data = {'five_hour': {'utilization': 10}, 'seven_day': {'utilization': 20},
                'model_scoped': [{'display_name': 'Fable', 'utilization': 30}]}
        result = parse('claude', {'rate_limits': data})
        self.assertEqual([result[k]['left'] for k in ('short','week','fable')], [90,80,70])

    def test_no_fable(self):
        data = {'limits': [{'kind': 'weekly_all', 'percent': 1},
                           {'kind': 'weekly_scoped', 'scope': {'model': {'display_name':'Sonnet'}}, 'percent': 20}]}
        self.assertEqual(list(parse('claude', {'rate_limits':data})), ['week'])

    def test_invalid(self):
        for bad in (None, True, -1, float('nan'), '30'):
            self.assertIsNone(window(bad, None))
        self.assertEqual(window(101, 1767225600000), {'left':0, 'reset':1767225600})
        for p in ('codex','claude'):
            self.assertEqual(parse(p, {}), {'error':'empty'})
