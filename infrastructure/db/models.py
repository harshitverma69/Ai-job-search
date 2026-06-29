"""
Legacy import path — re-exports MongoDB database layer.

SQLAlchemy models were replaced by MongoDB schemas per AI Career OS DB spec.
"""

from infrastructure.db import *  # noqa: F403
