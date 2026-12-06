# PR / Issue: Tiger Lake — Enable HBR3 (8.1 Gbps, `rate == 30`) on Dekel PHY DP-Alt and Legacy TC Ports

> **Target Repository**: `b00t0x/WhateverXe` (base: `0.8.6` / `codex/next-release`)  
> **Companion Patch**: [`01_tgl_dekel_hbr3.patch`](01_tgl_dekel_hbr3.patch)

---

## Summary

Allow DisplayPort 1.4 **HBR3 (`8.1 Gbps`, `rate == 30` / `0x1E`)** alongside RBR (`6`), HBR (`10`), and HBR2 (`20`) in the Tiger Lake Dekel PHY signal-level and DDI buffer symbol-count handlers:

1. `WhateverXe/kern_tgl_port_map.hpp` (`TGLDPAltSignal::program`)
2. `WhateverXe/kern_xe.cpp` (`XE::wrapTGLSignalLevels` — legacy TC path)
3. `WhateverXe/kern_xe.cpp` (`XE::wrapTGLPortWriteReg` — `DDI_BUF_CTL` symbol count calculation: `(30 * 27 + 9) / 10 = 81`)
4. Contract test updates: `tests/tgl_port_map_fixture.cpp` and `tests/tgl_dkl_signal.py`

---

## Motivation & Root Cause

In `WhateverXe 0.8.6`, Tiger Lake Dekel PHY signal programming was guarded to `{6, 10, 20}` (originally scoped to the three 8b/10b rates observed on MI646):

- When a Tiger Lake system connects an HBR3-capable USB-C DP-Alt sink or 2-lane USB-C + USB 3.1 dock (e.g., Pin Assignment D with 2 DP lanes), macOS `AppleIntelTGLGraphicsFramebuffer` attempts DisplayPort link training at **HBR3 (`0x1E` = 8.1 Gbps/lane × 2 lanes = 12.96 Gbps net)** to drive high-refresh modes such as **2560×1440 @ 120 Hz (30-bit)**.
- Because `TGLDPAltSignal::program` rejects `rate == 30` and returns `false` (`kIOReturnNotReady`), every HBR3 link-training attempt fails immediately (`0xE00002BC`, DPCD `0x202 = 0x00`), forcing macOS to fall back to HBR2 (`5.4 Gbps × 2 = 8.64 Gbps`), capping the display at `2560×1440 @ 60 Hz`.

### Reference Alignment (Linux `i915` & Existing WhateverXe ADL-S/Display13 Paths)

- In Linux `i915` (`drivers/gpu/drm/i915/display/intel_ddi_buf_trans.c`, `tgl_get_dkl_buf_trans_dp()`), Tiger Lake Dekel PHY selects `_tgl_dkl_phy_trans_dp_hbr2` for **both HBR2 (`540000`) and HBR3 (`810000`)** — i.e., `rate > 10` (`rate == 20` and `rate == 30`) uses the exact same 10-entry voltage-swing / pre-emphasis table already present in `TGLDPAltSignal::program` and `XE::wrapTGLSignalLevels`.
- In `WhateverXe` itself, `adls_clock_native_fixture.cpp` and `display13_combo_clock.py` already exercise `{6, 10, 20, 30}`.
- In `XE::wrapTGLPortWriteReg`, the existing formula `symbols = (rate * 27 + 9) / 10` evaluates to `81` for `rate == 30` (`8.1 Gbps`), matching the 8b/10b link-rate encoding.

---

## Hardware Verification

- **System**: Huawei MateBook E 2022 (`DRC-WXX`), Intel Core i5-1130G7 (Tiger Lake-UP4), Iris Xe (`0x9A40`, 80 EU)
- **OS**: macOS 26.7.3 (Build `25G342`) with `WhateverXe 0.8.6` + `WhateverXe-Graphics 0.4.5`
- **External Path**: Single USB-C / Thunderbolt 4 port (TC1 / DDI4, FIA Pin Assignment D: 2 DP lanes + USB 3.1) → USB-C to HDMI 2.0/2.1 dock → 2560×1440 @ 144 Hz monitor (uncompressed, no DSC)

### Before Patch (`WhateverXe 0.8.6`)
- `TGLTrainingPort4Last1`: HBR3 (`0x1E`) training failed (`0xE00002BC`, DPCD `0x202 = 0x00`) because `TGLDPAltSignal::program` returned `false` (`kIOReturnNotReady`).
- Link fell back to HBR2 (`0x14`) × 2 lanes; maximum selectable refresh rate was **2560×1440 @ 60 Hz**.

### After Patch
- `TGLTrainingPort4Last1`: HBR3 (`0x1E`) × 2 lanes succeeded on the **first attempt (`result = 0x00000000`)**.
- Live registers:
  - `0x1638A0 (DFLEXDPSP) = 0x00001033` (2 DP lanes assigned, `TC1_LIVE_STATE_TC = 1`)
  - `0x163890 (DFLEXDPPMS) = 0x00000001`, `0x163894 (DFLEXDPCSSS) = 0x00000001`, `0x1638C0 (DFLEXPA1) = 0x00000003`
  - `0x046000 (CDCLK_CTL) = 0x00380518` (`652.8 MHz`)
  - `0x064300 (DDI_BUF_CTL_TC1) = 0x80005202`
- `system_profiler SPDisplaysDataType`: **`2560 x 1440 @ 120.00Hz`, 30-Bit Color (`ARGB2101010`), Online: Yes** (2-lane HBR3 without DSC mathematical ceiling for 8/10-bit RGB; cold-unplugged hotplug also verified).

| External TC1 DP-Alt → HDMI (`2560×1440 @ 120 Hz` via 2-Lane HBR3) | Simultaneous Dual-Display (Internal MIPI DSI OLED + External DP-Alt) |
|---|---|
| ![External DP-Alt 2560x1440 @ 120Hz Displays Panel](images/fig7_dp_alt_hbr3_2560x1440_120hz.jpg) | ![Simultaneous Internal MIPI DSI + External DP-Alt Dual Display](images/fig6_dual_display_mipi_dsi_and_dp_alt.jpg) |

---

## Test Contract Updates Included in Patch

Per `AGENTS.md` and `tests/README.md`:
- `tests/tgl_port_map_fixture.cpp`:
  - Expand `TGLDPAltSignal::program` and `PortFixture` rate loops from `{6, 10, 20}` to `{6, 10, 20, 30}`.
  - Update the invalid-rate boundary rejection assertion from `30` to `40` (an invalid 8b/10b rate) so the out-of-range guard remains tested.
- `tests/tgl_dkl_signal.py`:
  - Expand the donor CPU replay loop from `{6, 10, 20}` to `{6, 10, 20, 30}` (relying on `oracle[rate > 10]` which selects `_tgl_dkl_phy_trans_dp_hbr2`).
  - Update the invalid-rate passthrough check from `30` to `40`.

### Tested Boundaries & Omissions
- Hardware-verified on **TC1 DP-Alt mode (`mode == 3`)** at HBR3 (`rate == 30`) × 2 lanes on Tiger Lake-UP4 (`0x9A40`).
- Legacy fixed TC (`mode == 4`) at HBR3 (`rate == 30`) was not hardware-tested on this laptop (it has no legacy TC port) and is covered by the Linux table contract and donor CPU replay test.
- Please run `python3 tools/test.py` on the integration host to confirm all CPU tests pass with the updated fixtures.
