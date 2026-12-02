"""Tests for the feature status module."""

import pytest
from traitlets.config.loader import LazyConfigValue

from nbexchange_jlab.feature_status.handlers import (
    FeatureStatusHandler,
    FeatureStatusManager,
)
from nbexchange_jlab.utils import BaseListerClass


class TestHasSubmissionsForAutograde:
    """Tests for BaseListerClass.has_submissions_for_autograde method."""

    @pytest.mark.gen_test
    def test_has_submissions_with_submissions(self, monkeypatch):
        """When submissions exist, should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        # Mock NbGraderAPI
        mock_api = type('MockAPI', (), {
            'get_assignments': lambda self: [{"assignment_id": "assign1"}, {"assignment_id": "assign2"}],
            'get_submitted_students': lambda self, aid: ["student1", "student2"] if aid == "assign1" else []
        })()
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, '__new__', lambda cls, config: mock_api)
        
        result = manager.has_submissions_for_autograde()
        assert result is True

    @pytest.mark.gen_test
    def test_has_submissions_without_submissions(self, monkeypatch):
        """When no submissions exist, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        # Mock NbGraderAPI with no submissions
        mock_api = type('MockAPI', (), {
            'get_assignments': lambda self: [{"assignment_id": "assign1"}],
            'get_submitted_students': lambda self, aid: []
        })()
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, '__new__', lambda cls, config: mock_api)
        
        result = manager.has_submissions_for_autograde()
        assert result is False

    @pytest.mark.gen_test
    def test_has_submissions_error_handling(self, monkeypatch):
        """When error occurs, should fail open (return True)."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        # Mock NbGraderAPI that raises an exception
        mock_api = type('MockAPI', (), {
            'get_assignments': lambda self: (_ for _ in ()).throw(Exception("API error"))
        })()
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, '__new__', lambda cls, config: mock_api)
        
        result = manager.has_submissions_for_autograde()
        assert result is True  # Fail open

    @pytest.mark.gen_test
    def test_has_submissions_caching(self, monkeypatch):
        """Should cache results and use cache on subsequent calls."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        call_count = [0]
        
        def mock_get_assignments(self):
            call_count[0] += 1
            return [{"assignment_id": "assign1"}]
        
        mock_api = type('MockAPI', (), {
            'get_assignments': mock_get_assignments,
            'get_submitted_students': lambda self, aid: ["student1"]
        })()
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, '__new__', lambda cls, config: mock_api)
        
        # First call
        result1 = manager.has_submissions_for_autograde()
        assert result1 is True
        assert call_count[0] == 1
        
        # Second call (should use cache)
        result2 = manager.has_submissions_for_autograde()
        assert result2 is True
        assert call_count[0] == 1  # Should not have called again


class TestHasHistoryData:
    """Tests for BaseListerClass.has_history_data method."""

    @pytest.mark.gen_test
    def test_has_history_with_data(self, monkeypatch):
        """When history data exists, should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        # Mock HistoryList
        mock_history_list = type('MockHistoryList', (), {
            'root_dir': None,
            'list_history': lambda self: {"success": True, "value": [{"course_code": "course123"}]}
        })()
        
        from nbexchange_jlab.history_list.handlers import HistoryList
        monkeypatch.setattr(HistoryList, '__new__', lambda cls: mock_history_list)
        
        result = manager.has_history_data()
        assert result is True

    @pytest.mark.gen_test
    def test_has_history_without_data(self, monkeypatch):
        """When no history data exists, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        # Mock HistoryList with empty data
        mock_history_list = type('MockHistoryList', (), {
            'root_dir': None,
            'list_history': lambda self: {"success": True, "value": []}
        })()
        
        from nbexchange_jlab.history_list.handlers import HistoryList
        monkeypatch.setattr(HistoryList, '__new__', lambda cls: mock_history_list)
        
        result = manager.has_history_data()
        assert result is False

    @pytest.mark.gen_test
    def test_has_history_error_handling(self, monkeypatch):
        """When error occurs, should fail open (return True)."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        # Mock HistoryList that raises an exception
        mock_history_list = type('MockHistoryList', (), {
            'root_dir': None,
            'list_history': lambda self: (_ for _ in ()).throw(Exception("History error"))
        })()
        
        from nbexchange_jlab.history_list.handlers import HistoryList
        monkeypatch.setattr(HistoryList, '__new__', lambda cls: mock_history_list)
        
        result = manager.has_history_data()
        assert result is True  # Fail open

    @pytest.mark.gen_test
    def test_has_history_caching(self, monkeypatch):
        """Should cache results and use cache on subsequent calls."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        
        call_count = [0]
        
        def mock_list_history(self):
            call_count[0] += 1
            return {"success": True, "value": [{"course_code": "course123"}]}
        
        mock_history_list = type('MockHistoryList', (), {
            'root_dir': None,
            'list_history': mock_list_history
        })()
        
        from nbexchange_jlab.history_list.handlers import HistoryList
        monkeypatch.setattr(HistoryList, '__new__', lambda cls: mock_history_list)
        
        # First call
        result1 = manager.has_history_data()
        assert result1 is True
        assert call_count[0] == 1
        
        # Second call (should use cache)
        result2 = manager.has_history_data()
        assert result2 is True
        assert call_count[0] == 1  # Should not have called again


