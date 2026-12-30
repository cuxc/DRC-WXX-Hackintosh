# 摄像头移植：MbeIpu6Cam → MateBook E 2022（DRC-WXX，Tiger Lake IPU6 8086:9a19）

来源：https://github.com/yuanshuai2017/Huawei-MateBook-E-2023-Hackintosh（`src/MbeIpu6Cam` v0.5.1）
工作副本：`camera/MbeIpu6Cam/`（已打 TGL 补丁），产物：`camera/release/`

## 本机核对结论（ACPI/PCI 实测）

| 项目 | 本机 DRC-WXX（Tiger Lake i5-1130G7） | 2023 款 DRR-WXX（Alder Lake i7-1260U） | 是否一致 |
| :--- | :--- | :--- | :--- |
| IPU0 | `00:05.0` `8086:9a19`（IPU6 TGL，BAR0 16 MiB，SSID 1EC9:3E44） | `8086:465d`（IPU6EP ADL） | ❌ 需移植 |
| 前置传感器 | `\_SB.PC00.LNK0` = `HYV0846`（HI846） | `HYV0846`（HI846） | ✅ |
| 后置传感器 | `\_SB.PC00.LNK1` = `S5K3L6`（原码判断 `SSE5364`） | `SSE5364`（S5K3L6） | ⚠️ HID 字符串不同，已兼容 |
| 电源/时钟逻辑 | `DSC0`/`DSC1` = `INT3472`，`FLM1` = `DIOO5644` | `DSC0`/`DSC1`，`FLM1` = `AWDZ3642` | ✅ 框架一致 |
| IPU0 `_DSM` | UUID `9a9e6ab4…` 返回 `0x70503C19 / 0xFFF0783C`；`7192a970…` 返回 CSLU/CSSP | 同 | ✅ |
| GINF/GADR/ICLK/SBRG/ICKP | 全部存在（DSDT） | 同 | ✅ |
| LPSS I2C | I2C0-3 `a0e8..a0eb`（15.0-15.3）、I2C4 `a0c5`（19.0）；**PCI 19.1（I2C5）未枚举** | I2C1 `51e9`、I2C5 `51c6` | ⚠️ 待实测（见下） |

## Tiger Lake 移植改动（v0.5.1 → v0.5.2）

1. `build.py`：`IOPCIMatch = "0x9a198086 0x465d8086"`；打包 `ipu6_fw.bin` + `ipu6ep_fw.bin`。
2. `MbeIpu6Regs.h`：新增 `kTglI2cDid[8] = {a0e8,a0e9,a0ea,a0eb,a0c5,a0c6,a0d8,a0d9}`。
3. `MbeIpu6Cam.cpp`：
   - `start()` 按 IPU PCI DID 选平台：`9a19` → TGL I2C 表 + `fFw.setTglPlatform(true)`；
   - `findLpssI2cPci`/日志改用 `i2cDidForBus()`；
   - 后摄 HID 判断兼容 `"S5K3L6"`（本机 ACPI）与 `"SSE5364"`（2023 款）。
4. `MbeIpu6Fw.h/.cpp`：
   - 新增 `fIsTgl`；`isysSetupHw()` CSI IRQ 端口数 TGL 8 / EP 4；
   - `csi2SetStream()`/`readAndClearCsi2*` 端口上限 TGL 8 / EP 4，端口时钟使能循环 nports；
   - `mcdPhySetPower()` 允许 PHY0/PHY1（`phyId = port/4`，本机前/后摄 port 1/2 仍在 PHY0）。
5. 固件：TGL 用 linux-firmware `intel/ipu/ipu6_fw.bin`（471040 B，sha256 `70cbe88d…`）；与 `ipu6ep_fw.bin` 的 CPD 头（`$CPD` v3、IUNM、`$MN2` 目录）结构一致，原 CPD 解析/MMU/CSE 认证代码按 Linux 主线同源实现（MMU 表、Buttress 寄存器、CSE BOOT_LOAD/AUTH_RUN、CDC 阈值 {6,8,2}、IS/PS 频控比 0x08/0x0d 均与 Linux IPU6 通用路径一致）。

## 产物

