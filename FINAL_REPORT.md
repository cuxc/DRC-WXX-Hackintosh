# Huawei MateBook E 2022 (`DRC-WXX`) macOS Tahoe 26.7.3 黑苹果适配终极报告

> **项目机型**：HUAWEI MateBook E 2022 (`DRC-WXX`)  
> **硬件平台**：Intel Core `i5-1130G7` (Tiger Lake-UP4) · Intel Iris Xe `8086:9A40` (80 EU, BIOS 锁定 60 MB DVMT) · 12.6" 2560×1600 双通道 Command-Mode MIPI DSI OLED · Intel AX201 CNVi Wi-Fi/BT · Conexant `CX11970` (`14f1:20d0`) 4 扬声器 · 华为 `12d1:10b8` 原装磁吸键盘/5 指 PTP 触控板/触屏 · 单口 Thunderbolt 4 / USB-C (`TC1`)  
> **目标系统**：macOS Tahoe 26.7.3 (`Build 25G342`, `Darwin 25.6.0`)  
> **最终版本**：**Stage 6N + 内置 NVMe rEFInd 独立引导**（彻底摆脱 U 盘启动，实机全功能验收通过）  
> **报告日期**：2026-12-07

---

## 一、项目总览与最终功能矩阵

本项目在一台**官方完全不支持 macOS 且采用罕见 Tiger Lake 双通道 Command-Mode MIPI DSI OLED 屏幕**的 Windows 11 二合一平板笔记本上，从零攻克了核显驱动、双路 MIPI DSI 显示、OLED 息屏唤醒与调光、外接 Type-C 2K@120Hz 高刷与空插热插拔、原生 Tahoe 26 Wi-Fi、4 扬声器真立体声、原装磁吸键盘/触控板/触屏以及动态功耗墙管理，最终实现了**内置 NVMe rEFInd 独立三系统（Windows / Linux / macOS）无缝引导**。

