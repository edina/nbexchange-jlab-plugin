# NbExchange JupyterLab Plugin

A JupyterLab extension which provides the plugins for [nbgrader](https://github.com/jupyter/nbgrader) to use [NbExchange](https://github.com/edina/nbexchange) as an external Exchange service.

It is composed of a Python package named `nbexchange_jlab` for the server extension and a NPM package named `nbexchange_jlab` for the frontend extension.

## Additional Functionality

In addition to the usual suite of plugins for exchanging files, the plugin provides a new autograde pre-processor and two additional commands options to the Nbgrader menu: `Exchange History` and `Bulk Autograding`.

![The new nbgrader menu options](new_menu_options.png)

### new autograde pre-processor

The new autograde preprocessor replaces the nbgrader `deduplicate` pre-processor. This one _deletes_ any 2nd & subsequent cells that duplicate any nbgrader _metadata_ [this has been a noticable issue seen in the Noteable service.]

### Exchange History

This provides a visual render of NbExchanges `history` endpoint:

![A screenshot of the History page](history_screenshot_closed.png)

The current course is shown in green (and is always placed at the top of the list), and each course indicates the first and last date of any activity _for the whole course_.

For each course, a summary of the actions is provided, and then (within each action) all actions are listed in time-order:

![A screenshot of ](history_screenshot_details.png)

You will notice that _submissions_ have some buttons:

If you are an instructor on a course, you have some additional features:

- A "Download" button is provided to download a specific submission into your home directory (`~/Downloads/<course_code>/<student>/<assignment>/`).
- For the current course - a "Collect" button is available, which will do a singular NbGrader `Collect` operation, replacing whatever is already there for the specific student.

### Bulk Autograde

This provides an interface to assist in autograding. The page starts with all the assignments for the current course:

![A screenshot of the Bulk Autograder table of assignments](ba_table.png)

For each assignment, there's

- a column listing the number of available submissions in the exchange &amp; the number of submissions that have been _collected_
- are two buttons: `Collect` and `Bulk Autograde`. The `Collect` button is disabled if there are no submissions <em>to</em> collect

Outputs from the actions of the buttons are displayed below the table

![A screenshot of a successful ](ba_autograde_autograde.png)

### Context-aware menu items

Both extensions are _context aware_: their menu items are automatically enabled or disabled (greyed out) based on your nbgrader configuration and data availability:

- **Exchange History**: Enabled when `course_id` is set AND history data exists in the exchange
- **Bulk Autograde**: Enabled when `course_id` and `db_url` are set (instructor-only) AND submissions exist to autograde

The menu items appear in the **Nbgrader** menu when the extensions are enabled, but are **greyed out** (disabled) if the required configuration or data is not present. This ensures users can see what features are available but only use them when the proper context is configured.

**Extension-level control**: Menu items only appear if the extension is enabled. Disable an extension completely with:

```bash
jupyter labextension disable @jupyter/nbexchange:history
jupyter labextension disable @jupyter/nbexchange:bulk-autograde
```

#### Configuration Examples

**Enable History only** (course_id without db_url, with history data):

```python
# nbgrader_config.py
c.CourseDirectory.course_id = "course101"
```

In this configuration, Exchange History will be enabled (usable), but Bulk Autograde will be greyed out (requires `db_url` and submissions).

**Enable both History and Bulk Autograde** (course_id with db_url, with submissions):

```python
# nbgrader_config.py
c.CourseDirectory.course_id = "course101"
c.CourseDirectory.db_url = "sqlite:///gradebook.db"
```

Both features will be enabled and accessible from the Nbgrader menu.

**Disable both** (no course_id):

```python
# nbgrader_config.py
# Don't set course_id
```

Without a course_id, both features will be greyed out in the menu (but still visible).

#### Manual Extension Control

Extensions can be manually enabled or disabled independently. This is useful if you want to completely hide a feature from the UI rather than just having it greyed out.

**Disable/enable specific extensions:**

```bash
# Disable Exchange History (Bulk Autograde will continue to work)
jupyter labextension disable @jupyter/nbexchange:history
jupyter labextension enable @jupyter/nbexchange:history

# Disable Bulk Autograde (History will continue to work)
jupyter labextension disable @jupyter/nbexchange:bulk-autograde
jupyter labextension enable @jupyter/nbexchange:bulk-autograde
```

**Disable/enable via configuration file:**

Create or edit `jupyter-config/labconfig/page_config.json`:

```json
{
  "disabledExtensions": {
    "@jupyter/nbexchange:history": true,
    "@jupyter/nbexchange:bulk-autograde": true
  }
}
```

This configuration disables only the Exchange History extension while keeping Bulk Autograde functional.

**Available extension IDs:**

- `@jupyter/nbexchange:history` - Exchange History extension
- `@jupyter/nbexchange:bulk-autograde` - Bulk Autograde extension
- `@jupyter/nbexchange:feature-status` - Feature status service (required by both extensions above)
- `@jupyter/nbexchange:menu` - Nbgrader menu integration

> **Note:** The `@jupyter/nbexchange:feature-status` plugin provides the shared service that both History and Bulk Autograde depend on. It should not be disabled unless you want to disable both features.

## Requirements

- JupyterLab >= 4.5.0
- NbGrader

## Installation

The primary reference for this should be the `nbgrader` documentation - but in short:

1. Install `nbexchange_jlab_plugin` into your jupyter environment [from github, using pip]

- This will also install `nbgrader` - this release installs 0.9.5 (which makes it compatible with JupyterLab & Notebook 7)

3. Include the following in your `nbgrader_config.py` file:

```python
c.ExchangeFactory.exchange = 'nbexchange_jlab.plugins.Exchange'
c.ExchangeFactory.list = 'nbexchange_jlab.plugins.ExchangeList'
c.ExchangeFactory.release_assignment = 'nbexchange_jlab.plugins.ExchangeReleaseAssignment'
c.ExchangeFactory.fetch_assignment = 'nbexchange_jlab.plugins.ExchangeFetchAssignment'
c.ExchangeFactory.submit = 'nbexchange_jlab.plugins.ExchangeSubmit'
c.ExchangeFactory.collect = 'nbexchange_jlab.plugins.ExchangeCollect'
c.ExchangeFactory.release_feedback = 'nbexchange_jlab.plugins.ExchangeReleaseFeedback'
c.ExchangeFactory.fetch_feedback = 'nbexchange_jlab.plugins.ExchangeFetchFeedback'
```

(note the change to `plugins`, _plural_)

These plugins will also check the size of _releases_ & _submissions_

`c.Exchange.max_buffer_size = 204800  # 200KB`

[or even a more specific `c.ExchangeSubmit.max_buffer_size = 204800 # 200KB`]

By default, upload sizes are limited to 5GB (5253530000)

The figure is bytes

### Configuring the plugins to talk to the NbExchange server

The plugins make http requests to the server, which requires it to prepare several things:

- `base_service_url` is the `http origin` of the NbExchange service - we default this to `https://noteable.edina.ac.uk`, 'cos.... _advertising_
- `base_path` is the path-part of requests into the exchange. This needs to match `base_url` defined in the NbExchange service, and (likewise) defaults to `/services/nbexchange/`.
- `api_plugin_class` is the name of the class that sets up headers, cookies, etc for the `api_request` to call the external exchange
  - Whatever is used here needs to match whatever the [nbexchange `get_current_user`](https://github.com/edina/nbexchange?tab=readme-ov-file#user_plugin_class-revisited) will use to identify the user.
  - This see the `test_plugin_exchange_with_bespoke_apiPlugin.py` test file for an simplistic example using JSON Web Tokens

eg:

```python
from nbexchange_jlab.plugins import BaseApiPlugin

class AuthApiPlugin(BaseApiPlugin):
    def prep_api_call(self, path):

        # Gets an HTTP Authentication Token
        auth_token = _some_magic_function()
        cookies = dict()
        headers = dict()

        if auth_token:
            headers["Authorization"] = f"Basic {auth_token}"

        url = self.service_url() + path
        return url, cookies, headers
c.Exchange.api_plugin_class = AuthApiPlugin
c.Exchange.base_service_url = 'https://nbexchange.example.com'
c.Exchange.base_path = '/services/exchange'

```

The `Exchange History` and `Bulk Autograde` commands use the NBgrader system to perform their actions, so require additional configuration.

## Contributing

See [Contributing.md](CONTRIBUTING.md) for details on how to extend/contribute to the code.