- `camera/release/MbeIpu6Cam.kext`（v0.5.2，二进制 sha256 `db074d62…`（rev2））
- `camera/release/MbeIpu6Camera.app`（含 `org.matebooke.MbeIpu6Camera.Extension.systemextension`，ad-hoc 签名+entitlements）
- `camera/release/{mbeipu_camd,mbeipu_cli,ipu6_fw.bin,ipu6ep_fw.bin}`
- 工作区 `EFI-fix/OC/Kexts/MbeIpu6Cam.kext` + `config.plist`（Kernel.Add 追加启用项；boot-args 加 `-mbeipu-no-d3` 先关闲置 D3hot 便于首次验证）

## 部署 / 诊断 / 回滚

```bash
sudo bash "/Users/hodge/WorkBuddy AI/2026-12-26-19-44-11/scripts/deploy-camera-tgl-v1.sh"
sudo reboot
sudo bash "/Users/hodge/WorkBuddy AI/2026-12-26-19-44-11/scripts/camera-tgl-check.sh"
# 打开相机扩展：系统设置 → 通用 → 登录项与扩展 → 相机扩展 → MateBook E Camera
# 或： open -a MbeIpu6Camera --args --activate-extension
sudo bash "/Users/hodge/WorkBuddy AI/2026-12-26-19-44-11/scripts/rollback-camera-tgl-v1.sh"
```

应急 boot-args：`-mbeipuoff`（完全不加载逻辑）、`-mbeipu-acpi-only`（只解析 ACPI）、`-mbeipu-no-d3`（禁用闲置 D3hot，当前已默认加）。

## 风险 / 待实测点

- 未上机验证；首次启动若驱动在 CSE 认证或 PHY 处失败，看 `sysctl -n debug.mbeipu.fw` / `debug.mbeipu.acpi` / `debug.mbeipu.probe`。
- 本机 PCI `00:19.1`（I2C5，`a0c6`）在 macOS 下未枚举；若后摄 SSDB 指向 I2C5，日志会显示 `[I2C5] PCI device 8086:a0c6 not found`，需进一步确认后摄实际总线（或从 ACPI/BIOS 启用 19.1）。
- 若 `debug.mbeipu.acpi` 显示 csiPort 不是 1/2 或 lanes 不是 4，需要按实际值调整端口/PHY 映射。
- 待验证通过后再考虑上传 GitHub 仓库（同步 `EFI/OC` + 文档）。


## 首轮实机验证与修复（v0.5.2 rev2）

首轮部署（`74232e9e`）已通过：kext 绑定 `IPU0@5`、CSE 认证 PASS（`pkgDate=0x20230925`）、ISYS 上电/MMU/TSC sync/SYSCOM READY、CMIOExtension 注册前后摄、camd socket 就绪。暴露两个问题并在 rev2 修复：

1. **平台检测取错半字**：`configRead32(0x00)` 低 16 位是 vendorID(`0x8086`)，deviceID 在高 16 位。改为 `(id0 >> 16) & 0xFFFF == 0x9A19`，并加 `CLOG("platform detect ...")`。修复后 `debug.mbeipu.probe` 使用 TGL I2C DID 表（I2C1=`a0e9`、I2C2=`a0ea`），`debug.mbeipu.fw` 的 `nports=8 csiIrqs=0x33333333`。此前 `[I2C1] PCI device 8086:51e9 not found` 与取流 `stage=705 err=5`（`fLiveI2c.openBus()` 失败）均由此引起。
2. **GPCL 解析 0/18 组**：反编译本机 DSDT（`\_SB.GINF` / `GADR` / `GPCL` / `GNUM`）确认 GPCL 每组 7 个字段，ACPI pin 基址在 **index 6**（`GNUM()` 用 `GINF(group,6)+member`），而原驱动（2023 款 DSDT）用 index 8 → 越界求值失败。rev2 改为 index 6（保留 index 8 作回退），并在 `debug.mbeipu.acpi` 增加 `GPCL diag`（g0 的 r1/r2/r3、SBRG/ICKP 求值返回与 ICLK 基址）和 `IPU0._DSM ret=` 诊断。
   - PADCFG0 物理地址公式与 DSDT `GPC0()` 一致：`GADR(g,2) + member*0x10`（`GADR(g,2)=GINF(g,0)+SBRG+GINF(g,2)`），驱动原实现正确，仅基址/分组表缺失。
   - 本机有效组 12/18（其余 6 组 `[6]=0xFFFF` 表示未用），前后摄/闪光灯用到的 pin 140/144/357/271/23/268/47/43/45 均落在有效组内。