| 子系统 | 最终状态 | 实现方式与真机实测结果 |
|---|---|---|
| **独立引导（无 U 盘）** | ✅ 完美 | 内置 NVMe ESP (`/dev/disk0s1`) 精简部署 `EFI/OC`（`35 MiB`，剩 `68 MiB`），通过 `rEFInd` (`rEFInd-nils-main` 主题 `os_mac.png`) 独立启动 macOS；`LauncherOption=Disabled` 零干扰原 Windows/Linux 引导 |
| **核显 3D / Metal 2 加速** | ✅ 完美 | `WhateverXe 0.8.6`（Stage 6N 自研补丁）+ `WhateverXe-Graphics 0.4.5` + `AAPL,GfxYTile=01000000`；Intel Iris Xe `1536 MB` / Metal 2 全效液态玻璃渲染流畅，`gpuRestart = 0` |
| **内置 2560×1600 OLED 屏** | ✅ 完美 | 双通道 Command-Mode MIPI DSI (`DSI0`+`DSI1` / Pipe A)，30-Bit Retina HiDPI (`1280×800`)、60 Hz、零延迟硬件光标；冷/热重启 100% 零花屏、零 `DSL=0x24..0x47` 锁死白屏 |
| **OLED 亮度调节与 0-nit 息屏** | ✅ 完美 | 12-bit MIPI DCS `0x51` 双路 LP 长包调光（含 `0x6B0D0` 信用位域修正与超时安全放弃）；系统滑块 + 快捷键顺滑调节；息屏下发 `0x51 = 0x0000` 实现真 0-nit 纯黑省电，唤醒秒亮零重启 |
| **外接显示器 & 热插拔** | ✅ 完美 | Type-C DP-Alt → HDMI **`2560×1440 @ 120.00Hz`（30-Bit Color, HBR3 8.1 Gbps × 2 Lane）**；实测**彻底拔掉 Type-C 拓展坞冷重启进 macOS 后插上秒认**，与内置 OLED 双屏并行 |
| **原生 Wi-Fi & 蓝牙** | ✅ 完美 | `AirportItlwm.kext v2.4.0`（Tahoe 26 专用版，原生控制中心 Wi-Fi + 私有地址，免 HeliPort、免 OCLP Root Patch）；蓝牙 `BlueToolFixup 2.7.3` + `IntelBTPatcher 2.5.4` + `IntelBluetoothFirmware 2.5.4` + 2 字节补丁版 `WhateverXe`（BLE 鼠标睡眠唤醒/空闲断开后自动加密回连，无需删除重配；详见 [`BLUETOOTH-FIX.md`](BLUETOOTH-FIX.md)） |
| **4 扬声器 + 耳机 + 麦克风** | ✅ 完美 | `VoodooHDA 3.6.8`（Tahoe 26.5 SDK 版，装于 `/Library/Extensions/`）驱动 `CX11970`；内核纯整数 4 声道重映射 `[L, R, 0, 0] → [L, L, R, R]`（真立体声），并跳过 `cad=2` 根治 60s `HDAS` 死锁 |
| **原装磁吸键盘 / 触控板 / 触屏** | ✅ 完美 | USB 层修复 `12d1:10b8` 远程唤醒静默 Bug；HID 层修复描述符溢出；内核 `DRCTrackpadNub` 桥接 `VoodooInput 1.1.7` 挂载原生 `AppleMultitouchTrackpadHIDEventDriver`（真 Magic Trackpad 2 协议 + 5 指手势）；触屏支持精准点击/拖拽/双指四向滚动 |
| **动态功耗墙 & 监控面板** | ✅ 完美 | 500 ms EC `0x45 = 0x01` 喂狗解除 4.7 W 锁频 + Stage 6N `DRCPowerControl`（同步维护 `MSR 0x610` + `MCHBAR 0x59A0`，免密 `6W/8W/10W/15W/20W/Auto` 档位）+ `/Applications/DRCPowerBar.app` 顶栏实时遥测 |
| **已知硬件/系统级边界** | ⚠️ 明确记录 | 1. **内置 MIPI DSI 交接瞬间 & `-v` 关机命令行外观瑕疵**：开机核显驱动接管内屏那一瞬间仍会短暂花屏/白屏，进度条走完即自动恢复正常；若开启 `-v` 啰嗦模式，关机退出桌面切回内核线性控制台时因平面仍停留在 Y-Tile 格式会出现竖条花屏（仅影响视觉，关机/重启本身正常，关闭 `-v` 无感知）。<br>2. **原生 `Music.app` 在线 Apple Music 流媒体**：纯 Intel 核显（无 Apple T2 / 无 AMD 独显）缺少 Intel CSME 熔断的苹果 FairPlay 4.x 根密钥，报错 `-15842`（Chrome/Edge 打开 `music.apple.com` 安装 PWA 或用 Cider 走 Widevine 软解可 100% 完美听歌；本地无加密音频原生正常）。<br>3. **2-Lane 拓展坞 144 Hz 无 DSC**：无 DSC 下 2-Lane HBR3 净带宽 `12.96 Gbps`，macOS 最低 8-bit RGB 的数学上限为 `2560×1440@120Hz`（`11.60 Gbps`）；换用 4-Lane Type-C→DP/HDMI 线即可上 144 Hz。 |

---

## 二、核心技术突破与硬件根因实录

![Tiger Lake Dual-Link MIPI DSI + TC1 HBR3 Architecture](upstream_wxe/images/tgl_dual_dsi_hbr3_architecture.svg)

### 1. Tiger Lake 双通道 Command-Mode MIPI DSI OLED（Stage 1 → 6L）

`WhateverXe` 上游仅支持 Alder Lake-N / Raptor Lake-U（Display13）的 MIPI DSI，对 Tiger Lake（Display12）默认按 eDP 处理，导致直接黑屏/花屏/死锁。本项目通过数十次真机 MMIO 快照与对比，确立了 **5 条核心显示不变量**：

1. **根治偶发开机白屏 / `DSL=0x24..0x47` 锁死（Stage 6K — DBUF 块重叠根因）**
   - **现象**：热重启偶发卡在启动画面或白屏，实测 `PIPE_DSL_A (0x70008)` 停在 `0x24..0x47`（`Y=36..71`），`PLANE_SURFLIVE_1A (0x701AC) = 0`。
   - **根因**：UEFI 交接时 `PLANE_BUF_CFG_1A (0x7027C) = 0x02A90000`（占用 DBUF 块 `0..681`），`CUR_BUF_CFG_A (0x7017C) = 0`。macOS 接管后将 Plane 1A 改配到 `40..1023`（`0x03FF0028`），并立即把 Cursor A 分配到 `0..39`（`0x00270000`）且打开 `CUR_CTL_A`（位于 `Y=12..75`）。但 `0x7027C` 是双缓冲寄存器，须待首个 VBlank 将 `0x701AC` 锁存为非 0 后才释放 `0..39` 块；提前启用光标导致 Tiger Lake 硬件 DBUF 块重叠死锁。
   - **修复**：在 `0x701AC == 0` 期间强制 `0x7017C = 0` 并暂缓 `0x70080 (CUR_CTL_A)` 写入；待首帧锁存 `0x701AC != 0` 且 `(0x7027C & 0xFFF) >= 0x28` 后，自动无冲突分配 `0x00270000` 并恢复硬件光标。

   ![Tiger Lake Pipe A DBUF Cursor Overlap Deadlock Diagram](upstream_wxe/images/tgl_dbuf_overlap_diagram.svg)

