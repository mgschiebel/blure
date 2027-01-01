#!/usr/bin/env python3
"""Run generated binary fixtures through blure-mcp over stdio.

Valid fixtures open and exercise format-appropriate MCP tools (including
big-endian ELF, Java class, Intel HEX, S-record, Mach-O fat64 and Objective-C
metadata, rich/detail WASM, ROM/cartridge headers, ELF core dumps, PDB/MSF 7.0,
.NET metadata/method bodies, DEX annotations and the wave 25-48 tools);
malformed, corrupt-header, and truncated fixtures must fail gracefully (or
parse partially for truncations) without taking the server down. After every
negative input the runner checks tools/list, then reopens a valid fixture at the
end.

Usage: python3 tests/corpus_check.py [--mcp PATH] [--fixtures DIR]
       python3 tests/corpus_check.py [--mcp PATH] [FIXTURE_DIR]

Default mcp binary is dist/blure-mcp; default fixture dir is tests/generated_corpus.
Generate fixtures first with tests/generate_corpus.py.
"""
import argparse
import json
import os
import select
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_corpus  # noqa: E402


class McpClient:
    def __init__(self, binary, timeout=10.0):
        self.timeout = timeout
        self.stderr = tempfile.TemporaryFile()
        self.proc = subprocess.Popen(
            [binary],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.stderr,
            bufsize=0,
        )
        self.buf = b""
        self.next_id = 0

    def alive(self):
        return self.proc.poll() is None

    def send(self, msg):
        raw = (json.dumps(msg, separators=(",", ":")) + "\n").encode("utf-8")
        try:
            self.proc.stdin.write(raw)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise RuntimeError(f"write failed: {exc}") from exc

    def _read_line(self, timeout):
        deadline = time.monotonic() + timeout
        while b"\n" not in self.buf:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("timed out waiting for server response")
            ready, _, _ = select.select([self.proc.stdout], [], [], remaining)
            if not ready:
                if self.proc.poll() is not None:
                    raise EOFError(f"server exited with code {self.proc.returncode}")
                continue
            chunk = os.read(self.proc.stdout.fileno(), 65536)
            if not chunk:
                raise EOFError(f"server closed stdout (exit {self.proc.poll()})")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        return line.strip()

    def request(self, method, params=None):
        self.next_id += 1
        rid = self.next_id
        msg = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)
        deadline = time.monotonic() + self.timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"timed out waiting for response to {method} (id {rid})")
            line = self._read_line(remaining)
            if not line:
                continue
            try:
                resp = json.loads(line.decode("utf-8", errors="replace"))
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"invalid JSON from server: {exc}: {line[:200]!r}") from exc
            if not isinstance(resp, dict):
                raise RuntimeError(f"JSON-RPC frame is not an object: {resp!r}")
            if resp.get("id") == rid:
                return resp
            # Ignore server notifications or unrelated ids.

    def notify(self, method, params=None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)

    def call_tool(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def stderr_text(self):
        try:
            self.stderr.seek(0)
            return self.stderr.read().decode("utf-8", errors="replace")
        except OSError:
            return ""

    def shutdown(self):
        if self.proc.stdin and not self.proc.stdin.closed:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
        if self.proc.poll() is None:
            try:
                return self.proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=2.0)
                return None
        return self.proc.returncode

    def kill(self):
        if self.proc.poll() is None:
            self.proc.kill()
            try:
                self.proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                pass
        try:
            self.stderr.close()
        except OSError:
            pass


class FixtureFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise FixtureFailure(message)


def error_text(resp):
    if "error" in resp:
        return json.dumps(resp["error"], ensure_ascii=False)
    result = resp.get("result")
    if isinstance(result, dict):
        content = result.get("content")
        if isinstance(content, list) and content:
            first = content[0]
            if isinstance(first, dict) and isinstance(first.get("text"), str):
                return first["text"]
    return ""


def structured_content(resp):
    result = resp.get("result")
    if not isinstance(result, dict) or result.get("isError"):
        return None
    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        return structured
    content = result.get("content")
    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, dict) and isinstance(first.get("text"), str):
            try:
                parsed = json.loads(first["text"])
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict):
                return parsed
    return None


def tool_result_text(resp):
    result = resp.get("result")
    if not isinstance(result, dict) or result.get("isError"):
        return None
    content = result.get("content")
    if not isinstance(content, list) or not content:
        return None
    first = content[0]
    if isinstance(first, dict) and isinstance(first.get("text"), str):
        return first["text"]
    return None


def call_tool_json(client, name, arguments):
    resp = client.call_tool(name, arguments)
    if "error" in resp:
        raise FixtureFailure(f"{name} JSON-RPC error: {error_text(resp)}")
    result = resp.get("result")
    require(isinstance(result, dict), f"{name}: missing result object")
    require(not result.get("isError"), f"{name} failed: {error_text(resp)}")
    data = structured_content(resp)
    require(isinstance(data, dict), f"{name}: missing structured content")
    return data


def call_tool_text(client, name, arguments):
    resp = client.call_tool(name, arguments)
    if "error" in resp:
        raise FixtureFailure(f"{name} JSON-RPC error: {error_text(resp)}")
    result = resp.get("result")
    require(isinstance(result, dict), f"{name}: missing result object")
    require(not result.get("isError"), f"{name} failed: {error_text(resp)}")
    text = tool_result_text(resp)
    require(isinstance(text, str) and text.strip() != "", f"{name}: empty text result")
    return text


def list_tool_names(client):
    resp = client.request("tools/list", {})
    require("error" not in resp, f"tools/list JSON-RPC error: {error_text(resp)}")
    result = resp.get("result")
    require(isinstance(result, dict), "tools/list: missing result object")
    tools = result.get("tools")
    require(isinstance(tools, list) and tools, "tools/list: missing tools array")
    names = set()
    for tool in tools:
        if isinstance(tool, dict) and isinstance(tool.get("name"), str):
            names.add(tool["name"])
    require({"open", "info", "list_archive"} <= names, "tools/list: expected core tools missing")
    return names


def is_tool_error(resp):
    if "error" in resp:
        return True
    result = resp.get("result")
    return isinstance(result, dict) and bool(result.get("isError"))


def result_reason(resp):
    if "error" in resp:
        return "json-rpc error: " + error_text(resp).splitlines()[0]
    text = error_text(resp)
    if text:
        return text.splitlines()[0]
    return "handled"


EXPECT_SECTIONS = {
    "elf64_valid.bin": [".text", ".rodata", ".shstrtab"],
    "elf64_rich_valid.bin": [".text", ".rodata", ".note.gnu.build-id", ".tdata", ".symtab", ".strtab"],
    "elf32_valid.bin": [".text", ".rodata", ".symtab", ".dynamic", ".rel.dyn"],
    "elf64_be_valid.bin": [".text", ".rodata", ".symtab", ".strtab", ".shstrtab"],
    "elf32_be_valid.bin": [".text", ".rodata", ".symtab", ".strtab", ".shstrtab"],
    "pe32plus_valid.bin": [".text", ".rdata"],
    "pe32plus_rich_valid.bin": [".text", ".rdata"],
    "macho64_valid.bin": ["__text"],
    "macho64_fat_valid.bin": ["__text"],
    "macho64_exports_valid.bin": ["__text"],
    "macho_fat_valid.bin": ["__text"],
    "coff_valid.bin": [".text", ".rdata"],
    "dex_valid.bin": ["header", "string_ids", "method_ids", "class_defs", "data"],
    "wasm_valid.bin": ["type", "import", "export", "code", "data", "custom:name"],
    "wasm_rich_valid.bin": [
        "type", "import", "function", "table", "memory", "global", "export",
        "start", "element", "datacount", "code", "data", "custom:name",
    ],
    "firmware.ihex": ["segment_0"],
    "firmware.srec": ["segment_0", "segment_1", "segment_2"],
    "gb_rom_valid.gb": ["ROM"],
    "nes_rom_valid.nes": ["PRG", "PRG_MIRROR", "CHR"],
    "snes_rom_valid.sfc": ["ROM"],
    "gba_rom_valid.gba": ["ROM"],
    "genesis_rom_valid.md": ["ROM"],
    "dotnet_valid.exe": [".text"],
    "dex_annotations_valid.bin": [
        "header", "string_ids", "type_ids", "class_defs", "data",
    ],
    "wasm_detail_valid.bin": [
        "type", "import", "function", "export", "start", "code", "custom:name",
    ],
    "macho_objc_valid.macho": [
        "__objc_classlist", "__objc_catlist", "__objc_protolist", "__objc_data",
    ],
}

