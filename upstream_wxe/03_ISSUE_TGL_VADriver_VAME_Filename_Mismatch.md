# Bug Report: `AppleIntelTGLGraphicsVADriver.bundle` Hardcodes `AppleIntelICLGraphicsVAME.bundle` Instead of `AppleIntelICLLPGraphicsVAME.bundle`

> **Target Repository**: `b00t0x/WhateverXe-Graphics` (version `0.4.5`, macOS Tahoe `26.7.3`)

---

## Summary

On macOS 26.7.3 (`25G342`) with `WhateverXe 0.8.6` and `WhateverXe-Graphics 0.4.5`, `/Library/GPUBundles/AppleIntelTGLGraphicsVADriver.bundle/Contents/MacOS/AppleIntelTGLGraphicsVADriver` contains a hardcoded path string looking for:

```text
AppleIntelICLGraphicsVAME.bundle/Contents/MacOS/AppleIntelICLGraphicsVAME
```

However, macOS ships the Ice Lake VAME bundle under the name **`ICLLP`** (not `ICL`):

```text
/System/Library/Extensions/AppleIntelICLLPGraphicsVAME.bundle/Contents/MacOS/AppleIntelICLLPGraphicsVAME
```

Because `AppleIntelICLGraphicsVAME.bundle` does not exist in either `/Library/GPUBundles/` or `/System/Library/Extensions/`, `dlopen` fails and logs:

```text
(AppleIntelTGLGraphicsVADriver) AVD Error: Gen75IntelGVAGetDriverParameter: ME not loaded
(AppleGVA) GVA error: flow_KE1 getParam 7
```

even when `AppleIntelMEIDriver` and `AppleIntelMEClientController` are properly loaded, active in IORegistry, and exchanging MEI messages with the CSME hardware.

---

## Reproduction & Evidence

- **CPU / iGPU**: Intel Core i5-1130G7 (Tiger Lake-UP4), Iris Xe (`0x9A40`)
- **OS**: macOS 26.7.3 (Build `25G342`)
- **Packages**: `WhateverXe 0.8.6` + `WhateverXe-Graphics 0.4.5` (Standard pkg)

### 1. Kernel MEI Driver Is Active
```text
+-o AppleIntelMEIDriver  <class AppleIntelMEIDriver, registered, matched, active>
+-o AppleIntelMEClientController  <class AppleIntelMEClientController, registered, matched, active>
  "IOUserClientClass" = "AppleIntelMEUserClient"
"TGLMEICount" = 250
"TGLMEIFilterCount" = 21
```

### 2. Strings Inside `AppleIntelTGLGraphicsVADriver`
```text
AVD Error: %s: ME not loaded
AppleIntelICLGraphicsVAME.bundle/Contents/MacOS/AppleIntelICLGraphicsVAME
/Library/GPUBundles/
/System/Library/Extensions/
```

### 3. Actual System Bundle Path on macOS 26.7.3
```text
/System/Library/Extensions/AppleIntelICLLPGraphicsVAME.bundle/Contents/MacOS/AppleIntelICLLPGraphicsVAME
(Platform identifier=26, signed by Apple Root CA)
```

### 4. Verification of the Filename Mismatch
Creating a read-only symlink at `/Library/GPUBundles/AppleIntelICLGraphicsVAME.bundle/Contents/MacOS/AppleIntelICLGraphicsVAME` pointing to `/System/Library/Extensions/AppleIntelICLLPGraphicsVAME.bundle/Contents/MacOS/AppleIntelICLLPGraphicsVAME` (preserving the original Apple platform signature for `library-validation` processes like `Music.app`):
- `lsof -p <Music_PID>` confirms `AppleIntelICLLPGraphicsVAME` loads cleanly into `Music.app`.
- Both `AVD Error: Gen75IntelGVAGetDriverParameter: ME not loaded` and `GVA error: flow_KE1 getParam 7` disappear completely.

---

## Scope & Caveat

- Fixing the VAME bundle lookup (either by updating the hardcoded path in `AppleIntelTGLGraphicsVADriver` to `AppleIntelICLLPGraphicsVAME.bundle` or installing a symlink in `/Library/GPUBundles/`) resolves the `ME not loaded` / `flow_KE1 getParam 7` failure cleanly.
- **Note on FairPlay 4.x DRM**: On non-Apple OEM Tiger Lake hardware (which lacks Apple-fused FairPlay root keys in Intel CSME and has no T2 / AMD dGPU), Apple Music HLS FairPlay Streaming (`AVContentKeyRequest`) still subsequently fails with `OSStatus -15842` after VAME loads. This report specifically targets the missing-file / `ME not loaded` mismatch in `AppleIntelTGLGraphicsVADriver.bundle`.
