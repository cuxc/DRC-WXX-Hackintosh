# WhateverXe (`wxe`) 上游提交材料说明

本目录整理了在 **Huawei MateBook E 2022 (`DRC-WXX`, Tiger Lake-UP4 `i5-1130G7` / Iris Xe `0x9A40`)** 上适配 macOS Tahoe 26.7.3 期间沉淀出的 **3 份可直接提交给上游的独立贡献**，严格遵守 `b00t0x/WhateverXe` 的 `AGENTS.md` 与 `.github/ISSUE_TEMPLATE/report.yml` 规范（已去除所有个人标识、设备私密信息与机型无关补丁）。

---

## 文件清单与提交指引

| 序号 | 文件 | 目标仓库 | 建议提交形式 | 价值与优先级 |
|---|---|---|---|---|
| 1 | [`01_PR_TGL_Dekel_HBR3_81Gbps.md`](01_PR_TGL_Dekel_HBR3_81Gbps.md) + [`01_tgl_dekel_hbr3.patch`](01_tgl_dekel_hbr3.patch) | `b00t0x/WhateverXe` | **Pull Request**（或附 patch 的 Issue） | ⭐⭐⭐ **最推荐优先提交**：仅改动 4 个文件共 8 行（含上游要求的 `tgl_port_map_fixture.cpp` 与 `tgl_dkl_signal.py` 单元测试契约更新），可直接解锁 Tiger Lake Type-C DP-Alt **HBR3 (8.1 Gbps)**（实测 2-Lane 拓展坞从 2K@60Hz 跃升至 2K@120Hz 30-bit） |
| 2 | [`02_ISSUE_TGL_DualLink_MIPI_DSI_Support.md`](02_ISSUE_TGL_DualLink_MIPI_DSI_Support.md) | `b00t0x/WhateverXe` | **Feature Request / Hardware Report Issue** | ⭐⭐⭐ 完整沉淀 **Tiger Lake (`Display12`) 双通道 Command-Mode MIPI DSI** 的 UEFI 寄存器快照与 5 大硬件不变量（含与上游 `display13_dbuf.cpp` 同源的 `PLANE_SURFLIVE_1A == 0` 光标 DBUF 重叠死锁根因、`0x6B034` 主从周期刷帧、`0x6B0D0` 信用位域修正），为上游扩展 Display12 MIPI DSI 提供第一手真机规格 |
| 3 | [`03_ISSUE_TGL_VADriver_VAME_Filename_Mismatch.md`](03_ISSUE_TGL_VADriver_VAME_Filename_Mismatch.md) | `b00t0x/WhateverXe-Graphics` | **Bug Report Issue** | ⭐⭐ 精准定位 `WhateverXe-Graphics 0.4.5` 中 `AppleIntelTGLGraphicsVADriver.bundle` 硬编码查找 `AppleIntelICLGraphicsVAME.bundle`（少写 `LP`）导致 `ME not loaded` / `flow_KE1 getParam 7` 的明确 Bug |

---

## 快速应用 Patch（本地复现/提 PR 用）

```bash
git clone https://github.com/b00t0x/WhateverXe.git
cd WhateverXe
git checkout codex/next-release   # 或 v0.8.6
git apply /path/to/01_tgl_dekel_hbr3.patch
python3 tools/test.py
python3 tools/build.py --release --output build/RELEASE
```

> **注意（符合上游 `AGENTS.md` 规范）**：本机的华为 EC 功耗墙解锁、华为 `12d1:10b8` 磁吸键盘/触控板/触屏驱动、以及 `VoodooHDA` 4 扬声器声道重映射均属于机型特定补丁，**不应**混入 `WhateverXe` 上游 PR，已全部剥离。