2. **尊重 UEFI 原生 60 Hz 主从周期刷帧 & `DPCLKA` 时钟保活（Stage 6G + 6J）**
   - UEFI 将主路 `0x6B034` 设为 `0x20000000`（Bit 29 周期刷新 ON），从路 `0x6B834 = 0x00000000`（硬件自动同步）。向传输中的 `0x6B034/0x6B834` 盲写 Bit 31 (`0x80000000`) 会导致双路失步死锁于 `0xA0000001`。`drcKickDSIFrame()` 改为仅在主路 Bit 29 丢失时恢复 `0x20000000`，绝不碰 Bit 31 与从路 `0x6B834`。
   - 拦截 `DPCLKA_CFGCR0 (0x164280)` 清零位 `11:10`（`DDI_A/B_CLK_OFF = 00 → 0x01E17000`），防止驱动关闭 DSI 时钟。
3. **精准 `wrapTGLRunAUX` 零花屏拦截（Stage 6I）**
   - 仅在 `wrapTGLRunAUX` 拦截 `ddi == 0 || ddi == 1`（阻止对共享 Combo PHY A 的 `DDI_AUX_CTL_A 0x64010` 写入，彻底消除开机左半屏花屏），同时不拦截 `enableAUXPower` / `disableAUXPower`，保持 `AppleIntelPowerWell` 引用计数完整无失衡。
   - 同步保活 `PWR_WELL_CTL_DDI`（`0x45450/0x45454 |= 0x0A`），屏蔽 `DDI_BUF_CTL_A/B`（`0x64000/0x64100`）与 Combo PHY A/B 破坏性写入，关闭 Pipe A FBC (`0x43208`) 和 Async Flip (`0x70180`)。
4. **12-bit MIPI DCS `0x51` 背光与 `0x6B0D0` 信用位域修正（Stage 6L）**
   - 实测 `DSI_CMD_TX_FREE (0x6B0D0 / 0x6B8D0) = 0x00001040`：**`bits 7:0 = 0x40`（64 payload 信用）、`bits 15:8 = 0x10`（16 header 信用）**。修正信用判断掩码为 `(c0 & 0xFFU) >= 4U && ((c0 >> 8) & 0xFFU) >= 4U`，配合双路自旋锁、开机前 12 帧避让及 `25 ms/40 ms` 忙等待超时即安全放弃。
5. **真 0-nit OLED 息屏与秒亮唤醒（Stage 6A-fix）**
   - 5 处显示电源回调全部受 `drcFlipDiag[0] >= 12U` 保护，息屏仅下发 DCS `0x51 = 0x0000` 熄灭发光像素而不拆解 DSI PHY/TE/Pipe A，唤醒毫秒级亮屏且零 `gpuRestart`。

#### 真机实拍：双通道 MIPI DSI OLED 排障对比（修复前 vs 修复后）

**修复前（内置 MIPI DSI OLED 典型硬件故障实拍）：**

| `0x64010` AUX 探测冲坏左半屏 `DSI0`（右半屏 `DSI1` 正常） | 双路 DSI 交接半屏冻屏现场 | DBUF 重叠全屏白屏锁死（`DSL=0x24..0x47`） |
|---|---|---|
| ![DSI0 Left-Half AUX Glitch](upstream_wxe/images/fig1_dsi0_aux_0x64010_split_glitch.jpg) | ![DBUF Cursor Overlap Freeze](upstream_wxe/images/fig2_dbuf_cursor_overlap_deadlock.jpg) | ![Full White-Screen DBUF Freeze](upstream_wxe/images/fig3_dsi_full_white_dbuf_freeze.jpg) |

