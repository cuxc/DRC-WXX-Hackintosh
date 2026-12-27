# Intel AX201 蓝牙 BLE 鼠标唤醒不回连 — 根因与修复（IntelBTPatcher / IntelBluetoothFirmware 2.5.4 + WhateverXe 2 字节补丁）

> 机型：HUAWEI MateBook E 2022 (`DRC-WXX`) · macOS Tahoe 26.7.x (`Darwin 25.6.0`)  
> 网卡：Intel AX201 CNVi（蓝牙 USB `8087:0026`，挂 `HS10`）  
> 鼠标：HUAWEI CD23（BLE 5.0，`D8:6C:EB:62:C0:63`）  
> 修复日期：2026-12-26

---

## 一、问题现象

- 蓝牙鼠标（BLE HID）在**睡眠/合盖唤醒后不自动回连**；更严重时**空闲省电断开后再也连不上**，必须「忽略设备 → 重新配对」才能恢复。
- 日志特征：LE 链路能建立（`LE_READY_CONNECTION_COMPLETE`），但永远到不了加密完成：
  - `Failed to set prioritization threshold` / `HCI expected event 8 … LE_START_ENCRYPTION … STATUS 634`
  - `Failed to encrypt connection STATUS 634` → `BLE Disconnected … reason 762` → `Retrying` → `Encryption is now disabled`
  - 7 天日志里 `Encryption is now enabled` 只在重新配对成功时出现过 1 次。

## 二、根因（两层）

### 1. 主因：`IntelBTPatcher 2.5.0` 缺少 Tahoe 的 BLE 事件注入

`IntelBTPatcher 2.5.0` 构建于 2026-03-10，早于上游（`lshbluesky/IntelBluetoothFirmware`）针对 Tahoe 的 BLE 修复：

- Intel 固件在 Tahoe 下不会主动上报 `LE PHY Update Complete` / `LE Data Length Change`，`bluetoothd` 的 ready 状态机卡在 `LE_READY_WAIT_FOR_LENGTH` / `LE_READY_CONNECTION_COMPLETE`，加密握手永远无法启动（上游 issue #514）。
- **v2.5.4**（2026-12-05）为这两个 HCI 事件注入合成应答（假 `LE PHY Update Complete` + `LE Data Length Change 27/328`），并允许控制器 USB 空闲挂起。

### 2. 升级 2.5.4 后触发的次生问题：Lilu `routeMultiple` 冲突 → 开机 panic

直接把两个 Intel 蓝牙 kext 换成 2.5.4 会**无法进系统（循环回到 OpenCore 选择界面）**：

```
panic(cpu 0): Lilu patcher: @ previous plugin had short jump type on a multiroute function, this is not allowed
backtrace: Lilu KernelPatcher::routeMultiple <- com.zxystd.IntelBTPatcher(2.5.4) CIntelBTPatcher::processKext
```

原因：本项目的 Stage 6N 版 `WhateverXe`（`src/kern_xe.cpp` 的 `drcProcessHIDKext` → `kextDRCHIDPair[1]` 分支，约 L1400–L1404）用 `routeMultiple` 路由了 `IOUSBHostFamily` 的两个函数做 USB 诊断计数：

- `__ZN18IOUSBHostInterface8copyPipeEh`
- `__ZN13IOUSBHostPipe2ioEP18IOMemoryDescriptorjP19IOUSBHostCompletionj`

而 `IntelBTPatcher 2.5.4` 为注入 LE 事件又路由了同样这两个函数（2.5.0 只路由 `IOUSBHostDevice::deviceRequest` 的另一个重载，不冲突）。Lilu 1.7.3 不允许同一函数被第二个插件再次 `routeMultiple`，于是 panic。

## 三、修复内容（仅 EFI 文件，`config.plist` 与 boot-args 均无需改动）

| 文件 | 变更 | 二进制 SHA-256 |
|---|---|---|
| `EFI/OC/Kexts/IntelBTPatcher.kext` | 2.5.0 → **2.5.4**（`lshbluesky/IntelBluetoothFirmware` 分支，2026-12-05，Tahoe 原生构建） | `5df17e5d155b3c75e71bae9a454d3a9d1b0d70ee7f311133adeb0c9be11646e4` |
| `EFI/OC/Kexts/IntelBluetoothFirmware.kext` | 2.5.0 → **2.5.4**（支持设备表不变，含 AX201 `8087:0026`） | `1c6c82a4cff1eab860e3af87584f3b42ab5924444b251aab1e41d2557228c1a4` |
| `EFI/OC/Kexts/WhateverXe.kext/Contents/MacOS/WhateverXe` | Stage 6N 原版 + **2 字节兼容补丁**（文件偏移 `0x124774`、`0x124798`，两条符号名首字符 `_` → `X`） | `d83be8cccfa85d9ab3f2f508e9958664dc009b3ac8056f498f3d6b8261787d1e` |
| `EFI/OC/Kexts/BlueToolFixup.kext` | 保持 2.7.3 不变 | — |

