#!/usr/bin/env python3
"""Deterministically generate minimal synthetic binary fixtures for blure tests.

No upstream cutter/rizin checkouts are read. Fixtures are hand-built bytes for:
ELF64, ELF32 LE, PE32+, Mach-O 64 thin, COFF object, DEX, and WASM, plus one
malformed/truncated fixture per format.

Usage: python3 tests/generate_corpus.py [TARGET_DIR]
       python3 tests/generate_corpus.py --out TARGET_DIR
"""
import argparse
import os
import struct
import sys


def p16(v):
    return struct.pack("<H", v)


def p32(v):
    return struct.pack("<I", v)


def p64(v):
    return struct.pack("<Q", v)


def pad_to(b, target):
    if len(b) > target:
        raise ValueError(f"buffer already past target: {len(b)} > {target}")
    b.extend(b"\x00" * (target - len(b)))


def fixed16(text):
    raw = text.encode("ascii")
    if len(raw) > 16:
        raise ValueError(f"fixed16 field too long: {text!r}")
    return raw.ljust(16, b"\x00")


def shdr64(name, stype, flags, addr, offset, size, link, info, align, entsize):
    return struct.pack(
        "<IIQQQQIIQQ",
        name, stype, flags, addr, offset, size, link, info, align, entsize,
    )


def shdr32(name, stype, flags, addr, offset, size, link, info, align, entsize):
    return struct.pack(
        "<IIIIIIIIII",
        name, stype, flags, addr, offset, size, link, info, align, entsize,
    )


def build_elf64():
    b = bytearray()
    # ELF64 header (64 bytes).
    b += b"\x7fELF\x02\x01\x01" + b"\x00" * 9
    b += p16(2) + p16(62) + p32(1)  # ET_EXEC, EM_X86_64, EV_CURRENT
    b += p64(0x401000) + p64(64) + p64(0x100)
    b += p32(0) + p16(64) + p16(56) + p16(1) + p16(64) + p16(4) + p16(3)
    # One PT_LOAD program header (56 bytes).
    b += (
        p32(1) + p32(5) + p64(0) + p64(0x400000) + p64(0x400000)
        + p64(0x200) + p64(0x200) + p64(0x1000)
    )
    pad_to(b, 0x80)
    b += b"\x55\x48\x89\xe5\xc3"  # .text: push rbp; mov rbp, rsp; ret
    pad_to(b, 0x90)
    b += b"hello elf64\x00"  # .rodata
    pad_to(b, 0xA0)
    shstr = b"\x00.text\x00.rodata\x00.shstrtab\x00"
    b += shstr
    pad_to(b, 0x100)
    # Section headers: null, .text, .rodata, .shstrtab.
    b += b"\x00" * 64
    b += shdr64(1, 1, 6, 0x401000, 0x80, 5, 0, 0, 16, 0)
    b += shdr64(7, 1, 2, 0x402000, 0x90, 12, 0, 0, 4, 0)
    b += shdr64(15, 3, 0, 0, 0xA0, len(shstr), 0, 0, 1, 0)
    return bytes(b)


