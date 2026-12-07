"""Tornado handlers for nbexchange feature status web service."""

import json

from jupyter_server.base.handlers import JupyterHandler
from jupyter_server.utils import url_path_join
from tornado import web

from nbexchange_jlab.utils import BaseListerClass


class FeatureStatusManager(BaseListerClass):
    """Manager for checking feature status based on configuration validity."""

    SUPPORTED_METHODS = ("GET", "HEAD")

    def get_status(self) -> dict:
        """Get the status of all features.

        Checks configuration validity (course_id, db_url) and data availability
        to determine if features are available.

        For History: requires course_id AND history data from exchange
        For Bulk Autograde: requires course_id, db_url, AND submissions to autograde

        Returns:
            Dict with feature status information.
        """
        # Check configuration for both features
        history_config = self.check_enabled(instructor_only=False)
        bulk_config = self.check_enabled(instructor_only=True)

        # Check data availability for features with valid configuration
        history_enabled = False
        if history_config:
            history_enabled = self.has_history_data()
            if not history_enabled:
                self.log.debug("History disabled: no history data available")

        bulk_enabled = False
        if bulk_config:
            bulk_enabled = self.has_submissions_for_autograde()
            if not bulk_enabled:
                self.log.debug("Bulk autograde disabled: no submissions to autograde")

        features = {
            "history": history_enabled,
            "bulk_autograde": bulk_enabled,
        }
        return {"success": True, "value": features}


class BaseFeatureStatusHandler(JupyterHandler):
    """Base handler for feature status endpoints."""

    @property
    def manager(self):
        return self.settings["feature_status_manager"]


class FeatureStatusHandler(BaseFeatureStatusHandler):
    """Handler for getting feature status."""

    @web.authenticated
    def get(self):
        self.finish(json.dumps(self.manager.get_status()))


def setup_handlers(web_app):
    """Set up the feature status handlers."""
    host_pattern = ".*$"
    base_url = web_app.settings["base_url"]

    default_handlers = [
        (r"feature-status", FeatureStatusHandler),
    ]

    web_app.add_handlers(
        host_pattern,
        [(url_path_join(base_url, "nbexchange-jlab", hook), handler) for hook, handler in default_handlers],
    )


def load_jupyter_server_extension(nbapp):
    """Load the feature status server extension."""
    web_app = nbapp.web_app
    web_app.settings["feature_status_manager"] = FeatureStatusManager(parent=nbapp)
    web_app.settings["feature_status_manager"].root_dir = nbapp.root_dir

    setup_handlers(web_app)
    name = "nbexchange_jlab_feature_status"
    nbapp.log.info(f"Registered {name} server extension")