EXPECT_ROM_ENTRY = {
    "gb_rom_valid.gb": 0x00,
    "nes_rom_valid.nes": 0x11,
    "snes_rom_valid.sfc": 0x5A,
    "gba_rom_valid.gba": 0x00,
    "genesis_rom_valid.md": 0x4E,
}

EXPECT_SYMBOLS = {
    "elf64_rich_valid.bin": ["main", "helper", "puts"],
    "elf32_valid.bin": ["main", "puts"],
    "elf64_be_valid.bin": ["main", "puts"],
    "elf32_be_valid.bin": ["main", "puts"],
    "pe32plus_rich_valid.bin": ["alpha", "beta", "FwdFn", "CreateFileW", "ordinal_9"],
    "macho64_valid.bin": ["_main", "_printf"],
    "coff_valid.bin": ["main", "puts", "very_long_symbol"],
    "dex_valid.bin": ["Lcom/Example;", "Lcom/Example;->main"],
    "dex_annotations_valid.bin": ["Lcom/Example;"],
    "wasm_valid.bin": ["env.print", "main"],
    "wasm_rich_valid.bin": ["env.print", "main", "mem"],
    "wasm_detail_valid.bin": ["env.print", "main"],
}


def check_valid_binary(client, spec, path):
    name = spec["name"]
    expected_format = spec["format"]
    info = call_tool_json(client, "open", {"path": path})
    for key in (
        "path", "format", "arch", "bits", "little_endian", "entry", "image_base",
        "sections", "segments", "symbols", "strings", "relocs", "libraries",
        "interp", "soname", "seek",
    ):
        require(key in info, f"open/info missing key {key!r}")
    require(info.get("path") == path, f"open path mismatch: {info.get('path')!r}")
    require(info.get("format") == expected_format,
            f"expected format {expected_format!r}, got {info.get('format')!r}")
    if "arch" in spec:
        require(info.get("arch") == spec["arch"],
                f"expected arch {spec['arch']!r}, got {info.get('arch')!r}")
    if "bits" in spec:
        require(info.get("bits") == spec["bits"],
                f"expected bits {spec['bits']!r}, got {info.get('bits')!r}")
    if "little_endian" in spec:
        require(info.get("little_endian") is spec["little_endian"],
                f"expected little_endian {spec['little_endian']!r}, got {info.get('little_endian')!r}")
    if "entry" in spec:
        require(info.get("entry") == spec["entry"],
                f"expected entry {spec['entry']!r}, got {info.get('entry')!r}")
    if "image_base" in spec:
        require(info.get("image_base") == spec["image_base"],
                f"expected image_base {spec['image_base']!r}, got {info.get('image_base')!r}")
    if spec["kind"] != "java":
        require(isinstance(info.get("sections"), int) and info["sections"] > 0,
                "open info reported no sections")

    info2 = call_tool_json(client, "info", {})
    require(info2.get("format") == expected_format,
            f"info format {info2.get('format')!r} != {expected_format!r}")
    require(info2.get("path") == path, "info path mismatch")
    require(info2.get("entry") == info.get("entry"), "info entry mismatch")

    sections_out = call_tool_json(client, "list_sections", {})
    sections = sections_out.get("sections")
    require(isinstance(sections, list) and len(sections) == info["sections"],
            "list_sections count mismatch")
    for sec in sections:
        for key in ("name", "addr", "size", "offset", "read", "write", "exec", "kind"):
            require(key in sec, f"list_sections entry missing {key!r}")
    section_names = {sec["name"] for sec in sections}
    for needed in EXPECT_SECTIONS.get(name, []):
        require(needed in section_names, f"missing expected section {needed!r}")

    symbols_out = call_tool_json(client, "list_symbols", {})
    symbols = symbols_out.get("symbols")
    require(isinstance(symbols, list) and len(symbols) == info["symbols"],
            "list_symbols count mismatch")
    for sym in symbols:
        for key in ("name", "addr", "size", "kind", "bind", "import"):
            require(key in sym, f"list_symbols entry missing {key!r}")
    symbol_names = {sym["name"] for sym in symbols}
    for needed in EXPECT_SYMBOLS.get(name, []):
        require(needed in symbol_names, f"missing expected symbol {needed!r}")

    hex_section = next((sec for sec in sections if sec["size"] >= 4), None)
    if hex_section is not None:
        hexdump = call_tool_text(client, "hexdump", {"addr": hex_section["addr"], "len": 4})
        require(len(hexdump.strip()) >= 4, "hexdump text unexpectedly short")

    def contains_addr(addr):
        for sec in sections:
            if sec["size"] > 0 and sec["addr"] <= addr < sec["addr"] + sec["size"]:
                return True
        return False

    if (spec.get("little_endian", True) and info.get("arch") != "unknown"
            and not spec.get("skip_disasm")):
        exec_section = next(
            (sec for sec in sections if sec.get("exec") and sec["size"] > 0), None
        )
        dis_addr = info["entry"]
        if not contains_addr(dis_addr):
            dis_addr = exec_section["addr"] if exec_section else dis_addr
        disasm = call_tool_json(client, "disassemble", {"addr": dis_addr, "count": 2})
        instructions = disasm.get("instructions")
        require(isinstance(instructions, list) and len(instructions) >= 1,
                f"disassemble expected instructions at 0x{dis_addr:x}")
        for insn in instructions:
            for key in ("addr", "size", "bytes_hex", "mnemonic", "operands"):
                require(key in insn, f"disassemble entry missing {key!r}")

    kind = spec["kind"]
    if kind in ("elf64", "elf32"):
        notes = call_tool_json(client, "list_notes", {})
        require(isinstance(notes.get("notes"), list), "list_notes missing notes array")
        require(isinstance(notes.get("build_id"), str), "list_notes missing build_id string")
        for note in notes["notes"]:
            for key in ("name", "kind", "desc_hex"):
                require(key in note, f"list_notes entry missing {key!r}")
        tls = call_tool_json(client, "elf_tls", {})
        require(isinstance(tls.get("found"), bool), "elf_tls missing found flag")
        if name == "elf64_rich_valid.bin":
            require(notes["build_id"] == "0102030405060708",
                    f"unexpected build_id {notes['build_id']!r}")
            require(any(n["name"] == "GNU" and n["kind"] == 3 for n in notes["notes"]),
                    "rich ELF missing GNU build-id note")
            require(tls["found"] is True, "rich ELF missing PT_TLS")
            require(tls.get("filesz") == 8 and tls.get("memsz") == 16,
                    f"rich ELF TLS sizes wrong: {tls}")
            require(tls.get("template_hex") == "1011121314151617",
                    f"rich ELF TLS template wrong: {tls.get('template_hex')!r}")
        else:
            require(tls["found"] is False, "plain ELF unexpectedly has PT_TLS")
    elif kind == "pe":
        exports_out = call_tool_json(client, "pe_exports", {})
        imports_out = call_tool_json(client, "pe_imports", {})
        exports = exports_out.get("exports")
        imports = imports_out.get("imports")
        require(isinstance(exports, list), "pe_exports missing exports array")
        require(isinstance(imports, list), "pe_imports missing imports array")
        for entry in exports:
            for key in ("name", "ordinal", "rva", "forwarder"):
                require(key in entry, f"pe_exports entry missing {key!r}")
        for entry in imports:
            for key in ("library", "name", "ordinal", "thunk_rva", "delay"):
                require(key in entry, f"pe_imports entry missing {key!r}")
        if name == "pe32plus_rich_valid.bin":
            export_names = {e["name"] for e in exports}
            require({"alpha", "beta", "FwdFn"} <= export_names,
                    f"rich PE exports incomplete: {sorted(export_names)}")
            require(any(e["name"] == "FwdFn" and e["forwarder"] == "KERNEL32.Sleep"
                        for e in exports), "rich PE missing forwarder")
            require(any(i["library"] == "KERNEL32.dll" and i["name"] == "CreateFileW"
                        for i in imports), "rich PE missing CreateFileW import")
            require(any(i["library"] == "KERNEL32.dll" and i["ordinal"] == 9
                        for i in imports), "rich PE missing ordinal import")
        else:
            require(exports == [] and imports == [],
                    "plain PE unexpectedly has import/export directories")
    elif kind == "macho64":
        exports_out = call_tool_json(client, "macho_exports", {})
        exports = exports_out.get("exports")
        require(isinstance(exports, list), "macho_exports missing exports array")
        for entry in exports:
            for key in ("name", "flags", "addr"):
                require(key in entry, f"macho_exports entry missing {key!r}")
        if name == "macho64_exports_valid.bin":
            require(any(e["name"] == "foo" and e["addr"] == 0x100000100 for e in exports),
                    f"macho_exports missing foo: {exports!r}")
        else:
            require(exports == [], f"unexpected Mach-O exports: {exports!r}")
        objc = call_tool_json(client, "list_objc_classes", {})
        require(isinstance(objc.get("classes"), list),
                "list_objc_classes missing classes array")
        expected_fat = spec.get("fat_tool")
        if expected_fat:
            fat = call_tool_json(client, "macho_fat", {"path": path})
            require(fat.get("valid") is True, f"macho_fat not valid: {fat!r}")
            require(fat.get("kind") == expected_fat,
                    f"macho_fat kind {fat.get('kind')!r} != {expected_fat!r}")
            slices = fat.get("slices")
            require(isinstance(slices, list), "macho_fat missing slices array")
            if expected_fat == "fat64":
                require(len(slices) == 2, f"macho_fat expected 2 slices: {slices!r}")
                require([s.get("cpu_name") for s in slices] == ["x86_64", "aarch64"],
                        f"macho_fat cpu names wrong: {slices!r}")
                require(slices[0].get("offset") == 0x1000 and slices[1].get("offset") == 0x2000,
                        f"macho_fat slice offsets wrong: {slices!r}")
                require(slices[0].get("size") == slices[1].get("size")
                        and slices[0].get("size") > 0,
                        f"macho_fat slice sizes wrong: {slices!r}")
            else:
                require(len(slices) == 1 and slices[0].get("cpu_name") == "x86_64",
                        f"macho_fat fat32 slices wrong: {slices!r}")
        if expected_fat:
            # Fat fixtures keep the whole fat container as image data; the ObjC tool rejects it
            # cleanly as a non-thin Mach-O image.
            require(is_tool_error(client.call_tool("macho_objc_meta", {})),
                    "macho_objc_meta accepted fat Mach-O container bytes")
        else:
            meta = call_tool_json(client, "macho_objc_meta", {})
            for key in ("classes", "categories", "protocols"):
                require(isinstance(meta.get(key), list),
                        f"macho_objc_meta missing {key} array")
            require(meta.get("entries_truncated") is False
                    and meta.get("strings_truncated") is False
                    and meta.get("truncated") is False,
                    f"macho_objc_meta unexpectedly truncated: {meta!r}")
        if name == "macho_objc_valid.macho":
            classes = meta["classes"]
            require(len(classes) == 2, f"macho_objc_meta classes wrong: {classes!r}")
            cls_a = classes[0]
            require(cls_a.get("name") == "ClassA"
                    and cls_a.get("superclass") == "ClassB",
                    f"macho_objc_meta ClassA wrong: {cls_a!r}")
            methods = {m.get("name"): m for m in cls_a.get("methods", [])}
            require(methods.get("-init", {}).get("types") == "v16@0:8"
                    and methods.get("-init", {}).get("imp") == 28672
                    and "doThing:" in methods,
                    f"macho_objc_meta ClassA methods wrong: {methods!r}")
            props = {p.get("name"): p for p in cls_a.get("properties", [])}
            require("prop1" in props and "prop2" in props
                    and 'T@"NSString",C,N,V_name' in props["prop1"].get("attrs", ""),
                    f"macho_objc_meta ClassA properties wrong: {props!r}")
            ivars = {i.get("name"): i for i in cls_a.get("ivars", [])}
            require(ivars.get("ivarName", {}).get("type_name") == "^{NSString=@}"
                    and ivars.get("ivarName", {}).get("offset") == 8
                    and ivars.get("ivarCount", {}).get("offset") == 16,
                    f"macho_objc_meta ClassA ivars wrong: {ivars!r}")
            require(cls_a.get("protocols") == ["ProtoA"],
                    f"macho_objc_meta ClassA protocols wrong: {cls_a!r}")
            require(classes[1].get("name") == "ClassB"
                    and any(m.get("name") == "relMethod"
                            for m in classes[1].get("methods", [])),
                    f"macho_objc_meta ClassB wrong: {classes[1]!r}")
            cats = meta["categories"]
            require(isinstance(cats, list) and len(cats) == 1
                    and cats[0].get("name") == "CatA"
                    and cats[0].get("class_name") == "ClassA"
                    and any(m.get("name") == "+catClass"
                            for m in cats[0].get("methods", [])),
                    f"macho_objc_meta categories wrong: {cats!r}")
            protos = {p.get("name"): p for p in meta["protocols"]}
            require(set(protos) == {"ProtoA", "ProtoB"}
                    and protos["ProtoA"].get("protocols") == ["ProtoB", "ProtoA"]
                    and any(m.get("name") == "optMethod"
                            for m in protos["ProtoA"].get("methods", []))
                    and any(m.get("name") == "oldMethod"
                            for m in protos["ProtoB"].get("methods", [])),
                    f"macho_objc_meta protocols wrong: {protos!r}")
    elif kind == "dex":
        verified = call_tool_json(client, "verify_dex", {})
        for key in ("header_ok", "size_ok", "checksum_ok", "signature_ok"):
            require(verified.get(key) is True, f"verify_dex {key} not true: {verified!r}")
        map_out = call_tool_json(client, "dex_map_list", {})
        items = map_out.get("items")
        require(isinstance(items, list) and len(items) >= 4, "dex_map_list missing items")
        map_names = {item.get("kind_name") for item in items}
        require({"header_item", "string_id_item", "method_id_item", "map_list"} <= map_names,
                f"dex_map_list kinds incomplete: {sorted(str(n) for n in map_names)}")
        for item in items:
            for key in ("kind", "kind_name", "size", "offset"):
                require(key in item, f"dex_map_list entry missing {key!r}")
        defs = call_tool_json(client, "dex_class_defs", {})
        classes = defs.get("classes")
        require(isinstance(classes, list) and len(classes) == 1,
                f"dex_class_defs expected 1 class: {defs!r}")
        cls = classes[0]
        require(cls.get("name") == "Lcom/Example;", f"dex class name wrong: {cls!r}")
        require(cls.get("superclass_name") == "Ljava/lang/Object;",
                f"dex superclass wrong: {cls!r}")
        require(cls.get("method_count") == 1 and cls.get("field_count") == 0,
                f"dex class member counts wrong: {cls!r}")
        code_out = call_tool_json(client, "dex_code_info", {"addr": 0x180})
        require(code_out.get("header_ok") is True and code_out.get("insns_size") == 2
                and code_out.get("registers_size") == 1,
                f"dex_code_info wrong: {code_out!r}")
        try_out = call_tool_json(client, "dex_try", {"addr": 0x180})
        require(try_out.get("tries") == [], f"dex_try expected no tries: {try_out!r}")
        dbg_out = call_tool_json(client, "dex_debug_info", {"addr": 0x180})
        for key in ("line_start", "parameters", "positions", "last_addr", "last_line"):
            require(key in dbg_out, f"dex_debug_info missing {key!r}")
    elif kind == "wasm":
        types_out = call_tool_json(client, "wasm_types", {})
        for key in ("types", "func_type_indices", "import_funcs", "export_funcs"):
            require(isinstance(types_out.get(key), list), f"wasm_types missing {key}")
        require(len(types_out["types"]) >= 1, "wasm_types returned no types")
        require(any(f["module"] == "env" and f["field"] == "print"
                    for f in types_out["import_funcs"]), "wasm_types missing env.print")
        require(any(f["name"] == "main" and f.get("type_index") == 0
                    for f in types_out["export_funcs"]), "wasm_types missing main export")
        names_out = call_tool_json(client, "wasm_names", {})
        require(names_out.get("module") == "fixture",
                f"wasm_names module wrong: {names_out.get('module')!r}")
        require(any(f.get("index") == 1 and f.get("name") == "main"
                    for f in names_out.get("functions", [])),
                "wasm_names missing function 1 main")
        sections_out = call_tool_json(client, "wasm_sections", {})
        for key in ("valid", "globals", "tables", "memories", "elements", "data", "data_count"):
            require(key in sections_out, f"wasm_sections missing {key!r}")
        if name == "wasm_rich_valid.bin":
            require(sections_out.get("valid") is True,
                    f"wasm_sections not valid: {sections_out!r}")
            require(len(sections_out["tables"]) == 1, "wasm_sections missing table")
            require(len(sections_out["memories"]) == 1, "wasm_sections missing memory")
            require(len(sections_out["globals"]) == 1, "wasm_sections missing global")
            require(len(sections_out["elements"]) == 1, "wasm_sections missing element")
            require(len(sections_out["data"]) == 1, "wasm_sections missing data segment")
            require(sections_out.get("data_count") == 1,
                    f"wasm_sections data_count wrong: {sections_out.get('data_count')!r}")
        detail = call_tool_json(client, "wasm_detail", {})
        require(detail.get("header_ok") is True, f"wasm_detail header not ok: {detail!r}")
        require(isinstance(detail.get("valid"), bool), f"wasm_detail missing valid flag: {detail!r}")
        require(isinstance(detail.get("counts"), dict), f"wasm_detail missing counts: {detail!r}")
        require(any(i.get("resolved_name") == "env.print"
                    for i in detail.get("imports", [])),
                f"wasm_detail missing env.print import: {detail!r}")
        if name in ("wasm_rich_valid.bin", "wasm_detail_valid.bin"):
            require(detail.get("valid") is True and detail.get("sections_valid") is True,
                    f"wasm_detail sections invalid: {detail!r}")
            require(detail.get("issues") == [], f"wasm_detail issues present: {detail!r}")
        if name == "wasm_detail_valid.bin":
            require(detail.get("module_name") == "fixture"
                    and detail.get("start") == 1
                    and detail.get("counts", {}).get("functions") == 2
                    and detail.get("counts", {}).get("imports") == 1
                    and detail.get("counts", {}).get("exports") == 2
                    and detail.get("counts", {}).get("custom_sections") == 1,
                    f"wasm_detail counts/module wrong: {detail!r}")
            names = detail.get("names", {})
            require(names.get("module") == "fixture"
                    and any(f.get("index") == 1 and f.get("name") == "main"
                            for f in names.get("functions", [])),
                    f"wasm_detail names wrong: {names!r}")
            functions = detail.get("functions", [])
            require(len(functions) == 2 and functions[1].get("name") == "main"
                    and functions[1].get("type_index") == 0,
                    f"wasm_detail functions wrong: {functions!r}")
            by_path = call_tool_json(client, "wasm_detail", {"path": path})
            require(by_path.get("valid") is True
                    and by_path.get("module_name") == "fixture",
                    f"wasm_detail by path wrong: {by_path!r}")
            bad_path = os.path.join(os.path.dirname(path), "wasm_detail_bad.bin")
            bad_resp = client.call_tool("wasm_detail", {"path": bad_path})
            require(not is_tool_error(bad_resp), f"wasm_detail bad fixture errored: {bad_resp!r}")
            bad_data = structured_content(bad_resp)
            require(isinstance(bad_data, dict) and bad_data.get("valid") is False
                    and bad_data.get("sections_valid") is False,
                    f"wasm_detail bad fixture result wrong: {bad_resp!r}")
            for arguments, needle in (
                ({"path": path + ".missing"}, "cannot read WASM file"),
                ({"path": "", }, "path must be between"),
                ({"path": path, "bogus": 1}, "invalid arguments"),
            ):
                resp = client.call_tool("wasm_detail", arguments)
                require(is_tool_error(resp) and needle in error_text(resp),
                        f"wasm_detail {arguments!r} expected {needle!r}: {resp!r}")
    elif kind == "java":
        jc = call_tool_json(client, "java_class_info", {"path": path})
        require(jc.get("valid") is True, f"java_class_info not valid: {jc!r}")
        require(jc.get("major") == 52 and jc.get("minor") == 0,
                f"java version wrong: {jc!r}")
        require(jc.get("name") == "com/example/Test", f"java class name wrong: {jc!r}")
        require(jc.get("super_name") == "java/lang/Object",
                f"java superclass wrong: {jc!r}")
        require(jc.get("interfaces") == ["com/example/IFace"],
                f"java interfaces wrong: {jc!r}")
        fields = jc.get("fields")
        require(isinstance(fields, list) and len(fields) == 1
                and fields[0].get("name") == "value" and fields[0].get("descriptor") == "I",
                f"java fields wrong: {fields!r}")
        methods = jc.get("methods")
        require(isinstance(methods, list) and len(methods) == 1
                and methods[0].get("name") == "run"
                and methods[0].get("descriptor") == "()V"
                and methods[0].get("code_size") == 3
                and methods[0].get("max_stack") == 2
                and methods[0].get("max_locals") == 3,
                f"java methods wrong: {methods!r}")
        require(jc.get("source_file") == "Test.java",
                f"java source_file wrong: {jc.get('source_file')!r}")
    elif kind == "ihex":
        require(info.get("entry") == 0x08000010,
                f"ihex entry wrong: {info.get('entry')!r}")
        ih = call_tool_json(client, "parse_ihex", {"path": path})
        require(ih.get("valid") is True, f"parse_ihex not valid: {ih!r}")
        require(ih.get("records") == 5, f"parse_ihex records wrong: {ih!r}")
        require(ih.get("start_addr") == 0x08000010,
                f"parse_ihex start_addr wrong: {ih!r}")
        require(ih.get("has_eof") is True, f"parse_ihex has_eof wrong: {ih!r}")
        require(ih.get("segments") == [{"addr": 0x10010, "size": 6}],
                f"parse_ihex segments wrong: {ih.get('segments')!r}")
    elif kind == "srec":
        require(info.get("entry") == 0x08000000,
                f"srec entry wrong: {info.get('entry')!r}")
        sr = call_tool_json(client, "parse_srec", {"path": path})
        require(sr.get("valid") is True, f"parse_srec not valid: {sr!r}")
        require(sr.get("records") == 5, f"parse_srec records wrong: {sr!r}")
        require(sr.get("start_addr") == 0x08000000,
                f"parse_srec start_addr wrong: {sr!r}")
        require(sr.get("header") == "HDR", f"parse_srec header wrong: {sr!r}")
        require(sr.get("segments") == [
            {"addr": 0x1000, "size": 4},
            {"addr": 0x123456, "size": 2},
            {"addr": 0x08000000, "size": 1},
        ], f"parse_srec segments wrong: {sr.get('segments')!r}")
    elif kind == "rom":
        expected_byte = EXPECT_ROM_ENTRY.get(name)
        require(expected_byte is not None, f"missing ROM entry expectation for {name}")
        rb = call_tool_json(client, "read_bytes", {"addr": info["entry"], "len": 1})
        require(rb.get("data") == [expected_byte],
                f"ROM entry byte wrong: {rb.get('data')!r} != [{expected_byte}]")
    elif kind == "dotnet":
        tables = call_tool_json(client, "dotnet_tables", {})
        require(tables.get("valid") is True, f"dotnet_tables not valid: {tables!r}")
        module = tables.get("module")
        require(isinstance(module, dict) and module.get("name") == "Test.dll",
                f"dotnet module wrong: {module!r}")
        types = tables.get("types")
        require(isinstance(types, list)
                and any(t.get("full_name") == "Demo.Program" for t in types),
                f"dotnet types wrong: {types!r}")
        fields = tables.get("fields")
        require(isinstance(fields, list)
                and any(f.get("name") == "count"
                        and f.get("owner_type_name") == "Demo.Program" for f in fields),
                f"dotnet fields wrong: {fields!r}")
        methods = tables.get("methods")
        require(isinstance(methods, list) and len(methods) == 2,
                f"dotnet methods wrong: {methods!r}")
        method_by_name = {m.get("name"): m for m in methods}
        require(method_by_name.get("Main", {}).get("rva") == 0x2400,
                f"dotnet Main rva wrong: {methods!r}")
        require(method_by_name.get("Helper", {}).get("rva") == 0x2600,
                f"dotnet Helper rva wrong: {methods!r}")
        require(method_by_name.get("Main", {}).get("owner_type_name") == "Demo.Program",
                f"dotnet Main owner wrong: {methods!r}")
        refs = tables.get("member_refs")
        require(isinstance(refs, list)
                and any(r.get("name") == "ToString"
                        and r.get("resolved_class") == "Demo.Program" for r in refs),
                f"dotnet member_refs wrong: {refs!r}")
        assemblies = tables.get("assemblies")
        require(isinstance(assemblies, list)
                and any(a.get("name") == "TestAsm" for a in assemblies),
                f"dotnet assemblies wrong: {assemblies!r}")
        asm_refs = tables.get("assembly_refs")
        require(isinstance(asm_refs, list)
                and any(a.get("name") == "System.Runtime" for a in asm_refs),
                f"dotnet assembly_refs wrong: {asm_refs!r}")
        counts = tables.get("counts")
        require(isinstance(counts, dict) and counts.get("types") == 1
                and counts.get("methods") == 2 and counts.get("fields") == 1
                and counts.get("member_refs") == 1,
                f"dotnet table counts wrong: {counts!r}")
        require(tables.get("truncated") is False, "dotnet_tables unexpectedly truncated")

        bodies_out = call_tool_json(client, "dotnet_method_bodies", {})
        summary = bodies_out.get("summary")
        require(isinstance(summary, dict) and summary.get("total") == 2
                and summary.get("tiny") == 1 and summary.get("fat") == 1
                and summary.get("total_code_size") == 14
                and summary.get("total_il_bytes") == 14
                and summary.get("with_exception_clauses") == 1,
                f"dotnet method body summary wrong: {summary!r}")
        bodies = bodies_out.get("bodies")
        require(isinstance(bodies, list) and len(bodies) == 2,
                f"dotnet method bodies wrong: {bodies!r}")
        tiny = next((b for b in bodies if b.get("header_kind") == "tiny"), None)
        fat = next((b for b in bodies if b.get("header_kind") == "fat"), None)
        require(tiny is not None and tiny.get("rva") == 0x2400
                and tiny.get("il_hex") == "1718582a",
                f"dotnet tiny body wrong: {tiny!r}")
        require(fat is not None and fat.get("rva") == 0x2600
                and fat.get("il_hex") == "001718582a001718582a"
                and len(fat.get("exception_clauses", [])) == 1,
                f"dotnet fat body wrong: {fat!r}")
        require(bodies_out.get("truncated") is False, "dotnet bodies unexpectedly truncated")
        limited = call_tool_json(client, "dotnet_method_bodies", {"limit": 1})
        require(len(limited.get("bodies", [])) == 1 and limited.get("truncated") is True,
                f"dotnet limit handling wrong: {limited!r}")
        for tool, arguments in (
            ("dotnet_method_bodies", {"limit": 0}),
            ("dotnet_method_bodies", {"bogus": 1}),
            ("dotnet_tables", {"bogus": 1}),
        ):
            require(is_tool_error(client.call_tool(tool, arguments)),
                    f"{tool} accepted invalid arguments {arguments!r}")
    elif kind == "dex_anno":
        verified = call_tool_json(client, "verify_dex", {})
        for key in ("header_ok", "size_ok", "checksum_ok", "signature_ok"):
            require(verified.get(key) is True, f"dex annotations verify_dex {key} not true")
        class0 = call_tool_json(client, "dex_annotations", {"class_idx": 0})
        require(class0.get("class_idx") == 0, f"dex_annotations class_idx wrong: {class0!r}")
        anns = class0.get("annotations")
        require(isinstance(anns, list) and len(anns) == 2,
                f"dex class annotations wrong: {anns!r}")
        first = anns[0]
        require(first.get("visibility") == 1 and first.get("visibility_name") == "runtime",
                f"dex annotation visibility wrong: {first!r}")
        require(first.get("type_name") == "Lcom/Example/Anno;",
                f"dex annotation type name wrong: {first!r}")
        elems = first.get("elements")
        require(isinstance(elems, list) and len(elems) == 5,
                f"dex annotation elements wrong: {elems!r}")
        require(elems[0].get("name") == "value"
                and elems[0].get("value", {}).get("kind") == "int"
                and elems[0].get("value", {}).get("int_value") == 42,
                f"dex int element wrong: {elems[0]!r}")
        require(elems[1].get("value", {}).get("kind") == "string"
                and elems[1].get("value", {}).get("string_value") == "hello",
                f"dex string element wrong: {elems[1]!r}")
        require(elems[2].get("name") == "I"
                and elems[2].get("value", {}).get("kind") == "type"
                and elems[2].get("value", {}).get("type_value") == "Lcom/Example/Anno;",
                f"dex type element wrong: {elems[2]!r}")
        arr = elems[3].get("value", {})
        require(arr.get("kind") == "array" and len(arr.get("array", [])) == 2
                and arr["array"][0].get("kind") == "int"
                and arr["array"][0].get("int_value") == 7
                and arr["array"][1].get("kind") == "null",
                f"dex array element wrong: {arr!r}")
        nested = elems[4].get("value", {}).get("annotation", {})
        require(elems[4].get("value", {}).get("kind") == "annotation"
                and nested.get("visibility_name") == "build"
                and nested.get("type_name") == "Lcom/Example;"
                and nested.get("elements", [{}])[0].get("value", {}).get("int_value") == 9,
                f"dex nested annotation wrong: {nested!r}")
        require(class0.get("truncated") is False, "dex class annotations truncated")
        dirs = call_tool_json(client, "dex_annotations", {})
        entries = dirs.get("directories")
        require(isinstance(entries, list) and len(entries) == 1,
                f"dex annotation directories wrong: {dirs!r}")
        entry = entries[0]
        require(entry.get("name") == "Lcom/Example;"
                and entry.get("class_idx") == 0
                and [f.get("idx") for f in entry.get("fields", [])] == [5]
                and [m.get("idx") for m in entry.get("methods", [])] == [7]
                and [p.get("idx") for p in entry.get("parameters", [])] == [7],
                f"dex annotation directory entry wrong: {entry!r}")
        for arguments, needle in (
            ({"class_idx": 2}, "cannot parse annotations"),
            ({"class_idx": 3}, "out of range"),
            ({"class_idx": 999}, "out of range"),
            ({"bogus": 1}, "invalid arguments"),
        ):
            resp = client.call_tool("dex_annotations", arguments)
            require(is_tool_error(resp) and needle in error_text(resp),
                    f"dex_annotations {arguments!r} expected {needle!r}: {resp!r}")


