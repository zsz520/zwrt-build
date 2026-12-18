# ZWRT F7005MV3 GitHub Actions 构建仓库

面向 **ZTE ZXHN F7005MV3（ZX279133）** 的轻量云端构建仓库，基于
[`fxfall/ZWRT`](https://github.com/fxfall/ZWRT) 的 `next` 分支和
[教程 Issue #269](https://github.com/fxfall/ZWRT/issues/269)。

固件只在 GitHub Actions 的 Ubuntu 24.04 云端环境编译，本机不需要安装
OpenWrt 工具链，也不需要启动 Docker。

## 当前配置

- 机型：ZTE ZXHN F7005MV3
- 配置文件：`configs/my.config`
- 当前单机型目标：`CONFIG_TARGET_zte_zx279133_DEVICE_zte_f7005mv3=y`
- 已启用插件：
  - `luci-app-zte-sqm`
  - `luci-app-fwupdate` / `fwupdate`
  - `luci-app-zte-iptv`（自动带入 `zte-iptv-omcproxy`、`zte-iptv-msd`）
  - `luci-app-prism`
  - `luci-app-flowproxy`
  - `dae`
  - `mcfast`
  - `luci-app-lxc`
  - `luci-theme-aerowrt`
- `dae` 所需内核 BTF/BPF events、宿主 LLVM eBPF 工具链已同步启用
- `luci-app-lxc` 所需内核与网络选项已同步启用
- `tar` 关闭 `TAR_XZ`（上游依赖旧包名 `xz`，当前源已改名为 `xz-utils`），
  以保证 `tar → lxc-create → luci-app-lxc` 依赖链完整
- 默认启用 `ccache` 与 `dl` 缓存
- 默认不打包全部 `kmod`，需要时在手动触发时勾选 `all_kmods`

`configs/my.config` 已预留多机型注释写法；以后确实需要同编多台设备时，
再切换到 `CONFIG_TARGET_MULTI_PROFILE=y` + `CONFIG_TARGET_PER_DEVICE_ROOTFS=y`
并追加目标设备即可。

## 自动同步策略

- 每天 **北京时间 03:37** 主调度、**北京时间 05:17** 兜底调度。
- 调度先检查 `fxfall/ZWRT@next` 最新 commit；若已存在带固件镜像资产
  （`squashfs-sysupgrade.bin` 或 `initramfs.itb`）的同 commit Release，则直接跳过。
- 上游有新 commit 才自动编译发布。
- 两次调度使用同一个并发队列；若主调度仍在编译，兜底任务会排队，待其
  完成后再检查一次，避免重复构建。
- 手动 `workflow_dispatch` 始终编译，不受“无更新跳过”限制。

## 触发构建

1. 打开仓库的 **Actions → Build ZWRT Firmware**。
2. 点击 **Run workflow**，选择 `main` 分支。
3. 保持默认参数后再次点击 **Run workflow**：
   - `config_file`: `configs/my.config`
   - `enable_ccache`: `true`
   - `all_kmods`: `false`
4. 首次编译通常需要约 45–90 分钟；后续复用缓存会明显加快。
5. 完成后在仓库 **Releases** 页面下载：
   - `*zte_f7005mv3-*-squashfs-sysupgrade.bin`：F7005MV3 正式固件
   - `*zte_f7005mv3-*-initramfs.itb`：F7005MV3 内存引导 / 救砖镜像
   - `sha256sums` 与 `.manifest`：校验和与软件包清单

## 在线升级（OTA）

固件内置 `luci-app-fwupdate`。首次刷入带该插件的正式固件后，在 LuCI 的
“系统 → 固件更新”里把 GitHub 仓库设为：

```text
zsz520/zwrt-build
```

工作流会拉取 ZWRT 的完整提交历史（文件内容仍按需获取），使
`scripts/getver.sh` 生成形如 `r38848-f6722e73eb` 的修订号；Release 中还会
生成 `zwrt-f7005mv3-r38848-f6722e73eb.bin` 别名资产，匹配 `fwupdate` 的
文件名规则。

## 添加插件

在 `configs/my.config` 中取消对应行注释，提交并推送，然后重新运行
Actions。例如启用 UPnP 和 WoL：

```ini
CONFIG_PACKAGE_luci-app-upnp=y
CONFIG_PACKAGE_luci-app-wol=y
```

第三方插件加到
`.github/workflows/build-zwrt.yml` 的 `Add custom feeds / plugins` 步骤，
并在配置文件中加入对应 `CONFIG_PACKAGE_<包名>=y`。

## 构建稳定性说明

- `Apply .config` 会校验用户配置里所有 `=y` 选项在 `make defconfig` 后仍
  存在，避免依赖不满足的插件被静默丢弃。
- `ccache` 缓存拆分为 restore/save 两步，即使编译失败也会尽量保存已编译
  对象，修复后可以快速续跑。
- `Download sources` 只清理 `dl/` 顶层小于 1KB 的无效文件，并在下载前
  清空 `dl/go-mod-cache`，避免误删 Go 模块缓存中大量小于 1KB 的源码文件
  导致 `dae` 编译失败。

## 刷机提醒

- 建议沿用 [`zsz520/zte133-flash`](https://github.com/zsz520/zte133-flash)
  中的 bootweb 或 `sysupgrade` 流程。
- `initramfs.itb` 用于 TFTP 内存引导 / 救砖，不作为持久化固件写入闪存。
- 本项目只负责云端编译与发布，不会连接或刷写设备；刷机前请先备份并确认
  U-Boot、分区布局与现有系统一致。