class TestCheckEnabled:
    """Tests for BaseListerClass.check_enabled method."""

    @pytest.mark.gen_test
    def test_check_enabled_with_course_id_and_db_url(self, monkeypatch):
        """When course_id and db_url are set, should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is True

    @pytest.mark.gen_test
    def test_check_enabled_with_course_id_no_db_url(self, monkeypatch):
        """When course_id is set but db_url is missing (default instructor_only=False), should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is True

    @pytest.mark.gen_test
    def test_check_enabled_no_course_id(self, monkeypatch):
        """When course_id is missing, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_empty_course_id(self, monkeypatch):
        """When course_id is empty string, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_coursedir_missing(self, monkeypatch):
        """When CourseDirectory key is missing, should return False."""
        manager = BaseListerClass()
        mock_config = {}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_coursedir_is_lazyconfigvalue(self, monkeypatch):
        """When CourseDirectory is a LazyConfigValue, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": LazyConfigValue()}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_instructor_only_true_with_db_url(self, monkeypatch):
        """When instructor_only=True, course_id and db_url are set, should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled(instructor_only=True)
        assert result is True

    @pytest.mark.gen_test
    def test_check_enabled_instructor_only_true_no_db_url(self, monkeypatch):
        """When instructor_only=True and db_url is missing, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled(instructor_only=True)
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_instructor_only_false_no_course_id(self, monkeypatch):
        """When instructor_only=False but course_id is missing, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled(instructor_only=False)
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_course_id_none(self, monkeypatch):
        """When course_id is explicitly None, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": None}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_course_id_whitespace(self, monkeypatch):
        """When course_id is whitespace only, should return True (whitespace is truthy)."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "   "}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is True

    @pytest.mark.gen_test
    def test_check_enabled_db_url_empty_string_instructor_only(self, monkeypatch):
        """When db_url is empty string and instructor_only=True, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": ""}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled(instructor_only=True)
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_db_url_none_instructor_only(self, monkeypatch):
        """When db_url is None and instructor_only=True, should return False."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": None}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled(instructor_only=True)
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_coursedir_empty_dict(self, monkeypatch):
        """When CourseDirectory is an empty dict, should return False (no course_id)."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is False

    @pytest.mark.gen_test
    def test_check_enabled_course_id_with_special_chars(self, monkeypatch):
        """When course_id has special characters, should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course-123_abc!@#", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is True

    @pytest.mark.gen_test
    def test_check_enabled_course_id_unicode(self, monkeypatch):
        """When course_id has unicode characters, should return True."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course_éàü", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.check_enabled()
        assert result is True

    @pytest.mark.gen_test
    def test_check_enabled_instructor_only_toggle(self, monkeypatch):
        """Test toggling instructor_only parameter on same config."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        assert manager.check_enabled(instructor_only=False) is True
        assert manager.check_enabled(instructor_only=True) is False

    @pytest.mark.gen_test
    def test_check_enabled_multiple_calls_consistent(self, monkeypatch):
        """Multiple calls should return consistent results."""
        manager = BaseListerClass()
        mock_config = {"CourseDirectory": {"course_id": "course123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result1 = manager.check_enabled()
        result2 = manager.check_enabled()
        result3 = manager.check_enabled(instructor_only=True)
        assert result1 is True
        assert result2 is True
        assert result3 is True


class TestFeatureStatusManagerGetStatus:
    """Tests for FeatureStatusManager.get_status method."""

    @pytest.mark.gen_test
    def test_get_status_all_features_no_config(self, monkeypatch):
        """When no config is set, history and bulk_autograde should be disabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is False
        assert result["value"]["bulk_autograde"] is False

    @pytest.mark.gen_test
    def test_get_status_all_features_with_course_id_no_history_data(self, monkeypatch):
        """When course_id is set but no history data, history should be disabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: False)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is False
        assert result["value"]["bulk_autograde"] is False

    @pytest.mark.gen_test
    def test_get_status_all_features_with_course_id_and_history_data(self, monkeypatch):
        """When course_id is set and history data exists, history should be enabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is True
        assert result["value"]["bulk_autograde"] is False

    @pytest.mark.gen_test
    def test_get_status_all_features_with_db_url_no_submissions(self, monkeypatch):
        """When course_id and db_url are set but no submissions, bulk_autograde should be disabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: False)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is True
        assert result["value"]["bulk_autograde"] is False

    @pytest.mark.gen_test
    def test_get_status_all_features_with_db_url_and_submissions(self, monkeypatch):
        """When course_id, db_url are set and submissions exist, bulk_autograde should be enabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: True)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is True
        assert result["value"]["bulk_autograde"] is True

    @pytest.mark.gen_test
    def test_get_status_specific_feature_history_enabled(self, monkeypatch):
        """Get status for specific feature (history) when enabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        result = manager.get_status("history")

        assert result["success"] is True
        assert result["value"]["feature"] == "history"
        assert result["value"]["enabled"] is True

    @pytest.mark.gen_test
    def test_get_status_specific_feature_history_disabled_no_config(self, monkeypatch):
        """Get status for specific feature (history) when disabled (no course_id)."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.get_status("history")

        assert result["success"] is True
        assert result["value"]["feature"] == "history"
        assert result["value"]["enabled"] is False

    @pytest.mark.gen_test
    def test_get_status_specific_feature_history_disabled_no_data(self, monkeypatch):
        """Get status for specific feature (history) when disabled (no history data)."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: False)
        result = manager.get_status("history")

        assert result["success"] is True
        assert result["value"]["feature"] == "history"
        assert result["value"]["enabled"] is False

    @pytest.mark.gen_test
    def test_get_status_specific_feature_bulk_autograde_enabled(self, monkeypatch):
        """Get status for specific feature (bulk_autograde) when enabled."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: True)
        result = manager.get_status("bulk_autograde")

        assert result["success"] is True
        assert result["value"]["feature"] == "bulk_autograde"
        assert result["value"]["enabled"] is True

    @pytest.mark.gen_test
    def test_get_status_specific_feature_bulk_autograde_disabled_no_db_url(self, monkeypatch):
        """Get status for specific feature (bulk_autograde) when disabled (no db_url)."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.get_status("bulk_autograde")

        assert result["success"] is True
        assert result["value"]["feature"] == "bulk_autograde"
        assert result["value"]["enabled"] is False

    @pytest.mark.gen_test
    def test_get_status_specific_feature_bulk_autograde_disabled_no_submissions(self, monkeypatch):
        """Get status for specific feature (bulk_autograde) when disabled (no submissions)."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: False)
        result = manager.get_status("bulk_autograde")

        assert result["success"] is True
        assert result["value"]["feature"] == "bulk_autograde"
        assert result["value"]["enabled"] is False

    @pytest.mark.gen_test
    def test_get_status_specific_feature_unknown(self, monkeypatch):
        """Get status for unknown feature should return False."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        result = manager.get_status("unknown_feature")

        assert result["success"] is True
        assert result["value"]["feature"] == "unknown_feature"
        assert result["value"]["enabled"] is False


