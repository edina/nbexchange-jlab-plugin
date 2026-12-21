"""Tests for the bulk autograder handlers."""

import pytest
from traitlets.config import Config

from nbexchange_jlab.bulk_authograder.handlers import BaAssignmentsList


@pytest.fixture
def instructor_config():
    """Create a mock instructor config for nbgrader."""
    config = Config()
    config.CourseDirectory = Config()
    config.CourseDirectory.course_id = "test_course"
    config.CourseDirectory.db_url = "sqlite:///test_grades.db"
    return config


@pytest.fixture
def manager():
    """Create a BaAssignmentsList manager instance."""
    return BaAssignmentsList()


class MockNbGraderAPI:
    """Mock NbGraderAPI for testing."""

    def __init__(self, config=None):
        self.config = config
        self.coursedir = Config()
        self.coursedir.assignment_id = None
        self._submissions = {}  # dict: assignment_id -> list of student_ids
        self._collect_result = {"success": True, "log": "Collected successfully"}
        self._autograde_result = {"success": True, "log": "Autograded successfully"}

    def get_submitted_students(self, assignment_id):
        """Return mock submitted students for an assignment."""
        return self._submissions.get(assignment_id, [])

    def collect(self, assignment_id):
        """Mock collect operation."""
        return self._collect_result

    def autograde(self, assignment_id, student_id):
        """Mock autograde operation."""
        return self._autograde_result