def build_elf32():
    b = bytearray()
    # ELF32 LE header (52 bytes).
    b += b"\x7fELF\x01\x01\x01" + b"\x00" * 9
    b += p16(2) + p16(3) + p32(1)  # ET_EXEC, EM_386, EV_CURRENT
    b += p32(0x08048000) + p32(52) + p32(116) + p32(0)
    b += p16(52) + p16(32) + p16(2) + p16(40) + p16(9) + p16(8)
    # Two program headers (52..116): PT_LOAD and PT_INTERP.
    b += (
        p32(1) + p32(584) + p32(0x08048000) + p32(0x08048000)
        + p32(16) + p32(16) + p32(5) + p32(0x1000)
    )
    b += (
        p32(3) + p32(573) + p32(0x08049000) + p32(0x08049000)
        + p32(11) + p32(11) + p32(4) + p32(1)
    )
    # Nine section headers (116..476).
    b += p32(0) * 10
    b += shdr32(1, 1, 6, 0x08048000, 584, 4, 0, 0, 16, 0)       # .text
    b += shdr32(7, 1, 2, 0x08048004, 588, 12, 0, 0, 4, 0)       # .rodata
    b += shdr32(15, 3, 0, 0, 543, 11, 0, 0, 1, 0)               # .strtab
    b += shdr32(23, 2, 0, 0, 600, 48, 3, 1, 4, 16)              # .symtab
    b += shdr32(31, 3, 0, 0, 554, 19, 0, 0, 1, 0)               # .dynstr
    b += shdr32(39, 6, 3, 0x08049000, 648, 24, 5, 0, 4, 8)      # .dynamic
    b += shdr32(48, 4, 2, 0x08049020, 672, 24, 4, 2, 4, 12)     # .rel.dyn
    b += shdr32(57, 3, 0, 0, 476, 67, 0, 0, 1, 0)               # .shstrtab
    pad_to(b, 476)
    b += (
        b"\x00.text\x00.rodata\x00.strtab\x00.symtab\x00.dynstr\x00"
        b".dynamic\x00.rel.dyn\x00.shstrtab\x00"
    )
    pad_to(b, 543)
    b += b"\x00main\x00puts\x00"
    pad_to(b, 554)
    b += b"\x00libc.so.6\x00test.so\x00"
    pad_to(b, 573)
    b += b"/lib/ld.so\x00"
    pad_to(b, 584)
    b += b"\x55\x89\xe5\xc3"
    pad_to(b, 588)
    b += b"hello elf32\x00"
    pad_to(b, 600)
    # .symtab: null, main, puts (import).
    b += b"\x00" * 16
    b += p32(1) + p32(0x08048000) + p32(4) + bytes([0x12, 0]) + p16(1)
    b += p32(6) + p32(0) + p32(0) + bytes([0x12, 0]) + p16(0)
    pad_to(b, 648)
    # .dynamic: DT_NEEDED, DT_SONAME, DT_NULL.
    b += p32(1) + p32(1) + p32(14) + p32(11) + p32(0) + p32(0)
    pad_to(b, 672)
    # .rel.dyn: R_386_32 main +4, R_386_GLOB_DAT puts.
    b += p32(0x08049020) + p32(0x101) + p32(4)
    b += p32(0x08049024) + p32(0x206) + p32(0)
    pad_to(b, 696)
    return bytes(b)


def build_pe32plus():
    b = bytearray()
    b += b"MZ"
    pad_to(b, 0x3C)
    b += p32(0x40)
    pad_to(b, 0x40)
    b += b"PE\x00\x00"
    b += p16(0x8664) + p16(2) + p32(0) + p32(0) + p32(0) + p16(0xF0) + p16(0x0022)
    # Optional header (240 bytes, PE32+).
    b += p16(0x020B) + bytes([0, 0])
    b += p32(0x200) + p32(0x200) + p32(0) + p32(0x1000) + p32(0x1000)
    b += p64(0x140000000)
    b += p32(0x1000) + p32(0x200)
    b += p16(6) + p16(0) + p16(0) + p16(0) + p16(6) + p16(0)
    b += p32(0) + p32(0x3000) + p32(0x200) + p32(0)
    b += p16(3) + p16(0)
    b += p64(0x100000) + p64(0x1000) + p64(0x100000) + p64(0x1000)
    b += p32(0) + p32(16)
    for _ in range(16):
        b += p32(0) + p32(0)
    # Sections: .text (rx) and .rdata (r).
    b += b".text\x00\x00\x00"
    b += p32(0x10) + p32(0x1000) + p32(0x200) + p32(0x200)
    b += p32(0) + p32(0) + p16(0) + p16(0) + p32(0x60000020)
    b += b".rdata\x00\x00"
    b += p32(0x10) + p32(0x2000) + p32(0x200) + p32(0x400)
    b += p32(0) + p32(0) + p16(0) + p16(0) + p32(0x40000040)
    pad_to(b, 0x200)
    b += b"\x55\x48\x89\xe5\xc3"
    pad_to(b, 0x400)
    b += b"hello from pe\x00"
    pad_to(b, 0x600)
    return bytes(b)


def build_macho64():
    b = bytearray()
    # mach_header_64 (32 bytes).
    b += p32(0xFEEDFACF) + p32(0x01000007) + p32(3) + p32(2)
    b += p32(3) + p32(200) + p32(0) + p32(0)
    # LC_SEGMENT_64 (72 bytes) + one section_64 (80 bytes).
    b += p32(0x19) + p32(152)
    b += fixed16("__TEXT")
    b += p64(0x100000000) + p64(0x1000) + p64(0) + p64(0x160)
    b += p32(7) + p32(5) + p32(1) + p32(0)
    b += fixed16("__text") + fixed16("__TEXT")
    b += p64(0x100000100) + p64(0x10)
    b += p32(0x100) + p32(0) + p32(0) + p32(0)
    b += p32(0x80000400) + b"\x00" * 12
    # LC_MAIN.
    b += p32(0x80000028) + p32(24) + p64(0x100) + p64(0)
    # LC_SYMTAB.
    b += p32(2) + p32(24) + p32(0x140) + p32(2) + p32(0x120) + p32(15)
    pad_to(b, 0x100)
    b += b"\x55\x48\x89\xe5\xc3"
    pad_to(b, 0x120)
    b += b"\x00_main\x00_printf\x00"
    pad_to(b, 0x140)
    # nlist_64: _main (defined) and _printf (import).
    b += p32(1) + bytes([0x0F, 1]) + p16(0) + p64(0x100000100)
    b += p32(7) + bytes([0x01, 0]) + p16(0) + p64(0)
    pad_to(b, 0x160)
    return bytes(b)


