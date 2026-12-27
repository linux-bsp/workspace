# AM625 workspace guidelines

## Where to work

This repository pins submodules and holds the [workspace guide](README.md) and
[AM625 board documentation](docs/am62x/README.md). Check `.gitmodules` and the
active Buildroot configuration for the selected sources. Work in the repository
that owns the change.

- `buildroot/` owns the build system. `bsp-base-external/` owns packaging,
  board interfaces, units, storage layout and recovery. Select a single
  `products/<name>/rootfs-overlay` after the common and board overlays.
  Keep deployment addresses, trust material and node settings with the
  product. EDK's `projects/` owns the HWID, protocol and command/telemetry tables.
- The AM625 defconfig selects `linux/linux-7.0/` and `uboot/u-boot-2026.04/`.
  Both R5 and A53 use the configured U-Boot tree.
- Follow [EDK guidelines](edk/AGENTS.md) for `edk/`. The management board runs
  the CCM services. The payload host runs `pmcd`. The BMC and PMC clients
  belong to EDK's `libserver`. Keep the independent `libbmc` SDK, reference
  projects and unrelated board manuals outside the product checkout.
  Workspace builds and tests must work without those repositories.
- Put board references in `docs/am62x/`, EDK contracts in `edk/docs/` and
  generated files in [separate output trees](README.md#本地输出与清理).
  Put each run's logs and evidence in a new `output/validation/<task>-XXXXXXXX/`.
  Preserve active builds, delivery evidence and local-only files. Archive old
  logs only after checking references, recording paths and verifying hashes.
  Keep the root Makefile small. Put workspace checks in `scripts/` and
  package or board behavior in the owning repository.

## Build and check

Run `make` at the workspace root for the available targets. Use `make init`
to fill missing submodules, then `make status` to review existing checkouts.
Use `OUT=<parent>` for isolated builds. Keep Buildroot's `O=` for a single
tree when calling `make -C buildroot` directly.

```sh
make check
make am625
```

Reuse the configured output for source changes. Refresh only affected packages,
then build and validate the configured image. For removed or moved files and stale
objects, run `edk-dirclean` or `host-edk-dirclean` before reconfiguration.
Use a clean separate output for a toolchain change or unresolved installation
conflicts. Check which source, effective configuration and installed files the
build used. See [EDK assembly](edk/docs/guides/project-assembly.md).

```sh
make edk host am625
```

`make host` refreshes the developer tools. `make test-workspace` checks
configuration isolation. `make test` includes the BSP integration suite.
Use `make check` with clean submodules and their intended pins staged
to verify source and output consistency. Use
`make -C edk test-logctl` and `make -C edk test-fwctl` for native module tests,
or `make -C edk test-project` to check project assembly. Follow the
[EDK test prerequisites](edk/README.md#test-and-consume-the-sdk).
Add regression coverage with the relevant feature or fix.

Run `make pmc` from the root to build the
[S5000C PMC package](bsp-base-external/README.md#phytium-s5000c-pmc-user-service)
under `output/pmc-phytium-s5000c`. Run its package
test using QEMU user mode or native AArch64. Keep deployment and service
activation separate from the build.

## Stages and source delivery

Work on `master` in the workspace and active project repositories. For staged
work, complete the agreed stages in order. Record the environment, commands,
results and any explicitly deferred checks. A failing required check or missing
required equipment keeps its stage open. Track deferred hardware acceptance
separately. Respect the active task's device and publication restrictions.

After validation, commit the stage's sources, tests, configuration, documentation
and required records. Use short `type: imperative summary` commits. Exclude build
outputs and unrelated edits. Push affected submodules first. Verify the commits
on their intended remote branches, then commit and push the exact gitlinks with
any workspace changes. Check the remote workspace pointers and remaining local
changes. Resolve failed pushes and report tests and repository commits before
continuing. For pull requests, describe the reason, visible impact and validation.

## Firmware and release evidence

Source delivery, GitHub Releases and device OTA publication are separate actions.
Run the firmware workflow only within the authorized release scope. Offline
builds and isolated package tests do not authorize deployment, publication,
tag changes or contact with devices.

- `edk/VERSION` is the common version source for the EDK, Buildroot packages and
  board firmware. Keep `0.0.1` unless explicitly asked to change it. Content
  identity uses the full SHA256. Publication numbers are separate audit IDs.
- Before another build overwrites an actual candidate, preserve its configuration,
  sources, image hashes, test records and any publication and device transaction
  in a unique evidence directory. Never overwrite earlier release evidence.
- For an authorized OTA release, validate the AM625 image before publication.
  Commit the release sources only after the intended device reports `success`
  for that publication and running version following reboot and health checks.
  Investigate failure, rollback or quarantine. Keep the changes and evidence.
  Never bypass quarantine or count a download, installation or boot test as
  success. A kernel/rootfs OTA cannot verify an uninstalled bootloader.
- Keep a single active publication, historical audit records and stable firmware
  identity and download metadata in the server SQLite catalog. Avoid rehashing
  unchanged payloads on UI refresh. Use concise `[module] [INFO|WARN|ERROR] message`
  logs without banners or duplicate prefixes.
