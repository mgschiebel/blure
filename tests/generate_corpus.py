#!/usr/bin/env python3
"""Deterministically generate minimal synthetic binary fixtures for blure tests.

No upstream cutter/rizin checkouts are read. Fixtures are hand-built bytes for:
ELF64 (two variants), ELF32 LE, big-endian ELF64/ELF32, PE32+ (plain and
import/export-rich), Mach-O 64 thin/fat/fat64/exports, COFF object, DEX, WASM
(plain and section-rich), Java class, Intel HEX, Motorola S-record, ar64
archive, and stored ZIP, plus malformed, corrupt-header, and truncated variants.

Usage: python3 tests/generate_corpus.py [TARGET_DIR]
       python3 tests/generate_corpus.py --out TARGET_DIR
"""
import argparse
import hashlib
import os
import struct
import sys
import zlib


def p16(v):
    return struct.pack("<H", v)


def p16be(v):
    return struct.pack(">H", v)


def p32(v):
    return struct.pack("<I", v)


def p32be(v):
    return struct.pack(">I", v)


def p64(v):
    return struct.pack("<Q", v)


def p64be(v):
    return struct.pack(">Q", v)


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


def shdr64be(name, stype, flags, addr, offset, size, link, info, align, entsize):
    return struct.pack(
        ">IIQQQQIIQQ",
        name, stype, flags, addr, offset, size, link, info, align, entsize,
    )


