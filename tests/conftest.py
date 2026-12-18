import os
import subprocess
import sys
import textwrap

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="session")
def mpl_config_dir(tmp_path_factory):
    """One matplotlib config directory per session, so its font cache is built once."""
    return tmp_path_factory.mktemp("mplconfig")


@pytest.fixture
def run_isolated(tmp_path, mpl_config_dir):
    """Run Python code in a fresh interpreter whose HOME is a temporary directory.

    cmtutils reads ``~/.cmt_user.cfg`` at import, so a fresh process with its
    own HOME keeps the developer's configuration and data out of the tests.
    """
    home = tmp_path / "home"
    home.mkdir()

    def run(code, user_cfg=None):
        if user_cfg is not None:
            (home / ".cmt_user.cfg").write_text(textwrap.dedent(user_cfg))
        env = dict(os.environ, HOME=str(home), MPLBACKEND="Agg",
                   MPLCONFIGDIR=str(mpl_config_dir), PYTHONPATH=REPO_ROOT)
        result = subprocess.run(
            [sys.executable, "-c", textwrap.dedent(code)],
            env=env, capture_output=True, text=True, cwd=str(tmp_path),
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    run.home = home
    return run