rev2 产物 sha256：`db074d6270368b5ff1ddf76445812e21b156c4dd41de354d422b7bceb0702efd`（`MbeIpu6Cam.kext/Contents/MacOS/MbeIpu6Cam`）；`mbeipu_camd`/`MbeIpu6Camera.app` 未变。部署脚本 `KEXT_SHA` 已同步。


## rev2 实机验证结果（2026-12-30 12:12 重启后）

全部通过：

- `platform detect`: 平台检测生效（`nports=8 csiIrqs=0x33333333`、I2C 表切到 TGL `a0e9`/`a0ea`）。
- GPCL：`resolved groups: 12 / 18`，DSC0/DSC1/FLM1 共 9 个 GPIO 全部解析到 `0xfd6d0840` 等非零 PADCFG0 物理地址（`GADR(g,2)+member*0x10`，与 DSDT `GPC0()` 一致）。`GPCL diag` 显示 `g0: r1=0x0 padCnt=26 r2=0x0 acpiBase=0x0 r3=0x0 padBase=0xfd6e0700`；`SBRG`/`ICKP` 是 OperationRegion 字段单元，`evaluateInteger` 返回 `0xe00002bc`（不支持），所以 `fIclkBasePhys=0`，但时钟走 `DSC._DSM(82c0d13a)` 成功（ret=0x0），不影响功能。`IPU0._DSM` 返回 success 但值读出 0（类型不是 OSNumber，仅日志用）。
- 传感器探测：前摄 HI846 `chipId=0x0846 PASS`（I2C1 a0e9 @0x20），后摄 S5K3L6 `chipId=0x30c6 rev=0xb000 PASS`（I2C2 a0ea @0x10），AUX（EEPROM/VCM）ack 正常。
- 固件/取流：CSE 认证 PASS（`pkgDate=0x20230925`）、ISYS 上电、MMU、TSC sync、SYSCOM READY；`STREAM_OPEN port=1/2`、`PHY0 MCD D-PHY powerup + x4 READY`、`CSI2-1/2 enabled`、`STREAM_ON OK`、`STREAM_FLUSH ACK`、`STREAM_CLOSE ACK`。
- camd：`Stream STARTED cam=0 3280x2464 (mapped 48758784 B zero-copy ring)`，cam=1 2072x1552 亦启动；CMIOExtension 激活，`system_profiler SPCameraDataType` 可见前后摄。

## rev3：camd Metal 重试（2026-12-30）

- 现象：开机后 camd 由 LaunchDaemon 在 GPU 驱动就绪前启动，`MTLCreateSystemDefaultDevice()` 返回 nil → 日志 `Metal device unavailable — using CPU SoftISP fallback`，整段运行都用 CPU SoftISP（3280x2464 软 debayer 很慢）。
- 修复：`mbeipu_camd.mm` 的 `SoftIspEngine::init(bool logUnavailable)` 支持重入；`processFrame()` 在 `!fUseMetal` 时每 3 秒重试一次（最多 40 次，约 2 分钟），成功后打印 `Metal 2 SoftISP initialized on GPU: ...` 并切回 GPU。
- 新 `mbeipu_camd` sha256 `c36ed8efc77eb460ec6754a26580a0df8e4aa0c578da536dcac99538316c42e7`（kext 未改，仍为 `db074d62…`）。
- 新增 `scripts/camera-tgl-capture.sh`：用 `mbeipu_cli capture front|rear` 直接内核抓 4 帧 → 输出 `.raw/.ppm/.png` 到 `~/Desktop/Camera-Test-<时间戳>/`，并打印 `Capture Result`（frames/SOF/EOF/csiErr/min/max/mean）。


## rev3 抓帧实测（2026-12-30 12:21）

- `mbeipu_cli capture front`：`CAPTURED 4/4 FRAMES (SOF=4 EOF=4 csiErr=0x0 sync=0x0 min=42 max=269 mean=87 nz=126280)`，PNG 为清晰人脸照片 —— **前摄 HI846 全链路成功**。
- `mbeipu_cli capture rear`：`CAPTURED 4/4 FRAMES (SOF=4 EOF=4 csiErr=0x0 sync=0x0 min=61 max=72 mean=64 nz=50246)`；RAW 直方图 60..73（黑电平 64），对比度放大 24× 后能看到天花板风扇/线缆等真实场景 → 后摄 S5K3L6 物理链路通，但**曝光/增益严重不足**（约暗 4–5 档）。
- camd Metal 重试生效：重启后日志 `Metal 2 SoftISP initialized on GPU: Intel(R) Iris(TM) Graphics Uxxx`。
- 待查：S5K3L6 曝光/增益寄存器（0x0202/0x0204）是否按预期生效（用 `--exp 3200 --gain 512` vs `--gain 32` 对比验证）。

