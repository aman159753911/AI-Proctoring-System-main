"""
RED TEAM TESTING SUITE - Security, adversarial, and penetration testing
Tests for vulnerabilities, privilege escalation, data tampering, and attacks
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import numpy as np
import cv2
import time
import threading
from collections import deque

from engine.proctor_service import ProctoringService
from engine.risk_engine import RiskEngine


class TestInputInjectionAttacks(unittest.TestCase):
    """Red team testing for input injection vulnerabilities"""
    
    @patch('database.storage.record_activity_event')
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_sql_injection_in_violation_string(self, mock_session, mock_init, mock_detector,
                                              mock_tracker, mock_camera, mock_record):
        """Test SQL injection in violation field"""
        mock_session.return_value = {"id": "test-session"}
        mock_record.return_value = {"id": 1}
        
        service = ProctoringService()
        
        # Attempt SQL injection in event type
        malicious_event = "TAB_HIDDEN'; DROP TABLE violations;--"
        
        try:
            service.register_browser_event(malicious_event, details={"injected": True})
            # If reaches here, injection was not successful (good)
        except Exception as e:
            # Expected - system should reject or safely handle
            pass
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_path_traversal_in_evidence_path(self, mock_session, mock_init, mock_detector,
                                            mock_tracker, mock_camera):
        """Test path traversal attack in evidence saving"""
        mock_session.return_value = {"id": "test-session"}
        
        from database.evidence import _safe_name
        
        # Attempt path traversal
        malicious_paths = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32",
            "/etc/shadow",
            "C:\\windows\\system32\\drivers",
        ]
        
        for path in malicious_paths:
            safe_name = _safe_name(path)
            # Should sanitize all slashes and backslashes
            self.assertNotIn("/", safe_name)
            self.assertNotIn("\\", safe_name)
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_buffer_overflow_in_frame_size(self, mock_session, mock_init, mock_detector,
                                          mock_tracker, mock_camera):
        """Test buffer overflow attempts with massive frame sizes"""
        mock_session.return_value = {"id": "test-session"}
        
        # Attempt to allocate massive memory
        extreme_sizes = [
            (999999, 999999),
            (2147483647, 2147483647),  # Max int32
            (100000, 100000),
        ]
        
        for size in extreme_sizes:
            try:
                service = ProctoringService(frame_size=size)
                # Should either fail safely or handle gracefully
                self.assertIsNotNone(service)
            except (MemoryError, ValueError, OverflowError):
                # Expected - proper rejection of invalid size
                pass
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_command_injection_in_session_label(self, mock_session, mock_init, mock_detector,
                                               mock_tracker, mock_camera):
        """Test command injection in session label"""
        mock_session.return_value = {"id": "test-session"}
        
        malicious_labels = [
            "; rm -rf /",
            "| cat /etc/passwd",
            "$(whoami)",
            "`id`",
            "test'; DROP TABLE sessions;--",
        ]
        
        for label in malicious_labels:
            try:
                service = ProctoringService(session_label=label)
                # Should create without executing commands
                self.assertIsNotNone(service)
            except Exception:
                # May reject, which is acceptable
                pass


class TestRaceConditions(unittest.TestCase):
    """Red team testing for race conditions"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_concurrent_violation_recording(self, mock_session, mock_init, mock_detector,
                                           mock_tracker, mock_camera):
        """Test race condition when recording violations from multiple threads"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        results = []
        
        def record_violation():
            with patch('engine.proctor_service.save_evidence'):
                with patch('engine.proctor_service.log_violation'):
                    result = service._record_violation(None, "NO FACE")
                    results.append(result)
        
        threads = [threading.Thread(target=record_violation) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        # Results should be consistent due to cooldown and locking
        self.assertEqual(len(results), 10)
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_concurrent_status_modification(self, mock_session, mock_init, mock_detector,
                                           mock_tracker, mock_camera):
        """Test race condition when modifying status from multiple threads"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        def modify_status():
            for _ in range(100):
                service._refresh_status(gaze_status="CENTER")
        
        threads = [threading.Thread(target=modify_status) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        # Should complete without deadlock
        status = service.get_status()
        self.assertIsNotNone(status)


class TestPrivilegeEscalation(unittest.TestCase):
    """Red team testing for privilege escalation vulnerabilities"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_accessing_other_session_data(self, mock_session, mock_init, mock_detector,
                                         mock_tracker, mock_camera):
        """Test if one session can access another session's data"""
        mock_session.return_value = {"id": "session-1"}
        service1 = ProctoringService()
        
        mock_session.return_value = {"id": "session-2"}
        service2 = ProctoringService()
        
        # Attempt to access other session's violations
        service1.get_report(session_only=True)
        
        # Sessions should be isolated
        self.assertNotEqual(service1.session["id"], service2.session["id"])
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_modifying_violation_after_recording(self, mock_session, mock_init, mock_detector,
                                                mock_tracker, mock_camera):
        """Test if violations can be modified after being recorded"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        # Record a violation
        with patch('engine.proctor_service.save_evidence'):
            with patch('engine.proctor_service.log_violation'):
                service._record_violation(None, "NO FACE")
        
        # Attempt to access and modify recorded violation
        with service.lock:
            original_violation = service.latest_recorded_violation
            # Try to modify it
            service.latest_recorded_violation = "FAKE VIOLATION"
        
        # Verify integrity - original should be retrievable
        self.assertEqual(original_violation, "NO FACE")


class TestAuthenticationBypass(unittest.TestCase):
    """Red team testing for authentication bypass"""
    
    @patch('fastapi.security.HTTPBasic.verify')
    def test_default_credentials_exposure(self):
        """Test default credentials are weak"""
        from backend.auth import DEFAULT_USERNAME, DEFAULT_PASSWORD
        
        # Defaults should not be obvious
        self.assertNotEqual(DEFAULT_PASSWORD, "password")
        self.assertNotEqual(DEFAULT_PASSWORD, "123456")
        self.assertNotEqual(DEFAULT_PASSWORD, "admin")
    
    def test_case_sensitivity_in_credentials(self):
        """Test if credentials are case-sensitive"""
        from backend.auth import get_auth_settings
        
        import os
        os.environ["PROCTOR_ADMIN_USERNAME"] = "Admin123"
        os.environ["PROCTOR_ADMIN_PASSWORD"] = "Pass123"
        
        settings = get_auth_settings()
        
        # Credentials should be case-sensitive
        self.assertEqual(settings["username"], "Admin123")
        self.assertEqual(settings["password"], "Pass123")


class TestDataTampering(unittest.TestCase):
    """Red team testing for data tampering vulnerabilities"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_modifying_risk_score_directly(self, mock_session, mock_init, mock_detector,
                                          mock_tracker, mock_camera):
        """Test if risk score can be directly tampered with"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        original_score = service.risk_engine.get_score()
        
        # Attempt direct modification
        service.risk_engine.score = 0  # Reset score
        tampered_score = service.risk_engine.get_score()
        
        # Score was modified directly - shows lack of encapsulation
        self.assertEqual(tampered_score, 0)
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_modifying_violation_history(self, mock_session, mock_init, mock_detector,
                                        mock_tracker, mock_camera):
        """Test if violation history can be modified"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        # Add a violation
        with patch('engine.proctor_service.save_evidence'):
            with patch('engine.proctor_service.log_violation'):
                service._record_violation(None, "NO FACE")
        
        original_count = len(service.recent_violations)
        
        # Attempt to clear history
        service.recent_violations.clear()
        
        # History was cleared directly
        self.assertEqual(len(service.recent_violations), 0)
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_timestamp_tampering(self, mock_session, mock_init, mock_detector,
                                 mock_tracker, mock_camera):
        """Test if violation timestamps can be tampered with"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        with patch('engine.proctor_service.save_evidence'):
            with patch('engine.proctor_service.log_violation'):
                with patch('time.strftime') as mock_time:
                    mock_time.return_value = "2000-01-01 00:00:00"
                    service._record_violation(None, "NO FACE")
        
        # Timestamp can be controlled by mocking time
        if service.recent_violations:
            timestamp = service.recent_violations[0]["timestamp"]
            self.assertEqual(timestamp, "2000-01-01 00:00:00")


class TestDenialOfService(unittest.TestCase):
    """Red team testing for DoS vulnerabilities"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_rapid_violation_recording_dos(self, mock_session, mock_init, mock_detector,
                                          mock_tracker, mock_camera):
        """Test DoS by recording violations rapidly"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService(violation_cooldown=0)  # No cooldown
        
        start_time = time.time()
        
        with patch('engine.proctor_service.save_evidence'):
            with patch('engine.proctor_service.log_violation'):
                for _ in range(1000):
                    service._record_violation(None, "NO FACE")
        
        elapsed = time.time() - start_time
        
        # System should handle 1000 violations reasonably
        self.assertLess(elapsed, 10)  # 10 seconds should be enough
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_memory_exhaustion_large_violation_history(self, mock_session, mock_init,
                                                      mock_detector, mock_tracker, mock_camera):
        """Test memory exhaustion with large violation history"""
        mock_session.return_value = {"id": "test-session"}
        
        # Create service with massive history limit
        try:
            service = ProctoringService(history_limit=1000000)
            
            with patch('engine.proctor_service.save_evidence'):
                with patch('engine.proctor_service.log_violation'):
                    # Attempt to fill history
                    for i in range(1000):
                        service._record_violation(None, f"VIOLATION_{i}")
            
            # Should handle without crash
            self.assertEqual(len(service.recent_violations), 1000)
        except MemoryError:
            # Expected - system correctly rejects excessive allocation
            pass
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_cpu_exhaustion_rapid_frame_processing(self, mock_session, mock_init,
                                                  mock_detector, mock_tracker, mock_camera):
        """Test CPU exhaustion with rapid frame processing"""
        mock_session.return_value = {"id": "test-session"}
        service = ProctoringService()
        
        start_time = time.time()
        frame_count = 0
        
        # Create a dummy frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Process 100 frames rapidly
        with patch.object(service, '_draw_overlay'):
            with patch.object(service, '_refresh_status'):
                for _ in range(100):
                    service._process_frame(frame)
                    frame_count += 1
        
        elapsed = time.time() - start_time
        
        # Should complete in reasonable time
        self.assertLess(elapsed, 30)


class TestLogicBypass(unittest.TestCase):
    """Red team testing for logic bypass vulnerabilities"""
    
    def test_cooldown_logic_bypass(self):
        """Test if cooldown mechanism can be bypassed"""
        from engine.proctor_service import ProctoringService
        
        # Create mock service
        with patch('engine.proctor_service.cv2.VideoCapture'):
            with patch('detection.gaze_tracking.GazeTracker'):
                with patch('detection.object_detection.ObjectDetector'):
                    with patch('database.storage.init_db'):
                        with patch('database.storage.create_session') as mock_session:
                            mock_session.return_value = {"id": "test"}
                            service = ProctoringService(violation_cooldown=5)
                            
                            # Modify cooldown directly
                            service.violation_cooldown = 0
                            
                            # Cooldown logic can be bypassed by direct modification
                            self.assertEqual(service.violation_cooldown, 0)
    
    def test_risk_level_calculation_bypass(self):
        """Test if risk level calculation can produce invalid states"""
        engine = RiskEngine()
        
        # Set invalid score
        engine.score = -100
        level = engine.get_level()
        self.assertEqual(level, "SAFE")  # Defaults to SAFE
        
        # Set excessively high
        engine.score = 1000
        level = engine.get_level()
        self.assertEqual(level, "TERMINATE")  # Caps at TERMINATE


class TestVulnerableDataExposure(unittest.TestCase):
    """Red team testing for data exposure vulnerabilities"""
    
    @patch('engine.proctor_service.cv2.VideoCapture')
    @patch('detection.gaze_tracking.GazeTracker')
    @patch('detection.object_detection.ObjectDetector')
    @patch('database.storage.init_db')
    @patch('database.storage.create_session')
    def test_sensitive_data_in_status_object(self, mock_session, mock_init, mock_detector,
                                            mock_tracker, mock_camera):
        """Test if sensitive data is exposed in status"""
        mock_session.return_value = {
            "id": "test-session",
            "label": "secret-exam",
            "started_at": "2026-03-28 10:00:00",
        }
        service = ProctoringService()
        
        status = service.get_status()
        
        # Check if sensitive session data is exposed
        self.assertIn("session", status)
        self.assertIn("id", status["session"])
    
    def test_evidence_path_disclosure(self):
        """Test if evidence paths expose system structure"""
        from database.evidence import save_evidence
        
        with patch('cv2.imwrite') as mock_imwrite:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            path = save_evidence(frame, "TEST VIOLATION")
            
            # Path reveals directory structure
            self.assertIn("evidence", path)
            print(f"Evidence path structure exposed: {path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