def build_coff():
    b = bytearray()
    # COFF header (20 bytes).
    b += p16(0x8664) + p16(2) + p32(0) + p32(0x12A) + p32(3) + p16(0) + p16(0)
    # .text section header (40 bytes).
    b += b".text\x00\x00\x00"
    b += p32(0) + p32(0) + p32(4) + p32(0x100) + p32(0x120) + p32(0)
    b += p16(1) + p16(0) + p32(0x60000020)
    # .rdata section header.
    b += b".rdata\x00\x00"
    b += p32(0) + p32(0) + p32(11) + p32(0x110) + p32(0) + p32(0)
    b += p16(0) + p16(0) + p32(0x40000040)
    pad_to(b, 0x100)
    b += b"\x55\x48\x89\xe5"
    pad_to(b, 0x110)
    b += b"hello coff\x00"
    pad_to(b, 0x120)
    # Relocation for .text: offset 1, symbol 1 (puts), AMD64_REL32.
    b += p32(1) + p32(1) + p16(4)
    pad_to(b, 0x12A)
    # Symbol 0: main (inline, section 1, function, external).
    b += b"main\x00\x00\x00\x00" + p32(0) + p16(1) + p16(0x20) + bytes([2, 0])
    # Symbol 1: puts (inline, undefined import).
    b += b"puts\x00\x00\x00\x00" + p32(0) + p16(0) + p16(0x20) + bytes([2, 0])
    # Symbol 2: long name via string table.
    b += p32(0) + p32(4) + p32(0) + p16(0) + p16(0x20) + bytes([2, 0])
    # String table: total length 4 + len("very_long_symbol\0") = 21.
    b += p32(21) + b"very_long_symbol\x00"
    return bytes(b)


def dex_str(b, text):
    raw = text.encode("ascii")
    if len(raw) >= 0x80:
        raise ValueError("dex test string too long")
    b += bytes([len(raw)]) + raw + b"\x00"


def build_dex():
    b = bytearray()
    # Header (112 bytes).
    b += b"dex\n035\x00"
    b += p32(0)
    b += b"\x00" * 20
    b += p32(0x208)      # file_size
    b += p32(112)        # header_size
    b += p32(0x12345678) # endian_tag
    b += p32(0)          # link_size
    b += p32(0)          # link_off
    b += p32(0)          # map_off
    b += p32(4)          # string_ids_size
    b += p32(112)        # string_ids_off
    b += p32(2)          # type_ids_size
    b += p32(128)        # type_ids_off
    b += p32(1)          # proto_ids_size
    b += p32(136)        # proto_ids_off
    b += p32(0)          # field_ids_size
    b += p32(0)          # field_ids_off
    b += p32(1)          # method_ids_size
    b += p32(148)        # method_ids_off
    b += p32(1)          # class_defs_size
    b += p32(156)        # class_defs_off
    b += p32(332)        # data_size
    b += p32(188)        # data_off
    # string_ids at 112: offsets 0x100, 0x120, 0x130, 0x140.
    b += p32(0x100) + p32(0x120) + p32(0x130) + p32(0x140)
    # type_ids at 128: string 0 and string 3.
    b += p32(0) + p32(3)
    # proto_ids at 136 (12 bytes): shorty 2, return type 0, params 0.
    b += p32(2) + p32(0) + p32(0)
    # method_ids at 148: class 0, proto 0, name 1.
    b += p16(0) + p16(0) + p32(1)
    # class_defs at 156 (32 bytes), class_data_off 0x200.
    b += p32(0) + p32(1) + p32(1) + p32(0) + p32(0xFFFFFFFF) + p32(0) + p32(0x200) + p32(0)
    pad_to(b, 0x100)
    dex_str(b, "Lcom/Example;")
    pad_to(b, 0x120)
    dex_str(b, "main")
    pad_to(b, 0x130)
    dex_str(b, "()V")
    pad_to(b, 0x140)
    dex_str(b, "Ljava/lang/Object;")
    pad_to(b, 0x180)
    # code_item: regs 1, ins 0, outs 0, tries 0, debug 0, insns_size 2, return-void, nop.
    b += p16(1) + p16(0) + p16(0) + p16(0) + p32(0) + p32(2) + p16(0x000E) + p16(0x0000)
    pad_to(b, 0x200)
    # class_data_item: 0 static, 0 instance, 1 direct, 0 virtual, method idx 0, access 0x1000, code off 0x180.
    b += bytes([0, 0, 1, 0, 0, 1, 0x80, 0x03])
    return bytes(b)


