import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.fixture
def agent_cli(tmp_path):
    def run(*args):
        return subprocess.run(
            [sys.executable, '-m', 'maxcli', '--non-interactive', 'agent-config', *map(str, args)],
            cwd=Path(__file__).resolve().parents[2],
            env=dict(os.environ, MAXCLI_CONFIG_DIR=str(tmp_path / 'config')),
            capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=15,
        )
    return run


@pytest.fixture
def agent_repo(tmp_path):
    repo = tmp_path / 'source repo'
    repo.mkdir()

    def git(*args):
        subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)

    git('init', '-b', 'main')
    (repo / 'install.sh').write_text('cd "$(dirname "$0")"\nexec python3 install.py "$@"\n')
    (repo / 'install.py').write_text(
        'from pathlib import Path\n'
        'import sys\n'
        'print("install", Path.cwd(), *sys.argv[1:])\n'
        'if "--dry-run" not in sys.argv:\n'
        '    Path("installed").write_text("yes")\n'
    )
    (repo / 'sync.py').write_text(
        'from pathlib import Path\n'
        'import sys\n'
        'print("sync", Path.cwd(), *sys.argv[1:])\n'
        'if Path("fail-sync").exists():\n'
        '    sys.exit(7)\n'
    )
    git('add', 'install.sh', 'install.py', 'sync.py')
    git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.test', '-c', 'commit.gpgsign=false',
        'commit', '-m', 'Add agent configuration scripts')
    return repo


def test_clone_install_and_sync_selected_repository(agent_cli, agent_repo, tmp_path):
    checkout = tmp_path / 'config' / 'agent-config'
    assert agent_cli('clone', agent_repo).returncode == 0
    assert checkout.is_dir()
    assert not (checkout / 'installed').exists()

    preview = agent_cli('install', '--dry-run', '--keep-local')
    assert preview.returncode == 0
    assert f'install {checkout.resolve()} --dry-run --keep-local' in preview.stdout
    assert not (checkout / 'installed').exists()

    assert agent_cli('install').returncode == 0
    assert (checkout / 'installed').read_text() == 'yes'
    assert '?? installed' in agent_cli('status').stdout

    update = agent_cli('update')
    assert update.returncode == 0
    assert update.stdout.strip() == f'sync {checkout.resolve()}'
    schedule = agent_cli('sync', '--enable')
    assert schedule.returncode == 0
    assert schedule.stdout.strip() == f'sync {checkout.resolve()} --enable'


def test_use_keeps_existing_checkout_and_propagates_script_failure(agent_cli, agent_repo):
    assert 'No agent configuration' in agent_cli('update').stderr
    assert agent_cli('use', agent_repo).returncode == 0
    assert agent_cli('use', agent_repo / 'missing').returncode != 0
    assert str(agent_repo.resolve()) in agent_cli('status').stdout

    (agent_repo / 'fail-sync').touch()
    assert agent_cli('update').returncode == 7
