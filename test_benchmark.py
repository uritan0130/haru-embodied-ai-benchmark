import tempfile
import unittest
from pathlib import Path
from benchmark import generate, score, controls

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.answers,self.digest=generate(self.root)
        self.controls=controls(self.answers)

    def test_final_frames_equal_but_initial_frames_differ(self):
        f=self.root/"frames"
        self.assertEqual((f/"history-a-1.ppm").read_bytes(),(f/"history-b-1.ppm").read_bytes())
        self.assertNotEqual((f/"history-a-0.ppm").read_bytes(),(f/"history-b-0.ppm").read_bytes())

    def test_oracle(self):
        result=score(self.answers,self.controls["oracle"])
        self.assertEqual((result["joint_success"],result["strict_pair_success"]),(6,3))

    def test_final_frame_shortcut_fails_pair(self):
        result=score(self.answers,self.controls["final_frame_shortcut"])
        self.assertEqual((result["joint_success"],result["strict_pair_success"]),(5,2))

    def test_correct_speech_wrong_gesture(self):
        result=score(self.answers,self.controls["correct_speech_wrong_gesture"])
        self.assertEqual((result["joint_success"],result["wrong_target_actions"]),(1,5))

    def test_stale_action(self):
        data=[dict(p) for p in self.controls["oracle"]]
        data[-1]["stale_motion"]=True
        result=score(self.answers,data)
        self.assertEqual((result["joint_success"],result["stale_actions"]),(5,1))

    def test_missing_and_duplicate_fail(self):
        preds=self.controls["oracle"]
        with self.assertRaises(ValueError): score(self.answers,preds[:-1])
        with self.assertRaises(ValueError): score(self.answers,preds+[preds[0]])

    def test_invalid_field_rejected(self):
        preds=[dict(p) for p in self.controls["oracle"]]
        preds[0]["stale_motion"]=1
        with self.assertRaises(ValueError): score(self.answers,preds)
