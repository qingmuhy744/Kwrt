# SL-3000 eMMC Wi-Fi 后续待办

记录日期：2026-12-08。`board.d` 固化 `CN`、首启 5 GHz 默认 `channel=149`/`HE80`/`SL3000-Setup-5G`，以及仅对通用兜底 EEPROM 派生 AP MAC 的改动已纳入正式配方；以下两项留作后续按需评估与实机实验。

## 1. 升级 MT7981 无线 MCU 固件到 `20260515`（需实机实验）

- **现状**：当前锁定的 `openwrt-25.12` 基线（`mt76 2026.03.19~39c960c3-r3`）自带的 `mt7981_wm.bin`、`mt7981_wa.bin`、`mt7981_rom_patch.bin` 仍为 `20240823` 版；上游 `openwrt/mt76` 已于 `2026-06-23`（提交 `2dd6e4c8892f`）升级到 `20260515`。
- **暂缓原因**：提前把 `2026-06` 的无线固件混搭到 `2026-03` 的 `mt76` 驱动上，脱离了 `openwrt-25.12` 原生验证组合；本地单元测试无法覆盖 MCU 命令交互、5 GHz 同射频 AP+STA 断线重连和长时间带载稳定性。
- **推进方式**：
  - [ ] 若线上 Wi-Fi 与 5 GHz WISP 中继稳定，优先等待 `openwrt-25.12` 上游同步更新 `mt76` 驱动与固件。
  - [ ] 若需提前验证，在独立测试分支固定 `20260515` 三个固件文件及其 SHA-256，编译 `initramfs.itb` 从 RAM 启动实机验证（不刷写 eMMC）：
    - [ ] 核查 `dmesg` 无 MCU timeout / 固件加载异常，且无 `eeprom load fail, use default bin`（确认本机 SPI-NOR Factory NVMEM 正常生效）。
    - [ ] 验证 5 GHz 同射频 AP+STA（`phy1-sta0`）长时间带载稳定性，以及上游重启/断连后 `900-apsta-reset-clients.patch` 客户端自愈是否正常。
    - [ ] 对比 2.4 GHz / 5 GHz 吞吐、延迟与断流情况，无回归再考虑合入正式分支。

## 2. 按需评估将 `wpad-basic-mbedtls` 替换为完整版 `wpad-mbedtls`

- **现状**：当前构建使用 `wpad-basic-mbedtls`（包含 WPA3-SAE、802.11w PMF、802.11r FT，不含 802.11v WNM、OWE、802.1X/EAP、MBO）。
- **暂缓原因**：单台 SL-3000 双频分名使用时 802.11v/k 收益很有限；换用完整版会引入更多用户态协议代码，扩大 `sl3000-security-monitor.yml` 的安全监控与告警面。
- **触发条件与核对清单**（仅在新增多 AP 漫游组网，或明确需要 802.11v / OWE / 802.1X 时执行）：
  - [ ] 在 `.config`、`sources.lock.json`、`verify.py` 及相关单元测试中将 `wpad-basic-mbedtls` 切换为 `wpad-mbedtls`（或明确关闭不需要的额外子特性）。
  - [ ] 确认本地补丁 `patches/hostapd/900-apsta-reset-clients.patch` 在新包变体上编译并通过原生状态机回归测试与 SquashFS 二进制标记检查。
  - [ ] 复核 `security_assessment.py` / `security-policy.json` 对新增 hostapd 功能的跟踪范围。

## 附：当前运行设备自查清单（无需改代码）

以下条目针对已“保留配置升级”的在线路由器，可在实机直接核对：

- [ ] `dmesg | grep -iE 'mt79|eeprom|spi|factory'` 确认没有 `eeprom load fail, use default bin`。
- [ ] `iw reg get` 确认为 `country CN`；5 GHz（若为 WISP 中继则看上游路由器）尽量使用 `149–161` 信道与 `HE80`（官方合规 `CN` 上限 33 dBm、无 DFS）。
- [ ] 在 LuCI `网络 → 接口 → 全局网络选项` 开启 Packet Steering（数据包引导），保持 `mt7915e` `wed_enable=N` 以兼容 5 GHz AP+STA、透明代理与 vnStat。