def check_valid_core(client, spec, path):
    info = call_tool_json(client, "open", {"path": path})
    require(info.get("format") == "ELF64", f"core open format wrong: {info!r}")
    require(info.get("arch") == "x86-64", f"core open arch wrong: {info!r}")
    require(info.get("bits") == 64, f"core open bits wrong: {info!r}")
    require(info.get("little_endian") is True, f"core open endianness wrong: {info!r}")
    require(info.get("sections") == 0, f"core open expected no sections: {info!r}")
    require(info.get("segments") == 2, f"core open expected 2 segments: {info!r}")

    core = call_tool_json(client, "core_debug_info", {"path": path})
    for key, value in (
        ("valid", True),
        ("format", "ELF64"),
        ("arch", "x86-64"),
        ("bits", 64),
        ("little_endian", True),
        ("pc", 272),
        ("truncated", False),
    ):
        require(core.get(key) == value,
                f"core_debug_info {key} wrong: {core.get(key)!r} != {value!r}")
    threads = core.get("threads")
    require(isinstance(threads, list) and len(threads) == 1,
            f"core_debug_info threads wrong: {threads!r}")
    thread = threads[0]
    require(thread.get("tid") == 1234 and thread.get("pid") == 1234,
            f"core_debug_info thread ids wrong: {thread!r}")
    registers = {r.get("name"): r.get("value") for r in thread.get("registers", [])}
    require(registers.get("r15") == 256 and registers.get("rip") == 272
            and registers.get("rsp") == 275,
            f"core_debug_info registers wrong: {registers!r}")
    maps = core.get("maps")
    require(isinstance(maps, list) and len(maps) == 1
            and maps[0].get("start") == 0x400000 and maps[0].get("end") == 0x400040
            and maps[0].get("read") is True and maps[0].get("write") is True
            and maps[0].get("exec") is False,
            f"core_debug_info maps wrong: {maps!r}")
    require(core.get("auxv") == [{"kind": 3, "value": 4096}],
            f"core_debug_info auxv wrong: {core.get('auxv')!r}")
    nt_file = core.get("nt_file")
    require(isinstance(nt_file, list) and len(nt_file) == 1
            and nt_file[0].get("start") == 0x400000
            and nt_file[0].get("end") == 0x401000
            and nt_file[0].get("path") == "/bin/cat",
            f"core_debug_info nt_file wrong: {nt_file!r}")

    read0 = call_tool_json(client, "core_debug_read",
                           {"path": path, "addr": 0x400000, "len": 4})
    require(read0.get("bytes_hex") == "10111213" and read0.get("size") == 4,
            f"core_debug_read first read wrong: {read0!r}")
    read1 = call_tool_json(client, "core_debug_read",
                           {"path": path, "addr": 0x400010, "len": 4})
    require(read1.get("bytes_hex") == "20212223" and read1.get("size") == 4,
            f"core_debug_read second read wrong: {read1!r}")
    for arguments, needle in (
        ({"path": path, "addr": 0x500000, "len": 4}, "cannot read"),
        ({"path": path, "addr": 0xFFFFFFFFFFFFFFFF, "len": 4}, "from core dump"),
        ({"path": path, "addr": 0x400000, "len": 0}, "len must be between"),
        ({"path": path, "addr": 0x400000, "len": 1048577}, "len must be between"),
        ({"path": path, "addr": 0x400000, "len": 4, "bogus": 1}, "invalid arguments"),
        ({"path": path + ".missing"}, "cannot read"),
    ):
        tool = "core_debug_info" if "addr" not in arguments else "core_debug_read"
        resp = client.call_tool(tool, arguments)
        require(is_tool_error(resp) and needle in error_text(resp),
                f"{tool} {arguments!r} expected {needle!r}: {resp!r}")