def wasm_section(b, sid, payload):
    if len(payload) >= 0x80:
        raise ValueError("wasm test payload too long")
    b += bytes([sid, len(payload)]) + payload


def build_wasm():
    b = bytearray()
    b += b"\x00asm\x01\x00\x00\x00"
    wasm_section(b, 1, b"\x01\x60\x00\x00")
    wasm_section(b, 2, b"\x01\x03env\x05print\x00\x00")
    wasm_section(b, 3, b"\x01\x00")
    wasm_section(b, 8, b"\x01")
    wasm_section(b, 7, b"\x02\x04main\x00\x01\x03mem\x02\x00")
    wasm_section(b, 10, b"\x01\x04\x00\x41\x2a\x0b")
    wasm_section(b, 11, b"\x01\x00\x41\x00\x0b\x0bhello wasm\x00")
    wasm_section(b, 0, b"\x04name\x00")
    return bytes(b)


def build_malformed_elf64():
    return b"\x7fELF\x02\x01\x01"


def build_malformed_elf32():
    return b"\x7fELF\x01\x01\x01"


def build_malformed_pe():
    return b"MZ" + p32(0) + b"\x00" * 60


def build_malformed_macho64():
    return b"\xcf\xfa\xed\xfe"


def build_malformed_coff():
    return p16(0x8664) + p16(2) + p32(0) + p32(0) + p32(0) + p16(0) + p16(0)


def build_malformed_dex():
    return b"dex\n035\x00"


def build_malformed_wasm():
    return b"\x00asm\x01\x00\x00\x00\x01\x04\x01"


FIXTURES = [
    {"name": "elf64_valid.bin", "format": "ELF64", "malformed": False, "build": build_elf64},
    {"name": "elf64_malformed.bin", "format": None, "malformed": True, "build": build_malformed_elf64},
    {"name": "elf32_valid.bin", "format": "ELF32", "malformed": False, "build": build_elf32},
    {"name": "elf32_malformed.bin", "format": None, "malformed": True, "build": build_malformed_elf32},
    {"name": "pe32plus_valid.bin", "format": "PE", "malformed": False, "build": build_pe32plus},
    {"name": "pe32plus_malformed.bin", "format": None, "malformed": True, "build": build_malformed_pe},
    {"name": "macho64_valid.bin", "format": "Mach-O 64", "malformed": False, "build": build_macho64},
    {"name": "macho64_malformed.bin", "format": None, "malformed": True, "build": build_malformed_macho64},
    {"name": "coff_valid.bin", "format": "COFF", "malformed": False, "build": build_coff},
    {"name": "coff_malformed.bin", "format": None, "malformed": True, "build": build_malformed_coff},
    {"name": "dex_valid.bin", "format": "DEX", "malformed": False, "build": build_dex},
    {"name": "dex_malformed.bin", "format": None, "malformed": True, "build": build_malformed_dex},
    {"name": "wasm_valid.bin", "format": "WASM", "malformed": False, "build": build_wasm},
    {"name": "wasm_malformed.bin", "format": None, "malformed": True, "build": build_malformed_wasm},
]


def generate(target):
    os.makedirs(target, exist_ok=True)
    written = []
    for spec in FIXTURES:
        data = spec["build"]()
        path = os.path.join(target, spec["name"])
        with open(path, "wb") as fh:
            fh.write(data)
        written.append((spec, path, len(data)))
    return written


def main():
    default_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_corpus")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", nargs="?", default=None, help="target directory")
    parser.add_argument("--out", default=None, help="target directory")
    args = parser.parse_args()
    target = args.out or args.target or default_dir
    written = generate(target)
    for spec, path, size in written:
        kind = "malformed" if spec["malformed"] else spec["format"]
        print(f"{os.path.relpath(path)}  {size} bytes  {kind}")
    print(f"wrote {len(written)} fixtures to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