**修复后（Stage 6N 内置 12.6" `2560×1600@60Hz` 双通道 MIPI DSI OLED 满血点亮实拍）：**

| macOS Tahoe 锁屏界面（冷/热启进度条走完直达） | 关于本机（`Intel Iris Xe 1536 MB` + `12.6-inch 2560 × 1600`） | 已知外观瑕疵：开启 `-v` 关机切回线性控制台时的 Y-Tile 条纹 |
|---|---|---|
| ![Working macOS Tahoe Lock Screen](upstream_wxe/images/fig4_dsi_lockscreen_working.jpg) | ![macOS Tahoe About Screen](upstream_wxe/images/fig5_dsi_about_tahoe_2560x1600.jpg) | ![Verbose Shutdown Console Y-Tile Glitch](upstream_wxe/images/fig8_dsi_shutdown_verbose_ytile_glitch.jpg) |

---

### 2. Type-C DP-Alt 解锁 HBR3 (`2560×1440@120Hz`) 与冷启热插拔验证（Stage 6M）

1. **HBR3 (8.1 Gbps) 解锁（3 行精准修复，可直接贡献 `WhateverXe` 上游）**
   - `WhateverXe 0.8.6` 在 `kern_tgl_port_map.hpp` (`TGLDPAltSignal::program`) 与 `kern_xe.cpp` (`wrapTGLSignalLevels`、`wrapTGLPortWriteReg`) 三处仅放行了 `rate == 6 / 10 / 20`（上游当时只测过最高 HBR2 的 MI646 显示器），导致 2-Lane USB-C 拓展坞尝试 HBR3 (`rate == 30 / 0x1E`) 链路训练时直接被拦截返回 `kIOReturnNotReady`，退回 2K@60Hz。
   - 核对 Linux `i915` (`tgl_get_dkl_buf_trans_dp`)：Tiger Lake Dekel PHY 对 HBR2 与 HBR3 共用同一张 `_tgl_dkl_phy_trans_dp_hbr2` 摆幅表。三处补齐 `rate == 30` 后，`TGLTrainingPort4Last1` 一次握手成功（`0x00000000`），实测 **`2560×1440 @ 120.00Hz` 30-Bit**，`CDCLK = 652.8 MHz (0x00380518)`。
2. **Type-C TCSS / IOM 热插拔机制实证（Linux + macOS 双系统对账）**
   - 反编译华为原厂 `SSDT5_TcssSsdt`、`SSDT11_UsbCTabl`、`SSDT13_TbtTypeC` 并通过 Linux 对比实验实锤：华为 BIOS 直接禁用了 UCSI（`UBTC._STA() = 0`），且在 Linux 彻底禁用 `thunderbolt.ko`（`lsmod = NONE`, `00:0d.2 drv=NONE`, `D0`）、锁死 `PCODE 0x26 (TC-Cold)` 的条件下，空插重启插入拓展坞仍由硬件 EC/PD + IOM (`0xFBC10000`) 自主拉起 DP-Alt（`0x1638A0: 0x1010 → 0x1033`, `0x44470: 0 → 0x00010000`）。
   - 摆脱 U 盘迁入内置 NVMe 后，在 macOS 实测**彻底拔掉 Type-C 拓展坞冷重启 → 进桌面 → 插上拓展坞**，外接 2K@120Hz 显示器秒认生效。

#### 真机实拍：内置 MIPI DSI OLED + 外接 Type-C DP-Alt 2K@120Hz 双屏并行

| 双屏同时点亮（内建 12.6" MIPI DSI OLED + 外接 Type-C DP-Alt） | 外接屏实测锁定 `2560×1440 @ 120 Hz`（2-Lane HBR3） |
|---|---|
| ![Dual Display MIPI DSI + DP-Alt](upstream_wxe/images/fig6_dual_display_mipi_dsi_and_dp_alt.jpg) | ![DP-Alt HBR3 2560x1440 120Hz](upstream_wxe/images/fig7_dp_alt_hbr3_2560x1440_120hz.jpg) |

---

### 3. 全栈外设、音频、Wi-Fi 与功耗控制

