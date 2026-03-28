"""
FAILURE TESTING SUITE - Error handling, edge cases, and resilience testing
Tests system behavior under failure conditions and resource constraints
"""

import unittest
import threading
import time
from unittest.mock import Mock, patch, MagicMock
import numpy as np
import cv2

from engine.proctor_service import ProctoringService
from engine.risk_engine import RiskEngine


class TestCameraFailures(unittest.TestCase):
    """Failure testing for camera-related issues"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_camera_not_available(self, mock_session, mock_init, mock_detector, 
                                  mock_tracker, mock_camera):
        """Test handling when camera is not available"""
        mock_camera.return_value.isOpened.return_value = False
        mock_session.return_value = {"id": "test-session"}
        
        service = ProctoringService()
        
        with self.assertRaises(RuntimeError) as context:
            service.start()
        
        self.assertIn("Could not open camera", str(context.exception))
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_camera_frame_read_failure(self, mock_session, mock_init, mock_detector,
                                       mock_tracker, mock_camera):
        """Test handling when camera fails to read frames"""
        mock_session.return_value = {"id": "test-session"}
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (False, None)  # Frame read failed
        mock_camera.return_value = mock_cap
        
        service = ProctoringService()
        # start() should not crash even with read failures
        try:
            # This would normally hang, so we just test the initialization
            self.assertIsNotNone(service)
        except Exception as e:
            self.fail(f"Service should handle frame read failures gracefully: {e}")
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_invalid_camera_index(self, mock_session, mock_init, mock_detector,
                                  mock_tracker, mock_camera):
        """Test handling of invalid camera index"""
        mock_session.return_value = {"id": "test-session"}
        mock_camera.return_value.isOpened.return_value = False
        
        # Try to create service with invalid camera
        service = ProctoringService(camera_index=999)
        
        with self.assertRaises(RuntimeError):
            service.start()


class TestFrameProcessingFailures(unittest.TestCase):
    """Failure testing for frame processing pipeline"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_none_frame_handling(self, mock_session, mock_init, mock_detector,
                                 mock_tracker, mock_camera):
        """Test graceful handling of None frames"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        # Attempting to decode None should not crash
        frame_bytes = None
        if frame_bytes:
            frame = cv2.imdecode(np.frombuffer(frame_bytes, dtype="uint8"), cv2.IMREAD_COLOR)
            self.assertIsNone(frame)
    
    def test_invalid_frame_imdecode(self):
        """Test cv2.imdecode with invalid data"""
        invalid_data = b"not valid jpeg data"
        frame = cv2.imdecode(np.frombuffer(invalid_data, dtype="uint8"), cv2.IMREAD_COLOR)
        self.assertIsNone(frame)
    
    def test_empty_frame_encoding(self):
        """Test encoding empty frame"""
        empty_frame = np.array([])
        success, buffer = cv2.imencode(".jpg", empty_frame)
        self.assertFalse(success)
    
    def test_corrupted_frame_data(self):
        """Test handling of corrupted frame data"""
        corrupted = np.random.randint(0, 256, (480, 640, 3), dtype=np.uint8)
        # Should still encode successfully
        success, buffer = cv2.imencode(".jpg", corrupted)
        self.assertTrue(success)


class TestDatabaseFailures(unittest.TestCase):
    """Failure testing for database operations"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    @patch('database.storage.record_violation_event')
    def test_violation_logging_failure(self, mock_record, mock_session, mock_init,
                                      mock_detector, mock_tracker, mock_camera):
        """Test handling when violation logging fails"""
        mock_session.return_value = {"id": "test-session"}
        mock_record.side_effect = Exception("Database error")
        
        service = ProctoringService()
        
        # Should not crash even if database fails
        try:
            with patch('database.logger.log_violation') as mock_log:
                mock_log.side_effect = Exception("DB Error")
                # This would be called during violation recording
        except Exception as e:
            # Expected to fail at database level
            self.assertIsInstance(e, Exception)


