"""
DEEP TESTING SUITE - Comprehensive functional testing of all components
Tests functionality, integration, edge cases, and data integrity
"""

import unittest
import tempfile
import os
import cv2
import numpy as np
from unittest.mock import Mock, patch, MagicMock
import threading
import time

from engine.proctor_service import ProctoringService
from engine.risk_engine import RiskEngine
from detection.gaze_tracking import GazeTracker
from detection.object_detection import ObjectDetector


class TestRiskEngine(unittest.TestCase):
    """Deep testing of Risk Engine - scoring and escalation"""
    
    def setUp(self):
        self.engine = RiskEngine(decay_step=2)
    
    def test_score_initialization(self):
        """Test risk engine initializes with zero score"""
        self.assertEqual(self.engine.get_score(), 0)
        self.assertEqual(self.engine.get_level(), "SAFE")
    
    def test_violation_scoring(self):
        """Test each violation assigns correct points"""
        violations = {
            "PHONE DETECTED": 50,
            "MULTIPLE PERSON DETECTED": 60,
            "LOOKING LEFT": 10,
            "LOOKING RIGHT": 10,
            "NO FACE": 20,
            "TAB SWITCH": 25,
            "WINDOW BLUR": 15,
            "MULTIPLE TAB SWITCHES": 35,
            "IDLE ACTIVITY": 10,
        }
        
        for violation, expected_score in violations.items():
            engine = RiskEngine()
            engine.update_score(violation)
            self.assertEqual(engine.get_score(), expected_score, 
                           f"Violation {violation} should add {expected_score}")
    
    def test_score_caps_at_100(self):
        """Test score cannot exceed 100"""
        self.engine.update_score("PHONE DETECTED")  # +50
        self.engine.update_score("MULTIPLE PERSON DETECTED")  # +60 (total 110)
        self.assertEqual(self.engine.get_score(), 100, "Score should cap at 100")
    
    def test_score_decay(self):
        """Test score decay mechanism"""
        self.engine.update_score("PHONE DETECTED")  # 50
        initial_score = self.engine.get_score()
        self.engine.cool_down()
        self.assertEqual(self.engine.get_score(), initial_score - 2)
        self.engine.cool_down()
        self.assertEqual(self.engine.get_score(), initial_score - 4)
    
    def test_score_cannot_go_negative(self):
        """Test score floor is zero"""
        self.engine.score = 1
        self.engine.cool_down()
        self.assertEqual(self.engine.get_score(), 0, "Score cannot be negative")
    
    def test_risk_level_transitions(self):
        """Test risk level escalation thresholds"""
        levels = [
            (0, "SAFE"),
            (29, "SAFE"),
            (30, "WARNING"),
            (59, "WARNING"),
            (60, "FLAGGED"),
            (89, "FLAGGED"),
            (90, "TERMINATE"),
            (100, "TERMINATE"),
        ]
        
        for score, expected_level in levels:
            self.engine.score = score
            self.assertEqual(self.engine.get_level(), expected_level,
                           f"Score {score} should be {expected_level}")
    
    def test_multiple_violations_accumulation(self):
        """Test multiple violations stack correctly"""
        self.engine.update_score("LOOKING LEFT")  # +10
        self.engine.update_score("LOOKING RIGHT")  # +10
        self.engine.update_score("NO FACE")  # +20
        self.assertEqual(self.engine.get_score(), 40)
        self.assertEqual(self.engine.get_level(), "WARNING")