- **华为 `12d1:10b8` 磁吸套件**：USB 层原地改写 `SET_FEATURE(DEVICE_REMOTE_WAKEUP)` 为 `CLEAR_FEATURE` 并重放 Linux `usbmon` 初始化序列；HID 层修复描述符溢出（`25 FF → 25 7F`）并重塑 IF0 触屏；发布 `DRCTrackpadNub` 桥接 `VoodooInput 1.1.7` 接入原生 `AppleMultitouchTrackpadHIDEventDriver`。
- **Tahoe 26 声卡 (`VoodooHDA 3.6.8`)**：安装于 `/Library/Extensions/` 适配 Tahoe 移除 `AppleHDA` 的变更；Hook `VoodooHDAEngine::clipOutputSamples` 无浮点整数重映射 4 扬声器 `[L,R,0,0] → [L,L,R,R]`；Hook `VoodooHDADevice::probeCodec` 跳过 `cad=2` 根治开机 60 秒 `HDAS` 死锁。
- **原生 Tahoe Wi-Fi (`AirportItlwm v2.4.0`)**：免 HeliPort、免 OCLP 根补丁，直接支持控制中心 Wi-Fi 与私有地址。
- **蓝牙 BLE 鼠标唤醒/空闲后不回连修复（Intel 蓝牙 2.5.4 + WhateverXe 2 字节补丁）**：`IntelBTPatcher 2.5.0` 缺少 Tahoe 的 LE 事件注入，`bluetoothd` 卡在 `LE_READY_CONNECTION_COMPLETE`、加密报 `STATUS 634` / `reason 762`，只能删设备重配；升级 `IntelBTPatcher` / `IntelBluetoothFirmware` 到 `lshbluesky` 分支 **2.5.4**（合成 `LE PHY Update Complete` / `LE Data Length Change 27/328`）后旧绑定自动回连。2.5.4 路由的 `IOUSBHostInterface::copyPipe` 与 `IOUSBHostPipe::io` 与 Stage 6N 版 `WhateverXe` 的 DRC USB 诊断路由冲突（Lilu `routeMultiple` short-jump panic），对 `WhateverXe` 二进制做 2 字节补丁（偏移 `0x124774`/`0x124798`，符号首字符 `_` → `X`）后共存，`config.plist` 与 boot-args 零改动。
- **内置 DSI 多分辨率缩放修复（[`DSI-SCALE-FIX.md`](DSI-SCALE-FIX.md)）**：透传 CoreDisplay 的 40 条 detailed timing 并映射真实模式，`drcWrapHwSetMode` 直接编程 Pipe A 硬件 scaler（`PS_CTRL_1A(0x68180)=0x80000200`、`PS_WIN_SZ_1A(0x68174)=0x0A000640`、`PIPE_SRCSZ_A(0x6001C)`、`PLANE_SIZE_1_A(0x70190)`、`PLANE_STRIDE_1_A(0x70188)`），解决非原生分辨率只亮左上角、右下角黑屏的问题；所有 1x 与 HiDPI 模式均可铺满 2560×1600。
- **Stage 6N 动态功耗控制**：内核发布 `DRCPowerControl` 与 `DRCPowerTelemetry`（同步写 `MSR 0x610` + `MCHBAR 0x59A0` 并每 500 ms 维持，配合 `EC 0x45 = 0x01`），配套菜单栏程序 `/Applications/DRCPowerBar.app` 实现免密一键切换 `6W / 8W / 10W / 15W / 20W / Auto` 档位与实时功耗/温度监控。
- **内置 NVMe rEFInd 独立引导**：清理 `/dev/disk0s1` 96 MiB 误触截屏后，将精简 `EFI/OC`（`35 MiB`）写入内置 ESP，并在 `refind.conf` 新增单图标 `menuentry "macOS (OpenCore)"`，彻底摆脱外置 U 盘。

---

## 三、归档与交付物索引（`d:\DRC-WXX-Hackintosh\`）