## 后摄 S5K3L6 暗帧定位（2026-12-30 12:40）

对照实验（同一场景、同一后摄，raw 以 pedestal=64 计算有效信号）：

| 文件 | exp | gain | 平均信号(>BL) | 说明 |
|---|---|---|---|---|
| rear_lo.raw | 3200 | 32 (1x) | 0.32 | 噪声底（σ=0.62） |
| rear_e100.raw | 100 | 512 (16x) | 1.15 ≈ 纯噪声 | 与 rear_max 相关性仅 0.085，σ=2.96（16x 放大读出噪声）→ **信号确实消失，曝光寄存器 0x0202 生效** |
| rear_max.raw | 3200 | 512 (16x) | 4.60 | 场景信号 |
| rear_bright.raw | 3200 | 512 (16x) | 4.89 | 与 rear_max 场景相同（相关性 0.64，同一桌面），并未换亮处 |

结论修正：**曝光 0x0202 与模拟增益 0x0204 均正常线性生效**（100→3200 信号归零；32→512 增益 16x 线性）。
后摄在最大模拟曝光（exp 3200 × 16x）下信号仅约 4.6 LSB / 959，说明当前场景极暗（约为前摄同房间同增益单位灵敏度下的 1/20，接近平板立在桌面、后摄对着阴影里的桌面/天花板）。
需用户把后摄对准台灯/窗口再抓一帧验证线性响应。

### camd 低光自动数字增益（rev4）
- `resetAeAwb`：后摄 fMaxGain 448→512（16x 满量程），新增 fMaxDig（后摄 16x、前摄 4x）、fDigitalGain=1。
- 新增 `updateDigitalGain()`：仅当 exp 与 gain 均顶满（≥ max-1）且 clipFrac<4% 时，按 `targetLuma/meanLuma` 平滑提升 ISP digitalGain（0.82/0.18），否则衰减回 1.0，不与传感器 AE 环打架。
- `ip.digitalGain = 1.05f * fDigitalGain`。
- 每 3 秒输出 `[AE] cam= exp= gain= dig= luma= fps=` 日志便于诊断。
- 构建：`python3 build.py --sdk /Users/hodge/wxe-build/WhateverXe/MacKernelSDK --out /tmp/mbeipu6cam-tgl-build --no-sync`，camd sha256 `33ee76b974ca2dd8c79bc5629d8a17eda3b05ef6301561e8f7a3a1fcc21f5b7e`，已更新 `camera/release/mbeipu_camd`（kext 未改动，仍为 db074d62…）。

### 对灯复测：后摄硬件完全正常（2026-12-30 13:22）
`capture rear /tmp/rear_lamp --frames 2 --exp 3200 --gain 512`（后摄对准桌面台灯）：
- CLI：`min=116 max=1023 mean=931`；SoftISP：`rawMin=71 rawMax=1023 rawMean=851.3 p01=188 p995=1023`；
- raw 统计：p50=1023、57.8% 像素饱和、mean 850.8（对比暗桌面场景 mean 68、信号 4.6 LSB）。
- 预览图：桌面/线缆/植物被灯照得完全过曝发白，画面结构清晰。
→ 结论：S5K3L6 曝光 0x0202、增益 0x0204、D-PHY/CSI2、ISP 链路全部正常；之前"极暗"确为场景光照不足（后摄对着阴影中的桌面，非硬件/寄存器问题）。
→ camd rev4（33ee76b9…）已由用户复制到 /Library/Application Support/MbeIpu6Cam/ 并 kickstart，日志确认 `Metal 2 SoftISP initialized on GPU` + `Listening on /var/run/mbeipu_camd.sock`。下一步：验证 CMIOExtension 实时预览（前后摄）与 [AE] 日志。

### 实时取流验证（CMIOExtension / camd，2026-12-30 17:42）
`/var/log/mbeipu_camd.log`（camd rev4，GPU Metal SoftISP）：
- 后摄 cam=1：`Stream STARTED cam=1 2072x1552`，`[AE] cam=1 exp=3200 gain=512 dig=7.58 luma=23.1 fps=30.0` —— AE 推满模拟曝光+16x 模拟增益后自动数字增益 7.58x 补足到目标亮度，**实时 30.0 fps**；
- 前摄 cam=0：`Stream STARTED cam=0 3280x2464`，`[AE] cam=0 exp=2510 gain=220 dig=3.57 luma=48.4 fps=29.9`，随后正常场景 `exp=1800 gain=48 dig=1.00`，**实时 29.9~30.0 fps**；
- 客户端分辨率切换 1920×1080 ↔ 1280×720 正常（`Client fd=8 START cam=0/1 ...`）。
- 结论：前后摄均已通过 CMIOExtension 以 30fps 实时出图，AE/AWB/低光数字增益闭环正常，macOS 相机可用。

