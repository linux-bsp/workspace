# BSP workspace

嵌入式 Linux BSP 开发工作区，通过 Git 子模块固定一组可配套构建的源码版本。当前主线板卡为 ALIENTEK AM625。

## 组成

| 目录 | 职责 |
| --- | --- |
| `buildroot/` | 构建系统 |
| `bsp-base-external/` | 板卡配置、Buildroot 包、启动脚本、镜像布局 |
| `bsp-base-external/products/` | 各产品的网络、恢复网络、服务端点、证书和节点部署配置 |
| `linux/linux-7.0/` | Linux 内核及板级驱动 |
| `uboot/u-boot-2026.04/` | R5/A53 SPL 和 U-Boot |
| `edk/` | PDM/PDI 外设管理及业务服务 |
| `edk/user/domain/` | 遥测共享类型与 IPC、固件身份及归档规则；通用 BSL 与运行时应用分别维护 |
| `edk/user/apps/` | 遥控遥测、PMC 管理 Web、OTA、设备日志及授时 |
| `docs/am62x/` | AM625 硬件资料、操作说明与验收记录 |
| `output/` | 本地构建、测试与发布产物，Git 忽略 |

EDK 子仓提供设备工具、PMC 主机服务和共享协议。载荷服务器的 BMC 和 PMC 客户端统一由 `libserver` 提供。
当前模块与构建基线见 [EDK 架构](edk/docs/architecture.md)、[软件架构框图](edk/docs/软件架构设计.drawio) 和 [模块契约与维护入口](edk/docs/guides/module-contracts.md)。
新维护者从 [EDK 首次开发](edk/README.md#第一次开发) 开始。产品适配、板号选择和 SDK 交付见[项目装配指南](edk/docs/guides/project-assembly.md)。

修改部署地址或替换节点时，从[飞腾产品目录](bsp-base-external/products/phytium-s5000c/)开始。
板级接口、存储、服务和升级兼容范围见 [AM625 板级说明](bsp-base-external/board/ti/am625/README.md)。
星务协议、HWID 对应关系与遥控遥测表由 [EDK 项目](edk/projects/)维护。产品 overlay 只安装部署参数，
同一镜像内仍由实际 HWID 唯一选择已编入的 EDK 项目。

### 独立 SDK 和参考资料

`.gitmodules` 固定五个产品子仓。AM625 的 BMC 客户端随 `libserver` 交付。
独立 BMC SDK 可在工作区同级用 `git clone git@github.com:wanguo99/libbmc.git` 单独获取，
按该仓库的 CMake 说明构建。交叉编译时，使用方需在目标 sysroot 中提供所选后端的依赖，
例如 Redfish 需要 libcurl 和 cJSON，IPMI 需要 FreeIPMI。

`zd_interface`、电源控制参考工程和其他板卡手册可集中放在工作区外的 `references/`。
需要查阅迁移前的 SDK 指针、i.MX6ULL 示例或 H200 手册时，使用
`git ls-tree 4ba86736 libbmc docs/guide docs/debug-issues docs/imx6ull docs/h200` 查询原始版本。

## 拉取与构建

```sh
git clone --recurse-submodules git@github.com:linux-bsp/workspace.git am62x
cd am62x
make check
make am625
```

在工作区根目录运行 `make` 查看帮助。需要 Git、GNU Make、Python 3 和 Buildroot 的主机依赖。
首次构建使用内部工具链，无需预装 SDK。用 `BR2_DL_DIR="$HOME/workspaces/dl"` 共享下载缓存。
镜像生成在 `output/am625/images/`。

| 操作 | 工作区命令 |
| --- | --- |
| 初始化缺失的子仓，保留已有检出 | `make init` |
| 查看本地改动和子仓状态 | `make status` |
| 仅配置一个输出目录 | `make config-am625`、`make config-pmc` 或 `make config-sdk` |
| 增量构建管理板镜像 | `make am625` |
| 修改 EDK 后刷新管理板包、开发机工具并重建镜像 | `make edk host am625` |
| 构建飞腾载荷端用户服务安装包 | `make pmc` |
| 打包 AM62x 交叉工具链 | `make sdk` |
| 验证配置隔离，或连同 BSP 集成测试一起运行 | `make test-workspace` 或 `make test` |

已有输出会复用 `.config`，遇到用途不符的目录会停止。另建输出可用
`make OUT=output/validation/my-build am625`，`OUT` 指定三个输出的父目录。
单独切换工具链、源码或增删文件后的包清理，使用 [Buildroot 原生命令](bsp-base-external/README.md)
和单个输出目录 `O=`。SDK 解压后先运行 `relocate-sdk.sh`，工具链可独立放在 `~/workspaces/toolchain/`。
将 `make sdk` 生成的工具链用作另一个 Buildroot 工程的外部工具链时，选择 GCC 15、Linux 7.0
头文件、glibc 和 C++，使用前缀 `aarch64-buildroot-linux-gnu`，关闭 `BR2_TOOLCHAIN_EXTERNAL_INET_RPC`。

`make check` 在本地核对 `.gitmodules`、Git 索引中的子仓提交、子仓工作树和默认配置引用。
没有输出时只检查源码。已有输出时还核对用途、Buildroot 实际选择的源码、产品目录及已有的
EDK 构建记录和板级镜像清单。该命令在临时目录查询 Buildroot，不重配现有输出。
有意改动子仓时，可直接构建和测试，提交子仓并在主仓暂存对应指针后再做一致性检查。

## 本地输出与清理

`output/` 由 Git 忽略。每种构建使用独立目录，避免复用另一种配置的工具链或安装树。

| 目录 | 内容与保留方式 |
| --- | --- |
| `output/am625/` | 管理板镜像和开发机工具，保留 `.config`、`host/` 和增量构建状态 |
| `output/pmc-phytium-s5000c/` | 载荷端程序及安装包 |
| `output/am62x-sdk/` | AM62x 交叉工具链 SDK 的独立构建 |
| `output/validation/<任务>-<唯一后缀>/` | 一次验证的环境、命令、日志、测试输出及校验值 |
| `output/deliverables/` | 需单独留存的交付件，按交付批次隔离 |

用 `mktemp -d` 创建每次验证的目录，避免零散日志写到 `output/` 顶层。清理前核对引用和在用状态。
旧构建可能记录绝对路径，保留在原位。确认无引用的旧日志可按批次移入 `output/validation/history/`，
保留原路径清单与 SHA256。发布证据、设备记录、本地独有文件和未提交资料单独保留。
覆盖候选镜像前先保存其配置、源码版本、镜像校验值和相关验证记录。不要整目录清空 `output/`。

## 开发机与载荷服务器

| 运行位置 | 构建配置与目标 | 产物 |
| --- | --- | --- |
| AM625 管理板 | `alientek_am62x_defconfig` 的 `edk` | `output/am625/target/` 中的 CCM 程序，随镜像交付 |
| 开发机 | AM625 输出中的 `host-edk` | `output/am625/host/bin/pmcd`，用于本地联调 |
| 飞腾 S5000C | `phytium_s5000c_defconfig` 的 `edk` | `output/pmc-phytium-s5000c/images/pmcd-phytium-s5000c-aarch64.tar.gz` |

飞腾 PMC 独立构建，沿用现有服务器 Linux 和用户服务。首次配置、离线验包、安装与回退见
[BSP 交付说明](bsp-base-external/README.md#phytium-s5000c-pmc-user-service)。
本地联调使用开发机程序。

```sh
make host
mkdir -p output/validation
feed=$(mktemp -d "$PWD/output/validation/pmcd-local.XXXXXXXX")
output/am625/host/bin/pmcd --root "$feed" --bind 127.0.0.1 --port 8090 --ntp-port 8123
```

## 设备管理与日志

使用 [pmcd 管理服务](edk/user/apps/pmcd/README.md) 管理固件上传、发布、设备升级结果及审计。OTA/SOL 位于侧栏；SOL 支持只读网络日志查看和回放，当前调试环境免凭据自动连接，配置见 [SOL 指南](edk/user/apps/pmcd/README.md#启动日志与异常证据)。端口 8090 避开本机 GitLab 的 8080。

OTA 自动按固件包声明的全部 HWID 发布，页面产品信息从 HWID 解析。身份字段与配置见 [HWID 说明](edk/user/apps/fwctl/README.md#hwid)，操作与验证见 [固件 HWID 自动发布](docs/am62x/firmware-hwid-publication.md)。

跨 U-Boot/Linux 的命令、槽位含义、手动维护及恢复边界见 [固件升级操作指南](docs/am62x/firmware-upgrade-guide.md)；逐阶段实机结果见 [优化验收记录](docs/am62x/firmware-upgrade-optimization-validation.md)。

设备串口执行 `logctl status`、`logctl boots`、`logctl show --boot previous` 查看日志。持久化要求已有可写的 `/data` 文件系统；没有时退回 RAM 并告警。系统不会自动格式化分区，也不依赖 SSH。SPL/U-Boot 日志接力需要安装对应新引导程序，kernel/rootfs OTA 不会自动完成这一步。

AM625 的操作、服务、可靠性边界与验证资料统一见 [板卡文档索引](docs/am62x/README.md)。

## 子模块与版本管理

```sh
make init
make status
make check
```

默认使用本仓库记录的准确提交。当前开发统一使用 `master`，EDK、Linux 原 OTA 开发线已经合入主分支。`.gitmodules` 中的 `branch = master` 只影响显式执行 `git submodule update --remote`；普通子模块初始化仍检出固定提交，可能显示 detached HEAD。

EDK 和设备固件共用 [edk/VERSION](edk/VERSION)，当前为 `0.0.1`。Buildroot 的 target/host EDK 包和板级 `firmware.json` 都读取此文件；同版本的不同内容通过 SHA256 hash ID 区分。

离线验证通过后，先提交并推送子仓库，核对远端提交后再提交和推送工作区指针。记录验证环境、命令、结果及未验项。版本仅在明确要求时调整。

源码交付、GitHub Release 和设备 OTA 分别授权。仅在获准执行 OTA 的交付流程中，等待目标设备重启、通过健康检查并上报对应版本成功后，再提交该次发布对应的源码。验证记录见 [AM625 发布记录](bsp-base-external/board/ti/am625/releases/README.md)。
