# Buildroot owns the build graph. Keep its three output trees independent.
.DEFAULT_GOAL := help
.NOTPARALLEL:

OUT ?= output
ifeq ($(origin O),command line)
$(error Use OUT=<parent> here. O=<single build> belongs to make -C buildroot)
endif
br_args := -C buildroot BR2_EXTERNAL="$(CURDIR)/bsp-base-external"
am625 := $(abspath $(OUT)/am625)
pmc := $(abspath $(OUT)/pmc-phytium-s5000c)
sdk := $(abspath $(OUT)/am62x-sdk)
am625_seed := alientek_am62x_defconfig
pmc_seed := phytium_s5000c_defconfig
sdk_seed := am62x_sdk_defconfig
profiles := am625 pmc sdk

.PHONY: help init status check am625 edk host pmc sdk test test-workspace $(addprefix config-,$(profiles))
help:
	@echo 'init         Initialize missing submodules at the recorded commits'
	@echo 'status       Show local changes and submodule versions'
	@echo 'check        Check pinned sources and any configured output trees'
	@echo 'config-{am625,pmc,sdk}  Configure a new output or verify its role'
	@echo 'am625        Build the AM625 image'
	@echo 'edk / host   Refresh the CCM package / developer tools'
	@echo 'pmc          Refresh and package pmcd for Phytium S5000C'
	@echo 'sdk          Build a standalone AM62x toolchain archive'
	@echo 'test-workspace  Test configuration isolation in temporary outputs'
	@echo 'test         Run the workspace and BSP integration tests'
	@echo 'Output parent: $(abspath $(OUT)) (override with OUT=<directory>)'

init:
	@python3 scripts/workspace.py init

status:
	@git status --short --branch --ignore-submodules=none
	@git submodule status

profile = "$($(1))" "$($(1)_seed)"
check:
	@python3 scripts/workspace.py check $(foreach p,$(profiles),$(call profile,$(p)))

# Never apply a defconfig over an existing configuration.
$(addprefix config-,$(profiles)): config-%:
	@python3 scripts/workspace.py guard $(call profile,$*)
	@if test ! -f "$($*)/.config"; then \
		$(MAKE) $(br_args) O="$($*)" $($*_seed); \
	fi

am625: config-am625
	$(MAKE) $(br_args) O="$(am625)" all

edk: config-am625
	$(MAKE) $(br_args) O="$(am625)" edk-reconfigure

host: config-am625
	$(MAKE) $(br_args) O="$(am625)" host-edk-reconfigure

pmc: config-pmc
	$(MAKE) $(br_args) O="$(pmc)" edk-reconfigure
	$(MAKE) $(br_args) O="$(pmc)" all

sdk: config-sdk
	$(MAKE) $(br_args) O="$(sdk)" sdk

test-workspace:
	@python3 -B scripts/test-workspace.py

test: test-workspace config-am625
	$(MAKE) $(br_args) O="$(am625)" edk-bsp-tests
