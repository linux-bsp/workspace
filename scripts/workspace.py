"""Check the workspace without changing an existing checkout or output."""

import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


ROOT = Path.cwd()
BSP = ROOT / "bsp-base-external"
EDK = ROOT / "edk"


def require(condition, message):
    if not condition:
        raise SystemExit(f"workspace: {message}")


def run(*args, cwd=ROOT):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def gitlinks():
    pins = {}
    for entry in run("git", "ls-files", "--stage").splitlines():
        if entry.startswith("160000 "):
            fields, name = entry.split("\t", 1)
            pins[name] = fields.split()[1]
    entries = run("git", "config", "-f", ".gitmodules", "--get-regexp", r"^submodule\..*\.path$")
    declared = {row.split(maxsplit=1)[1] for row in entries.splitlines()}
    require(declared == pins.keys(), ".gitmodules and staged submodule paths disagree")
    return pins


def init_missing():
    for name in gitlinks():
        path = ROOT / name
        if not (path / ".git").exists():
            require(not path.exists() or not any(path.iterdir()), f"{name} is not empty")
            subprocess.run(["git", "submodule", "update", "--init", "--", name], check=True)


def check_pins():
    pins = gitlinks()
    for name, revision in pins.items():
        path = ROOT / name
        require((path / ".git").exists(), f"{name} missing, run make init")
        require(run("git", "rev-parse", "HEAD", cwd=path) == revision, f"{name} differs from pin")
        require(not run("git", "status", "--porcelain", cwd=path), f"{name} has local changes")
        print(f"{name} {revision[:12]}")
    return pins


def settings(path):
    config = {}
    for line in path.read_text().splitlines():
        if line.startswith("BR2_") and "=" in line:
            key, value = line.split("=", 1)
            config[key] = value.strip('"')
    if config.get("BR2_PACKAGE_EDK") == "y":
        preset = EDK / "configs" / config["BR2_PACKAGE_EDK_DEFCONFIG"]
        require(preset.is_file(), f"{path} selects missing {preset}")
    return config


def check_config(out, seed):
    expected = settings(BSP / "configs" / seed)
    config = out / ".config"
    if not config.is_file():
        require(not out.exists() or not any(out.iterdir()), f"{out} is nonempty with no .config")
        print(f"{out.name} unconfigured ({seed})")
        return None

    # Match the role, not the defconfig filename or a particular toolchain.
    actual = settings(config)
    require(actual.get("BR2_HAVE_DOT_CONFIG") == "y", f"{config} is not a Buildroot configuration")
    require(actual.get("BR2_EXTERNAL_LINUX_BSP_PATH") == str(BSP), f"{out} uses another BSP")
    for key in ("aarch64", "ARM64_PAGE_SIZE_64K", "LINUX_KERNEL", "TARGET_UBOOT",
                "PACKAGE_EDK", "PACKAGE_EDK_PMCD",
                "PACKAGE_EDK_FWCTL_PLATFORM_AM625", "PACKAGE_HOST_EDK", "PACKAGE_HOST_EDK_PMCD",
                "PACKAGE_HOST_ENVIRONMENT_SETUP", "ROOTFS_POST_IMAGE_SCRIPT"):
        key = "BR2_" + key
        require(actual.get(key, "") == expected.get(key, ""), f"{out}: {key} differs from {seed}")
    print(f"{out.name} configuration OK")
    return actual


def selected_sources(out):
    # Even printvars regenerates .br2-external.*. Keep it out of the real build.
    names = ("EDK_SELECTED_SOURCE HOST_EDK_SELECTED_SOURCE EDK_BASENAME HOST_EDK_BASENAME "
             "LINUX_OVERRIDE_SRCDIR UBOOT_OVERRIDE_SRCDIR TI_K3_R5_LOADER_OVERRIDE_SRCDIR "
             "BSP_PRODUCT_OVERLAY")
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copyfile(out / ".config", Path(tmp) / ".config")
        if (out / "local.mk").is_file():
            shutil.copyfile(out / "local.mk", Path(tmp) / "local.mk")
        text = run("make", "-s", "--no-print-directory", "-C", "buildroot", f"O={tmp}",
                   f"BR2_EXTERNAL={BSP}", "printvars", f"VARS={names}")
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_edk(out, config, selected, revision):
    version = (EDK / "VERSION").read_text().strip()
    for role in ("EDK", "HOST_EDK"):
        if config.get("BR2_PACKAGE_" + role) != "y":
            continue
        source = selected[role + "_SELECTED_SOURCE"]
        require(Path(source).resolve() == EDK, f"{out}: {role} selects {source}")
        package = out / "build" / selected[role + "_BASENAME"]
        build = package / "buildroot-build"
        info = build / "build-info.json"
        if not info.exists() and not (package / ".stamp_built").exists():
            continue
        data = json.loads(info.read_text())
        arch = platform.machine() if role == "HOST_EDK" else config["BR2_ARCH"]
        require(data["arch"] == arch and data["version"] == version and
                data["source"]["revision"] == revision and not data["source"]["dirty"],
                f"{info} differs from the selected EDK, refresh {role}")
        require(data["configuration"] == checksum(build / ".config"), f"{info} configuration mismatch")


def check_board(out, config, selected, pins):
    overlays = selected["BSP_PRODUCT_OVERLAY"].split()
    require(len(overlays) == 1 and Path(overlays[0]).is_dir(), f"{out} needs one product overlay")
    roles = {"buildroot": "buildroot", "bsp-base-external": "bsp-base-external",
             "edk": "edk", "host-edk": "edk"}
    for role, option in (("LINUX", "LINUX_KERNEL"), ("UBOOT", "TARGET_UBOOT"),
                         ("TI_K3_R5_LOADER", "TARGET_TI_K3_R5_LOADER")):
        url = config[f"BR2_{option}_CUSTOM_REPO_URL"]
        name = str(Path(selected[role + "_OVERRIDE_SRCDIR"]).resolve().relative_to(ROOT))
        require(url == "file://$(TOPDIR)/../" + name and name in pins,
                f"{role} URL and pinned source disagree")
        roles[role.lower().replace("_", "-")] = name
    require(roles["uboot"] == roles["ti-k3-r5-loader"], f"{out}: R5 and A53 U-Boot differ")
    manifest = out / "images/release/build-manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text())
        for role, name in roles.items():
            require(data["source_roles"][role] == name, f"{manifest}: wrong source for {role}")
            source = data["sources"][name]
            require(pins[name] == source["revision"] and not source["dirty"],
                    f"{manifest}: stale {name} revision")
        require(data["configuration_sha256"]["buildroot"] == checksum(out / ".config"),
                f"{manifest}: stale configuration")


def main(action, *profiles):
    if action == "init":
        init_missing()
        return
    require(action in ("guard", "check") and len(profiles) % 2 == 0, "invalid profile arguments")
    pins = check_pins() if action == "check" else None
    for directory, seed in zip(profiles[::2], profiles[1::2]):
        out = Path(directory)
        config = check_config(out, seed)
        if pins and config and config.get("BR2_PACKAGE_EDK") == "y":
            selected = selected_sources(out)
            check_edk(out, config, selected, pins["edk"])
            if config.get("BR2_LINUX_KERNEL") == "y":
                check_board(out, config, selected, pins)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"workspace: {error}")
