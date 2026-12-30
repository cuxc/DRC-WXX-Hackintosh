# Huawei MateBook E 2022 (`DRC-WXX`) — macOS Tahoe 26.7.3 Hackintosh

> **机型**：HUAWEI MateBook E 2022 (`DRC-WXX`, Intel Core `i5-1130G7` Tiger Lake-UP4, Intel Iris Xe `8086:9A40` 80 EU, BIOS 锁定 60 MB DVMT)  
> **系统**：macOS Tahoe 26.7.3 (Build `25G342`, Darwin `25.6.0`)  
> **当前状态**：**Stage 6N + 内置 NVMe rEFInd 独立引导 全功能毕业**（零花屏高可靠双路 OLED + **OLED 0-nit 息屏秒亮** + **外接 2K@120Hz HBR3 高刷 & 真冷启空插热插拔** + **原生 Tahoe 26 Wi-Fi** + **蓝牙 BLE 鼠标唤醒/空闲后自动回连（Intel 蓝牙 2.5.4 + WhateverXe 兼容补丁）** + **内置 DSI 多分辨率缩放（Pipe A 硬件 scaler，任意 1x 与 HiDPI 模式铺满 2560×1600）** + 原生亮度 + Stage 6N 动态功耗墙控制 `DRCPowerBar` + 磁吸键盘 + 原生 MacBook 触控板 + 触屏 + 4 扬声器真立体声 & 耳机/麦克风 + 彻底摆脱 U 盘启动 + **雷电 4 / USB4 原生驱动（OpenUSB4 0.12.0：双口 40 Gb/s 总线 + 雷雳网桥 `bridge0`，外设待测）** + **前后双摄（Intel IPU6 8086:9a19 + MbeIpu6Cam 0.5.2 Tiger Lake 移植：前摄 HI846 / 后摄 S5K3L6，CMIOExtension 实时 30fps 取流 + Metal 2 SoftISP + 自动曝光/白平衡/低光数字增益）**）

> 📄 **终极验收报告**：[`FINAL_REPORT.md`](FINAL_REPORT.md) · 🖱️ **蓝牙 BLE 鼠标唤醒不回连修复**：[`BLUETOOTH-FIX.md`](BLUETOOTH-FIX.md) · 📺 **内置 DSI 多分辨率缩放修复**：[`DSI-SCALE-FIX.md`](DSI-SCALE-FIX.md) · 🚀 **`WhateverXe` 上游提交套装（Patch / PR / Issue）**：[`upstream_wxe/README.md`](upstream_wxe/README.md) · ⚡ **雷电 4 / USB4 原生驱动**：[`THUNDERBOLT4-OPENUSB4.md`](THUNDERBOLT4-OPENUSB4.md) · 📷 **前后双摄 IPU6 移植**：[`camera/CAMERA-TGL-PORT.md`](camera/CAMERA-TGL-PORT.md)

| 内置 12.6" 2560×1600 MIPI DSI OLED 实拍（macOS Tahoe 26.7.3） | 内置 OLED + 外接 Type-C DP-Alt (`2560×1440@120Hz`) 双屏实拍 |
|---|---|
| ![macOS Tahoe About on Built-in 12.6-inch 2560x1600 OLED](upstream_wxe/images/fig5_dsi_about_tahoe_2560x1600.jpg) | ![Dual Display Internal MIPI DSI + External DP-Alt](upstream_wxe/images/fig6_dual_display_mipi_dsi_and_dp_alt.jpg) |

![Tiger Lake Dual-Link MIPI DSI + TC1 HBR3 Architecture](upstream_wxe/images/tgl_dual_dsi_hbr3_architecture.svg)

---

## 一、功能支持矩阵

