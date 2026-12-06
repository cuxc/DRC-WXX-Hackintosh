# Feature Request & Hardware Report: Tiger Lake (`0x9A40`) Dual-Link Command-Mode MIPI DSI Support

> **Target Repository**: `b00t0x/WhateverXe` (formatted per `.github/ISSUE_TEMPLATE/report.yml`)

---

## Issue Template Fields

- **Pre-submission check**: [x] I have successfully installed and booted this version of macOS with neither WhateverXe nor WhateverXe Graphics installed.
- **CPU model**: Intel Core i5-1130G7 (Tiger Lake-UP4)
- **macOS version**: macOS 26.7.3 (Build `25G342`, Darwin `25.6.0`)
- **WhateverXe version**: `0.8.6` (tested with custom local bring-up patches on top of `0.8.6`)
- **WhateverXe Graphics version**: `0.4.5`
- **Computer model or motherboard**: Huawei MateBook E 2022 (`DRC-WXX`)
- **iGPU device ID**: `0x9A40` (Intel Iris Xe Graphics, 80 EU; BIOS-locked 60 MB DVMT pre-alloc)
- **Graphics installation method**: Standard pkg
- **Display configuration**:
  - Internal display: `2560x1600 @ 60 Hz` Dual-Link Command-Mode MIPI DSI OLED panel (`DSI0` + `DSI1` on Pipe A, Combo PHY A + Combo PHY B, 12-bit MIPI DCS `0x51` backlight)
  - External display: `2560x1440 @ 120 Hz` (30-bit), USB-C DP-Alt (TC1 / DDI4) → HDMI dock (2-lane HBR3)
  - Connected displays: both internal-only and internal + external dual-display tested

---

## Request / Technical Summary

`WhateverXe` currently supports internal MIPI DSI panels on Display13 platforms (Alder Lake-N / Raptor Lake-U, e.g. MiniBook X N100/U300), while Tiger Lake (`Display12`, `0x9A40`) currently assumes an internal eDP panel on Combo DDI A.

On Tiger Lake tablets/2-in-1s with a **Dual-Link Command-Mode MIPI DSI OLED panel** (such as the Huawei MateBook E 2022 `DRC-WXX`), we successfully achieved full **30-bit Retina HiDPI (`2560x1600 @ 60 Hz`), Metal 2 acceleration, reliable cold/warm boot (only a brief transient flash at initial framebuffer handoff before the progress bar finishes), native 12-bit MIPI DCS backlight control, true 0-nit display sleep/wake, and simultaneous external 2K@120Hz DP-Alt output** on macOS 26.7.3.

Below is the verified register-level hardware specification and the **five Display12-specific invariants** required to bring up Tiger Lake Dual-Link Command-Mode MIPI DSI cleanly without breaking `AppleIntelTGLGraphicsFramebuffer` or `AppleIntelPowerWell`.

![Tiger Lake Dual-Link MIPI DSI + TC1 HBR3 Architecture](images/tgl_dual_dsi_hbr3_architecture.svg)

---

## 1. UEFI Handoff Register Snapshot (Read-Only Hardware Baseline)

At UEFI → macOS handoff (before `AppleIntelTGLGraphicsFramebuffer` mutates display registers), the hardware state on `DRC-WXX` is:

