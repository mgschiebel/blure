# WS-2.12 — Server-Sent Events (SSE) framing helper

## Goal
Add a pure, bounded SSE event-stream parser/formatter in `packages/protocol` for future MCP
HTTP streaming and daemon notifications: incremental line/event parsing plus event encoding.

## Background / references
- SSE (`text/event-stream`) format: lines terminated by LF/CRLF/CR; fields `event:`,
  `id:`, `retry:` (digits only), `data:` (leading single space optional), comments lines `:`.
  Blank line dispatches event (if any data/fields set; ping comment does not). Multiple data
  lines join with `\n`; payload length cap; `id` must not contain NUL; unknown fields ignored.
- `packages/protocol/protocol.blood` DTO style, `docs/DECISIONS.md` (native Blood), `docs/BLOOD_NOTES.md`.
- Existing `http_server.blood`/`http_server` streaming uses no SSE yet; integrate later.

## File scope
- NEW `packages/protocol/sse.blood`
- NEW `packages/protocol/sse_tests.blood`
- NEW `docs/workstreams/WS-2.12-sse-framing.md` (this brief)

Must not edit existing protocol files, engine/MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct SseEvent {
    pub event: str,        // default "message" when empty/unset? Document (raw empty vs default)
    pub data: str,
    pub id: str,
    pub retry: Option<u64>,
}

/// Incremental parser for SSE byte streams. `feed(bytes)` appends bounded partial line data
/// and returns dispatched events in order; malformed/oversized input stops/ignores safely
/// without losing already-emitted events; `finish()` returns remaining partial line/event
/// dispatch (or drops per spec; document).
pub struct SseParser {
    pub pending: str,
    pub cur_event: str,
    pub cur_data: str,
    pub cur_id: str,
    pub cur_retry: Option<u64>,
    pub seen_field: bool,
    pub total: u64,
}
pub fn SseParser.new() -> SseParser
pub fn SseParser.feed(mut p: SseParser, chunk: [u8]) -> Vec<SseEvent>
pub fn SseParser.finish(mut p: SseParser) -> Vec<SseEvent>   // feed final line/blank handling documented

/// Encodes one event as SSE text: `event: ...\n` (when non-empty), `id: ...\n` (when non-empty),
/// `retry: ...\n` (when Some), each data line prefixed `data: ` and `\n`, final blank line.
pub fn encode_sse_event(ev: SseEvent) -> str
/// Convenience encoder for a data-only message event.
pub fn encode_sse_message(data: str) -> str
```
Rules: partial strings returned accumulate across chunk boundaries safely (UTF-8? treat bytes as
UTF-8 lossy or reject invalid; document; simple ASCII/UTF-8 pass-through with
`std.text.from_utf8_slice ?? ""` maybe; test multi-chunk line split). Cap max line length (e.g.
64 KiB), max event data (e.g. 1 MiB), max total buffered pending, retry parse overflow; ignore
oversized lines/events cleanly without trap; `id` persists across events if not set? SSE spec
last event ID buffer is client-side; parser stores current id on event only; simplest clear
per event; document. `feed` handles CRLF split across chunks, lone CR, comments, multiple
events in one chunk, no trailing newline; `finish` flushes/drops partial event per spec
(document and test). Escaping in encode: data lines containing `\n` split; CR? maybe normalize
or split; document.

## Work items
1. Implement parser state/feed/finish with line splitting across CR/LF/CRLF boundaries,
   field parsing (colon, optional one leading space), comment/unknown fields, event dispatch,
   caps and safe retry parsing.
2. Implement encoders; ensure round-trip parse(encode(ev)) equivalence for normal fields and
   multiline data; newline normalization.
3. Tests chunk-split arbitrary boundaries (one byte at a time), multi-event chunk, comments,
   CRLF/CR/LF, multiline data join, retry invalid/overflow, empty event dispatch suppression,
   id/event fields, large line/data caps, invalid UTF-8 handling, finish behavior, round-trip.

## Acceptance tests
`packages/protocol/sse_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wire into `http_server.blood`/MCP HTTP transport (integrator later), reconnect/Last-Event-ID
client logic, HTTP headers.
