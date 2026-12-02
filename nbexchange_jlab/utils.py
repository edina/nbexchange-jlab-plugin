import contextlib
import os
import time

from jupyter_core.paths import jupyter_config_path
from nbgrader.apps import NbGrader, NbGraderAPI
from traitlets.config import LoggingConfigurable
from traitlets.config.loader import LazyConfigValue


def get_current_course():
    return os.environ.get("NAAS_COURSE_ID", None)


class BaseListerClass(LoggingConfigurable):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._status_cache = {}
        self._cache_ttl = 30  # seconds

    def load_config(self):
        paths = jupyter_config_path()
        app = NbGrader()
        app.config_file_paths.append(paths)
        app.load_config_file()

        return app.config

    @contextlib.contextmanager
    def yield_config(self):
        yield self.load_config()

    def check_enabled(self, instructor_only: bool = False) -> bool:
        """
        Returns whether or not a feature should be enabled in the UI.

        Checks configuration validity (course_id, db_url).

        Args:
            instructor_only: If True, only instructors can use the feature. Requires db_url. Default is False.

        Returns:
            True if the feature is enabled, False otherwise.
        """
        config = self.load_config()
        self.log.info(f"Loaded config: {config}")

        course_dir = config.get("CourseDirectory")
        if course_dir is None or isinstance(course_dir, LazyConfigValue):
            self.log.warning("CourseDirectory config is missing or not fully loaded.")
            return False
        if not course_dir.get("course_id"):
            self.log.warning("Feature is disabled because course_id is not set.")
            return False
        if instructor_only:
            if not course_dir.get("db_url"):
                self.log.warning("Instructor-only feature is disabled because db_url is not set.")
                return False
        return True

    def _get_cached_status(self, cache_key: str) -> tuple:
        """
        Get cached status if still valid.
        
        Returns:
            Tuple of (is_valid, cached_value)
        """
        if cache_key in self._status_cache:
            cached_time, cached_value = self._status_cache[cache_key]
            if time.time() - cached_time < self._cache_ttl:
                return (True, cached_value)
            else:
                del self._status_cache[cache_key]
        return (False, None)

    def _set_cached_status(self, cache_key: str, value: bool):
        """Set cached status with current timestamp."""
        self._status_cache[cache_key] = (time.time(), value)

    def has_submissions_for_autograde(self) -> bool:
        """
        Check if there are any submitted assignments that can be autograded.
        
        Uses NbGraderAPI.get_submitted_students('*') to check for submissions
        across all assignments.
        
        Returns:
            True if there are submissions to autograde, False otherwise.
        """
        cache_key = "has_submissions"
        is_valid, cached_value = self._get_cached_status(cache_key)
        if is_valid:
            self.log.debug(f"Using cached submission check result: {cached_value}")
            return cached_value

        try:
            config = self.load_config()
            api = NbGraderAPI(config=config)
            
            # Get all assignment IDs
            assignments = api.get_assignments()
            self.log.info(f"Found {len(assignments)} assignments to check for submissions")
            
            # Check each assignment for submitted students
            for assignment in assignments:
                assignment_id = assignment.get("assignment_id")
                if assignment_id:
                    try:
                        submitted_students = api.get_submitted_students(assignment_id)
                        if submitted_students and len(submitted_students) > 0:
                            self.log.info(f"Found {len(submitted_students)} submissions for assignment {assignment_id}")
                            self._set_cached_status(cache_key, True)
                            return True
                    except Exception as e:
                        self.log.warning(f"Could not check submissions for assignment {assignment_id}: {e}")
                        continue
            
            self.log.info("No submissions found for any assignment")
            self._set_cached_status(cache_key, False)
            return False
            
        except Exception as e:
            self.log.warning(f"Error checking for submissions: {e}")
            # If we can't check, assume there might be submissions (fail open)
            self._set_cached_status(cache_key, True)
            return True

    def has_history_data(self) -> bool:
        """
        Check if there is any history data available from the exchange.
        
        Uses the Exchange plugin's list functionality to check for history entries.
        
        Returns:
            True if there is history data, False otherwise.
        """
        cache_key = "has_history"
        is_valid, cached_value = self._get_cached_status(cache_key)
        if is_valid:
            self.log.debug(f"Using cached history check result: {cached_value}")
            return cached_value

        try:
            from nbexchange_jlab.history_list.handlers import HistoryList
            
            history_list = HistoryList()
            history_list.root_dir = getattr(self, 'root_dir', None)
            
            history_result = history_list.list_history()
            
            if history_result.get("success") and history_result.get("value"):
                history_data = history_result["value"]
                if isinstance(history_data, list) and len(history_data) > 0:
                    self.log.info(f"Found {len(history_data)} history entries")
                    self._set_cached_status(cache_key, True)
                    return True
                else:
                    self.log.info("History returned empty list")
                    self._set_cached_status(cache_key, False)
                    return False
            else:
                self.log.warning(f"History query was not successful: {history_result}")
                self._set_cached_status(cache_key, False)
                return False
                
        except Exception as e:
            self.log.warning(f"Error checking for history data: {e}")
            # If we can't check, assume there might be history (fail open)
            self._set_cached_status(cache_key, True)
            return True
