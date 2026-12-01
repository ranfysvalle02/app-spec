"""AppSpec Studio — the web app for generating and previewing applications.

Modular replacement for the former single-file ``demo.py`` monolith:

* :mod:`appspec.studio.app` — FastAPI application factory and routes.
* :mod:`appspec.studio.storage` — MongoDB / in-memory persistence.
* :mod:`appspec.studio.security` — rate limiting, prompt sanitisation, headers.
* :mod:`appspec.studio.preview` — generated-app preview page builder.
* :mod:`appspec.studio.insights` — MongoDB design-insights panel.
"""

from appspec.studio.app import app, create_app

__all__ = ["app", "create_app"]