- `WhateverXe` 的补丁让 Lilu 找不到那两条符号，`routeMultiple` 直接放弃这两条路由，仅损失 `drcUSBPipe` 诊断计数（显示 / 触控 / 键盘 / 音频 / 功耗控制均不依赖它）；`IntelBTPatcher 2.5.4` 即可独占这两个函数。
- `config.plist` 中 `Kernel.Add` 顺序（`Lilu → WhateverXe → BlueToolFixup → IntelBTPatcher → IntelBluetoothFirmware`）、`-ibtcompatbeta` boot-arg、`bluetoothExternalDongleFailed` / `bluetoothInternalControllerInfo` NVRAM 项保持原样。

### 复现补丁 / 重新编译 WhateverXe 时

仓库附带 `tools/patch_whateverxe_for_intelbt.py`，可对 Stage 6N 原版（SHA-256 `d7b165d247a6c4ed7ac262e2d4acd0c720cf569be2349177e2d491e253d057c9`）一键复现该 2 字节补丁并校验输出哈希：

```bash
# 检查当前 EFI 里的 WhateverXe 状态（patched / unpatched）
python3 tools/patch_whateverxe_for_intelbt.py --check EFI/OC/Kexts/WhateverXe.kext/Contents/MacOS/WhateverXe

# 用未补丁的原版生成补丁版
python3 tools/patch_whateverxe_for_intelbt.py <unpatched-WhateverXe> WhateverXe.patched
```

如果日后自行重新编译 `WhateverXe`（见 `src/kern_xe.cpp`），有两个等效选择：
1. 在 `src/kern_xe.cpp` 的 `kextDRCHIDPair[1]` 分支里删掉 `r3`（`copyPipe`）与 `r4`（`io`）两条 `RouteRequest` 后重新编译；或
2. 编译完用上面的脚本给二进制打 2 字节补丁。

> ⚠️ **红线**：只要使用 `IntelBTPatcher 2.5.4`，就**不能**搭配未补丁的 Stage 6N 版 WhateverXe，否则必现上述 Lilu panic 无法开机。

## 四、验证结果（实机，macOS Tahoe 26.7.5 / 25G450）

- 加载版本：`WhateverXe (0.8.6)` + `IntelBTPatcher (2.5.4)` + `IntelBluetoothFirmware (2.5.4)` + `BlueToolFixup 2.7.3`。
- 开机自动回连旧绑定（无需删除重配）：

```
Le topology ready-state: LE_READY_CONNECTION_COMPLETE, enc-state: OFF
Encryption is now enabled for device "055D6A50-…"          ← 修复前 24h 全是 STATUS 634
Device ready - {devicename: HUAWEI  Mouse, result: 0}
Data Length Changed for central lmhandle 00000E01: Tx [27 -> 27, 328], Rx [27 -> 27, 328], ready-state: idle, phy-ready 1
Le topology ready-state: LE_READY_IDLE, enc-state: ON
```

- 鼠标空闲省电断开（`reason 719, encryptionPending 0`）后多次自动回连成功，每次约 0.3 s 内完成 `Encryption is now enabled` → `Device ready` → `Data Length Changed 27/328`，全程无 `STATUS 634` / `reason 762`。
- 整机睡眠 → 唤醒后 bluetoothd 无断连/重加密事件，LE 链路直接保留，`system_profiler` 显示 HUAWEI Mouse 仍 Connected、电量 100%。
- 同时建议的电源设置（降低 DarkWake 反复上电）：`sudo pmset -a powernap 0 tcpkeepalive 0 womp 0 proximitywake 0`。

## 五、回滚

把 `EFI/OC/Kexts/` 下以下三个文件恢复为提交 `05992b6`（Stage 6N）的版本即可（`git checkout 05992b6 -- EFI/OC/Kexts`）：

- `IntelBTPatcher.kext`、`IntelBluetoothFirmware.kext` 回到 2.5.0
- `WhateverXe.kext/Contents/MacOS/WhateverXe` 回到未补丁原版（SHA-256 `d7b165d2…`）

> 注意：回滚 Intel 蓝牙 kext 到 2.5.0 时必须同时回滚 WhateverXe（2.5.0 与未补丁 WhateverXe 本来就不冲突）；反之，2.5.4 与补丁版 WhateverXe 必须成对出现。
