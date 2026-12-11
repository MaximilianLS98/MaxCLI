"""Run a user-selected agent configuration repository's installer and sync scripts."""

from pathlib import Path
import subprocess
import tempfile

from .paths import config_dir
from .runtime import CommandError
from .storage import read_object, write_object


REQUIRED_SCRIPTS = ('install.sh', 'install.py', 'sync.py')
SELECT_CHECKOUT = 'Run max agent-config clone REPOSITORY or max agent-config use PATH.'


def settings_path() -> Path:
    return config_dir() / 'agent-config.json'


def validate_checkout(path: Path) -> None:
    if not path.is_dir():
        raise CommandError(f'Agent configuration checkout is missing at {path}. {SELECT_CHECKOUT}')
    result = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=path, capture_output=True, text=True)
    if result.returncode or Path(result.stdout.rstrip('\n')).resolve() != path:
        raise CommandError(f'Expected the root of a Git checkout at {path}.')
    missing = [script for script in REQUIRED_SCRIPTS if not (path / script).is_file()]
    if missing:
        raise CommandError(f'Agent configuration repository is missing {", ".join(missing)}.')


def configured_checkout() -> Path | None:
    data = read_object(settings_path())
    if not data:
        return None
    path = data.get('checkout')
    if not isinstance(path, str) or not Path(path).is_absolute():
        raise CommandError(f'Invalid agent configuration checkout path. {SELECT_CHECKOUT}')
    return Path(path).resolve()


def require_checkout() -> Path:
    path = configured_checkout()
    if path is None:
        raise CommandError(f'No agent configuration checkout selected. {SELECT_CHECKOUT}')
    validate_checkout(path)
    return path


def select_checkout(path: Path) -> None:
    write_object(settings_path(), {'checkout': str(path)})
    print(f'Using agent configuration checkout at {path}.')


def clone_checkout(args) -> None:
    destination = Path(args.path).expanduser() if args.path else config_dir() / 'agent-config'
    if destination.exists() or destination.is_symlink():
        raise CommandError(f'{destination} already exists. Use max agent-config use PATH to select an existing checkout.')
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.agent-config-', dir=destination.parent) as stage:
        checkout = Path(stage) / 'checkout'
        subprocess.run(['git', 'clone', '--', args.repository, str(checkout)], check=True)
        validate_checkout(checkout)
        checkout.rename(destination)
    select_checkout(destination)


def use_checkout(args) -> None:
    path = Path(args.path).expanduser().resolve()
    validate_checkout(path)
    select_checkout(path)


def status(args) -> None:
    path = configured_checkout()
    if path is None:
        print(f'No agent configuration checkout selected. {SELECT_CHECKOUT}')
        return
    print(f'Agent configuration checkout at {path}.', flush=True)
    validate_checkout(path)
    subprocess.run(['git', 'status', '--short', '--branch'], cwd=path, check=True)


def install(args) -> None:
    command = ['sh', './install.sh']
    if args.dry_run:
        command.append('--dry-run')
    if args.keep_local:
        command.append('--keep-local')
    subprocess.run(command, cwd=require_checkout(), check=True)


def update(args) -> None:
    command = ['python3', './sync.py']
    if args.enable:
        command.append('--enable')
    subprocess.run(command, cwd=require_checkout(), check=True)


def register_commands(subparsers) -> None:
    group = subparsers.add_parser('agent-config', help='Install and sync agent rules and skills from your Git repository')
    commands = group.add_subparsers(dest='agent_config_command', required=True)

    clone = commands.add_parser('clone', help='Clone and select a compatible repository')
    clone.add_argument('repository', help='Git remote URL or local repository path')
    clone.add_argument('path', nargs='?', help='Checkout location (defaults to agent-config in the MaxCLI config directory)')
    clone.set_defaults(func=clone_checkout)

    use = commands.add_parser('use', help='Select an existing checkout')
    use.add_argument('path', help='Root of a compatible Git checkout')
    use.set_defaults(func=use_checkout)

    commands.add_parser('status', help='Show the selected checkout and its Git status').set_defaults(func=status)

    installer = commands.add_parser('install', help='Install or preview the rules and skills in the checkout')
    installer.add_argument('--dry-run', action='store_true', help='Preview the installer changes')
    installer.add_argument('--keep-local', action='store_true', help='Keep conflicting local files without failing')
    installer.set_defaults(func=install)

    sync = commands.add_parser('update', aliases=['sync'], help='Run the repository sync script')
    sync.add_argument('--enable', action='store_true', help='Enable scheduled sync on macOS')
    sync.set_defaults(func=update)