| 模块 | 状态 | 技术实现与实测表现 |
|---|---|---|
| **核显 3D / Metal 2 加速** | ✅ 完美 | `WhateverXe 0.8.6` + `WhateverXe-Graphics 0.4.5` + `AAPL,GfxYTile=01000000`；Intel Iris Xe `1536 MB` / Metal 2，液态玻璃半透明与动画流畅，0 次 `gpuRestart` |
| **内置 2560×1600 OLED 屏** | ✅ 完美 | 突破 Tiger Lake **双通道 Command-Mode MIPI DSI**（`DSI0`+`DSI1` / Pipe A），30-bit Retina HiDPI（`1280×800`）、60Hz 刷新、零延迟硬件光标；Stage 6I–6K 精准在 `wrapTGLRunAUX` 零写入拦截 `0x64010`（开机零左半屏花屏），尊重 UEFI 原生 60Hz 周期主从刷新（`0x6B034=0x20000000` / `0x6B834=0x00000000`），保持 `DPCLKA=0x01E17000`，并以 `PLANE_SURFLIVE_1A != 0` 光标 DBUF 门禁根治 `DSL=0x24..0x47` 锁死白屏；**多分辨率缩放**：透传 CoreDisplay 的 40 条 detailed timing 并按真实模式映射，`drcWrapHwSetMode` 直接编程 Pipe A 硬件 scaler（`PS_CTRL/PS_WIN_SZ/PIPE_SRCSZ/PLANE_SIZE/PLANE_STRIDE`），1280×800/960×600/1024×640/800×600/800×500 HiDPI 与全部 1x 模式均可铺满整屏（详见 [`DSI-SCALE-FIX.md`](DSI-SCALE-FIX.md)） |
| **内置 OLED 息屏 / 秒亮唤醒** | ✅ 完美 | Stage 6A-fix 接管 `setConnectionAttribute` / `setFBPower` / `FBDisable` / `EngineDisable`（全部受 `drcFlipDiag[0] >= 12U` 保护），息屏下发 MIPI DCS `0x51 = 0x0000` 实现真 0-nit 纯黑省电，保持 DSI PHY/TE/CDCLK 存活，唤醒秒亮零 `GPURestart` |
| **外接 2K@120Hz 高刷显示器** | ✅ 完美 | Type-C DP-Alt → HDMI **`2560×1440@120Hz` 30-bit**（Stage 6M 解锁 Tiger Lake Dekel PHY **HBR3 8.1 Gbps**，2-Lane 拓展坞实测首试握手成功；可与内置 OLED 双屏并行；**实测彻底拔掉 Type-C 拓展坞冷重启进 macOS 后插上秒认**） |
| **内置 OLED 亮度调节** | ✅ 完美 | 原生 12-bit MIPI DCS `0x51` 双路 LP 长包调光，带 `0x0040..0x0FFF` 防黑屏保底、双路自旋锁、开机前 12 帧避让、Stage 6L 修正 `0x6B0D0` 信用位域（`bits 7:0 / 15:8`），以及 **25ms/40ms 等待超时即安全放弃** |
| **内置 4 扬声器 + 3.5mm + 麦克风** | ✅ 完美 | `VoodooHDA 3.6.8`（Tahoe 26.5 SDK 版，装于 `/Library/Extensions/`）驱动 Conexant `CX11970`（`14f1:20d0`）；Stage 4Z+5B 内核无浮点整数重映射 4 声道 `[L, R, 0, 0] → [L, L, R, R]`（实测 1/2 左、3/4 右真立体声），并跳过易因核显 `PG2` 掉电引发 `HDAS 60s` 死锁的 `cad=2` |
| **CPU 动态功耗墙控制** | ✅ 完美 | 500ms EC `0x45 = 0x01` 喂狗解除 4.7W PL1 锁频 + Stage 6N `DRCPowerControl`（同步维护 `MSR 0x610` + `MCHBAR 0x59A0`，免密 `6W/8W/10W/15W/20W/Auto` 档位与 `DRCPowerBar.app` 顶栏遥测） |
| **原装磁吸键盘 + 多媒体键** | ✅ 完美 | 根治 `12d1:10b8` 在 macOS 下的 `SET_FEATURE(DEVICE_REMOTE_WAKEUP)` 静默 Bug，并原位修复 HID 描述符 `25 FF -> 25 7F` |
| **原装磁吸触控板（5 指 PTP）** | ✅ 完美 | 内核发布 `DRCTrackpadNub` 桥接 `VoodooInput 1.1.7`，挂载原生 `AppleMultitouchTrackpadHIDEventDriver`（真 Magic Trackpad 2 协议）：完整系统设置触控板面板、原版 MacBook 加速度/惯性滚动/缩放/三四指手势 |
| **内置触摸屏** | ✅ 完美 | IF0 描述符重塑为原生 Absolute Mouse + 垂直/水平滚动（`RID 0x0E`），保留原 `RID 0x08` 手写笔集合：单指精准点击/拖动，双指上下左右翻页滚动 |
| **USB 控制器 & 端口定制** | ✅ 完美 | `00:14.0` (`8086:A0ED`) 运行原生 `AppleIntelICLUSBXHCI` + `DRC-USBMap-Tahoe.kext` + 升级版 `SSDT-XOSI.aml` (`Windows 2021`) |
| **原生 Wi-Fi / 蓝牙** | ✅ 完美 | Intel AX201：`laobamac/itlwm` `AirportItlwm.kext v2.4.0`（Tahoe 专用版，原生控制中心 Wi-Fi + 私有无线局域网地址，零 HeliPort / 零 OCLP 补丁）+ `BlueToolFixup 2.7.3` / `IntelBTPatcher 2.5.4` / `IntelBluetoothFirmware 2.5.4`（`lshbluesky` 分支，Tahoe BLE 事件注入）+ 2 字节补丁版 `WhateverXe`；BLE 鼠标睡眠唤醒 / 空闲断开后自动加密回连，无需删除重配 |
| **雷电 4 / USB4** | ✅ 驱动已接管（外设待测） | 集成 NHI `00:0d.2` `8086:9a1b`（Tiger Lake USB4 Host Router，ICM 固件模式）由 [OpenUSB4 v0.12.0](https://github.com/yuanshuai2017/OpenUSB4) 原生接管：ICM 握手 `DriverReady ok (did=0x9a1b)`、`HostRouter up=7`、系统信息显示双口 40 Gb/s 总线（UID `0x8087F0F1F7A35B90`）、自动注册雷雳网桥 `bridge0`；无需雷电 SSDT/ACPI 补丁；当前未插外设，PCIe 隧道/热插拔/网桥对端尚未实测（详见 [`THUNDERBOLT4-OPENUSB4.md`](THUNDERBOLT4-OPENUSB4.md)） |
| **前后双摄像头（IPU6）** | ✅ 前后摄实时取流 | Intel Tiger Lake IPU6 `IPU0` `8086:9a19` 由 [MbeIpu6Cam v0.5.2 Tiger Lake 移植版](camera/CAMERA-TGL-PORT.md)（纯 IOKit PCI kext，无 Lilu）原生接管：CSE 认证 + ISYS/MMU/SYSCOM + MIPI D-PHY x4 全链路打通；**前摄** SK Hynix HI846 `3280×2464`、**后摄** Samsung S5K3L6 `2072×1552`/`4208×3120`（DW9714 VCM 对焦）均经 CMIOExtension 实时 30fps 取流（`mbeipu_camd` + Metal 2 SoftISP + 自动曝光/白平衡 + 低光自动数字增益），系统「照片 Booth / 相机」与 `MbeIpu6Camera.app` 可选 `MateBook E Front/Rear Camera`；需 `DisableIoMapper=true`、`csr-active-config=03080000`、`AMFIAnchor` 与 boot-arg `-mbeipu-no-d3`（详见 [`camera/CAMERA-TGL-PORT.md`](camera/CAMERA-TGL-PORT.md)） |
| **内置 NVMe rEFInd 独立引导** | ✅ 完美 | 内置 ESP `/dev/disk0s1` 部署精简 `EFI/OC`（35 MiB）+ `rEFInd-nils-main` 单图标 macOS 启动项，彻底摆脱 U 盘 |
| **已知边界（硬件/系统限制）** | ⚠️ 已记录 | ① 内置 MIPI DSI 接管瞬间仍会短暂花屏/白屏（进度条走完自动恢复），若开启 `-v` 关机切回命令行时显示仍会花屏（纯视觉瑕疵，不影响正常开关机与日常使用）；② 原生 `Music.app` 在线 Apple Music 流媒体因纯 Intel 核显缺少 Apple CSME FairPlay 4.x 密钥报 `-15842`（Chrome/Edge 打开 `music.apple.com` 安装 PWA 或使用 Cider 完美替代）；③ 2-Lane 无 DSC 上限为 2K@120Hz（换 4-Lane 线可上 144Hz） |

---

## 二、核心技术突破摘要（Stage 6M）

1. **双通道 Command-Mode MIPI DSI OLED 驱动、息屏唤醒与零花屏/零死锁终极加固（`src/kern_xe.cpp`）**
   - **根治 DBUF 重叠导致 `DSL=0x24..0x47` 锁死白屏（Stage 6K）**：UEFI 启动时 `PLANE_BUF_CFG_1A (0x7027C)` 占用 DBUF 块 `0..681`（`0x02A90000`），macOS 将其移至 `40..1023`（`0x03FF0028`），但须待首个 VBlank 把 `PLANE_SURFLIVE_1A (0x701AC)` 锁存为非 0 后才释放 `0..39` 块。Stage 6K 在 `0x701AC == 0` 期间强制 `CUR_BUF_CFG_A (0x7017C) = 0` 并暂缓启用 `CUR_CTL_A (0x70080)`，待首帧锁存后自动无冲突分配 `0..39` 块并恢复硬件光标。
   - **尊重 UEFI 原生 60Hz 主从周期刷帧 & 正确 `DPCLKA` 时钟（Stage 6G + 6J）**：UEFI 主路 `0x6B034 = 0x20000001`（Bit 29 周期刷新 ON）、从路 `0x6B834 = 0x00000001`（自动跟随）。`drcKickDSIFrame()` 不再向传输中的 `0x6B034/0x6B834` 盲砸 Bit 31 (`0x80000000`) 或碰从路 `0x6B834`（仅主路 Bit 29 丢失时兜底恢复 `0x20000000`），并清零 `DPCLKA_CFGCR0 (0x164280)` 位 `11:10`（`DDI_A/B_CLK_OFF = 00 → 0x01E17000`）。
   - **精准 `wrapTGLRunAUX` 零花屏拦截 + 安全 LP 亮度锁（Stage 6I + 6L）**：保留 `AppleIntelPowerWell` 电源域引用计数完整，仅在 `wrapTGLRunAUX` 拦截 `DDI 0/1` 使 `0x64010` 写入清零；修正 `DSI_CMD_TX_FREE (0x6B0D0/0x6B8D0 = 0x00001040)` 的信用位域为 `bits 7:0`（payload）与 `bits 15:8`（header）；`drcSendDSILevel12` 锁失败或等待 `25 ms`（息屏/唤醒 `40 ms`）仍忙时安全放弃，且跳过开机前 12 次翻转的背光风暴。
   - **解锁 Type-C DP-Alt HBR3 8.1 Gbps 高刷（Stage 6M，`src/kern_tgl_port_map.hpp` + `src/kern_xe.cpp`）**：补齐 `TGLDPAltSignal::program` 与 `wrapTGLSignalLevels` / `wrapTGLPortWriteReg` 漏放行的 `rate == 30`（HBR3 `0x1E`，沿用 Linux `tgl_dkl_phy_trans_dp_hbr2` 摆幅表），2-Lane USB-C 拓展坞一次成功握手 HBR3（12.96 Gbps），直接解锁 **`2560×1440@120Hz`**。
   - **OLED 0-nit 真黑息屏与秒亮唤醒（Stage 6A-fix）**：全部 5 个显示电源 Hook 严格受 `drcFlipDiag[0] >= 12U` 门禁保护，息屏仅发 DCS `0x51 = 0x0000` 熄灭发光像素而不拆解 DSI PHY/TE/Pipe A，唤醒毫秒级亮屏且 `GPURestart = 0`。
   - 强制保活 `PWR_WELL_CTL_DDI`（`0x45450/0x45454 |= 0x0A`）、屏蔽 `DDI_BUF_CTL_A/B`（`0x64000`/`0x64100`）及 Combo PHY A/B，禁用 Pipe A FBC（`0x43208`）与 Async Flip（`0x70180`）。

2. **原生 macOS Tahoe 26 Wi-Fi（Stage 6G）**
   - 切换至 `laobamac/itlwm` 的 **`AirportItlwm.kext v2.4.0`**（Tahoe 26 专用目标，`MinKernel=25.0.0`, `MaxKernel=25.99.99`），原生接管控制中心 Wi-Fi 扫描与私有无线局域网地址，无需 HeliPort、无需 OCLP Root Patch，与原蓝牙栈（`BlueToolFixup 2.7.3` + `IntelBTPatcher 2.5.4` + `IntelBluetoothFirmware 2.5.4`）稳定共存。

2. **华为 `12d1:10b8`（USB `HS02`）全栈输入设备修复**
   - **USB 协议层**：通过 macOS `XHC20` 全量抓包查明，macOS 在 `SET_CONFIGURATION(1)` 后立即发送 `SET_FEATURE(DEVICE_REMOTE_WAKEUP)`（`00 03 01 00`）会触发华为 MCU 静默。Hook `IOUSBHostDevice::deviceRequest` 全部重载，将其原地改写为 `CLEAR_FEATURE(DEVICE_REMOTE_WAKEUP)`（`00 01 01 00`），拦截 `SET_PROTOCOL` 并重放 Linux `usbmon` 初始化序列（含 `GET_REPORT 0x09` 与 `SET_REPORT 0x0A=3 / 0x0B=3`）。
   - **HID 描述符层**：Hook `IOHIDDevice::parseReportDescriptor`，修复 IF2（679B）`15 00 25 FF -> 15 00 25 7F` 溢出并升级 `RID 0x0C` 兜底滑轮；将 IF0（483B）重塑为 194B 纯净 `RID 0x0E` Absolute Pointer + Wheel + AC Pan + 原 `RID 0x08` Stylus。
   - **多点触控与触屏转译**：发布 `DRCTrackpadNub` 匹配已启用的 `VoodooInput 1.1.7`（消息号 `0x3039`、`0x38` 字节 `Transducer` 结构），将 IF2 `RID 0x07` 5 指 PTP 坐标直通原生 `AppleMultitouchTrackpadHIDEventDriver`；IF0 `RID 0x01` 在回调中原地零分配覆写 `report->writeBytes` 输出 `RID 0x0E` 点击/拖拽/双指滚动。

3. **Tahoe 26 声卡与 4 扬声器真立体声内核重映射（Stage 4Z + 5B）**
   - macOS Tahoe 26 已彻底移除 `AppleHDA.kext`，采用 `VoodooHDA 3.6.8`（Tahoe 26.5 SDK 编译版）安装至 `/Library/Extensions/VoodooHDA.kext`（链接 `SystemKernelExtensions.kc` 中的 `IOAudioFamily.kext`），识别 `Codec #0: Conexant 14f1:20d0`（4 扬声器 + 3.5mm 耳机 + 麦克风）。
   - **4 扬声器声道重映射**：实测本机物理接线为 `Ch1+2 = 左声道`（DAC 34 / Pin 29）、`Ch3+4 = 右声道`（DAC 35 / Pin 38）。在 `kern_xe.cpp` 通过 Lilu hook `VoodooHDAEngine::clipOutputSamples`，使用纯整数 `uint32_t` 位拷贝（零 FPU/XMM 风险）将 CoreAudio 立体声 `[L, R, 0, 0]` 实时重映射为 `[L, L, R, R]`，四只扬声器满功率真立体声输出。
   - **根治 `cad=2` 死锁**：Hook `VoodooHDADevice::probeCodec` 跳过核显 `PG2` 电源域内的 `Codec #2`（`Intel 8086:2812`），根除开机无外接显示器时 `TIMEOUT cad=2` → `pinSense=0xFFFFFFFF` → `HDAS busy timeout (60s)` 拖死 `WindowServer` 的竞态 Bug。

4. **Intel AX201 蓝牙 BLE 鼠标唤醒/空闲后不回连修复（`BLUETOOTH-FIX.md`）**
   - **根因**：`IntelBTPatcher 2.5.0`（2026-03）缺少上游针对 Tahoe 的 BLE 事件注入，Intel 固件不上报 `LE PHY Update Complete` / `LE Data Length Change`，`bluetoothd` 的 ready 状态机卡死，加密握手报 `STATUS 634` / `reason 762`，只能删设备重配。升级到 **`IntelBTPatcher` / `IntelBluetoothFirmware` 2.5.4**（`lshbluesky` 分支，2026-12-05）后，合成 LE 事件使旧绑定自动回连成功。
   - **Lilu 冲突处理**：2.5.4 为注入 LE 事件路由了 `IOUSBHostInterface::copyPipe(unsigned char)` 与 `IOUSBHostPipe::io(…)`，与 Stage 6N 版 `WhateverXe` 的 DRC USB 诊断路由（`src/kern_xe.cpp` `drcProcessHIDKext` → `kextDRCHIDPair[1]` 的 `r3`/`r4`）冲突，触发 `Lilu patcher: … short jump type on a multiroute function` panic。通过对 `WhateverXe` 二进制做 **2 字节补丁**（偏移 `0x124774`、`0x124798`，两条符号名首字符 `_` → `X`，使 `routeMultiple` 找不到符号而放弃这两条诊断路由）解决，`config.plist` 与 boot-args 零改动。补丁可用 `tools/patch_whateverxe_for_intelbt.py` 一键复现与校验。

5. **内置 MIPI DSI 多分辨率缩放修复（`DSI-SCALE-FIX.md`）**
   - **根因**：CoreDisplay 送来 40 条 detailed timing（`hScaled/vScaled` 为逻辑 framebuffer 尺寸、`hActive/vActive` 为 2560×1600），旧版 DRC 钩子用单条 `0x10000` timing 覆盖列表并丢弃，`computeTransformAndSetDimensions` 永远走非缩放分支；且 `drcWrapHwSetMode` 绕过原 `hwSetMode`，`AppleIntelScaler` 的 `setupPipeScaler()/programPipeScaler()` 从未执行，Pipe A 源固定 2560×1600、scaler 未使能，而 plane 按逻辑分辨率配置 → 只亮左上角。
   - **修复**：`drcWrapSetDetailedTimings` 透传列表并映射真实模式 ID；`drcWrapHwSetMode` 按逻辑尺寸写 `PIPE_SRCSZ_A(0x6001C)` / `PLANE_SIZE_1_A(0x70190)` / `PLANE_STRIDE_1_A(0x70188)` 并直接编程 Pipe A scaler（`PS_CTRL_1A(0x68180) |= 0x80000000`、`PS_WIN_SZ_1A(0x68174) = 2560×1600`、`PS_WIN_POS_1A = 0`）；`drcPopulatePipeACache` 动态化 source/plane 尺寸；发布 `DRCModeDiag` 诊断。
   - **验证**：1920×1200 缩放模式 `0x68180=0x80000200`、`0x68174=0x0A000640`、`0x6001C=0x077F04AF`、`0x70190=0x04AF077F`、`0x70188=0x3C`，画面铺满整屏；所有 1x 与 HiDPI 模式实测正常，1280×800 HiDPI 与蓝牙回连无回归。

---

## 三、目录结构与安装说明

- `EFI/`：精简脱敏版 OpenCore 引导配置与驱动（**Stage 6N + 蓝牙修复 + DSI 缩放修复**，`35 MiB`，`WhateverXe` SHA-256 `0ffa30accc891d95...`（源码内置蓝牙兼容补丁 + DSI 多分辨率缩放，配合 `IntelBTPatcher 2.5.4`），`OpenUSB4.kext v0.12.0`（雷电 4 / USB4），`AirportItlwm v2.4.0` Tahoe；三码已替换为占位符）
- `BLUETOOTH-FIX.md`：Intel AX201 蓝牙 BLE 鼠标唤醒/空闲后不回连的根因分析、2.5.4 升级与 WhateverXe 2 字节兼容补丁说明及验证记录
- `DSI-SCALE-FIX.md`：内置 MIPI DSI 屏多分辨率缩放修复的根因、源码改动、寄存器验证值与切换分辨率工具用法
- `THUNDERBOLT4-OPENUSB4.md`：雷电 4 / USB4 原生驱动（OpenUSB4 v0.12.0）的硬件识别、配置改动、启动后验证与应急开关
- `camera/`：IPU6 摄像头移植文档 [`CAMERA-TGL-PORT.md`](camera/CAMERA-TGL-PORT.md) 与用户态发布件 `release/`（`mbeipu_camd`、`mbeipu_cli`、`ipu6_fw.bin`、`ipu6ep_fw.bin`、`MbeIpu6Camera.app` 含 CMIOExtension）
- `src/MbeIpu6Cam/`：Tiger Lake 移植版摄像头栈完整源码（kext + camd + CLI + App/Extension + `build.py`；`upstream-v0.5.1/` 为上游原版对照）
- `extra_kexts/VoodooHDA.kext/`：需手动安装到 macOS `/Library/Extensions/` 的声卡驱动（不可放入 `OC/Kexts/`）
- `tools/DRCPowerBar/`：菜单栏功耗墙切换与实时遥测面板源码（配合 Stage 6N `DRCPowerControl`）
- `tools/patch_whateverxe_for_intelbt.py`：给 Stage 6N 原版 `WhateverXe` 复现 2 字节兼容补丁 / 校验补丁状态的脚本
- `tools/drcmode.c`：内置屏分辨率枚举/切换小工具（`clang -O1 -o /tmp/drcmode tools/drcmode.c -framework CoreGraphics -framework CoreFoundation`）
- `src/kern_xe.cpp` & `src/kern_tgl_port_map.hpp`：Stage 6N 完整自研补丁源码（基于 `WhateverXe 0.8.6`）
- `src/SSDT-XOSI.dsl`：支持至 `"Windows 2021"` 的 `_OSI` 伪装补丁源码
- `FINAL_REPORT.md`：项目终极验收报告（完整架构、硬件根因、真机对比图、边界记录与防回归红线）
- `upstream_wxe/`：可直接提交给 `b00t0x/WhateverXe` 与 `WhateverXe-Graphics` 上游的英文 PR/Issue 文档、SVG 架构图、脱敏真机图及已校验 `git apply` 的 `01_tgl_dekel_hbr3.patch`

### 安装步骤（首次装机必做）
1. **填写三码（重要）**：公开版 `EFI/OC/config.plist` 中的 `SystemSerialNumber`、`MLB`、`SystemUUID`、`ROM` 已脱敏为占位符，首次使用请用 [GenSMBIOS](https://github.com/corpnewt/GenSMBIOS) 生成 `MacBookPro16,2` 三码填入；
2. 将 `EFI/` 复制到引导盘 ESP 分区并启动进入 macOS；
3. 将 `extra_kexts/VoodooHDA.kext` 安装至 `/Library/Extensions/` 并重建内核缓存：
   ```bash
   sudo cp -R VoodooHDA.kext /Library/Extensions/
   sudo chown -R root:wheel /Library/Extensions/VoodooHDA.kext
   sudo chmod -R 755 /Library/Extensions/VoodooHDA.kext
   sudo kmutil install --update-all --check-rebuild
   ```
4. 打开 **系统设置 → 隐私与安全性** 点击允许加载 `VoodooHDA` 后重启，声音输出选择 `4CH (Green+Black Rear)` 即可享受 4 扬声器真立体声。
5. **摄像头用户态组件**（`EFI/OC/Kexts/MbeIpu6Cam.kext` 已随 EFI 加载，boot-args 已含 `-mbeipu-no-d3`）：将 `camera/release/` 中 `mbeipu_camd`、`mbeipu_cli`、`ipu6_fw.bin` 安装到 `/Library/Application Support/MbeIpu6Cam/`，注册 LaunchDaemon `org.matebooke.mbeipu.camd`（`--fw .../ipu6_fw.bin`，日志 `/var/log/mbeipu_camd.log`），并把 `MbeIpu6Camera.app` 复制到 `/Applications/`、执行 `systemextensionsctl developer on` 后重启；详见 [`camera/CAMERA-TGL-PORT.md`](camera/CAMERA-TGL-PORT.md)。

---

## 四、交叉编译注意事项（Linux → macOS Kext）

在交叉编译机编译 `WhateverXe.kext` 时必须确保消除 `___cxa_atexit` 未定义符号（否则 OpenCore 注入报 `RIP-relative overflow`）：

```bash
cd /home/vm/macos-kext-dev/WhateverXe_086
export PATH="/home/vm/macos-kext-dev/bin:/home/vm/macos-kext-dev/toolchain/bin:$PATH"
python3 tools/build.py --release --output build/RELEASE
x86_64-apple-darwin-nm -u build/RELEASE/WhateverXe.kext/Contents/MacOS/WhateverXe | grep -i cxa && exit 1 || echo "CLEAN: ZERO CXA SYMBOLS!"
```

详细踩坑记录与防回归硬性约束请先阅读 [`FINAL_REPORT.md`](FINAL_REPORT.md) 第四节。
