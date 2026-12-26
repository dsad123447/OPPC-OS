"""Run with python3 -B lab/perf-agent-test.py. No actual load or display."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("agent",Path(__file__).with_name("perf-agent.py"))
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)

class AgentTests(unittest.TestCase):
    def test_limits(self):
        for state in ((127,40),(250,75),(50,None)):
            with patch.object(agent,"sensors",return_value=state):
                with self.assertRaises(RuntimeError):
                    agent.guard()

    def test_missing_sensor(self):
        with patch.object(agent,"sensors",return_value=(200,None)), patch.object(
                agent.platform,"machine",return_value="armv7l"), patch.object(agent.sp,"Popen") as start:
            with self.assertRaises(RuntimeError):
                agent.trial(Path("."),True,True)
            start.assert_not_called()

    def test_emergency_stop(self):
        with patch.object(agent,"sensors",side_effect=[(200,40),(100,40)]), patch.object(
                agent.sp,"Popen") as start, patch.object(agent.os,"killpg",create=True) as kill:
            child=start.return_value
            child.poll.return_value=None
            child.communicate.side_effect=agent.sp.TimeoutExpired("test",1)
            with self.assertRaisesRegex(RuntimeError,"guard"):
                agent.trial(Path("."),True,True)
            self.assertEqual(kill.call_count,2)

if __name__=="__main__":
    unittest.main()
