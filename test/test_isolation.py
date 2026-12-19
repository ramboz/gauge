"""B-tests-reach-real-logs: no test may read the developer's real host logs, write to
their home or cache, or reach the network."""

import os
from pathlib import Path

import pytest

from gauge import cost


def test_host_logs_home_and_cache_are_temp_folders():
    for var in ("CLAUDE_CONFIG_DIR", "COPILOT_HOME", "CODEX_HOME", "XDG_CACHE_HOME", "HOME"):
        value = os.environ.get(var)
        assert value and "gauge-isolated" in value, (var, value)
        assert Path(value).is_dir() and not any(Path(value).iterdir()), var


def test_cost_py_is_a_stub_unless_configured():
    path = os.environ.get("GAUGE_COST_PY")
    assert path and Path(path).is_file()


def test_network_fetches_are_blocked():
    with pytest.raises(OSError, match="blocked in tests"):
        cost.urllib.request.urlopen("https://example.invalid/", timeout=1)


def test_a_gauge_subprocess_cannot_fetch_either():
    for var in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        assert os.environ.get(var) == "http://127.0.0.1:9", var
