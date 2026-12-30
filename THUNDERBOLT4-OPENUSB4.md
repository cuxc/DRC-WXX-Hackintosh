# 雷电 4 / USB4 原生驱动（OpenUSB4 v0.12.0）

> 适用机型：HUAWEI MateBook E 2022（`DRC-WXX`，Tiger Lake-UP4 `i5-1130G7`）  
> 驱动来源：[yuanshuai2017/OpenUSB4](https://github.com/yuanshuai2017/OpenUSB4) `v0.12.0`（BSD-3-Clause）  
> 部署日期：2026-12-30

## 一、硬件与问题

| 项 | 值 |
|---|---|
| 雷电 4 NHI（主机接口） | `00:0d.2`，ACPI 名 `TDM0@D,2`，PCI ID **`8086:9a1b`**（Tiger Lake 集成 USB4 Host Router，固件 ICM 模式） |
| 雷电根端口 TRP | `00:07.0` `TRP0@7` = `8086:9a23` |
| 雷电 xHCI | `00:0d.0` `TXHC@D` = `8086:9a13`（`AppleUSBXHCIPCI`，USB 口映射见 `DRC-USBMap-Tahoe.kext`） |
| 此前状态 | 系统未加载 `IOThunderboltFamily`，`system_profiler SPThunderboltDataType` 报 `No hardware was found`，`00:0d.2` 无驱动 |

## 二、改动内容

1. `EFI/OC/Kexts/OpenUSB4.kext`：v0.12.0 发布包（`OpenUSB4-v0.12.0.zip` SHA-256 `94f13445728b24bc4f457cb19488d57aa50658110af17f0f89a9fdef88e3b1ac`；二进制 `Contents/MacOS/OpenUSB4` SHA-256 `9850ce1f51971160548999c575b01a28819f04bac894b1ae2bc56f52a7c4d054`）。
2. `EFI/OC/config.plist`：`Kernel → Add` 末尾追加启用项 `OpenUSB4.kext`（`ExecutablePath = Contents/MacOS/OpenUSB4`，`PlistPath = Contents/Info.plist`）。
3. **无其它改动**：Tiger Lake 集成平台不需要雷电 SSDT / ACPI 补丁、不改 `DeviceProperties`、不改 `boot-args`、不装 `/Library/Extensions`；该 kext 只依赖 Apple 原生 kext（`OSBundleLibraries` 无 Lilu）。

OpenUSB4 的 `IOPCIMatch` 含 `0x9a1b8086`（`IOProbeScore = 1000`），`OSBundleRequired = Root`，与本机既有 kext 无冲突。

## 三、启动后验证（2026-12-30，macOS 26.7.5 / 25G450）

- `kextstat`：`io.github.yuanshuai2017.OpenUSB4 (0.12.0)` 已加载；**没有** `IOThunderboltFamily`。
- OpenUSB4 节点（`ioreg -l -w0 -c OpenUSB4`）关键属性：

| 属性 | 值 |
|---|---|
| `Stage1_Platform` | `Tiger Lake USB4 Host Router` |
| `Stage2_ICM_Mode` | `firmware_icm` |
| `Stage2_ICM_DriverReady` | `ok flags=0x22 slevel=0 proto=3 rtd3=0 acl=28 nvm=0x41004100 did=0x9a1b` |
| `Stage2_ICM_NVM_Auth` | `done` |
| `Stage2_HostRouter` | `ICM VID=0x8087 DID=0x9a1b up=7 rev=0x01 en=1 ver=0x20` |
| `Stage2_HostRouter_Status` | `ok` |
| `Stage3_PlatOSC_Q0_Sup / Q0_Sts` | `0x00040006` / `0x00000000` |
| `Stage5_PCI_PM_D3` | `enabled` |
| `Stage6_TBReport` | `published` |
| `Stage7_NetController` / `Stage7_NetEnableGate` | `started` / `enabled` |
| `Stage8_Link` | `sw_en=1 up=7 cmuv=0x10`，`s0L0:p1 / s0L1:p2 / s1L0:p3 / s1L1:p4` 均 `st=7(UNPLUGGED) spd=0x8`（未插线） |

- `system_profiler SPThunderboltDataType`：
  - `Thunderbolt/USB4 Bus`：Vendor `Intel`，Device `MacBook Pro`，UID `0x8087F0F1F7A35B90`，Route String 0，Domain UUID `8087F0F1-8087-4A1B-87A3-5B904F553430`
  - 端口 1 / 2：`Status: No device connected`，`Link Status: 0x101`，`Speed: Up to 40 Gb/s`，`Receptacle: 1 / 2`
- 雷雳网桥：`ifconfig -l` 出现 `bridge0`，`ifconfig bridge0` 为 `UP,RUNNING,SIMPLEX,MULTICAST`。

## 四、尚未验证（缺外设）

当前没有雷电 4 外设/雷电线，**PCIe 隧道、热插拔、双口换插、雷雳网桥对端连通均未实测**。有设备后可用 `tb4-check.sh`（插线前后各跑一次对比）：

```bash
ioreg -l -w0 -c OpenUSB4 | grep -E '"Stage8_Link|"Stage7_'
system_profiler SPThunderboltDataType
system_profiler SPPCIDataType | grep -iE -B1 -A5 "thunderbolt|nvme|9a2[0-9a-f]|9a3[01]"
ifconfig bridge0
```

预期：`Stage8_Link` 中对应端口由 `st=7(UNPLUGGED)` 变为已连接（`up=` 变化、`spd=` 40 Gb/s 档）；外置 NVMe 盒应出现在 `SPPCIDataType`（期望 `8.0 GT/s x4`）；直连另一台雷雳主机时 `bridge0` 出现对端链路。

## 五、应急开关（boot-args）

| 参数 | 作用 |
|---|---|
| `-openusb4_off` | 完全跳过 OpenUSB4 加载（兼容旧参数 `-lnlusb4_off`） |
| `-openusb4_nonet` | 只关雷雳网桥 `bridge0`，保留 PCIe 隧道 |
| `-openusb4_noe2e` | 关 ThunderboltIP 接收环 NHI 硬件端到端流控 |
| `-openusb4_nobridge` | 关独立 Maple Ridge 的 `PCI-Thunderbolt` 注入钩子（本机集成平台用不到） |

回滚：从 `EFI/OC/Kexts/` 删除 `OpenUSB4.kext` 并去掉 `config.plist` 中对应 `Kernel → Add` 条目即可。