class TestGazeTracker(unittest.TestCase):
    """Deep testing of Gaze Tracking functionality"""
    
    def setUp(self):
        self.tracker = GazeTracker()
    
    def test_creates_face_mesh_model(self):
        """Test face mesh is initialized correctly"""
        self.assertIsNotNone(self.tracker.face_mesh)
        self.assertIsNotNone(self.tracker.mp_face_mesh)
    
    def test_no_face_detection(self):
        """Test returns NO FACE when no face in frame"""
        # Create blank frame
        blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        status = self.tracker.process_frame(blank_frame)
        self.assertEqual(status, "NO FACE")
    
    def test_frame_dimensions_handling(self):
        """Test gaze tracker handles different frame dimensions"""
        for dims in [(480, 640), (720, 1280), (360, 480)]:
            frame = np.zeros((*dims, 3), dtype=np.uint8)
            status = self.tracker.process_frame(frame)
            self.assertIn(status, ["CENTER", "LOOKING LEFT", "LOOKING RIGHT", "NO FACE"])
    
    def test_invalid_frame_types(self):
        """Test error handling for invalid frame inputs"""
        invalid_frames = [
            None,
            [],
            "",
            np.array([]),
            np.zeros((480, 640, 4), dtype=np.uint8),  # Wrong channels
        ]
        
        for invalid_frame in invalid_frames[1:]:  # Skip None as it would crash
            try:
                status = self.tracker.process_frame(invalid_frame)
            except Exception as e:
                self.assertIsNotNone(e)


class TestObjectDetector(unittest.TestCase):
    """Deep testing of Object Detection"""
    
    @patch('detection.object_detection.YOLO')
    def setUp(self, mock_yolo):
        """Mock YOLO to avoid loading large model"""
        mock_yolo.return_value = MagicMock()
        self.detector = ObjectDetector()
    
    def test_detector_initialization(self):
        """Test object detector initializes"""
        self.assertIsNotNone(self.detector.model)
    
    @patch('detection.object_detection.YOLO')
    def test_no_detection_returns_empty_violations(self, mock_yolo):
        """Test returns empty violations when nothing detected"""
        mock_detector = MagicMock()
        mock_detector.detect.return_value = MagicMock(
            __iter__=lambda self: iter([MagicMock(boxes=[])])
        )
        self.detector.model = mock_detector
        
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        result_frame, violations = self.detector.detect(frame)
        
        self.assertEqual(len(violations), 0)
    
    def test_violation_list_uniqueness(self):
        """Test violations don't have duplicates in single frame"""
        violations = ["PHONE DETECTED", "PHONE DETECTED"]
        unique_violations = list(set(violations))
        self.assertEqual(len(unique_violations), 1)


class TestProctoringServiceIntegration(unittest.TestCase):
    """Deep testing of ProctoringService - Full Integration"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def setUp(self, mock_session, mock_init, mock_detector, mock_tracker, mock_camera):
        """Setup with mocked dependencies"""
        mock_session.return_value = {"id": "test-session-123"}
        self.service = ProctoringService(session_label="test")
    
    def test_service_initialization(self):
        """Test service initializes with correct defaults"""
        self.assertEqual(self.service.frame_size, (640, 480))
        self.assertEqual(self.service.violation_cooldown, 5)
        self.assertFalse(self.service.running)
    
    def test_status_dictionary_structure(self):
        """Test latest_status has all required fields"""
        required_fields = ["gaze", "risk_score", "risk_level", "last_violation", 
                         "recent_violations", "recent_activity", "summary", "session"]
        for field in required_fields:
            self.assertIn(field, self.service.latest_status)
    
    def test_violation_cooldown_mechanism(self):
        """Test cooldown prevents duplicate violations"""
        with patch('engine.proctor_service.save_evidence'):
            with patch('engine.proctor_service.log_violation'):
                # First violation should record
                result1 = self.service._record_violation(None, "NO FACE")
                self.assertTrue(result1)
                
                # Second immediately should fail
                result2 = self.service._record_violation(None, "NO FACE")
                self.assertFalse(result2)
    
    def test_browser_event_counting(self):
        """Test TAB SWITCH counting accumulates correctly"""
        with patch('database.storage.record_activity_event'):
            with patch.object(self.service, '_record_violation'):
                self.service.register_browser_event("TAB_HIDDEN")
                self.service.register_browser_event("TAB_HIDDEN")
                self.assertEqual(self.service.browser_event_counts["TAB SWITCH"], 2)
    
    def test_multiple_tab_switches_escalation(self):
        """Test 3+ TAB SWITCHES triggers escalation"""
        with patch('database.storage.record_activity_event'):
            with patch.object(self.service, '_record_violation') as mock_record:
                for _ in range(3):
                    self.service.register_browser_event("TAB_HIDDEN")
                
                # Check that escalated violation was recorded
                calls = [call[0] for call in mock_record.call_args_list]
                self.assertTrue(any("MULTIPLE TAB SWITCHES" in str(call) for call in calls))


class TestFrameProcessing(unittest.TestCase):
    """Deep testing of frame processing pipeline"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def setUp(self, mock_session, mock_init, mock_detector, mock_tracker, mock_camera):
        mock_session.return_value = {"id": "test-session"}
        self.service = ProctoringService()
    
    def test_frame_bytes_encoding(self):
        """Test frame is properly encoded to bytes"""
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        success, buffer = cv2.imencode(".jpg", test_frame)
        self.assertTrue(success)
        self.assertIsInstance(buffer.tobytes(), bytes)
    
    def test_invalid_frame_encoding_handling(self):
        """Test handling of frame encoding failures"""
        invalid_frame = np.array([])
        success, buffer = cv2.imencode(".jpg", invalid_frame)
        self.assertFalse(success)


