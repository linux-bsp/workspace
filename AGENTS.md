# Repository Guidelines

## Project Structure & Module Organization
This repository is a BSP workspace that aggregates the main source trees as Git submodules. Keep the repository root focused on workspace metadata, documentation, and submodule entries.

- `buildroot/` for the Buildroot source tree
- `bsp-base-external/` for board-specific Buildroot external configuration
- `linux/` for Linux kernel source trees, grouped by version such as `linux/linux-7.0/` and `linux/ti-linux-kernel-6.18.13/`
- `uboot/` for U-Boot source trees, grouped by version such as `uboot/uboot-2024.10/` and `uboot/ti-u-boot-2025.10/`
- `edk/` for peripheral management and the integrated device-manager module
- `edk/user/apps/{pmcd,fwctl,logctl,timectl}/` and `edk/user/lib/` for device management
- `docs/<board>/` for board-specific reference manuals, datasheets, schematics, and related documents

Do not mix generated build outputs into the repository root. Put new root-level documentation in `README.md`; put board-specific documents under `docs/<board>/` unless a tool requires a specific file at the root.

## Build, Test, and Development Commands
Use the workspace Buildroot configuration and keep generated files under `output/`:

- `make -C buildroot O="$PWD/output/am625" all` builds the configured AM625 image.
- `make -C buildroot O="$PWD/output/am625" host-edk` builds host management tools.
- `ctest --test-dir edk/.build/management-tests --output-on-failure -R management_logging` checks logging.
- `ctest --test-dir edk/.build/management-tests --output-on-failure -R management_firmware` checks firmware transactions.
- `git submodule update --init --recursive` initializes the source repositories.

For a fresh build, select `bsp-base-external` with `BR2_EXTERNAL` and apply `alientek_am62x_defconfig` first; preserve an existing build's toolchain configuration when rebuilding packages.

## Coding Style & Naming Conventions
Use 4-space indentation for new text-based source files unless the chosen language has a stronger community standard. Prefer ASCII-only content unless non-ASCII is required.

Naming guidance:

- Directories: lowercase, hyphenated when needed
- Files: descriptive and consistent with the language ecosystem
- Classes/types: `PascalCase`
- Functions/variables: `camelCase` or `snake_case`, matching the language

Add formatting or lint configuration with the first language/toolchain added to the repo.

## Testing Guidelines
Place tests under `tests/` and mirror the source layout where practical. Name tests after the unit under test, such as `tests/parser_test.*` or `tests/test_parser.*`, depending on the framework.

Every new feature or bug fix should include automated tests once a test framework exists.

## Commit & Pull Request Guidelines
Use the existing concise commit convention: `type: imperative summary` (for example, `docs: add contributor guide`).

Pull requests should include a short description, the reason for the change, and notes about validation performed. If the change affects user-visible behavior, include example output or screenshots where relevant.

### Staged development

Complete one plan stage at a time. Before committing, run its required checks and record the commands, environment and results. If a required check fails or its equipment is unavailable, keep the stage open and work on that stage until the check passes. Track hardware tests explicitly deferred by the plan under their assigned milestone.

After validation passes, commit and push all project changes for the stage, including new files, deletions, configuration, tests, documentation and validation records. Commit and push affected submodules first, then commit their exact gitlinks and any workspace changes and push the workspace branch. Verify that each commit is reachable from its intended remote branch and that all changes from the stage have been committed. Resolve any push failure and verify again. Begin the next stage only after these checks succeed. Report the stage results and commit IDs by repository.

## Firmware Release Workflow

For firmware changes, complete the applicable tests and AM625 image validation, then publish the new OTA release automatically. The user has authorized this workflow; a separate publication confirmation is unnecessary.

Commit the exact corresponding source changes only after the intended device reports `success` for that publication and running version following reboot and health confirmation. Download, installation, reboot, and boot-testing are not success. Preserve the release identity, device transaction, test results, and source snapshot for audit. If the release fails, rolls back, or is quarantined, retain the changes and investigate; do not commit it as a successful release or bypass quarantine.

Commit affected submodules before updating their workspace gitlinks. Push each affected repository to its configured remote after committing; push submodules before the workspace gitlink commit. Do not include generated firmware or unrelated concurrent edits. Hardware confirmation of a kernel/rootfs OTA does not validate an uninstalled bootloader.

Use `master` for workspace development and its active submodules. `edk/VERSION` is the shared EDK and firmware version source; Buildroot packages and firmware generation read it rather than duplicating a literal version. Keep it at `0.0.1` (firmware tag `v0.0.1`, packed version 1) unless the user explicitly requests a version change. Content changes produce a new full SHA256 identity; publication numbers remain distinct audit identifiers.

Reuse the configured Buildroot working output (normally `output/am625`) for ordinary source-only changes; do not rebuild the toolchain and unrelated packages for every stage. Refresh the affected package sources and build state with `edk-reconfigure` / `host-edk-reconfigure` or the applicable `edk-dirclean` / `host-edk-dirclean` when source moves, deletions, or stale objects require it, then run the complete configured image build and its required validation. Verify the exact selected source and installed artifacts; if configuration/toolchain changes or stale installed outputs cannot be safely reconciled, use an independent clean build.

Before a later build can overwrite working files, archive each actual candidate/release and its image digests, configuration, source snapshot, test records, publication and device transaction in a unique release/evidence directory. Never overwrite earlier release archives.

Use concise `[module] [INFO|WARN|ERROR] message` firmware logs; avoid separator banners and duplicate prefixes. Persist firmware identity and download metadata in the OTA server SQLite catalog; UI refresh must not rehash unchanged payloads. Keep one active publication and retain historical publication/audit records.
