import pytest

from flync.sdk.utils.model_dependencies import cleanup_old_caches
from tests.example_paths import FLYNC_EXAMPLE, FLYNC_EXAMPLE_EXPERIMENTAL


def pytest_configure(config):
    # Build the on-disk dependency graph cache once in the xdist master so that
    # workers start with a warm cache and don't serialize on the FileLock.
    if hasattr(config, "workerinput"):
        return
    cleanup_old_caches(force=True)
    from flync.sdk.workspace.flync_workspace import FLYNCWorkspace

    FLYNCWorkspace.load_workspace("flync_example", FLYNC_EXAMPLE)


def pytest_collection_modifyitems(config, items):
    # xfail is not allowed in this project: a known-failing test must be fixed
    # or removed (track the issue elsewhere) instead of silently tolerated.
    offenders = [item.nodeid for item in items if item.get_closest_marker("xfail")]
    if offenders:
        raise pytest.UsageError("xfail is not supported in FLYNC tests. Fix or remove these tests:\n  " + "\n  ".join(offenders))


# ============================================================================
# Shared Fixtures (used across multiple test suites)
# ============================================================================


@pytest.fixture(scope="session")
def example_workspace_path():
    """Return path to standard example FLYNC workspace.

    This fixture is used across multiple test suites (workspace_config, sdk, etc.)
    to load the common example workspace without modifications.
    """
    return FLYNC_EXAMPLE.absolute()


@pytest.fixture(scope="session")
def example_experimental_workspace_path():
    """Return path to the experimental example FLYNC workspace.

    ``flync_example_experimental`` is a sandbox copy of ``flync_example`` that
    developers may freely modify without affecting the canonical example that
    most tests depend on. It mirrors ``example_workspace_path`` so tests can
    exercise a workspace they are allowed to mutate.
    """
    return FLYNC_EXAMPLE_EXPERIMENTAL.absolute()