def check_valid_pdb(client, spec, path):
    lookup = call_tool_json(client, "pdb_lookup", {"path": path, "rva": 4112})
    require(lookup.get("valid") is True and lookup.get("rva") == 4112,
            f"pdb_lookup basic result wrong: {lookup!r}")
    require(lookup.get("module") == "main.obj", f"pdb_lookup module wrong: {lookup!r}")
    sc = lookup.get("section_contribution")
    require(isinstance(sc, dict) and sc.get("section") == 1
            and sc.get("offset") == 4096 and sc.get("size") == 512,
            f"pdb_lookup section contribution wrong: {sc!r}")
    line = lookup.get("line")
    require(isinstance(line, dict) and line.get("file") == "C:/src/main.c"
            and line.get("line") == 11 and line.get("address") == 4112,
            f"pdb_lookup line wrong: {line!r}")
    functions = lookup.get("functions")
    require(isinstance(functions, list)
            and any(f.get("name") == "main" and f.get("kind_name") == "S_GPROC32"
                    for f in functions),
            f"pdb_lookup functions wrong: {functions!r}")
    publics = lookup.get("public_symbols")
    require(isinstance(publics, list)
            and any(p.get("name") == "pub_fn" and p.get("kind_name") == "S_PUB32"
                    for p in publics),
            f"pdb_lookup public symbols wrong: {publics!r}")
    types = lookup.get("types")
    require(isinstance(types, list)
            and any(t.get("name") == "MyStruct" and t.get("kind_name") == "LF_STRUCTURE"
                    for t in types),
            f"pdb_lookup types wrong: {types!r}")
    require(lookup.get("truncated") is False, "pdb_lookup unexpectedly truncated")

    miss = call_tool_json(client, "pdb_lookup", {"path": path, "rva": 0x100000})
    require(miss.get("valid") is True and miss.get("rva") == 0x100000
            and miss.get("module") == "" and miss.get("line") is None
            and miss.get("functions") == [] and miss.get("types") == []
            and miss.get("truncated") is False,
            f"pdb_lookup unmatched rva wrong: {miss!r}")

    summary = call_tool_json(client, "pdb_summary", {"path": path})
    for key, value in (
        ("valid", True),
        ("stream_count", 6),
        ("detail_valid", True),
        ("symbols_valid", True),
        ("types_valid", True),
        ("lines_valid", True),
        ("module_count", 1),
        ("contribution_count", 1),
        ("symbol_module_count", 1),
        ("line_module_count", 1),
        ("file_count", 1),
        ("line_block_count", 1),
        ("line_count", 2),
        ("symbol_count", 2),
        ("function_count", 1),
        ("public_symbol_count", 1),
        ("type_count", 1),
        ("truncated", False),
    ):
        require(summary.get(key) == value,
                f"pdb_summary {key} wrong: {summary.get(key)!r} != {value!r}")
    info = summary.get("info")
    require(isinstance(info, dict)
            and info.get("guid_hex") == "112233445566778899aabbccddeeff00"
            and info.get("path") == "C:/build/lookup.pdb",
            f"pdb_summary info wrong: {info!r}")
    dbi = summary.get("dbi")
    require(isinstance(dbi, dict) and dbi.get("version") == 20091201
            and dbi.get("machine") == 34404,
            f"pdb_summary dbi wrong: {dbi!r}")
    for tool, arguments, needle in (
        ("pdb_lookup", {"path": path, "rva": -1}, "invalid arguments"),
        ("pdb_lookup", {"path": path, "rva": 4112, "bogus": 1}, "invalid arguments"),
        ("pdb_lookup", {"path": path}, "invalid arguments"),
        ("pdb_lookup", {"path": path + ".missing", "rva": 0}, "cannot read"),
        ("pdb_summary", {"path": path + ".missing"}, "cannot read"),
        ("pdb_summary", {"path": path, "bogus": 1}, "invalid arguments"),
    ):
        resp = client.call_tool(tool, arguments)
        require(is_tool_error(resp) and needle in error_text(resp),
                f"{tool} {arguments!r} expected {needle!r}: {resp!r}")


