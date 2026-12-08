# SL-3000 eMMC 专用 OpenWrt 固件

**本仓库仅服务于 SL-3000 eMMC，维护该型号的固件适配、构建、验证与安全更新监控。** 不提供其他路由器、SL-3000 非 eMMC 版本或其他硬件修订版的适配承诺，不是通用固件下载或多设备在线定制项目。

本项目最初从 [kiddin9/Kwrt](https://github.com/kiddin9/Kwrt) 派生，但**独立跟踪官方 `openwrt/openwrt` 的 `openwrt-25.12` 维护基线，不再同步 `kiddin9/Kwrt` 上游分支**（GitHub 页面上的 `behind kiddin9/Kwrt:25.12` 提示可直接忽略）。仓库中保留的其他设备目录、脚本和资源仅作上游历史留存，**不代表本仓库维护或支持这些设备**。

## 支持范围

- 设备标识为 `sl,3000-emmc`，MT7981 + MT7531，1 GiB RAM，使用 eMMC 启动。
- 刷入前必须核对[设备说明](devices/sl3000_emmc/README.md)中的 eMMC GPT 分区布局以及 32 MiB SPI-NOR（`spi2`）`Factory` 校准区布局，不能只凭外壳型号或“eMMC 版”字样判断兼容。
- 系统升级仅定位并更新 `kernel`、`rootfs` 分区，不格式化 `storage`，不提供或写入 BL2、FIP、GPT、U-Boot，也不要求重刷分区表。

## 固件内容

- 独立构建固定源码版本的 **OpenWrt 25.12.6 / Linux 6.12.121**（锁文件见 [`sources.lock.json`](devices/sl3000_emmc/sources.lock.json)），不调用上游 Kwrt 通用定制脚本，不关闭内核 ABI 校验。
- **无线与射频**：正式构建默认采用开源主线 `mac80211/mt76` + 本机只读 SPI-NOR `Factory` NVMEM 校准直读（`factory-nvmem`）+ 同射频 AP+STA 断线客户端自愈补丁；不内置任何单机的私人 EEPROM，仅保留配套公开通用 EEPROM 作为异常兜底；`board.json` 固化国家码 `CN`，全新首启默认 2.4 GHz `SL3000-Setup`、5 GHz `SL3000-Setup-5G`（信道 `149`、`HE80`），正常启动沿用本机 Factory 无线 MAC；保持 `wed_enable=N` 以兼容 WISP 中继、透明代理与流量统计。
- **内置组件**：Tailscale、PassWall（Xray / sing-box）、OpenClash 与内置 AArch64 Mihomo 核心、vnStat 流量统计、nftables UPnP、网络唤醒，以及 MMC / USB 3 / ext4 / F2FS 常用存储支持（代理与 UPnP 默认关闭）。
- **安全与默认口令**：不内置订阅、节点、账号、Tailscale 状态或 root 密码；首次安装启用临时 Wi-Fi（密码由 GitHub Secret `DEFAULT_WIFI_PASSWORD` 注入），首次登录后应立即修改管理密码与 Wi-Fi 密码。

## 构建、监控与文档

- **固件构建与发布**：在 [SL-3000 eMMC 构建页面](https://github.com/qingmuhy744/Kwrt/actions/workflows/sl3000-emmc.yml) 使用 `25.12` 分支手动触发。日常正式构建直接保持默认参数即可（`clean_build=false`、`publish_release=true`、`rf_test=false`、`nor_probe=false`），校验通过后会自动发布 GitHub Release（标签格式 `sl3000-<openwrt版本>-<YYYYMMDD-HHMM>-<8位短hash>`）并保留 Actions Artifacts。
- **安全更新监控**：[SL-3000 Security Monitor](.github/workflows/sl3000-security-monitor.yml) 每日自动比对锁文件、构建清单与上游安全公告，仅针对尚未纳入的有效更新发送 Telegram 提醒。
- **相关文档与配方**：
  - 完整硬件前提、组件锁定版本、保留配置升级与本地校验：[SL-3000 eMMC 设备说明](devices/sl3000_emmc/README.md)
  - Wi-Fi 后续实验待办与在线设备自查清单：[Wi-Fi 后续待办](devices/sl3000_emmc/TODO.md)
  - 按设备限速方案调研记录：[设备限速考察](devices/sl3000_emmc/TRAFFIC_CONTROL.md)
  - 构建配方目录：[`devices/sl3000_emmc`](devices/sl3000_emmc)，构建工作流：[`.github/workflows/sl3000-emmc.yml`](.github/workflows/sl3000-emmc.yml)

刷机或跨内核小版本升级前，请先核对兼容性、保存离线配置备份，切勿勾选强制升级。

## Acknowledgments

- [Kwrt](https://github.com/kiddin9/Kwrt)
- [OpenWrt](https://github.com/openwrt/openwrt)
- [Lean's OpenWrt](https://github.com/coolsnowwolf/lede)
- [ImmortalWrt](https://github.com/immortalwrt/immortalwrt)
- [iStoreOS](https://github.com/istoreos)
- [unifreq](https://github.com/unifreq/openwrt_packit)
- [ophub](https://github.com/ophub/amlogic-s9xxx-openwrt)
- [hanwckf](https://github.com/hanwckf/immortalwrt-mt798x)
- [aparcar](https://github.com/openwrt/asu)
- [GitHub](https://github.com)
- [GitHub Actions](https://github.com/features/actions)