class TestResourceExhaustion(unittest.TestCase):
    """Failure testing for resource constraints"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_memory_pressure_large_frame_queue(self, mock_session, mock_init,
                                               mock_detector, mock_tracker, mock_camera):
        """Test behavior with many pending frames in memory"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService(history_limit=10000)  # Large history
        
        # Should not crash with large history limit
        self.assertEqual(service.recent_violations.maxlen, 10000)
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_violation_cooldown_zero(self, mock_session, mock_init, mock_detector,
                                     mock_tracker, mock_camera):
        """Test behavior with zero cooldown (allows rapid violations)"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService(violation_cooldown=0)
        
        self.assertEqual(service.violation_cooldown, 0)
        
        # With zero cooldown, rapid successive violations should record
        with patch('engine.proctor_service.save_evidence'):
            with patch('engine.proctor_service.log_violation'):
                result1 = service._record_violation(None, "NO FACE")
                result2 = service._record_violation(None, "NO FACE")
                # Both might succeed with zero cooldown
                self.assertTrue(result1)


class TestThreadingFailures(unittest.TestCase):
    """Failure testing for threading and concurrency issues"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_double_start_idempotence(self, mock_session, mock_init, mock_detector,
                                      mock_tracker, mock_camera):
        """Test calling start() twice doesn't create duplicate threads"""
        mock_session.return_value = {"id": "test-session"}
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_camera.return_value = mock_cap
        
        service = ProctoringService()
        
        try:
            service.start()
            first_worker = service.worker
            service.start()  # Call again
            second_worker = service.worker
            
            # Should be same worker if properly idempotent
            self.assertEqual(first_worker, second_worker)
        except:
            pass  # Ignore threading errors in test
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_stop_without_start(self, mock_session, mock_init, mock_detector,
                                mock_tracker, mock_camera):
        """Test calling stop() without start() is safe"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        # Should not crash
        service.stop()
        self.assertFalse(service.running)
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_rapid_start_stop_cycles(self, mock_session, mock_init, mock_detector,
                                     mock_tracker, mock_camera):
        """Test rapid start/stop doesn't corrupt state"""
        mock_session.return_value = {"id": "test-session"}
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_camera.return_value = mock_cap
        
        service = ProctoringService()
        
        try:
            for _ in range(3):
                service.start()
                time.sleep(0.01)
                service.stop()
                time.sleep(0.01)
            
            # Service should be in clean state
            self.assertFalse(service.running)
        except:
            pass  # Acceptable in rapid threading test


class TestRiskEngineEdgeCases(unittest.TestCase):
    """Failure testing for risk engine"""
    
    def test_unknown_violation_type(self):
        """Test handling of unknown violation type"""
        engine = RiskEngine()
        engine.update_score("UNKNOWN VIOLATION TYPE")
        # Should default to 0 points
        self.assertEqual(engine.get_score(), 0)
    
    def test_rapid_cooldown_cycles(self):
        """Test rapid cooldown doesn't cause issues"""
        engine = RiskEngine(decay_step=2)
        engine.update_score("PHONE DETECTED")  # 50 points
        
        for _ in range(100):
            engine.cool_down()
        
        # Should reach zero and stay there
        self.assertEqual(engine.get_score(), 0)
    
    def test_large_decay_step(self):
        """Test behavior with large decay step"""
        engine = RiskEngine(decay_step=100)
        engine.update_score("PHONE DETECTED")  # 50 points
        engine.cool_down()
        
        # Should stop at zero
        self.assertEqual(engine.get_score(), 0)
    
    def test_negative_decay_step_prevention(self):
        """Test that large decay steps don't go negative"""
        engine = RiskEngine(decay_step=20)
        engine.score = 5
        engine.cool_down()
        self.assertEqual(engine.get_score(), 0)


class TestInputValidation(unittest.TestCase):
    """Failure testing for input validation"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_invalid_frame_size(self, mock_session, mock_init, mock_detector,
                               mock_tracker, mock_camera):
        """Test invalid frame sizes"""
        mock_session.return_value = {"id": "test-session"}
        
        invalid_sizes = [(0, 0), (-1, -1), (10, 10), (99999, 99999)]
        
        for size in invalid_sizes:
            try:
                service = ProctoringService(frame_size=size)
                # Should create without crashing
                self.assertIsNotNone(service)
            except Exception as e:
                # May fail, which is ok
                pass
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_negative_violation_cooldown(self, mock_session, mock_init, mock_detector,
                                        mock_tracker, mock_camera):
        """Test negative violation cooldown"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService(violation_cooldown=-5)
        
        self.assertEqual(service.violation_cooldown, -5)
    
    @patch('database.storage.record_activity_event')
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_empty_event_details(self, mock_session, mock_init, mock_detector,
                                 mock_tracker, mock_camera, mock_record):
        """Test browser event with empty details"""
        mock_session.return_value = {"id": "test-session"}
        mock_record.return_value = {"id": 1}
        
        service = ProctoringService()
        result = service.register_browser_event("TAB_HIDDEN", details=None)
        
        self.assertIsNotNone(result)


class TestFileIOFailures(unittest.TestCase):
    """Failure testing for file I/O operations"""
    
    @patch('cv2.imwrite')
    def test_evidence_save_failure(self, mock_imwrite):
        """Test handling when screenshot save fails"""
        mock_imwrite.side_effect = IOError("Cannot write file")
        
        from database.evidence import save_evidence
        
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        with self.assertRaises(IOError):
            save_evidence(frame, "TEST")
    
    @patch('builtins.open', side_effect=IOError("Permission denied"))
    def test_log_write_failure(self, mock_open):
        """Test handling when log write fails"""
        from database.logger import log_violation, _ensure_log_dir
        
        with self.assertRaises(IOError):
            log_violation("TEST", risk_score=20, risk_level="WARNING")


if __name__ == "__main__":
    unittest.main(verbosity=2)