def check_valid_archive(client, spec, path):
    data = call_tool_json(client, "list_archive", {"path": path})
    entries = data.get("entries")
    require(isinstance(entries, list) and len(entries) == 1,
            f"list_archive expected 1 entry, got {entries!r}")
    entry = entries[0]
    for key in ("name", "offset", "size", "compressed_size", "method", "crc32"):
        require(key in entry, f"list_archive entry missing {key!r}")
    if spec["kind"] == "ar":
        require(entry["name"] == "member.o", f"ar member name wrong: {entry['name']!r}")
        require(entry["offset"] == 68, f"ar member offset wrong: {entry['offset']}")
        require(entry["size"] == 8 and entry["compressed_size"] == 8,
                f"ar member size wrong: {entry}")
        require(entry["method"] == 0 and entry["crc32"] == 0,
                f"ar member metadata wrong: {entry}")
    else:
        require(entry["name"] == "hello.txt", f"zip member name wrong: {entry['name']!r}")
        require(entry["offset"] == 0, f"zip member offset wrong: {entry['offset']}")
        require(entry["size"] == 10 and entry["compressed_size"] == 10,
                f"zip member size wrong: {entry}")
        require(entry["method"] == 0, f"zip method wrong: {entry['method']}")
        require(entry["crc32"] == 1209125192, f"zip crc wrong: {entry['crc32']}")


