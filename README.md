# ZWRT 多机型 GitHub Actions 构建仓库

当前支持 **ZTE ZXHN F7005MV3 / F7615MV3（ZX279133）**，并可继续追加机型的轻量云端构建仓库，基于
[`fxfall/ZWRT`](https://github.com/fxfall/ZWRT) 的 `next` 分支和
[教程 Issue #269](https://github.com/fxfall/ZWRT/issues/269)。

固件只在 GitHub Actions 的 Ubuntu 24.04 云端环境编译，本机不需要安装
OpenWrt 工具链，也不需要启动 Docker。

## 当前配置

- 机型：ZTE ZXHN F7005MV3、ZTE ZXHN F7615MV3
- 共用配置：`configs/my.config`
- 多机型模式：`CONFIG_TARGET_MULTI_PROFILE=y`、`CONFIG_TARGET_PER_DEVICE_ROOTFS=y`
- 目标设备：
  - `CONFIG_TARGET_DEVICE_zte_zx279133_DEVICE_zte_f7005mv3=y`
  - `CONFIG_TARGET_DEVICE_zte_zx279133_DEVICE_zte_f7615mv3=y`
- 每台机型使用独立 rootfs，避免 F7615MV3 的 Wi-Fi 包混入 F7005MV3
- 已启用插件：`luci-app-zte-sqm`、`luci-app-fwupdate/fwupdate`、
  `luci-app-zte-iptv`（含 `zte-iptv-omcproxy`、`zte-iptv-msd`）、
  `luci-app-prism`、`luci-app-flowproxy`、`dae`、`mcfast`、
  `luci-app-lxc`、`luci-theme-aerowrt`
- `dae` 所需内核 BTF/BPF events、`luci-app-lxc` 所需内核与网络选项已同步启用
- 内核关闭 `DEBUG_INFO_REDUCED` 并生成 BTF，确保 `dae` 的
  `kmod-xdp-sockets-diag` 等依赖不会被 `make defconfig` 丢弃
- `CONFIG_DEVEL=y` 下通过 `CONFIG_BPF_TOOLCHAIN_HOST=y` 使用 CI 自带
  `clang/llvm` 编译 eBPF 程序，避免被 `make defconfig` 丢弃
- 默认启用 `ccache` 与 `dl` 缓存
- 默认不打包全部 `kmod`，需要时在手动触发时勾选 `all_kmods`

后续增加机型时，在 `configs/my.config` 追加对应的
`CONFIG_TARGET_DEVICE_zte_zx279133_DEVICE_<设备ID>=y` 即可，工作流会按
所选机型生成各自独立 rootfs 并自动收集全部产物。

## 自动同步策略

- 每天 **北京时间 03:37** 主调度、**北京时间 05:17** 兜底调度。
- 调度先检查 `fxfall/ZWRT@next` 最新 commit；若已存在带固件镜像资产
  （`squashfs-sysupgrade.bin` 或 `initramfs.itb`）的同 commit Release，则直接跳过。
- 上游有新 commit 才自动编译发布。
- 两次调度使用同一个并发队列；若主调度仍在编译，兜底任务会排队，待其
  完成后再检查一次，避免重复构建。
- 手动 `workflow_dispatch` 始终编译，不受“无更新跳过”限制。
- 缓存拆分为 restore/save 两步，即使编译失败也会尽量保存已编译对象，
  方便修复后快速续跑。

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
   - `*zte_f7615mv3-*-initramfs.itb`：F7615MV3 内存引导镜像
   - `sha256sums` 与 `.manifest`：校验和与软件包清单

> F7615MV3 在当前上游 `next` 仍属于首阶段测试机型：镜像定义中
> `IMAGES :=`、`ARTIFACTS :=`，因此只产出 `initramfs.itb`，不会产出
> 持久化 `squashfs-sysupgrade.bin`。上游后续开放正式镜像后，当前工作流会
> 自动一并收集发布。

## 在线升级（OTA）

固件内置 `luci-app-fwupdate`。首次在 F7005MV3 刷入带该插件的正式固件后，在 LuCI 的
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

## 已内置的兼容补丁

`scripts/patch_mac80211.py` 会在编译前给 `package/kernel/mac80211/Makefile`
注入一个幂等钩子：给 `net/mac80211/trace.h` 补上 `linux/string.h`，并把
Linux 7.3 已移除的内核态 `strncpy` 替换为等价的 `strscpy`，修复 F7615MV3
等 Wi-Fi 机型的编译错误；若上游后续已自行修复，重复替换也不会破坏源码。

`Download sources` 步骤只清理 `dl/` 顶层小于 1KB 的无效文件，并在下载前
清空 `dl/go-mod-cache`，避免误删 Go 模块缓存中大量小于 1KB 的源码文件
导致 `dae` 编译失败。

## 刷机提醒

- F7005MV3 建议沿用 [`zsz520/zte133-flash`](https://github.com/zsz520/zte133-flash)
  中的 bootweb 或 `sysupgrade` 流程。
- `F7615MV3` 当前只有 `initramfs.itb`，只能用于内存引导，不应作为持久化
  固件写入闪存；且该机型在上游仍标注“测试 / 未实机验证”。
- 任一机型的 `initramfs.itb` 都用于 TFTP 内存引导 / 救砖，不作为持久化固件写入闪存。
- 本项目只负责云端编译与发布，不会连接或刷写设备；刷机前请先备份并确认
  U-Boot、分区布局与现有系统一致。
