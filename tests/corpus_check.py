#!/usr/bin/env python3
"""Run generated binary fixtures through blure-mcp over stdio.

Valid fixtures open and exercise format-appropriate MCP tools (including
big-endian ELF, Java class, Intel HEX, S-record, Mach-O fat64, rich WASM and
the wave 25-29 tools); malformed, corrupt-header, and truncated fixtures must
fail gracefully (or parse partially for truncations) without taking the server
down. After every negative input the runner checks tools/list, then reopens a
valid fixture at the end.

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
    "wasm_valid.bin": ["env.print", "main"],
    "wasm_rich_valid.bin": ["env.print", "main", "mem"],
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

    if spec.get("little_endian", True) and info.get("arch") != "unknown":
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

    def malformed_path_tools():
        checks = [
            ("parse_ihex", "firmware_bad.ihex"),
            ("parse_srec", "firmware_bad.srec"),
            ("java_class_info", "java_bad.class"),
            ("pdb_info", "firmware_malformed.ihex"),
            ("macho_fat", "macho_fat_bad.bin"),
        ]
        details = []
        for tool, fname in checks:
            path = os.path.join(fixture_dir, fname)
            resp = client.call_tool(tool, {"path": path})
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
            tool = "list_archive" if spec["kind"] in ("ar", "zip") else "open"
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
                    else:
                        ok_partial = isinstance(data.get("entries"), list)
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