class TestBaAssignmentsList:
    """Tests for BaAssignmentsList class."""

    def test_list_no_course(self, manager, monkeypatch):
        """When no course is set, should return error."""
        monkeypatch.delenv("NAAS_COURSE_ID", raising=False)
        result = manager.list_BaAssignment()
        assert result["success"] is False
        assert "current course code" in result["value"]

    def test_list_not_instructor(self, manager, monkeypatch):
        """When user is not instructor, should return error."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: False)

        result = manager.list_BaAssignment()

        assert result["success"] is False
        assert "Instructor" in result["value"]

    def test_list_with_submissions(self, manager, monkeypatch):
        """When submissions exist in both exchange and locally, should return correct counts."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)

        # Mock history data with 2 exchange submissions
        mock_history = {"assignment1": {"student1", "student2"}}
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)

        # Mock NbGraderAPI
        mock_api = MockNbGraderAPI()
        mock_api._submissions = {"assignment1": ["student1"]}

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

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

    def test_list_exchange_only(self, manager, monkeypatch):
        """When submissions exist only in exchange (not locally), should show 0 locally."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)

        # Mock history data with 3 exchange submissions
        mock_history = {"assignment1": {"student1", "student2", "student3"}}
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)

        # Mock NbGraderAPI with no local submissions
        mock_api = MockNbGraderAPI()
        mock_api._submissions = {"assignment1": []}

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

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

    def test_list_get_submitted_students_returns_none(self, manager, monkeypatch):
        """When get_submitted_students returns None, should handle gracefully."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)

        # Mock history data
        mock_history = {"assignment1": {"student1"}}
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)

        # Mock NbGraderAPI returning None
        mock_api = MockNbGraderAPI()
        mock_api._submissions = {"assignment1": None}

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

                def __exit__(self, *args):
                    pass

            return ConfigContext()

        monkeypatch.setattr(manager, "yield_config", mock_yield_config)

        from nbgrader.apps import NbGraderAPI

        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)

        result = manager.list_BaAssignment()

        assert result["success"] is True
        assert result["value"]["assignment1"]["locally"] == 0

    def test_list_multiple_assignments(self, manager, monkeypatch):
        """When multiple assignments exist, should return correct counts for each."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=False: True)

        # Mock history data with multiple assignments
        mock_history = {
            "assignment1": {"student1", "student2"},
            "assignment2": {"student3"},
            "assignment3": set(),
        }
        monkeypatch.setattr(manager, "_get_history_data", lambda course_id: mock_history)

        # Mock NbGraderAPI with different local counts
        mock_api = MockNbGraderAPI()
        mock_api._submissions = {
            "assignment1": ["student1"],
            "assignment2": [],
            "assignment3": [],
        }

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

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


class TestBaCollectAssignmentHandler:
    """Tests for BaCollectAssignmentHandler functionality."""

    def test_collect_not_instructor(self, manager, monkeypatch):
        """When user is not instructor, collect should fail."""
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=True: False)

        result = manager.do_collect(assignment_code="assign1")

        assert result["success"] is False
        assert "Instructor" in result["value"]

    def test_collect_no_assignment_code(self, manager, monkeypatch):
        """When no assignment code is provided, should return error."""
        # check_enabled is called first, so we need to pass that check
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=True: True)

        result = manager.do_collect(assignment_code=None)

        assert result["success"] is False
        assert "assignment code" in result["value"]

    def test_collect_success(self, manager, monkeypatch):
        """When collect succeeds, should return success response."""
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=True: True)

        mock_api = MockNbGraderAPI()
        mock_api._collect_result = {"success": True, "log": "Collected 5 submissions"}

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

                def __exit__(self, *args):
                    pass

            return ConfigContext()

        monkeypatch.setattr(manager, "yield_config", mock_yield_config)

        from nbgrader.apps import NbGraderAPI

        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)

        result = manager.do_collect(assignment_code="assign1")

        # Note: The handler doesn't set success=True, only updates the value
        assert "Success" in result["value"]
        assert "Collected 5 submissions" in result["value"]

    def test_collect_failure(self, manager, monkeypatch):
        """When collect fails, should return error response."""
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=True: True)

        mock_api = MockNbGraderAPI()
        mock_api._collect_result = {
            "success": False,
            "error": "Assignment directory not found",
        }

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

                def __exit__(self, *args):
                    pass

            return ConfigContext()

        monkeypatch.setattr(manager, "yield_config", mock_yield_config)

        from nbgrader.apps import NbGraderAPI

        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)

        result = manager.do_collect(assignment_code="assign1")

        assert result["success"] is False
        assert "Failure" in result["value"]
        assert "Assignment directory not found" in result["value"]
        assert "ba_response" not in result["value"]


class TestBaBulkAutogradeHandler:
    """Tests for BaBulkAutogradeHandler functionality."""

    def test_autograde_no_course(self, manager, monkeypatch):
        """When no course is set, autograde should fail."""
        monkeypatch.delenv("NAAS_COURSE_ID", raising=False)
        result = manager.do_autograde(assignment_code="assign1")
        assert result["success"] is False
        assert "current course code" in result["value"]

    def test_autograde_no_assignment_code(self, manager, monkeypatch):
        """When no assignment code is provided, should return error."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        result = manager.do_autograde(assignment_code=None)

        assert result["success"] is False
        assert "assignment code" in result["value"]

    def test_autograde_success(self, manager, monkeypatch):
        """When autograde succeeds, should return success response."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=True: True)

        mock_api = MockNbGraderAPI()
        mock_api._submissions = {"assign1": ["student1", "student2"]}
        mock_api._autograde_result = {"success": True, "log": "Autograded successfully"}

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

                def __exit__(self, *args):
                    pass

            return ConfigContext()

        monkeypatch.setattr(manager, "yield_config", mock_yield_config)

        from nbgrader.apps import NbGraderAPI

        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)

        result = manager.do_autograde(assignment_code="assign1")

        # Note: The handler doesn't set success=True, only updates the value
        assert "Success: student1" in result["value"]
        assert "Success: student2" in result["value"]
        assert "ba_response" not in result["value"]

    def test_autograde_partial_failure(self, manager, monkeypatch):
        """When autograde fails for some students, should report failures."""
        monkeypatch.setenv("NAAS_COURSE_ID", "test_course")
        monkeypatch.setattr(manager, "check_enabled", lambda instructor_only=True: True)

        mock_api = MockNbGraderAPI()
        mock_api._submissions = {"assign1": ["student1", "student2"]}

        def autograde(assignment_id, student_id):
            if student_id == "student1":
                return {"success": True, "log": "Autograded successfully"}
            return {
                "success": False,
                "error": "Notebook execution failed",
                "log": "Error traceback...",
            }

        mock_api.autograde = autograde

        def mock_yield_config():
            class ConfigContext:
                def __enter__(self):
                    return Config()

                def __exit__(self, *args):
                    pass

            return ConfigContext()

        monkeypatch.setattr(manager, "yield_config", mock_yield_config)

        from nbgrader.apps import NbGraderAPI

        monkeypatch.setattr(NbGraderAPI, "__new__", lambda cls, config: mock_api)

        result = manager.do_autograde(assignment_code="assign1")

        assert "Success: student1" in result["value"]
        assert "Failure to autograde: student2" in result["value"]
        assert "Notebook execution failed" in result["value"]
        assert "ba_response" not in result["value"]


class TestBaAssignmentsListParseCourseData:
    """Tests for the _parse_course_data helper method."""

    def test_parse_none_course(self, manager):
        """When course is None, should return None."""
        result = manager._parse_course_data(None)
        assert result is None

    def test_parse_empty_course(self, manager):
        """When course has no assignments, should return empty dict."""
        course = {"assignments": []}
        result = manager._parse_course_data(course)
        assert result == {}

    def test_parse_course_with_assignments(self, manager):
        """When course has assignments, should parse correctly."""
        course = {
            "assignments": [
                {
                    "assignment_code": "assign1",
                    "actions": [
                        {"action": "AssignmentActions.submitted", "user": "student1"},
                        {"action": "AssignmentActions.submitted", "user": "student2"},
                        {"action": "AssignmentActions.released", "user": "student1"},
                    ],
                }
            ]
        }
        result = manager._parse_course_data(course)
        assert "assign1" in result
        assert result["assign1"] == {"student1", "student2"}

    def test_parse_course_multiple_assignments(self, manager):
        """When course has multiple assignments, should parse all."""
        course = {
            "assignments": [
                {
                    "assignment_code": "assign1",
                    "actions": [{"action": "AssignmentActions.submitted", "user": "student1"}],
                },
                {
                    "assignment_code": "assign2",
                    "actions": [
                        {"action": "AssignmentActions.submitted", "user": "student2"},
                        {"action": "AssignmentActions.submitted", "user": "student3"},
                    ],
                },
            ]
        }
        result = manager._parse_course_data(course)
        assert len(result) == 2
        assert result["assign1"] == {"student1"}
        assert result["assign2"] == {"student2", "student3"}


# Note: HTTP handler-level tests for BaAssignmentsListHandler,
# BaCollectAssignmentHandler, and BaBulkAutogradeHandler are not included.
# These handlers are thin wrappers around the manager methods tested above.
# Full handler testing would require mocking the Tornado web framework
# infrastructure (authentication, request/response cycle), which adds
# complexity without significant value given the simple pass-through nature.
# The business logic is thoroughly tested in the manager classes above.
