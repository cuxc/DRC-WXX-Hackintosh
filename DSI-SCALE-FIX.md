# 内置 MIPI DSI 屏多分辨率缩放修复（`REL-DSI-SCALE`）

> 对应 `WhateverXe` 二进制 SHA-256：`0ffa30accc891d95752a7de62d21a0ce271080a9ee1ab13a9f41846803de4fdb`（源码见 `src/kern_xe.cpp`）

## 现象
内置 12.6" 2560×1600 MIPI DSI OLED 屏在 macOS 中只能正常显示 `1280×800`（HiDPI）/ `2560×1600` / `2560×1400`，
选择其它分辨率时只有左上角一块有画面，右下角全黑。

## 根因
1. CoreDisplay 送来 40 条 detailed timing（`horizontalActive/verticalActive` 恒为 2560×1600，`horizontalScaled/verticalScaled`
   为逻辑 framebuffer 尺寸，`reservedA[0]` 为模式 ID `0x80001000+i`）。旧版 DRC 钩子用单条 `0x10000` timing 覆盖
   `fb+0x4260`、丢弃整个列表、`validateDisplayMode` 强转 `0x10000`，导致 `computeTransformAndSetDimensions` 永远走
   非缩放分支。
2. `drcWrapHwSetMode` 绕过原 `hwSetMode`，`AppleIntelScaler::setupPipeScaler()/programPipeScaler()` 从未执行 →
   Pipe A 源尺寸固定 2560×1600、scaler 未使能，而 plane 按逻辑分辨率配置 → 只亮左上角。
3. `drcPopulatePipeACache` 反复把 2560×1600 常量写回缓存。

## 修改（`src/kern_xe.cpp`）
- `drcWrapSetDetailedTimings` 透传列表并取 `reservedA[0] >= 0x80000000` 的首项为真实模式；`drcEffectiveMode` 按
  `mode & 0x3FF` 映射到列表索引；`drcWrapValidateMode` / `drcWrapGetModeInfo` / `drcWrapGetCurrentMode` 使用真实模式，
  annotate 失败时补齐 `ModeInformation` 字段；`drcEnsureFixedMode` 仅在列表为空时回退 `0x10000`。
- `drcWrapHwSetMode`：读取 `fb+0x4320/0x4324`（hScaled/vScaled）、`fb+0x4328/0x432C`（hActive/vActive）、
  `fb+0x4338`（flags）；缩放条件 `(flags & 2) && 64 <= hScaled <= hActive && vScaled <= vActive && 两者不等`。
  按逻辑尺寸计算 `pitch/stride/PIPE_SRCSZ/PLANE_SIZE`，并直接编程 Pipe A scaler：
  - 缩放：`PS_CTRL_1A(0x68180) = (old & 0x705FFEFF) | 0x80000000`、`PS_HPHASE_1A(0x68194) = 0`、
    `PS_WIN_POS_1A(0x68170) = 0`、`PS_WIN_SZ_1A(0x68174) = 2560×1600`；
  - 非缩放：`PS_CTRL_1A(0x68180) &= 0x7FFFFFFF`；
  - 两者都写 `PIPE_SRCSZ_A(0x6001C)`、`PLANE_SIZE_1_A(0x70190)`、`PLANE_STRIDE_1_A(0x70188)`。
- `drcPopulatePipeACache` 动态化 source/plane 尺寸，不再写死 2560×1600。
- 诊断：发布 `DRCModeDiag`（48×u32）；`DRCLiveHPD` 追加 `0x6001C / 0x60020 / 0x68180 / 0x68170 / 0x68174 / 0x68194 / 0x68188 / 0x60000`。

## 验证结果（HUAWEI MateBook E 2022 / Tahoe 26.7.3）
- 1920×1200 缩放模式：`DRCModeDiag` `scaling=1 flags=0x2 hScaled=1920 vScaled=1200 hActive=2560 vActive=1600
  stride=0x3c pitch=0x1e00`；寄存器 `0x68180=0x80000200`、`0x68174=0x0A000640`、`0x6001C=0x077F04AF`、
  `0x70190=0x04AF077F`、`0x70188=0x3C`；画面铺满整屏。
- 实测 960×600 / 1024×640 / 800×600 / 800×500（HiDPI，2x）与 1600×1200 / 1600×1000 / 2048×1280 等所有 1x 模式均可正常显示。
- 回归 1280×800 HiDPI（pixel 2560×1600，mode `0x80001000`）：`scaling=0`、`0x68180=0x00000200`（bit31 清）、
  `0x6001C=0x09FF063F`、`0x70188=0x50`、`0x70190=0x063F09FF`，正常；蓝牙 BLE 鼠标唤醒回连不受影响。

## 切换分辨率工具
`tools/drcmode.c`（CoreGraphics 枚举/切换，支持 HiDPI 完整列表）：
```bash
clang -O1 -o /tmp/drcmode tools/drcmode.c -framework CoreGraphics -framework CoreFoundation
/tmp/drcmode              # 列出全部 68 条模式（含 HiDPI 重复项）
/tmp/drcmode set1 20      # 去重列表索引（26 项）
/tmp/drcmode setid 80001011   # 按 IODisplayModeID 切换（0x80001011 = 1920×1200 缩放）
```
注：`setid 0x80001011` 会命中该 ID 的首个条目（HiDPI 960×600@2x，像素 1920×1200），与 1920×1200@1x 共用同一硬件 timing。

## 备注
- 曾尝试通过 `/Library/Displays/.../DisplayVendorID-5cb8/DisplayProductID-d510` 的 `scale-resolutions` override
  追加高于 1280×800 的 HiDPI（超采样缩小）及 16:9 / 4:3 等比留边模式，后已全部撤回，仅保留本文件描述的 v1 方案。