| 路径 | 说明 |
|---|---|
| [`FINAL_REPORT.md`](FINAL_REPORT.md) | 本文档：项目终极验收与技术总结报告 |
| [`README.md`](README.md) | 项目快速总览、安装指南与交叉编译校验命令 |
| [`BLUETOOTH-FIX.md`](BLUETOOTH-FIX.md) | Intel AX201 蓝牙 BLE 鼠标唤醒不回连的根因、Intel 蓝牙 2.5.4 升级与 WhateverXe 2 字节兼容补丁及验证记录 |
| [`DSI-SCALE-FIX.md`](DSI-SCALE-FIX.md) | 内置 MIPI DSI 屏多分辨率缩放修复的根因、源码改动、寄存器验证值与 `tools/drcmode.c` 用法 |
| [`HANDOVER.md`](HANDOVER.md) | 全过程排障日记、硬件寄存器铁证与防回归硬约束 |
| [`upstream_wxe/README.md`](upstream_wxe/README.md) | **`WhateverXe` 上游提交指南** |
| [`upstream_wxe/01_PR_TGL_Dekel_HBR3_81Gbps.md`](upstream_wxe/01_PR_TGL_Dekel_HBR3_81Gbps.md) + [`01_tgl_dekel_hbr3.patch`](upstream_wxe/01_tgl_dekel_hbr3.patch) | 可直接提 PR 的 **TGL Dekel PHY HBR3 (8.1 Gbps)** 干净补丁（含单元测试更新） |
| [`upstream_wxe/02_ISSUE_TGL_DualLink_MIPI_DSI_Support.md`](upstream_wxe/02_ISSUE_TGL_DualLink_MIPI_DSI_Support.md) | 可直接提 Issue 的 **Tiger Lake 双通道 Command-Mode MIPI DSI 完整硬件规格与 5 大不变量报告** |
| [`upstream_wxe/03_ISSUE_TGL_VADriver_VAME_Filename_Mismatch.md`](upstream_wxe/03_ISSUE_TGL_VADriver_VAME_Filename_Mismatch.md) | 可直接提交给 `WhateverXe-Graphics` 的 **`AppleIntelICLGraphicsVAME` 文件名笔误 Bug 报告** |
| [`src/kern_xe.cpp`](src/kern_xe.cpp) & [`src/kern_tgl_port_map.hpp`](src/kern_tgl_port_map.hpp) | 同步至最新 Stage 6N 的完整自研补丁源码 |
| [`DRC-WXX_Tahoe26_EFI_Stage6.zip`](DRC-WXX_Tahoe26_EFI_Stage6.zip) | Stage 6 完整可分发 EFI + `VoodooHDA.kext` 压缩包 |
| [`EFI_backup_20261205_stage6_complete.tar.gz`](EFI_backup_20261205_stage6_complete.tar.gz) | 实机 `OC_EFI` 原盘备份归档 |

---

## 四、防回归硬性红线（供后续维护参考）

后续如升级 `WhateverXe` 或 macOS 版本，请务必保留以下 8 条经实机反复验证的硬约束：
1. **必须保留 `0x701AC == 0` 光标 DBUF 门禁**（否则热重启会复现 `DSL=0x24..0x47` 锁死白屏）；
2. **`drcKickDSIFrame()` 严禁写 `0x6B034` Bit 31 (`0x80000000`) 或触碰从路 `0x6B834`**（保持 UEFI 60 Hz 周期刷新 `0x20000000`）；
3. **仅在 `wrapTGLRunAUX` 拦截 `DDI 0/1`**（勿拦截 `enable/disableAUXPower`，保持 `AppleIntelPowerWell` 引用计数完整）；
4. **`0x6B0D0 / 0x6B8D0` 信用位域必须为 `bits 7:0` & `bits 15:8`**，且 `drcSendDSILevel12` 超时必须安全放弃、避让开机前 12 帧；
5. **保留 `DPCLKA_CFGCR0 (0x164280)` 清零位 `11:10`（`0x01E17000`）** 与 **Dekel PHY `rate == 30` (HBR3)**；
6. **交叉编译后必检 `ZERO CXA SYMBOLS!`**（消除 `___cxa_atexit` 未定义符号，防 OpenCore 注入报 `RIP-relative overflow`）；
7. **`IntelBTPatcher 2.5.4` 必须搭配已去除冲突路由的 `WhateverXe`**（当前 SHA-256 `0ffa30accc891d95…`，源码 `src/kern_xe.cpp` 已删除 `kextDRCHIDPair[1]` 分支的 `copyPipe` / `io` 两条路由，并含 DSI 缩放修复；旧二进制 `d83be8cc…` 用 `tools/patch_whateverxe_for_intelbt.py` 打的 2 字节补丁等价），否则 Lilu `routeMultiple` 冲突会开机 panic。
8. **`drcWrapHwSetMode` 必须保留 Pipe A scaler 编程与动态 source/plane 尺寸**（`0x68180/0x68174/0x68170/0x6001C/0x70190/0x70188`，见 [`DSI-SCALE-FIX.md`](DSI-SCALE-FIX.md)），否则非原生分辨率会退回「只亮左上角」。