### rev5：后摄方向修正（上下颠倒 → 180° 旋转，2026-12-30 17:45）
- 现象：后摄 S5K3L6 画面上下颠倒（后摄传感器相对前摄 HI846 贴装旋转 180°）。
- 改动：`MbeCamClientCmd.flags` 新增 bit 2 = `flipY`；camd ISP（Metal 与 CPU 两条路径）`IspParams` 增加 `flipY`，`evalOutRgb/evalRgb` 对输出行 `oy` 做 `outHeight-1-oy` 翻转；后摄以 `flags = 1|4 = 5`（mirrorX + flipY = 旋转 180°）启动。
  - `MbeIpu6Camera.app`：前摄 `1`（镜像）、后摄 `5`；
  - `CMIOExtension`：后摄 `5`、前摄 `0`（系统相机应用里后摄同样转正）；
  - `mbeipu_cli`：`debayerToPpm` 增加 `rotate180`，后摄 PPM 预览按 180° 输出（行倒序 + 像素倒序，fseek 写回对应行）。
- 构建：camd `556956fb…`、cli `cfca09b7…`、app `6f825ff1…`、ext `b4e7aaeb…`（kext 未改动，仍 db074d62…）。
- 备注：若部署后发现画面上下已正但左右镜像（桌面垫文字反了），把后摄 flags 由 `5` 改为 `4`（仅 flipY）即可。

### rev6：后摄方向最终定案（扩展侧 flipY-only，2026-12-30 18:00）
- 关键发现：系统摄像头扩展实际运行在 `/Library/SystemExtensions/<UUID>/` 暂存副本，替换 `/Applications/MbeIpu6Camera.app` 不会更新它；改扩展必须走 App 内 `Uninstall Extension` → `Install / Activate System Camera Extension`（或 `systemextensionsctl`）让系统重新暂存。
- 方向结论（实测对照）：后摄 S5K3L6 物理上是 180° 旋转（App 传 flags=5=mirrorX|flipY 时文字可读）；但 **照片 Booth / FaceTime 会把摄像头画面水平镜像后再显示**，所以扩展对后摄传 `flags=4`（仅 flipY），经查看器镜像后正好是正向。
  - `MbeIpu6Camera.app`：前摄 1、后摄 5；
  - `CMIOExtension`：前摄 0、后摄 4。
- 新构建：ext `3d411ea7…`、app `6af37b62…`（camd `556e2aef…`、cli `cfca09b7…` 不变，kext 仍 `db074d62…`）。
- 部署确认（2026-12-30 18:04）：新扩展已在 `/Library/SystemExtensions/1A9B7F1A-…/` 激活（哈希 `3d411ea7…`），照片 Booth 后摄方向正常（用户确认“看上去正常了”）；AE 日志正常（场景明暗变化时 exp/gain 自动跟随，30 fps）。摄像头移植验收完成。

### rev7：可见命名改为 MateBook E 2022（DRC-WXX）2026-12-30 18:15
- 扩展设备 model：`Huawei MateBook E 2022 (DRC-WXX) HI846 (IPU6)` / `Huawei MateBook E 2022 (DRC-WXX) S5K3L6 (IPU6)`；provider name `MateBook E 2022 IPU6 Camera`；manufacturer `Huawei / Intel IPU6 (OpenSource macOS Driver)`。
- App 窗口标题 `MateBook E 2022 Intel IPU6 Camera`；Info.plist `NSSystemExtensionUsageDescription` 同步改为 2022。
- kext sysctl 节点描述 `Huawei MateBook E 2022 (DRC-WXX) Intel IPU6 Camera Driver (TGL port)`。
- 新构建：kext `80e0a25b…`（deploy 脚本 KEXT_SHA 已更新）、ext `1d48cf59…`、app `7d41f634…`（camd `556e2aef…`、cli `cfca09b7…` 不变）。Bundle ID / UUID / MachService 均未改，不影响系统扩展注册。