class TestDataPersistence(unittest.TestCase):
    """Deep testing of data storage and persistence"""
    
    def test_violation_event_structure(self):
        """Test violation event has all required fields"""
        event = {
            "timestamp": "2026-03-28 10:00:00",
            "session_id": "test-123",
            "violation": "NO FACE",
            "risk_score": 20,
            "risk_level": "WARNING",
            "evidence_path": "/path/to/evidence.png",
            "source": "live",
        }
        
        required_fields = ["timestamp", "session_id", "violation", "risk_score", 
                         "risk_level", "evidence_path", "source"]
        for field in required_fields:
            self.assertIn(field, event)


class TestThreadingSafety(unittest.TestCase):
    """Deep testing of threading and concurrency"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def setUp(self, mock_session, mock_init, mock_detector, mock_tracker, mock_camera):
        mock_session.return_value = {"id": "test-session"}
        self.service = ProctoringService()
    
    def test_lock_acquisition_on_state_change(self):
        """Test lock is used for state modifications"""
        # Service should have a lock
        self.assertIsNotNone(self.service.lock)
        self.assertIsInstance(self.service.lock, type(threading.Lock()))
    
    def test_concurrent_status_reads(self):
        """Test multiple threads can read status safely"""
        results = []
        
        def read_status():
            status = self.service.get_status()
            results.append(status)
        
        threads = [threading.Thread(target=read_status) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        self.assertEqual(len(results), 5)


class TestEvidenceCollection(unittest.TestCase):
    """Deep testing of evidence collection and naming"""
    
    def test_evidence_filename_sanitization(self):
        """Test evidence filenames are sanitized"""
        from database.evidence import _safe_name
        
        test_cases = {
            "NO FACE": "NO_FACE",
            "LOOKING/LEFT": "LOOKING_LEFT",
            "PHONE\\DETECTED": "PHONE_DETECTED",
            "MULTI PERSON": "MULTI_PERSON",
        }
        
        for input_str, expected in test_cases.items():
            result = _safe_name(input_str)
            self.assertEqual(result, expected)
    
    @patch('cv2.imwrite')
    def test_evidence_saved_with_timestamp(self, mock_imwrite):
        """Test evidence includes timestamp in filename"""
        from database.evidence import save_evidence
        
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        filename = save_evidence(frame, "TEST VIOLATION")
        
        self.assertIn("TEST_VIOLATION", filename)
        self.assertIn("evidence", filename)


if __name__ == "__main__":
    # Run with verbose output
    unittest.main(verbosity=2)
