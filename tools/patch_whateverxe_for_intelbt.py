#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_whateverxe_for_intelbt.py

为「Stage 6N DRC 版 WhateverXe 0.8.6」打 2 字节兼容补丁，使其与 IntelBTPatcher 2.5.4 在 Lilu 下共存。

背景
----
Stage 6N 版 WhateverXe（src/kern_xe.cpp 的 drcProcessHIDKext -> kextDRCHIDPair[1] 分支）用
KernelPatcher::routeMultiple 路由了 IOUSBHostFamily 的两个函数做 USB 诊断计数：
    __ZN18IOUSBHostInterface8copyPipeEh
    __ZN13IOUSBHostPipe2ioEP18IOMemoryDescriptorjP19IOUSBHostCompletionj
IntelBTPatcher 2.5.4（lshbluesky 分支，Tahoe BLE 事件注入）为了注入 LE Data Length Change
又路由了同样这两个函数。Lilu 1.7.3 不允许同一函数被第二次 routeMultiple，于是内核 panic：
    "Lilu patcher: @ previous plugin had short jump type on a multiroute function, this is not allowed"
    backtrace: KernelPatcher::routeMultiple <- com.zxystd.IntelBTPatcher CIntelBTPatcher::processKext

做法
----
把二进制里两条符号名字符串的首字符 '_' 改成 'X'（文件偏移 0x124774 与 0x124798），
Lilu 的 routeMultiple 找不到符号后直接跳过这两条路由（只损失 drcUSBPipe 诊断计数，
不影响显示/触控/键盘等任何功能），IntelBTPatcher 2.5.4 即可独占这两个函数。

用法
----
    # 检查某个二进制是否为补丁版 / 原版
    python3 tools/patch_whateverxe_for_intelbt.py --check <WhateverXe 二进制>

    # 把未补丁的原版（sha256 d7b165d2…）打补丁，输出到新文件（默认 <input>.patched）
    python3 tools/patch_whateverxe_for_intelbt.py <unpatched-WhateverXe> [output]

    # 直接原地替换
    python3 tools/patch_whateverxe_for_intelbt.py --in-place <unpatched-WhateverXe>
"""
import argparse
import hashlib
import os
import sys

ORIG_SHA256 = "d7b165d247a6c4ed7ac262e2d4acd0c720cf569be2349177e2d491e253d057c9"
PATCHED_SHA256 = "d83be8cccfa85d9ab3f2f508e9958664dc009b3ac8056f498f3d6b8261787d1e"

# (文件偏移, 原字节, 补丁字节)
PATCHES = [
    (0x124774, ord("_"), ord("X")),  # __ZN18IOUSBHostInterface8copyPipeEh
    (0x124798, ord("_"), ord("X")),  # __ZN13IOUSBHostPipe2ioEP18IOMemoryDescriptorjP19IOUSBHostCompletionj
]

EXPECT_PATCHED_SYMBOLS = [
    b"X_ZN18IOUSBHostInterface8copyPipeEh",
    b"X_ZN13IOUSBHostPipe2ioEP18IOMemoryDescriptorjP19IOUSBHostCompletionj",
]
FORBIDDEN_SYMBOLS = [
    b"__ZN18IOUSBHostInterface8copyPipeEh",
    b"__ZN13IOUSBHostPipe2ioEP18IOMemoryDescriptorjP19IOUSBHostCompletionj",
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check(data: bytes):
    """返回 ('patched' | 'unpatched' | 'unknown', 说明)"""
    h = sha256(data)
    if h == PATCHED_SHA256:
        return "patched", h
    if h == ORIG_SHA256:
        return "unpatched", h
    # 即使哈希不是已知值（例如其它机器重新编译过），也按符号内容判断
    patched_syms = all(s in data for s in EXPECT_PATCHED_SYMBOLS)
    orig_syms = all(s in data for s in FORBIDDEN_SYMBOLS)
    if patched_syms and not orig_syms:
        return "patched", h
    if orig_syms:
        return "unpatched", h
    return "unknown", h


def main() -> int:
    ap = argparse.ArgumentParser(description="2-byte compatibility patch for WhateverXe vs IntelBTPatcher 2.5.4")
    ap.add_argument("input", help="WhateverXe 二进制路径")
    ap.add_argument("output", nargs="?", help="输出路径（默认 <input>.patched；配合 --in-place 时忽略）")
    ap.add_argument("--in-place", action="store_true", help="直接原地覆盖 input")
    ap.add_argument("--check", action="store_true", help="只检查状态，不写文件")
    args = ap.parse_args()

    with open(args.input, "rb") as f:
        data = f.read()

    state, h = check(data)

    if args.check:
        print("file   : %s" % args.input)
        print("sha256 : %s" % h)
        if state == "patched":
            print("state  : PATCHED (与 IntelBTPatcher 2.5.4 兼容)")
            return 0
        if state == "unpatched":
            print("state  : UNPATCHED (与 IntelBTPatcher 2.5.4 同用会触发 Lilu routeMultiple panic)")
            return 1
        print("state  : UNKNOWN (既不是原版也不是补丁版，请确认 WhateverXe 来源)")
        return 2

    if state == "patched":
        print("已是补丁版，无需修改: %s (%s)" % (args.input, h))
        return 0
    if state == "unknown":
        print("错误：%s 既不是 Stage 6N 原版（%s）也不是已知补丁版，拒绝修改。" % (args.input, ORIG_SHA256), file=sys.stderr)
        return 2

    out = bytearray(data)
    for off, old, new in PATCHES:
        if out[off] != old:
            print("错误：偏移 0x%X 处字节为 0x%02X，预期 0x%02X（不是预期版本的 WhateverXe）" % (off, out[off], old), file=sys.stderr)
            return 2
        out[off] = new

    out = bytes(out)
    if sha256(out) != PATCHED_SHA256:
        print("警告：补丁后 sha256 = %s，与已知补丁版 %s 不同（仍继续写入）" % (sha256(out), PATCHED_SHA256), file=sys.stderr)
    if not all(s in out for s in EXPECT_PATCHED_SYMBOLS):
        print("错误：补丁后仍未找到预期的 X_ZN… 符号", file=sys.stderr)
        return 2

    dest = args.input if args.in_place else (args.output or (args.input + ".patched"))
    with open(dest, "wb") as f:
        f.write(out)
    if not args.in_place:
        st = os.stat(args.input)
        os.chmod(dest, st.st_mode & 0o777)
    print("已写入: %s" % dest)
    print("sha256 : %s" % sha256(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
