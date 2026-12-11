# MaxCLI

A personal developer CLI for projects, SSH, Docker, cloud environments, and
machine setup. Modules can be enabled independently.

## Install and develop

Requires Python 3.10+ on macOS or Linux.

```sh
# Install the latest published GitHub release as max:
./bootstrap.sh
# Install this checkout alongside stable as max-dev:
./bootstrap.sh --dev "$PWD" --with-dev-tools
export PATH="$HOME/.local/bin:$PATH"

max --version
max-dev --version
```

`max-dev` loads source changes on its next invocation. It has a separate virtual
environment and `~/.config/maxcli-dev` configuration. `max` stays on the installed
GitHub release, even when invoked inside the checkout. Both commands support
the workflows below; use `max-dev` to try your local changes.

See [installation, updates, rollback, and migration](docs/INSTALLATION.md).

## Projects and tasks

```sh
max project add app ~/developer/app --tag personal --editor 'code --wait'
max project list --tag personal
max project open app
# In a project, create .maxcli.json and define argument-array tasks:
max project init
max run dev
max run --project app --dry-run test
```

See [project configuration and environments](docs/PROJECTS.md).

## Agent configuration

Point MaxCLI at a Git repository that provides `install.sh`, `install.py`, and
`sync.py` at its root. These commands run the scripts supplied by your repository,
so select a source you trust. Git and `python3` must be on your `PATH`.

```sh
max agent-config clone https://github.com/OWNER/REPO.git
max agent-config install --dry-run
max agent-config install
max agent-config update
max agent-config status
```

If you already have a checkout, select it with `max agent-config use ~/path/to/checkout`.
`clone` accepts an optional destination and defaults to `agent-config/` in the
active MaxCLI configuration directory. Keep the checkout at a stable path so
installed symlinks keep working.

`max agent-config install --keep-local` keeps conflicting provider files and
reports them without failing. `max agent-config sync` is an alias for `update`.
`max agent-config update --enable` enables the repository's scheduled sync on
macOS. The reference implementation fast-forwards a clean `main` from
`origin/main` and refreshes provider links. [Reference scripts](https://github.com/MaximilianLS98/agent-config)

## Environment diagnostics

```sh
max doctor
max doctor --json
max doctor --network  # optional GitHub/Coolify probes
```

See [diagnostic checks and exit codes](docs/DOCTOR.md).

## Development disk cleanup

```sh
max clean                               # Preview development cache sizes
max clean --all                         # Also identify larger data folders for manual review
max clean --category xcode --category gradle --apply
max clean --category npm --apply --yes   # Explicitly clear the npm package cache
```

Cleanup supports package caches, Gradle, CocoaPods, Xcode build output, simulator
caches, and test browsers. The default is a preview; removal requires `--apply`
and confirmation. Stop tools using the selected caches first. Downloads, builds,
or browser installation may be required afterward.

See [supported locations, estimates, and cleanup safety](docs/CLEANUP.md).

## Images and saved commands

```sh
max gm appstore --input screenshot.png --output appstore.png
max gm appstore                         # Pick an image from the current directory
max gm                                  # Choose a recipe, then its inputs
max gm commands run                     # Choose a saved command, then its variables
max gm commands list
max gm commands save 'Resize thumbnail' \
  --command 'magick "{input}" -resize "{size}" "{output}"' \
  --default 'size=256x256' --engine imagemagick
max gm commands run 'Resize thumbnail' --set input=photo.png --set output=thumb.png
max gm commands export image-recipes.json appstore-resize 'Resize thumbnail'
max gm commands import image-recipes.json --replace
```

The App Store preset forces **1284x2778** pixels and flattens onto white. Variables
can have prompts, defaults, and choices. Recipes live in the active channel's
settings and can be shared as JSON packs. Omitted image inputs offer files from
the current directory in interactive terminals. ImageMagick (`magick`) or GraphicsMagick
(`gm`) is required for image conversion; on macOS, install with
`brew install imagemagick`.

See [image recipes, variables, and command packs](docs/SAVED_COMMANDS.md).

## Configuration and modules

```sh
max config init
max modules list
max modules enable docker_manager gcp_manager
max modules disable gcp_manager
max modules list --json
```

Use the same commands with `max-dev` to configure development independently.
`MAXCLI_CONFIG_DIR` overrides the configuration location; otherwise XDG paths
are used. See [commands in scripts](docs/COMMAND_CONTRACT.md).

| Module | Commands |
| --- | --- |
| SSH | `ssh targets add/list/remove`, `ssh connect`, `ssh generate-keypair`, `ssh backup`, `ssh rsync` |
| Docker | `docker clean --minimal`, `docker clean --extensive` |
| Kubernetes | `kctx CONTEXT` |
| GCP | `gcp config list/create/switch` |
| Coolify | `coolify health/status`, `coolify services`, `coolify applications` |
| Setup | `setup minimal`, `setup dev-full`, `setup apps` |
| Configuration | `config init/backup/restore` |
| OpenClaw | `openclaw status`, `openclaw gateway status/start/stop/restart`, `openclaw logs` |
| Miscellaneous | `process-csv`; `backup-db` and `deploy-app` remain placeholders |

Use `max <command> --help` for exact arguments. SSH, setup, and configuration
modules are enabled by default.

## Development and checks

```sh
./bootstrap.sh --dev "$PWD" --with-dev-tools
~/.local/share/maxcli/development/bin/python -m pytest -o addopts= -q
```

Tests use temporary configuration. Real installation tests are opt-in because
they download a GitHub release and Python packages; see the installation guide.

See [configuration safety, encrypted backups, and previews](docs/CONFIGURATION_SAFETY.md).

Additional documentation: [extensions](docs/extending_maxcli.md),
[Coolify](docs/COOLIFY_README.md), [CSV processing](docs/CSV_PROCESSING_README.md).

## Contributing

Every PR must include a release-note entry. Agents must follow [AGENTS.md](AGENTS.md).
See the [entry format](release-notes/README.md) and [GitHub release guide](docs/RELEASING.md)
for authoring, validation, and automatic release assembly.