| Register | Name | UEFI Boot Value | Meaning |
|---|---|---|---|
| `0x6001C` | `PIPE_SRCSZ_A` | `0x09FF063F` | `2560 x 1600` active Pipe A source |
| `0x7B008` | `TRANS_DDI_FUNC_CTL_DSI0` | `0xC0000024` | DSI0 active, Pipe A, 24bpp |
| `0x7B808` | `TRANS_DDI_FUNC_CTL_DSI1` | `0xC0000024` | DSI1 active, Pipe A, Dual-Link Slave |
| `0x6B000` / `0x6B800` | `DSI_TRANS_FUNC_CONF_0/1` | `0x058B04FF` | Dual-Link Command Mode, `1280` px/link (`0x4FF`) |
| `0x6B030` / `0x6B830` | `DSI_CMD_FRMCTL_0/1` | `0x18130300` | Periodic Frame Update & TE enabled |
| `0x6B034` | `DSI_CMD_FRMCTL_TRG_0` (Master) | `0x20000000` / `0x20000001` | **Bit 29 = Periodic Mode ON (60 Hz hardware TE pacing)** |
| `0x6B834` | `DSI_CMD_FRMCTL_TRG_1` (Slave) | `0x00000000` / `0x00000001` | **Slave follows Master automatically** |
| `0x6B0D0` / `0x6B8D0` | `DSI_CMD_TX_FREE_0/1` | `0x00001040` | `bits 7:0 = 0x40` (64 payload credits), `bits 15:8 = 0x10` (16 header credits) |
| `0x45454` | `PWR_WELL_CTL_DDI` | `0x0000000F` | DDI IO A + B enabled (required by DSI0/DSI1 Combo PHYs) |
| `0x164280` | `DPCLKA_CFGCR0` | `0x01E17000` | Bits `11:10` (`DDI_A_CLK_OFF`, `DDI_B_CLK_OFF`) = `00` (clocks ON) |
| `0x7027C` | `PLANE_BUF_CFG_1A` | `0x02A90000` | UEFI Plane 1A occupies **DBUF blocks `0..681`** |
| `0x7017C` | `CUR_BUF_CFG_A` | `0x00000000` | Cursor A DBUF unallocated at UEFI handoff |

---

## 2. Five Critical Display12 MIPI DSI Hardware Findings

### Finding 1: Tiger Lake DBUF Overlap Deadlock Between Cursor A and Inherited UEFI Plane 1A (`DSL=0x24..0x47` Freeze)

**Symptom**: Intermittent white/frozen screen during boot (especially on warm reboot), with Pipe A stuck at `PIPE_DSL_A (0x70008) = 0x24..0x47` (`Y = 36..71`), `PLANE_SURFLIVE_1A (0x701AC) = 0`, and `WindowServer` never reaching desktop.