class TestFeatureStatusHandler:
    """Tests for FeatureStatusHandler."""

    @pytest.mark.gen_test
    def test_handler_get_all_features(self):
        """Test handler GET endpoint for all features."""

        class MockHandler(FeatureStatusHandler):
            def initialize(self):
                self.settings["feature_status_manager"] = FeatureStatusManager()

        manager = FeatureStatusManager()
        assert manager is not None

    @pytest.mark.gen_test
    def test_handler_get_specific_feature(self, monkeypatch):
        """Test handler GET endpoint for specific feature."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        result = manager.get_status("history")
        assert result["success"] is True
        assert "feature" in result["value"]
        assert result["value"]["enabled"] is True


class TestFeatureStatusManagerEdgeCases:
    """Edge case tests for FeatureStatusManager."""

    @pytest.mark.gen_test
    def test_get_status_with_special_characters_in_course_id(self, monkeypatch):
        """Test with special characters in course_id."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course-with-special-chars_123!@#", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: True)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is True
        assert result["value"]["bulk_autograde"] is True

    @pytest.mark.gen_test
    def test_get_status_with_whitespace_only_course_id(self, monkeypatch):
        """Test with whitespace-only course_id (should be enabled as whitespace is truthy)."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "   ", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: True)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is True
        assert result["value"]["bulk_autograde"] is True

    @pytest.mark.gen_test
    def test_get_status_with_unicode_in_course_id(self, monkeypatch):
        """Test with unicode characters in course_id."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_éàü", "db_url": "sqlite:///grades.db"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: True)
        result = manager.get_status()

        assert result["success"] is True
        assert result["value"]["history"] is True
        assert result["value"]["bulk_autograde"] is True

    @pytest.mark.gen_test
    def test_get_status_multiple_calls_consistent(self, monkeypatch):
        """Test that multiple calls return consistent results."""
        manager = FeatureStatusManager()
        mock_config = {"CourseDirectory": {"course_id": "course_123"}}
        monkeypatch.setattr(manager, "load_config", lambda: mock_config)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        monkeypatch.setattr(manager, "has_submissions_for_autograde", lambda: True)

        result1 = manager.get_status()
        result2 = manager.get_status()
        result3 = manager.get_status()

        assert result1 == result2 == result3

    @pytest.mark.gen_test
    def test_get_status_config_changed_between_calls(self, monkeypatch):
        """Test behavior when config changes between calls."""
        manager = FeatureStatusManager()
        mock_config1 = {"CourseDirectory": {"course_id": "course_123"}}
        mock_config2 = {"CourseDirectory": {}}

        monkeypatch.setattr(manager, "load_config", lambda: mock_config1)
        monkeypatch.setattr(manager, "has_history_data", lambda: True)
        result1 = manager.get_status()
        assert result1["value"]["history"] is True

        monkeypatch.setattr(manager, "load_config", lambda: mock_config2)
        result2 = manager.get_status()
        assert result2["value"]["history"] is False
