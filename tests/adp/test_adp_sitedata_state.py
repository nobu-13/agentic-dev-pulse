import unittest

from adp.sitedata import analysis_state


class AnalysisStateTest(unittest.TestCase):
    def test_states(self):
        self.assertEqual(analysis_state({"origin": "AGENT_INFERENCE", "status": "ANALYZED"}), "ANALYZED")
        self.assertEqual(analysis_state({"origin": "AGENT_INFERENCE", "status": "INSUFFICIENT_SOURCES"}), "INSUFFICIENT_SOURCES")
        self.assertEqual(analysis_state({"origin": "DETERMINISTIC_TEMPLATE"}), "TEMPLATE")
        self.assertEqual(analysis_state({"origin": "UNKNOWN"}), "NOT_ANALYZED")
        self.assertEqual(analysis_state(None), "NOT_ANALYZED")


if __name__ == "__main__":
    unittest.main()