**Root Cause**:
- UEFI leaves `PLANE_BUF_CFG_1A (0x7027C) = 0x02A90000` (DBUF blocks **`0..681`**) and `CUR_BUF_CFG_A (0x7017C) = 0`.
- When macOS takes over Pipe A, `AppleIntelTGLGraphicsFramebuffer` stages `0x7027C = 0x03FF0028` (DBUF blocks **`40..1023`**) and immediately allocates `CUR_BUF_CFG_A (0x7017C) = 0x00270000` (DBUF blocks **`0..39`**) and enables `CUR_CTL_A (0x70080)` (typically positioned at `Y = 12..75`).
- Because `PLANE_BUF_CFG_1A` is double-buffered, hardware continues scanning out the inherited UEFI plane from blocks `0..681` until the first VBlank latches `PLANE_SURFLIVE_1A (0x701AC) != 0`.
- Enabling Cursor A on blocks `0..39` while `0x701AC == 0` causes a **Tiger Lake DBUF block overlap deadlock** right when scanout enters the cursor rows (`DSL = 0x24..0x47`). (Note: this mirrors the exact `40..681` DBUF boundary handled in `WhateverXe`'s `tests/display13_dbuf.cpp` for Display13!)

**Verified Fix**:
- While `PLANE_SURFLIVE_1A (0x701AC) == 0`, force `CUR_BUF_CFG_A (0x7017C) = 0` and defer `CUR_CTL_A (0x70080)` writes (caching the requested value).
- Once `0x701AC != 0` and `(PLANE_BUF_CFG_1A & 0xFFF) >= 0x28` (~16 ms later, after first VBlank), write `0x7017C = 0x00270000` and restore `CUR_CTL_A (0x70080)`.
- Result: 100% elimination of intermittent cold/warm boot freezes.

![Tiger Lake Pipe A DBUF Cursor Overlap Deadlock Diagram](images/tgl_dbuf_overlap_diagram.svg)

*Real-hardware captures on the internal 12.6" Dual-Link MIPI DSI OLED panel before applying the `0x701AC == 0` cursor DBUF guard:*

| Half-Frozen Dual-Link Boot Handoff (`DSI0` / `DSI1` Split) | Full White-Screen DBUF Deadlock (`DSL=0x24..0x47`) |
|---|---|
| ![Dual-Link DSI Boot Handoff Freeze](images/fig2_dbuf_cursor_overlap_deadlock.jpg) | ![Full White-Screen DBUF Overlap Freeze](images/fig3_dsi_full_white_dbuf_freeze.jpg) |

---

### Finding 2: UEFI Master/Slave Periodic Mode (`0x6B034` / `0x6B834`) & `DPCLKA_CFGCR0 (0x164280)`

- **Do NOT smash Bit 31 (`0x80000000`) or Slave `0x6B834`**: On Dual-Link Command-Mode DSI running in UEFI Periodic Mode (`0x6B034 = 0x20000000`, `0x6B834 = 0x00000000`), writing `0x80000000` mid-scanout (while Bit 0 `FRM_UPDATE_IN_PROGRESS == 1`) or manually triggering Slave `0x6B834` desynchronizes the Dual-Link state machine and deadlocks both links at `0xA0000001`. Only restore Bit 29 (`0x20000000`) on Master `0x6B034` if cleared.
- **Keep `DPCLKA_CFGCR0 (0x164280)` DDI A/B clocks enabled**: `AppleIntelTGLGraphicsFramebuffer` attempts to set bits `11:10` (`DDI_A_CLK_OFF` / `DDI_B_CLK_OFF`, writing `0x01E17C00`) when probing unused eDP/DDI paths. Clearing bits `11:10` (`&= ~0x00000C00U` → `0x01E17000`) prevents DSI clock starvation.

---

### Finding 3: Precision `wrapTGLRunAUX` Guard Without Breaking `AppleIntelPowerWell` Refcounts

- `AppleIntelTGLGraphicsFramebuffer` probes eDP on DDI A (`ddi == 0`) by writing to `DDI_AUX_CTL_A (0x64010)`, which shares Combo PHY A with `DSI0` and causes transient left-half-screen corruption during boot.
- Blocking `enableAUXPower` / `disableAUXPower` causes `AppleIntelPowerWell` refcount mismatches.
- Blocking **only `wrapTGLRunAUX`** for `ddi == 0 || ddi == 1` (returning `kIOReturnNotReady` without touching `0x64010`), while preserving `PWR_WELL_CTL_DDI` bits `3:0` (`0x45450` / `0x45454 |= 0x0A`) and blocking destructive `DDI_BUF_CTL_A/B` (`0x64000` / `0x64100`) and Combo PHY A/B resets, achieves **zero boot corruption** with intact power-well refcounts.
- Also disable Pipe A FBC (`0x43208`) and Async Flip (`0x70180` bit 9) on the Command-Mode DSI plane.

*Real-hardware capture of `DSI0` (left half, `X=0..1279`) blacked out by `DDI_AUX_CTL_A (0x64010)` while `DSI1` (right half, `X=1280..2559`) renders macOS desktop cleanly — eliminated 100% by guarding `wrapTGLRunAUX`:*

![DSI0 Left-Half AUX 0x64010 Corruption vs Clean DSI1 Right Half](images/fig1_dsi0_aux_0x64010_split_glitch.jpg)

---

### Finding 4: Dual-Link 12-bit MIPI DCS `0x51` Backlight & Non-Destructive 0-nit OLED Sleep/Wake

- **Correct `DSI_CMD_TX_FREE (0x6B0D0 / 0x6B8D0)` Credit Layout**: On Tiger Lake DSI, `0x6B0D0` reads **`0x00001040`**:
  - `bits 7:0` (`0x40` = 64): payload FIFO free credits
  - `bits 15:8` (`0x10` = 16): header FIFO free credits
  - *(Not `bits 23:16` — checking `(val >> 16) & 0xFF` always returns 0!)*
- **Safe LP Packet Timing**: Sending 12-bit DCS Long Write `0x39` (`{0x51, hi, lo}`) to both `DSI0` (`0x6B0D4/0x6B0D8`) and `DSI1` (`0x6B8D4/0x6B8D8`) must:
  1. Serialize under a spinlock;
  2. Wait up to `25 ms` (or `40 ms` for sleep/wake) for `((0x6B034 | 0x6B834) & 0x80000001U) == 0` and `(c & 0xFF) >= 4 && ((c >> 8) & 0xFF) >= 4`, **aborting cleanly without writing** if still busy;
  3. Skip LP backlight bursts during the first ~12 boot flips to avoid colliding with early mode setup.
- **Display Sleep / Wake**: Intercepting panel power-off (`setConnectionAttribute` / `setFBPower` / `FBDisable` / `EngineDisable`, gated after boot handoff completes) and emitting DCS `0x51 = 0x0000` achieves true **0-nit black OLED power saving** while keeping DSI PHY/TE/Pipe A alive, enabling instant wake with zero `gpuRestart`.

---

### Finding 5: North `DE_HPD_IER (0x4447C)` & Type-C DP-Alt Coexistence

- When an external USB-C DP-Alt monitor is connected alongside the internal MIPI DSI panel, ensuring North `DE_HPD_IER (0x4447C)` keeps TC1..TC4 + TBT1..TBT4 enabled (`0x000F000F`) allows both boot-connected and bare-metal cold-unplugged Type-C DP-Alt hotplug to fire cleanly (`0x44470 = 0x00010000`, `0x1638A0 = 0x00001033`).
- Note that `0x44478` is `DE_HPD_IIR` (Write-1-to-Clear), whereas `0x4447C` is `DE_HPD_IER`.

| Simultaneous Dual-Display (Internal MIPI DSI OLED + External DP-Alt) | External TC1 DP-Alt Running `2560×1440 @ 120 Hz` (2-Lane HBR3) |
|---|---|
| ![Simultaneous Internal MIPI DSI + External DP-Alt Dual Display](images/fig6_dual_display_mipi_dsi_and_dp_alt.jpg) | ![External DP-Alt 2560x1440 @ 120Hz](images/fig7_dp_alt_hbr3_2560x1440_120hz.jpg) |

---

## 3. Verified Working Result & Known Remaining Cosmetic Issues

With all five invariants applied on `WhateverXe 0.8.6` + `WhateverXe-Graphics 0.4.5`, the internal 12.6" `2560x1600 @ 60 Hz` Dual-Link Command-Mode MIPI DSI OLED boots reliably on every cold/warm reboot with full Metal 2 acceleration (`Intel Iris Xe Graphics 1536 MB`), 30-bit Retina HiDPI, and zero `gpuRestart`:

| macOS Tahoe Lock Screen (`2560×1600@60Hz` Dual-Link MIPI DSI) | System Settings → About (`Iris Xe 1536 MB` + `12.6-inch 2560 × 1600`) |
|---|---|
| ![Working macOS Tahoe Lock Screen on MIPI DSI OLED](images/fig4_dsi_lockscreen_working.jpg) | ![macOS Tahoe About on 12.6-inch 2560x1600 Built-in Retina Display](images/fig5_dsi_about_tahoe_2560x1600.jpg) |

### Known Remaining Cosmetic Issues (Internal MIPI DSI Only)
1. **Brief transient glitch / white flash at initial framebuffer handoff**: At the exact moment `AppleIntelTGLGraphicsFramebuffer` takes over Pipe A from UEFI GOP, the internal DSI panel still shows a brief transient glitch/white flash; it recovers automatically as soon as the macOS boot progress bar completes and `WindowServer` flips its first frame.
2. **Garbled verbose (`-v`) shutdown console**: If booted with `-v`, once `WindowServer` tears down during shutdown and hands back to the kernel's linear text console (`PE_video`), Pipe A's plane tiling/stride remains in the accelerated Y-tile configuration, causing vertical tiled striping on the shutdown text output (cosmetic only; shutdown/reboot completes normally, and does not affect non-verbose boots):

![Internal MIPI DSI -v Shutdown Console Y-Tile Striping](images/fig8_dsi_shutdown_verbose_ytile_glitch.jpg)

---

## 4. Suggested Upstream Path

1. Extend the existing Display13 DBUF overlap guard (`display13_dbuf.cpp`) and MIPI DSI handoff path to Display12 (Tiger Lake) when firmware handoff detects active `TRANS_DDI_FUNC_CTL_DSI0/DSI1` (`0x7B008/0x7B808` bits `31:30 == 0b11`).
2. Keep board-specific EC / HID / audio patches out of `WhateverXe` (handled separately in platform kexts/configs); only the generic Display12 Dual-Link MIPI DSI + DBUF + Dekel HBR3 display logic belongs in `WhateverXe`.