def shdr32be(name, stype, flags, addr, offset, size, link, info, align, entsize):
    return struct.pack(
        ">IIIIIIIIII",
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


def build_elf64_rich():
    b = bytearray()
    # ELF64 header (64 bytes), two program headers (.load + TLS), sections below.
    b += b"\x7fELF\x02\x01\x01" + b"\x00" * 9
    b += p16(2) + p16(62) + p32(1)  # ET_EXEC, EM_X86_64, EV_CURRENT
    b += p64(0x401000) + p64(64) + p64(0x240)
    b += p32(0) + p16(64) + p16(56) + p16(2) + p16(64) + p16(8) + p16(7)
    # PT_LOAD covering the image, and PT_TLS pointing at .tdata at 0x140.
    b += (
        p32(1) + p32(5) + p64(0) + p64(0x400000) + p64(0x400000)
        + p64(0x440) + p64(0x440) + p64(0x1000)
    )
    b += (
        p32(7) + p32(6) + p64(0x140) + p64(0x404000) + p64(0x404000)
        + p64(8) + p64(16) + p64(8)
    )
    text = b"\x55\x48\x89\xe5\xc3\x55\x48\x89\xe5\xc3"
    rodata = b"hello rich elf\x00"
    note_desc = bytes(range(1, 9))
    note = p32(4) + p32(len(note_desc)) + p32(3) + b"GNU\x00" + note_desc
    tdata = b"\x10\x11\x12\x13\x14\x15\x16\x17"
    strtab = b"\x00main\x00helper\x00puts\x00"
    shstr = (
        b"\x00.text\x00.rodata\x00.note.gnu.build-id\x00.tdata\x00"
        b".symtab\x00.strtab\x00.shstrtab\x00"
    )
    # .symtab: null, main (defined), helper (defined), puts (import).
    def sym(name_off, st_info, shndx, value, size):
        return p32(name_off) + bytes([st_info, 0]) + p16(shndx) + p64(value) + p64(size)

    symtab = (
        b"\x00" * 24
        + sym(1, 0x12, 1, 0x401000, 5)
        + sym(6, 0x12, 1, 0x401005, 5)
        + sym(13, 0x12, 0, 0, 0)
    )
    pad_to(b, 0x100)
    b += text
    pad_to(b, 0x110)
    b += rodata
    pad_to(b, 0x120)
    b += note
    pad_to(b, 0x140)
    b += tdata
    pad_to(b, 0x160)
    b += symtab
    pad_to(b, 0x1C0)
    b += strtab
    pad_to(b, 0x1E0)
    b += shstr
    pad_to(b, 0x240)
    # Section headers: null, .text, .rodata, .note.gnu.build-id, .tdata, .symtab,
    # .strtab, .shstrtab. Names are offsets into .shstrtab.
    names = {
        ".text": 1,
        ".rodata": 7,
        ".note.gnu.build-id": 15,
        ".tdata": 34,
        ".symtab": 41,
        ".strtab": 49,
        ".shstrtab": 57,
    }
    b += b"\x00" * 64
    b += shdr64(names[".text"], 1, 6, 0x401000, 0x100, len(text), 0, 0, 16, 0)
    b += shdr64(names[".rodata"], 1, 2, 0x402000, 0x110, len(rodata), 0, 0, 4, 0)
    b += shdr64(names[".note.gnu.build-id"], 7, 2, 0x403000, 0x120, len(note), 0, 0, 4, 0)
    b += shdr64(names[".tdata"], 1, 3, 0x404000, 0x140, len(tdata), 0, 0, 8, 0)
    b += shdr64(names[".symtab"], 2, 0, 0, 0x160, len(symtab), 6, 1, 8, 24)
    b += shdr64(names[".strtab"], 3, 0, 0, 0x1C0, len(strtab), 0, 0, 1, 0)
    b += shdr64(names[".shstrtab"], 3, 0, 0, 0x1E0, len(shstr), 0, 0, 1, 0)
    pad_to(b, 0x440)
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


def build_elf64_be():
    b = bytearray()
    # ELF64 big-endian header (64 bytes), PPC64.
    b += b"\x7fELF\x02\x02\x01" + b"\x00" * 9
    b += p16be(2) + p16be(21) + p32be(1)  # ET_EXEC, EM_PPC64, EV_CURRENT
    b += p64be(0x10000200) + p64be(64) + p64be(0x200)
    b += p32be(0) + p16be(64) + p16be(56) + p16be(1) + p16be(64) + p16be(6) + p16be(5)
    # One PT_LOAD program header (56 bytes).
    b += (
        p32be(1) + p32be(5) + p64be(0) + p64be(0x10000000) + p64be(0x10000000)
        + p64be(0x380) + p64be(0x380) + p64be(0x1000)
    )
    pad_to(b, 0x100)
    b += b"\x60\x00\x00\x00\x4e\x80\x00\x20"  # PPC64 nop; blr
    pad_to(b, 0x120)
    b += b"hello be elf64\x00"
    pad_to(b, 0x140)
    strtab = b"\x00main\x00puts\x00"
    symtab = b"\x00" * 24
    symtab += p32be(1) + bytes([0x12, 0]) + p16be(1) + p64be(0x10000200) + p64be(8)
    symtab += p32be(6) + bytes([0x12, 0]) + p16be(0) + p64be(0) + p64be(0)
    b += symtab
    pad_to(b, 0x1A0)
    b += strtab
    pad_to(b, 0x1C0)
    shstr = b"\x00.text\x00.rodata\x00.symtab\x00.strtab\x00.shstrtab\x00"
    b += shstr
    pad_to(b, 0x200)
    b += b"\x00" * 64
    b += shdr64be(1, 1, 6, 0x10000200, 0x100, 8, 0, 0, 16, 0)
    b += shdr64be(7, 1, 2, 0x10000220, 0x120, 15, 0, 0, 4, 0)
    b += shdr64be(15, 2, 0, 0, 0x140, len(symtab), 4, 1, 8, 24)
    b += shdr64be(23, 3, 0, 0, 0x1A0, len(strtab), 0, 0, 1, 0)
    b += shdr64be(31, 3, 0, 0, 0x1C0, len(shstr), 0, 0, 1, 0)
    pad_to(b, 0x380)
    return bytes(b)


def build_elf32_be():
    b = bytearray()
    # ELF32 big-endian header (52 bytes), MIPS.
    b += b"\x7fELF\x01\x02\x01" + b"\x00" * 9
    b += p16be(2) + p16be(8) + p32be(1)  # ET_EXEC, EM_MIPS, EV_CURRENT
    b += p32be(0x00400200) + p32be(52) + p32be(0x1C0)
    b += p32be(0) + p16be(52) + p16be(32) + p16be(1) + p16be(40) + p16be(6) + p16be(5)
    # One PT_LOAD program header (32 bytes).
    b += (
        p32be(1) + p32be(0) + p32be(0x00400000) + p32be(0x00400000)
        + p32be(0x2B0) + p32be(0x2B0) + p32be(5) + p32be(0x1000)
    )
    pad_to(b, 0x100)
    b += b"\x00\x00\x00\x00\x03\xe0\x00\x08"  # MIPS nop; jr ra
    pad_to(b, 0x120)
    b += b"hello be elf32\x00"
    pad_to(b, 0x140)
    strtab = b"\x00main\x00puts\x00"
    symtab = b"\x00" * 16
    symtab += p32be(1) + p32be(0x00400200) + p32be(8) + bytes([0x12, 0]) + p16be(1)
    symtab += p32be(6) + p32be(0) + p32be(0) + bytes([0x12, 0]) + p16be(0)
    b += symtab
    pad_to(b, 0x170)
    b += strtab
    pad_to(b, 0x180)
    shstr = b"\x00.text\x00.rodata\x00.symtab\x00.strtab\x00.shstrtab\x00"
    b += shstr
    pad_to(b, 0x1C0)
    b += b"\x00" * 40
    b += shdr32be(1, 1, 6, 0x00400200, 0x100, 8, 0, 0, 16, 0)
    b += shdr32be(7, 1, 2, 0x00400220, 0x120, 15, 0, 0, 4, 0)
    b += shdr32be(15, 2, 0, 0, 0x140, len(symtab), 4, 1, 4, 16)
    b += shdr32be(23, 3, 0, 0, 0x170, len(strtab), 0, 0, 1, 0)
    b += shdr32be(31, 3, 0, 0, 0x180, len(shstr), 0, 0, 1, 0)
    pad_to(b, 0x2B0)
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


def build_pe32plus_rich():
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
    for d in range(16):
        if d == 0:
            b += p32(0x2000) + p32(0x100)  # export directory
        elif d == 1:
            b += p32(0x2200) + p32(0x28)   # import directory
        else:
            b += p32(0) + p32(0)
    # .text (rx) and .rdata (r); raw size 0x400 covers 0x400..0x800.
    b += b".text\x00\x00\x00"
    b += p32(0x100) + p32(0x1000) + p32(0x200) + p32(0x200)
    b += p32(0) + p32(0) + p16(0) + p16(0) + p32(0x60000020)
    b += b".rdata\x00\x00"
    b += p32(0x800) + p32(0x2000) + p32(0x400) + p32(0x400)
    b += p32(0) + p32(0) + p16(0) + p16(0) + p32(0x40000040)
    pad_to(b, 0x200)
    b += b"\x55\x48\x89\xe5\xc3"
    pad_to(b, 0x400)
    # Export directory at file 0x400 (RVA 0x2000).
    b += (
        p32(0) + p32(0) + p16(0) + p16(0)
        + p32(0x2180) + p32(5) + p32(4) + p32(3)
        + p32(0x2100) + p32(0x2110) + p32(0x2120)
    )
    pad_to(b, 0x450)
    b += b"KERNEL32.Sleep\x00"
    pad_to(b, 0x500)
    b += p32(0x1000) + p32(0x1010) + p32(0x2050) + p32(0x1020)
    pad_to(b, 0x510)
    b += p32(0x2140) + p32(0x2148) + p32(0x2150)
    pad_to(b, 0x520)
    b += p16(0) + p16(1) + p16(2)
    pad_to(b, 0x540)
    b += b"alpha\x00"
    pad_to(b, 0x548)
    b += b"beta\x00"
    pad_to(b, 0x550)
    b += b"FwdFn\x00"
    pad_to(b, 0x580)
    b += b"app.dll\x00"
    # Import descriptor at file 0x600 (RVA 0x2200), then the all-zero terminator.
    pad_to(b, 0x600)
    b += p32(0x2300) + p32(0) + p32(0) + p32(0x23C0) + p32(0x2340)
    b += b"\x00" * 20
    pad_to(b, 0x700)
    b += p64(0x2380) + p64(0x8000000000000009) + p64(0)
    pad_to(b, 0x740)
    b += p64(0x2380) + p64(0x8000000000000009) + p64(0)
    pad_to(b, 0x780)
    b += p16(1) + b"CreateFileW\x00"
    pad_to(b, 0x7C0)
    b += b"KERNEL32.dll\x00"
    pad_to(b, 0x800)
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


def build_macho64_fat():
    thin = build_macho64()
    b = bytearray()
    # Big-endian FAT_MAGIC header with one x86_64 slice at 0x1000.
    b += p32be(0xCAFEBABE) + p32be(1)
    b += p32be(0x01000007) + p32be(3) + p32be(0x1000) + p32be(len(thin)) + p32be(12)
    pad_to(b, 0x1000)
    b += thin
    return bytes(b)


def uleb128(v):
    out = bytearray()
    while True:
        byte = v & 0x7F
        v >>= 7
        if v:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def build_macho64_exports():
    # Dyld export trie with one root child "foo" exporting address 0x100.
    trie = bytearray()
    trie += b"\x00"                 # root terminal size
    trie += b"\x01"                 # one child
    trie += b"foo\x00"
    trie += uleb128(7)              # child offset
    trie += b"\x03"                 # terminal size
    trie += b"\x00"                 # flags
    trie += uleb128(0x100)          # address
    trie += b"\x00"                 # no children
    b = bytearray()
    # mach_header_64: ncmds=2 (LC_SEGMENT_64 + LC_DYLD_INFO_ONLY), sizeofcmds=200.
    b += p32(0xFEEDFACF) + p32(0x01000007) + p32(3) + p32(2)
    b += p32(2) + p32(200) + p32(0) + p32(0)
    # LC_SEGMENT_64 with one __text section.
    b += p32(0x19) + p32(152)
    b += fixed16("__TEXT")
    b += p64(0x100000000) + p64(0x1000) + p64(0) + p64(0x160)
    b += p32(7) + p32(5) + p32(1) + p32(0)
    b += fixed16("__text") + fixed16("__TEXT")
    b += p64(0x100000100) + p64(0x10)
    b += p32(0x100) + p32(0) + p32(0) + p32(0)
    b += p32(0x80000400) + b"\x00" * 12
    # LC_DYLD_INFO_ONLY: export trie at 0x140.
    b += p32(0x80000022) + p32(48)
    b += p32(0) * 8
    b += p32(0x140) + p32(len(trie))
    pad_to(b, 0x100)
    b += b"\x55\x48\x89\xe5\xc3"
    pad_to(b, 0x140)
    b += trie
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
    assert len(b) == 0x208
    # map_list at 0x208: header, string_ids, method_ids, and the map_list itself.
    map_off = len(b)
    items = [
        (0x0000, 1, 0),
        (0x0001, 4, 112),
        (0x0005, 1, 148),
        (0x1000, 1, map_off),
    ]
    b += p32(len(items))
    for kind, count, offset in items:
        b += p16(kind) + p16(0) + p32(count) + p32(offset)
    file_size = len(b)
    b[32:36] = p32(file_size)
    b[52:56] = p32(map_off)
    b[104:108] = p32(file_size - 188)
    # DEX checksum covers [12, file_size); signature covers [32, file_size).
    b[12:32] = hashlib.sha1(bytes(b[32:file_size])).digest()
    b[8:12] = p32(zlib.adler32(bytes(b[12:file_size])) & 0xFFFFFFFF)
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
    # Custom name section: module "fixture" and function 1 named "main".
    name_payload = (
        b"\x04name"
        + b"\x00\x08\x07fixture"
        + b"\x01\x07\x01\x01\x04main"
    )
    wasm_section(b, 0, name_payload)
    return bytes(b)


def build_java_class():
    b = bytearray()
    b += p32be(0xCAFEBABE) + p16be(0) + p16be(52) + p16be(16)

    def utf8(text):
        raw = text.encode("utf-8")
        b.extend(b"\x01" + p16be(len(raw)) + raw)

    def cls(idx):
        b.extend(b"\x07" + p16be(idx))

    utf8("com/example/Test")   # 1
    cls(1)                     # 2
    utf8("java/lang/Object")   # 3
    cls(3)                     # 4
    utf8("com/example/IFace")  # 5
    cls(5)                     # 6
    utf8("value")              # 7
    utf8("I")                  # 8
    utf8("run")                # 9
    utf8("()V")                # 10
    utf8("Code")               # 11
    utf8("SourceFile")         # 12
    utf8("Test.java")          # 13
    utf8("Extra")              # 14
    b += b"\x0c" + p16be(9) + p16be(10)  # 15 NameAndType
    b += p16be(0x0021) + p16be(2) + p16be(4)
    b += p16be(1) + p16be(6)  # one interface
    # One field with a skipped attribute.
    b += p16be(1)
    b += p16be(0x0002) + p16be(7) + p16be(8) + p16be(1)
    b += p16be(14) + p32be(0)
    # One method with a 3-byte Code attribute.
    b += p16be(1)
    b += p16be(0x0009) + p16be(9) + p16be(10) + p16be(1)
    b += p16be(11) + p32be(29)
    b += p16be(2) + p16be(3) + p32be(3)
    b += b"\x10\x2a\xb1"
    b += p16be(1) + p16be(0) * 4
    b += p16be(1) + p16be(14) + p32be(0)
    # One class attribute: SourceFile.
    b += p16be(1)
    b += p16be(12) + p32be(2) + p16be(13)
    return bytes(b)


def ihex_line(rectype, addr, data):
    count = len(data)
    body = bytes([count, (addr >> 8) & 0xFF, addr & 0xFF, rectype]) + bytes(data)
    checksum = (-sum(body)) & 0xFF
    return ":" + (body + bytes([checksum])).hex().upper() + "\n"


def build_ihex():
    text = ""
    text += ihex_line(4, 0, b"\x00\x01")
    text += ihex_line(0, 0x0010, b"\x55\x48\x89\xE5")
    text += ihex_line(0, 0x0014, b"\x90\xC3")
    text += ihex_line(5, 0, b"\x08\x00\x00\x10")
    text += ihex_line(1, 0, b"")
    return text.encode("ascii")


def srec_line(ty, addr, data):
    addr_len = 2 if ty in "0159" else 3 if ty in "268" else 4
    addr_bytes = addr.to_bytes(addr_len, "big")
    count = addr_len + len(data) + 1
    body = bytes([count]) + addr_bytes + bytes(data)
    checksum = (~sum(body)) & 0xFF
    return f"S{ty}" + (body + bytes([checksum])).hex().upper() + "\n"


def build_srec():
    text = ""
    text += srec_line("0", 0, b"HDR")
    text += srec_line("1", 0x1000, b"\x01\x02\x03\x04")
    text += srec_line("2", 0x123456, b"\xAA\xBB")
    text += srec_line("3", 0x08000000, b"\xCC")
    text += srec_line("7", 0x08000000, b"")
    return text.encode("ascii")


def build_macho_fat64():
    thin_x86 = build_macho64()
    thin_arm = _patch(build_macho64(), 4, p32(0x0100000C))
    b = bytearray()
    b += p32be(0xCAFEBABF) + p32be(2)
    b += p32be(0x01000007) + p32be(3) + p64be(0x1000) + p64be(len(thin_x86)) + p32be(12) + p32be(0)
    b += p32be(0x0100000C) + p32be(0) + p64be(0x2000) + p64be(len(thin_arm)) + p32be(12) + p32be(0)
    pad_to(b, 0x1000)
    b += thin_x86
    pad_to(b, 0x2000)
    b += thin_arm
    return bytes(b)


def build_wasm_rich():
    b = bytearray()
    b += b"\x00asm\x01\x00\x00\x00"
    wasm_section(b, 1, b"\x01\x60\x00\x00")
    wasm_section(b, 2, b"\x01\x03env\x05print\x00\x00")
    wasm_section(b, 3, b"\x01\x00")
    wasm_section(b, 4, b"\x01\x70\x00\x01")
    wasm_section(b, 5, b"\x01\x00\x01")
    wasm_section(b, 6, b"\x01\x7f\x00\x41\x2a\x0b")
    wasm_section(b, 7, b"\x02\x04main\x00\x01\x03mem\x02\x00")
    wasm_section(b, 8, b"\x01")
    wasm_section(b, 9, b"\x01\x00\x41\x00\x0b\x01\x01")
    wasm_section(b, 12, b"\x01")
    wasm_section(b, 10, b"\x01\x04\x00\x41\x2a\x0b")
    wasm_section(b, 11, b"\x01\x00\x41\x00\x0b\x0bhello wasm\x00")
    name_payload = (
        b"\x04name"
        + b"\x00\x08\x07fixture"
        + b"\x01\x07\x01\x01\x04main"
    )
    wasm_section(b, 0, name_payload)
    return bytes(b)


def build_ar64_valid():
    payload = b"hello ar"
    hdr = bytearray()
    hdr += b"member.o/".ljust(16, b" ")
    hdr += b"0".ljust(12, b" ")
    hdr += b"0".ljust(6, b" ")
    hdr += b"0".ljust(6, b" ")
    hdr += b"100644".ljust(8, b" ")
    hdr += str(len(payload)).encode("ascii").ljust(10, b" ")
    hdr += b"`\n"
    if len(hdr) != 60:
        raise AssertionError("bad ar header length")
    return b"!<arch>\n" + bytes(hdr) + payload


def build_zip_valid():
    name = b"hello.txt"
    data = b"hello zip\n"
    crc = zlib.crc32(data) & 0xFFFFFFFF
    local = (
        p32(0x04034B50) + p16(20) + p16(0) + p16(0) + p16(0) + p16(0)
        + p32(crc) + p32(len(data)) + p32(len(data))
        + p16(len(name)) + p16(0) + name + data
    )
    cd = (
        p32(0x02014B50) + p16(20) + p16(20) + p16(0) + p16(0) + p16(0) + p16(0)
        + p32(crc) + p32(len(data)) + p32(len(data))
        + p16(len(name)) + p16(0) + p16(0) + p16(0) + p16(0)
        + p32(0) + p32(0) + name
    )
    eocd = (
        p32(0x06054B50) + p16(0) + p16(0) + p16(1) + p16(1)
        + p32(len(cd)) + p32(len(local)) + p16(0)
    )
    return local + cd + eocd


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


def build_malformed_ar():
    return b"!<arch"


def build_malformed_zip():
    return b"PK\x03\x04\x00\x00\x00\x00"


def build_malformed_elf64_be():
    return b"\x7fELF\x02\x02\x01"


def build_malformed_elf32_be():
    return b"\x7fELF\x01\x02\x01"


def build_malformed_java():
    return b"\xca\xfe\xba\xbe"


def build_malformed_ihex():
    return b"not ihex\n"


def build_malformed_srec():
    return b"not srec\n"


def build_malformed_macho_fat():
    return b"\xca\xfe\xba\xbf"


def _patch(base, offset, data):
    b = bytearray(base)
    b[offset:offset + len(data)] = data
    return bytes(b)


def build_elf64_bad():
    # Absurd e_shnum.
    return _patch(build_elf64(), 60, p16(0xFFFF))


def build_elf64_rich_bad():
    return _patch(build_elf64_rich(), 60, p16(0xFFFF))


def build_elf32_bad():
    # Unsupported ELF class marker (the ELF32/ELF-be loaders reject it).
    return _patch(build_elf32(), 4, b"\x09")


def _pe_bad(base):
    b = bytearray(base)
    pe_off = struct.unpack_from("<I", b, 0x3C)[0]
    # Absurd COFF NumberOfSections.
    b[pe_off + 6:pe_off + 8] = p16(0xFFFF)
    return bytes(b)


def build_pe32plus_bad():
    return _pe_bad(build_pe32plus())


def build_pe32plus_rich_bad():
    return _pe_bad(build_pe32plus_rich())


def build_macho64_bad():
    # Absurd ncmds.
    return _patch(build_macho64(), 16, p32(0xFFFFFFFF))


def build_macho64_fat_bad():
    # Absurd nfat_arch (big-endian field at offset 4).
    return _patch(build_macho64_fat(), 4, p32be(0xFFFFFFFF))


def build_macho64_exports_bad():
    return _patch(build_macho64_exports(), 16, p32(0xFFFFFFFF))


def build_coff_bad():
    # Absurd section count.
    return _patch(build_coff(), 2, p16(0xFFFF))


def build_dex_bad():
    # Absurd declared file_size.
    return _patch(build_dex(), 32, p32(0xFFFFFFFF))


def build_wasm_bad():
    # First section declares a payload longer than the file.
    b = bytearray(build_wasm())
    b[9] = 0x7F
    return bytes(b)


def build_zip_bad():
    # EOCD central-directory offset points outside the file.
    b = bytearray(build_zip_valid())
    eocd = len(b) - 22
    b[eocd + 16:eocd + 20] = p32(0xFFFFFFF0)
    return bytes(b)


def build_elf64_be_bad():
    # Unsupported ELF class marker.
    return _patch(build_elf64_be(), 4, b"\x09")


def build_elf32_be_bad():
    return _patch(build_elf32_be(), 4, b"\x09")


def build_java_bad():
    # Absurd constant-pool count.
    return _patch(build_java_class(), 8, p16be(0xFFFF))


def build_ihex_bad():
    # Bad checksum on the first record.
    return b":020000040001F8\n:00000001FF\n"


def build_srec_bad():
    good = srec_line("1", 0x1000, b"\x01\x02\x03\x04")
    bad = good[:-3] + "00\n"
    return (srec_line("0", 0, b"HDR") + bad + srec_line("7", 0x08000000, b"")).encode("ascii")


def build_macho_fat_bad():
    # Absurd nfat_arch (big-endian field at offset 4).
    return _patch(build_macho_fat64(), 4, p32be(0xFFFFFFFF))


def build_wasm_rich_bad():
    # First section declares a payload longer than the file.
    return _patch(build_wasm_rich(), 9, b"\x7f")


VALID_SPECS = [
    {"name": "elf64_valid.bin", "format": "ELF64", "kind": "elf64", "malformed": False,
     "build": build_elf64, "bad_build": build_elf64_bad},
    {"name": "elf64_rich_valid.bin", "format": "ELF64", "kind": "elf64", "malformed": False,
     "build": build_elf64_rich, "bad_build": build_elf64_rich_bad},
    {"name": "elf32_valid.bin", "format": "ELF32", "kind": "elf32", "malformed": False,
     "build": build_elf32, "bad_build": build_elf32_bad},
    {"name": "elf64_be_valid.bin", "format": "ELF64", "kind": "elf64", "malformed": False,
     "arch": "ppc", "bits": 64, "little_endian": False,
     "build": build_elf64_be, "bad_build": build_elf64_be_bad},
    {"name": "elf32_be_valid.bin", "format": "ELF32", "kind": "elf32", "malformed": False,
     "arch": "mips", "bits": 32, "little_endian": False,
     "build": build_elf32_be, "bad_build": build_elf32_be_bad},
    {"name": "pe32plus_valid.bin", "format": "PE", "kind": "pe", "malformed": False,
     "build": build_pe32plus, "bad_build": build_pe32plus_bad},
    {"name": "pe32plus_rich_valid.bin", "format": "PE", "kind": "pe", "malformed": False,
     "build": build_pe32plus_rich, "bad_build": build_pe32plus_rich_bad},
    {"name": "macho64_valid.bin", "format": "Mach-O 64", "kind": "macho64", "malformed": False,
     "build": build_macho64, "bad_build": build_macho64_bad},
    {"name": "macho64_fat_valid.bin", "format": "Mach-O 64", "kind": "macho64", "malformed": False,
     "fat_tool": "fat32",
     "build": build_macho64_fat, "bad_build": build_macho64_fat_bad},
    {"name": "macho64_exports_valid.bin", "format": "Mach-O 64", "kind": "macho64", "malformed": False,
     "build": build_macho64_exports, "bad_build": build_macho64_exports_bad},
    {"name": "macho_fat_valid.bin", "format": "Mach-O 64", "kind": "macho64", "malformed": False,
     "arch": "x86-64", "bits": 64, "little_endian": True, "fat_tool": "fat64",
     "build": build_macho_fat64, "bad_build": build_macho_fat_bad},
    {"name": "coff_valid.bin", "format": "COFF", "kind": "coff", "malformed": False,
     "build": build_coff, "bad_build": build_coff_bad},
    {"name": "dex_valid.bin", "format": "DEX", "kind": "dex", "malformed": False,
     "build": build_dex, "bad_build": build_dex_bad},
    {"name": "wasm_valid.bin", "format": "WASM", "kind": "wasm", "malformed": False,
     "build": build_wasm, "bad_build": build_wasm_bad},
    {"name": "wasm_rich_valid.bin", "format": "WASM", "kind": "wasm", "malformed": False,
     "arch": "wasm", "bits": 32, "little_endian": True,
     "build": build_wasm_rich, "bad_build": build_wasm_rich_bad},
    {"name": "java_valid.class", "format": "Java class", "kind": "java", "malformed": False,
     "arch": "unknown", "bits": 32, "little_endian": False,
     "build": build_java_class, "bad_build": build_java_bad},
    {"name": "firmware.ihex", "format": "Intel HEX", "kind": "ihex", "malformed": False,
     "arch": "unknown", "bits": 0, "little_endian": True,
     "build": build_ihex, "bad_build": build_ihex_bad},
    {"name": "firmware.srec", "format": "Motorola S-record", "kind": "srec", "malformed": False,
     "arch": "unknown", "bits": 0, "little_endian": True,
     "build": build_srec, "bad_build": build_srec_bad},
    {"name": "ar64_valid.a", "format": None, "kind": "ar", "malformed": False,
     "build": build_ar64_valid},
    {"name": "zip_valid.zip", "format": None, "kind": "zip", "malformed": False,
     "build": build_zip_valid, "bad_build": build_zip_bad},
]

MALFORMED_SPECS = [
    {"name": "elf64_malformed.bin", "format": None, "kind": "elf64", "malformed": True,
     "build": build_malformed_elf64},
    {"name": "elf32_malformed.bin", "format": None, "kind": "elf32", "malformed": True,
     "build": build_malformed_elf32},
    {"name": "elf64_be_malformed.bin", "format": None, "kind": "elf64", "malformed": True,
     "build": build_malformed_elf64_be},
    {"name": "elf32_be_malformed.bin", "format": None, "kind": "elf32", "malformed": True,
     "build": build_malformed_elf32_be},
    {"name": "pe32plus_malformed.bin", "format": None, "kind": "pe", "malformed": True,
     "build": build_malformed_pe},
    {"name": "macho64_malformed.bin", "format": None, "kind": "macho64", "malformed": True,
     "build": build_malformed_macho64},
    {"name": "coff_malformed.bin", "format": None, "kind": "coff", "malformed": True,
     "build": build_malformed_coff},
    {"name": "dex_malformed.bin", "format": None, "kind": "dex", "malformed": True,
     "build": build_malformed_dex},
    {"name": "wasm_malformed.bin", "format": None, "kind": "wasm", "malformed": True,
     "build": build_malformed_wasm},
    {"name": "wasm_rich_malformed.bin", "format": None, "kind": "wasm", "malformed": True,
     "build": build_malformed_wasm},
    {"name": "java_malformed.class", "format": None, "kind": "java", "malformed": True,
     "build": build_malformed_java},
    {"name": "firmware_malformed.ihex", "format": None, "kind": "ihex", "malformed": True,
     "build": build_malformed_ihex},
    {"name": "firmware_malformed.srec", "format": None, "kind": "srec", "malformed": True,
     "build": build_malformed_srec},
    {"name": "macho_fat_malformed.bin", "format": None, "kind": "macho64", "malformed": True,
     "build": build_malformed_macho_fat},
    {"name": "ar64_malformed.a", "format": None, "kind": "ar", "malformed": True,
     "build": build_malformed_ar},
    {"name": "zip_malformed.zip", "format": None, "kind": "zip", "malformed": True,
     "build": build_malformed_zip},
]


def _trunc_builder(base_build, index):
    def build():
        data = base_build()
        n = len(data)
        cuts = [1, max(2, n // 2), max(3, (2 * n) // 3)]
        cut = cuts[index]
        if cut >= n:
            cut = n - 1
        return data[:cut]
    return build


FIXTURES = []
for _spec in VALID_SPECS:
    FIXTURES.append(_spec)
    if _spec.get("bad_build") is not None:
        _bad_name = _spec["name"].replace("_valid", "_bad")
        if _bad_name == _spec["name"]:
            _stem, _ext = os.path.splitext(_spec["name"])
            _bad_name = _stem + "_bad" + _ext
        FIXTURES.append({
            "name": _bad_name,
            "format": _spec["format"],
            "kind": _spec["kind"],
            "malformed": True,
            "expect_error": True,
            "build": _spec["bad_build"],
        })
    _stem, _ext = os.path.splitext(_spec["name"])
    for _idx in range(3):
        FIXTURES.append({
            "name": f"{_stem}_trunc_{_idx + 1:02d}{_ext}",
            "format": _spec["format"],
            "kind": _spec["kind"],
            "malformed": True,
            "truncated": True,
            "build": _trunc_builder(_spec["build"], _idx),
        })
for _spec in MALFORMED_SPECS:
    _copy = dict(_spec)
    _copy.setdefault("expect_error", True)
    FIXTURES.append(_copy)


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
        if spec["malformed"]:
            kind = "truncated" if spec.get("truncated") else "malformed"
        else:
            kind = spec["format"] or f"{spec['kind']} archive"
        print(f"{os.path.relpath(path)}  {size} bytes  {kind}")
    print(f"wrote {len(written)} fixtures to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
