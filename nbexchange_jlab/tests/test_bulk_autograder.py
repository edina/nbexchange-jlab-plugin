"""Tests for the bulk autograder handlers."""

import pytest

from nbexchange_jlab.bulk_authograder.handlers import BaAssignmentsList
from nbexchange_jlab.tests.te_st_bulk_autograder import mock_config_instructor


class TestBaAssignmentsList:
    """Tests for BaAssignmentsList class."""

    @pytest.mark.gen_test
    def test_list_BaAssignment_no_course(self):
        """When no course is set, should return error."""
        import os
        original_course = os.environ.get("NAAS_COURSE_ID")
        os.environ.pop("NAAS_COURSE_ID", None)
        
        manager = BaAssignmentsList()
        result = manager.list_BaAssignment()
        
        assert result["success"] is False
        assert "current course code" in result["value"]
        
        if original_course:
            os.environ["NAAS_COURSE_ID"] = original_course

    @pytest.mark.gen_test
    def test_list_BaAssignment_not_instructor(self, monkeypatch):
        """When user is not instructor, should return error."""
        import os
        os.environ["NAAS_COURSE_ID"] = "test_course"
        
        manager = BaAssignmentsList()
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: False)
        
        result = manager.list_BaAssignment()
        
        assert result["success"] is False
        assert "Instructor" in result["value"]

    @pytest.mark.gen_test
    def test_list_BaAssignment_with_submissions(self, monkeypatch):
        """When submissions exist in both exchange and locally, should return correct counts."""
        import os
        os.environ["NAAS_COURSE_ID"] = "test_course"
        
        manager = BaAssignmentsList()
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)
        
        # Mock history data with 2 exchange submissions
        mock_history = {
            "assignment1": {"student1", "student2"}
        }
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)
        
        # Mock get_submitted_students to return 1 local submission
        mock_api = type(
            "MockAPI",
            (),
            {
                "coursedir": type("MockCourseDir", (), {"assignment_id": None})(),
                "get_submitted_students": lambda self, aid: ["student1"] if aid == "assignment1" else [],
            },
        )()
        
        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return mock_config_instructor
                def __exit__(self, *args):
                    pass
            return ConfigContext()
        
        monkeypatch.setattr(manager, "yield_config", mock_yield_config)
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)
        
        result = manager.list_BaAssignment()
        
        assert result["success"] is True
        assert result["value"]["assignment1"]["exchange"] == 2
        assert result["value"]["assignment1"]["locally"] == 1

    @pytest.mark.gen_test
    def test_list_BaAssignment_exchange_only(self, monkeypatch):
        """When submissions exist only in exchange (not locally), should show 0 locally."""
        import os
        os.environ["NAAS_COURSE_ID"] = "test_course"
        
        manager = BaAssignmentsList()
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)
        
        # Mock history data with 3 exchange submissions
        mock_history = {
            "assignment1": {"student1", "student2", "student3"}
        }
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)
        
        # Mock get_submitted_students to return empty list (no local submissions)
        mock_api = type(
            "MockAPI",
            (),
            {
                "coursedir": type("MockCourseDir", (), {"assignment_id": None})(),
                "get_submitted_students": lambda self, aid: [] if aid == "assignment1" else [],
            },
        )()
        
        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return mock_config_instructor
                def __exit__(self, *args):
                    pass
            return ConfigContext()
        
        monkeypatch.setattr(manager, "yield_config", mock_yield_config)
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)
        
        result = manager.list_BaAssignment()
        
        assert result["success"] is True
        assert result["value"]["assignment1"]["exchange"] == 3
        assert result["value"]["assignment1"]["locally"] == 0

    @pytest.mark.gen_test
    def test_list_BaAssignment_get_submitted_students_returns_none(self, monkeypatch):
        """When get_submitted_students returns None, should handle gracefully."""
        import os
        os.environ["NAAS_COURSE_ID"] = "test_course"
        
        manager = BaAssignmentsList()
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)
        
        # Mock history data
        mock_history = {
            "assignment1": {"student1"}
        }
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)
        
        # Mock get_submitted_students to return None
        mock_api = type(
            "MockAPI",
            (),
            {
                "coursedir": type("MockCourseDir", (), {"assignment_id": None})(),
                "get_submitted_students": lambda self, aid: None,
            },
        )()
        
        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return mock_config_instructor
                def __exit__(self, *args):
                    pass
            return ConfigContext()
        
        monkeypatch.setattr(manager, "yield_config", mock_yield_config)
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)
        
        result = manager.list_BaAssignment()
        
        assert result["success"] is True
        assert result["value"]["assignment1"]["locally"] == 0

    @pytest.mark.gen_test
    def test_list_BaAssignment_multiple_assignments(self, monkeypatch):
        """When multiple assignments exist, should return correct counts for each."""
        import os
        os.environ["NAAS_COURSE_ID"] = "test_course"
        
        manager = BaAssignmentsList()
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)
        
        # Mock history data with multiple assignments
        mock_history = {
            "assignment1": {"student1", "student2"},
            "assignment2": {"student3"},
            "assignment3": set()  # No submissions
        }
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)
        
        # Mock get_submitted_students with different local counts
        mock_api = type(
            "MockAPI",
            (),
            {
                "coursedir": type("MockCourseDir", (), {"assignment_id": None})(),
                "get_submitted_students": lambda self, aid: {
                    "assignment1": ["student1"],
                    "assignment2": [],
                    "assignment3": [],
                }.get(aid, []),
            },
        )()
        
        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return mock_config_instructor
                def __exit__(self, *args):
                    pass
            return ConfigContext()
        
        monkeypatch.setattr(manager, "yield_config", mock_yield_config)
        
        from nbgrader.apps import NbGraderAPI
        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)
        
        result = manager.list_BaAssignment()
        
        assert result["success"] is True
        assert result["value"]["assignment1"]["exchange"] == 2
        assert result["value"]["assignment1"]["locally"] == 1
        assert result["value"]["assignment2"]["exchange"] == 1
        assert result["value"]["assignment2"]["locally"] == 0
        assert result["value"]["assignment3"]["exchange"] == 0
        assert result["value"]["assignment3"]["locally"] == 0