def check_extra_tools(client, fixture_dir, record):
    def run(name, fn):
        try:
            detail = fn()
            require(client.alive(), "server exited")
            record(True, name, detail)
        except Exception as exc:
            record(False, name, str(exc))

    def demangle():
        out = call_tool_json(client, "demangle_rust", {
            "name": "_ZN4core3fmt9Formatter3pad17h0123456789abcdefE",
        })
        require(out.get("rust") is True, f"demangle_rust flag wrong: {out!r}")
        require(isinstance(out.get("demangled"), str)
                and "core::fmt::Formatter::pad" in out["demangled"],
                f"demangle_rust result wrong: {out!r}")
        resp = client.call_tool("demangle_rust", {"name": "plain_symbol"})
        require(is_tool_error(resp), "demangle_rust accepted a plain symbol")
        return "demangles legacy Rust symbol; rejects plain symbol"

    def assemble():
        out = call_tool_json(client, "assemble", {"text": "mov eax, 1"})
        require(out.get("bytes_hex") == "b801000000" and out.get("size") == 5,
                f"assemble result wrong: {out!r}")
        resp = client.call_tool("assemble", {"text": "not an instruction"})
        require(is_tool_error(resp), "assemble accepted invalid text")
        return "assembles mov eax, 1; rejects invalid text"

    def dwarf_expr():
        out = call_tool_json(client, "dwarf_expr_eval", {"hex": "33 34 22"})
        require(out.get("ok") is True and out.get("stack") == [7]
                and out.get("steps") == 3,
                f"dwarf_expr_eval result wrong: {out!r}")
        return "evaluates DWARF expression to [7]"

    def decompile_rop():
        elf = os.path.join(fixture_dir, "elf64_valid.bin")
        info = call_tool_json(client, "open", {"path": elf})
        require(info.get("format") == "ELF64", f"open elf64 failed: {info!r}")
        dec = call_tool_json(client, "decompile", {})
        for key in ("addr", "name", "text", "structured", "blocks_rendered"):
            require(key in dec, f"decompile missing {key!r}")
        require(isinstance(dec.get("text"), str) and dec["text"].strip() != "",
                "decompile returned empty text")
        rop = call_tool_json(client, "search_rop", {"max_depth": 8, "limit": 5})
        gadgets = rop.get("gadgets")
        require(isinstance(gadgets, list) and len(gadgets) >= 1,
                f"search_rop returned no gadgets: {rop!r}")
        for gadget in gadgets:
            for key in ("addr", "size", "text"):
                require(key in gadget, f"search_rop gadget missing {key!r}")
        return "decompiles entry0 and finds ROP gadgets"

    def assemble_new_archs():
        cases = [
            ("assemble_8051", "nop", "00", 1),
            ("assemble_avr", "nop", "0000", 2),
            ("assemble_m68k", "nop", "4e71", 2),
            ("assemble_gb", "ld a,0x55", "3e55", 2),
            ("assemble_spc700", "mov a,#0x55", "e855", 2),
            ("assemble_6809", "nop", "12", 1),
            ("assemble_65816", "nop", "ea", 1),
            ("assemble_6800", "nop", "01", 1),
        ]
        for tool, text, hexbytes, size in cases:
            out = call_tool_json(client, tool, {"text": text})
            require(out.get("bytes_hex") == hexbytes and out.get("size") == size,
                    f"{tool} result wrong: {out!r}")
            resp = client.call_tool(tool, {"text": "bogus"})
            require(is_tool_error(resp), f"{tool} accepted invalid text")
        return f"assembles {len(cases)} Wave 40-50 architectures; rejects invalid text"

    def decompile_new_archs():
        cases = [
            ("mcore", b"\x60\x51\x00\xcf", "r1 = 0x5;"),
            ("arc", b"\x34\xda\xe0\x7e", "r2 = 0x34;"),
            ("v810", b"\x41\x00\x00\x64", "r2 = r1;"),
        ]
        with tempfile.TemporaryDirectory(prefix="blure-corpus-raw-") as tmpdir:
            for arch, code, needle in cases:
                raw = os.path.join(tmpdir, f"{arch}.bin")
                with open(raw, "wb") as fh:
                    fh.write(code)
                opened = call_tool_json(client, "open_raw", {
                    "path": raw, "arch": arch, "base": 0x1000,
                })
                require(opened.get("arch") == arch,
                        f"open_raw {arch} arch mismatch: {opened!r}")
                dec = call_tool_json(client, "decompile", {"addr": 0x1000})
                require(dec.get("structured") is True
                        and needle in str(dec.get("text", "")),
                        f"decompile {arch} wrong: {dec!r}")
        return f"open_raw + decompile for {len(cases)} Wave 47-49 architectures"

    def cross_format_errors():
        elf = os.path.join(fixture_dir, "elf64_valid.bin")
        pe = os.path.join(fixture_dir, "pe32plus_valid.bin")
        call_tool_json(client, "open", {"path": elf})
        for tool, arguments in (
            ("dotnet_tables", {}),
            ("dotnet_method_bodies", {}),
            ("macho_objc_meta", {}),
            ("dex_annotations", {}),
        ):
            resp = client.call_tool(tool, arguments)
            require(is_tool_error(resp), f"{tool} accepted ELF64 image")
        call_tool_json(client, "open", {"path": pe})
        for tool, arguments in (
            ("dotnet_tables", {}),
            ("dotnet_method_bodies", {}),
        ):
            resp = client.call_tool(tool, arguments)
            require(is_tool_error(resp), f"{tool} accepted non-.NET PE image")
        return "state tools reject wrong image formats"

    def malformed_path_tools():
        checks = [
            ("parse_ihex", "firmware_bad.ihex", None),
            ("parse_srec", "firmware_bad.srec", None),
            ("java_class_info", "java_bad.class", None),
            ("pdb_info", "firmware_malformed.ihex", None),
            ("pdb_lookup", "firmware_malformed.ihex", {"rva": 0}),
            ("pdb_summary", "firmware_malformed.ihex", None),
            ("core_debug_info", "firmware_malformed.ihex", None),
            ("wasm_detail", "firmware_malformed.ihex", None),
            ("macho_fat", "macho_fat_bad.bin", None),
        ]
        details = []
        for tool, fname, extra in checks:
            path = os.path.join(fixture_dir, fname)
            arguments = {"path": path}
            if extra:
                arguments.update(extra)
            resp = client.call_tool(tool, arguments)
            if is_tool_error(resp):
                details.append(f"{tool}:error")
                continue
            data = structured_content(resp)
            require(isinstance(data, dict), f"{tool}: missing structured content")
            require(data.get("valid") is False,
                    f"{tool}: expected valid=false, got {data!r}")
            details.append(f"{tool}:valid=false")
        return "; ".join(details)

    run("tool_demangle_rust", demangle)
    run("tool_assemble", assemble)
    run("tool_assemble_new_archs", assemble_new_archs)
    run("tool_decompile_new_archs", decompile_new_archs)
    run("tool_cross_format_errors", cross_format_errors)
    run("tool_dwarf_expr_eval", dwarf_expr)
    run("tool_decompile_search_rop", decompile_rop)
    run("tool_malformed_path_tools", malformed_path_tools)


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    default_fixtures = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_corpus")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mcp", default=os.path.join("dist", "blure-mcp"),
                        help="path to blure-mcp binary (default: dist/blure-mcp)")
    parser.add_argument("--fixtures", default=None, help="fixture directory")
    parser.add_argument("fixtures_pos", nargs="?", default=None, help="fixture directory")
    args = parser.parse_args()

    mcp_path = args.mcp if os.path.isabs(args.mcp) else os.path.join(root, args.mcp)
    fixture_dir = args.fixtures or args.fixtures_pos or default_fixtures
    fixture_dir = fixture_dir if os.path.isabs(fixture_dir) else os.path.join(root, fixture_dir)

    if not os.path.isfile(mcp_path):
        print(f"error: blure-mcp binary not found: {mcp_path}", file=sys.stderr)
        return 2
    missing = [spec["name"] for spec in generate_corpus.FIXTURES
               if not os.path.isfile(os.path.join(fixture_dir, spec["name"]))]
    if missing:
        print(f"error: missing fixtures in {fixture_dir}: {', '.join(missing)}", file=sys.stderr)
        print("run: python3 tests/generate_corpus.py " + fixture_dir, file=sys.stderr)
        return 2

    passed = 0
    failed = 0
    results = []
    client = McpClient(mcp_path)
    handshake_ok = False

    def record(ok, name, detail):
        nonlocal passed, failed
        results.append((ok, name, detail))
        if ok:
            passed += 1
        else:
            failed += 1

    try:
        init = client.request("initialize", {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "blure-corpus-check", "version": "1"},
        })
        if "error" in init or "result" not in init:
            raise RuntimeError(f"initialize failed: {error_text(init) or init}")
        client.notify("notifications/initialized")
        handshake_ok = True
        list_tool_names(client)
        check_extra_tools(client, fixture_dir, record)

        crashed = None
        for spec in generate_corpus.FIXTURES:
            name = spec["name"]
            path = os.path.join(fixture_dir, name)
            if crashed is not None:
                record(False, name, f"not run: {crashed}")
                continue
            if not spec["malformed"]:
                try:
                    if spec["kind"] in ("ar", "zip"):
                        check_valid_archive(client, spec, path)
                        detail = f"valid {spec['kind']} archive and format tools"
                    elif spec["kind"] == "core":
                        check_valid_core(client, spec, path)
                        detail = "valid ELF core and core_debug tools"
                    elif spec["kind"] == "pdb":
                        check_valid_pdb(client, spec, path)
                        detail = "valid PDB/MSF and pdb_lookup/pdb_summary tools"
                    else:
                        check_valid_binary(client, spec, path)
                        detail = f"valid {spec['format']} and format tools"
                except FixtureFailure as exc:
                    record(False, name, str(exc))
                    continue
                except Exception as exc:  # timeout, EOF, protocol error
                    crashed = f"transport failure on {name}: {exc}"
                    record(False, name, crashed)
                    if client.alive():
                        client.kill()
                    continue
                if not client.alive():
                    crashed = f"server exited with code {client.proc.returncode} after {name}"
                    record(False, name, crashed)
                    continue
                record(True, name, detail)
                continue

            # Malformed, corrupt-header, and truncated fixtures.
            if spec["kind"] in ("ar", "zip"):
                tool = "list_archive"
            elif spec.get("path_tool"):
                tool = spec["path_tool"]
            else:
                tool = "open"
            try:
                resp = client.call_tool(tool, {"path": path})
            except Exception as exc:
                crashed = f"transport failure on {name}: {exc}"
                record(False, name, crashed)
                if client.alive():
                    client.kill()
                continue
            if not client.alive():
                crashed = f"server exited with code {client.proc.returncode} after {name}"
                record(False, name, crashed)
                continue
            handled = is_tool_error(resp)
            if not handled:
                data = structured_content(resp)
                if spec.get("truncated") and isinstance(data, dict):
                    if tool == "open":
                        ok_partial = data.get("format") == spec["format"]
                    elif tool == "list_archive":
                        ok_partial = isinstance(data.get("entries"), list)
                    elif tool in ("core_debug_info", "pdb_summary", "pdb_lookup"):
                        ok_partial = data.get("valid") is True
                    else:
                        ok_partial = True
                    if not ok_partial:
                        record(False, name, f"truncated returned unexpected result {resp!r}")
                        continue
                else:
                    record(False, name, f"expected graceful error, got {resp!r}")
                    continue
            try:
                list_tool_names(client)
                require(client.alive(), "server exited after malformed input")
            except Exception as exc:
                record(False, name, f"server unhealthy after malformed input: {exc}")
                if not client.alive():
                    crashed = f"server exited after {name}"
                continue
            if handled:
                detail = f"handled error: {result_reason(resp)}"
            else:
                detail = "truncated input parsed partially without crash"
            record(True, name, detail)

        # After all malformed inputs, reopening a valid fixture must still work.
        if crashed is None:
            try:
                reopen = call_tool_json(
                    client, "open", {"path": os.path.join(fixture_dir, "elf64_valid.bin")}
                )
                require(reopen.get("format") == "ELF64",
                        f"reopen returned format {reopen.get('format')!r}")
                record(True, "reopen_after_malformed", "ELF64 reopened and info answered")
            except Exception as exc:
                record(False, "reopen_after_malformed", str(exc))
        else:
            record(False, "reopen_after_malformed", f"not run: {crashed}")

        if handshake_ok:
            rc = client.shutdown()
            if rc is None:
                record(False, "clean_exit", "server did not exit after stdin EOF")
            elif rc != 0:
                record(False, "clean_exit", f"server exit code {rc}")
            else:
                record(True, "clean_exit", "exit 0")
            if not client.alive():
                err = client.stderr_text().strip()
                if err:
                    record(False, "stderr", err.splitlines()[-1])
    except Exception as exc:
        record(False, "handshake", str(exc))
        client.kill()
    finally:
        if client.alive():
            client.kill()
        try:
            client.stderr.close()
        except OSError:
            pass

    for ok, name, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    total = passed + failed
    print(f"corpus check: {passed}/{total} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
