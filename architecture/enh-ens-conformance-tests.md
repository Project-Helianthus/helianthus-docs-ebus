# ENH/ENS Shared Conformance Test Catalog

<!-- legacy-role-mapping:begin -->
> Legacy role mapping (for cross-referencing older materials): `master` -> `initiator`, `slave` -> `target`. Helianthus documentation uses `initiator`/`target`.
<!-- legacy-role-mapping:end -->

This document defines canonical cross-repo (XR) conformance test names for ENH and ENS transport behavior. Each test name is a contract: any implementation claiming ENH/ENS conformance MUST pass these tests or document an explicit deviation.

These tests are the **doc-gate** for aligning proxy PR #101, adaptermux PR #502, ebusgo PRs #131-134, and VRC Explorer PRs #245-250/follow-up.

## Scope: ENH/ENS in This Document

In this document and its referenced invariants, `ENH` and `ENS` refer to the **ebusd transport prefixes** (`enh:` on TCP, `ens:` as a serial-baud alias equivalent to `enh:` on network transports). This is NOT the firmware data-only ENS codec (`codec_ens.c`) described in [ens.md §Disambiguation](../protocols/ens.md#disambiguation). Conformance tests in this catalog apply to the transport protocol, not to the firmware codec layer.

## Timeout Glossary

The invariants below reference several distinct timeouts. All implementations MUST map their internal clocks to these canonical names:

| Symbol | Definition | Start | Stop | Default |
|--------|-----------|-------|------|---------|
| `T_init` | **INIT timeout** | `INIT` request sent | `RESETTED` received OR timeout | 500 ms |
| `T_read` | **Read timeout** (per-frame) | First byte of a frame received | Frame complete OR timeout | 200 ms |
| `T_request` | **Request timeout** (end-to-end) | Host issues request | Final response OR error OR timeout | 2000 ms |
| `T_reconnect` | **Reconnect deadline** | Reconnect initiated | Connection re-established OR timeout | 5000 ms |
| `T_inactivity` | **Inactivity timeout** (idle lease) | Last SYN observed | Next SYN OR lease expiry | 5000 ms |

XR rows below reference these symbols explicitly. Implementations MAY expose these as configurable, but MUST NOT silently extend them on incidental traffic.

## INIT and Connection Lifecycle

### XR_INIT_TimeoutFailOpen_Bounded

**Invariant:** If RESETTED is not received within the INIT timeout, the connection proceeds with `init_confirmed=false` and `features=unknown`. The host MUST NOT hang or assume optional features. Fail-closed (abort) is permitted only for explicit adapter errors or transport hard failures.

**Falsifiable:** Mock adapter that never sends RESETTED. Host must complete INIT within timeout and report `init_confirmed=false`.

### XR_UpstreamLoss_GracefulShutdown_NoHang

**Invariant:** If the upstream transport (TCP connection to adapter) is lost during an active session, the host shuts down gracefully within a bounded deadline. No goroutine/thread hangs indefinitely.

**Falsifiable:** Close the TCP connection mid-transaction. All pending operations must return errors within 2x the configured timeout.

### XR_START_ReconnectWait_BoundedDeadline

**Invariant:** If a reconnect is triggered during or after START/arbitration, the reconnect attempt is bounded by a configurable deadline. The host does not retry indefinitely.

**Falsifiable:** Mock adapter that accepts TCP but never responds to INIT. Reconnect must fail within the configured deadline.

## Session extension reservation

Assigned native ENH command IDs stay INIT, SEND, START and INFO on the host side and RESETTED, RECEIVED, STARTED, INFO, FAILED, ERROR_EBUS and ERROR_HOST on the adapter side. This section reserves unused nibbles for a session extension. It is not an additional native assignment, and this page does not implement the mux. This page is the home of the extension's command names and rules. The CC0 [ENH reference](../protocols/enh.md#unassigned-command-nibbles) lists only the reserved nibble values, without names.

Response timing is Unknown.

```text
Session to mux:
  0x4 = TARGET
  0x5 = UNTARGET
  0x6 = BEGIN
  0x7 = STAGE
  0x8 = COMMIT

Mux to session:
  0x4 = TARGETED
  0x5 = UNTARGETED
  0x6 = SLOT
  0x7 = SLOT_END
  0xD = TARGET_ERROR
```

Each reserved frame uses the encoded two-byte form. The short form is not used.
A session that never sends TARGET sees an unchanged ENH stream.
A TARGET sent to an adapter that has no extension receives the existing unknown-command error.
An unreserved nibble is still an explicit protocol error.

## ENH Command Handling

### XR_ENH_UnknownCommand_ExplicitError_AdapterToHost

**Invariant:** An encoded ENH response with an unreserved command nibble (carried in `byte1` bits 5..2) is reported by the host as an explicit protocol error, not as a timeout or collision. Assigned adapter replies remain 0x0-0x3 and 0xA-0xC. A mux-to-session nibble from an adapter that has no extension, including TARGETED, is that same existing error.

**Falsifiable:** Inject `0xD0 0x80` (byte1=`11_0100_00`, byte2=`10_000000`, command nibble 0x4, data=0x00) into the adapter→host stream of an adapter that has no extension. Host MUST emit a transport error (e.g., `ErrUnknownENHCommand`), not a timeout. Inject unreserved nibble 0x9 as `0xE4 0x80` on that stream. Host MUST emit the same kind of explicit protocol error.

### XR_ENH_UnknownCommand_ExplicitError_HostToAdapter

**Invariant:** An encoded ENH request with an unreserved command nibble MUST be rejected by the adapter with an explicit error signal, not silently dropped. Assigned host commands remain 0x0-0x3. A TARGET sent straight to an adapter that has no extension receives that existing error.

**Falsifiable:** Send encoded `0xD0 0x80` (command nibble 0x4) to an adapter that has no extension. Adapter MUST emit `ERROR_HOST` or `FAILED` (see [enh.md §Unknown Command Contract](../protocols/enh.md#unknown-command-contract) for variant handling); the host MUST NOT see a generic timeout. Send unreserved nibble 0x9 as `0xE4 0x80` to that adapter. The adapter MUST emit the same explicit error signal.

### XR_ENH_ParserReset_AfterReadTimeout

**Invariant:** A read timeout that interrupts a partially received ENH frame resets the parser state. The next frame is parsed from a clean state.

**Falsifiable:** Send first byte of a two-byte encoded sequence, then delay beyond read timeout. Send a valid RECEIVED frame. Host must decode the RECEIVED frame correctly, not as a continuation of the interrupted sequence.

### XR_ENH_0xAA_DataNotSYN

**Invariant:** A logical `0xAA` byte in payload data (a register value or protocol payload) is treated as data at the logical layer, not as a SYN/boundary marker. On ENH, the adapter forwards raw wire bytes without decoding escapes — so a logical `0xAA` payload byte arrives over the wire as the escape pair `RECEIVED(0xA9) RECEIVED(0x01)`, which the host-side escape decoder reassembles into logical `0xAA`. A bare `RECEIVED(0xAA)` is always a raw-wire SYN boundary, not a data byte.

**Falsifiable:** Feed the host's ENH event stream the sequence `RECEIVED(0xA9) RECEIVED(0x01)` inside an active frame's data region. The host's escape decoder MUST emit logical `0xAA` as a data byte in the decoded frame payload, and MUST NOT treat the sequence as a frame boundary or bus-idle marker.

## INFO and Feature Discovery

### XR_INFO_RESETTED_CachePolicy_Explicit

**Invariant:** Every adapter `RESETTED` clears the stored adapter information (INFO), and it is read from the adapter again without a new `INIT`. INFO responses received before RESETTED are not used after RESETTED. This invariant applies only to implementations that cache INFO responses across requests (ebusgo, adaptermux). Stateless implementations that issue single-request INFO without caching (e.g., VRC Explorer) are exempt.

**Falsifiable:** Query INFO ID 0x00, receive response, then receive RESETTED. Query INFO ID 0x00 again. Host must re-query the adapter, not return stale cached data, and must not send a new `INIT` to do so.

### XR_INFO_FrameLength_AndSerialAccess

**Invariant:** The first byte of an INFO response is the payload length `N` (the INFO ID is not echoed — it is known from the request). The host reads exactly `N` data bytes after the length byte. Per the primary spec ([enh.md §INFO Concurrency](../protocols/enh.md#info-concurrency)), concurrent INFO requests on the same session MUST be either **serialized** (queue the second request until the first completes) or **rejected** (explicit error to the second requester). Evict-old (cancelling the first request to admit a newer one) is NOT conformant — it is a documented deviation and must be flagged as such in the matrix.

**Falsifiable:** (a) Send INFO request for ID 0x00. Verify response starts with length byte, followed by exactly that many data bytes. (b) Issue two INFO requests concurrently. The implementation MUST either complete the first requester's response (serialize) or return an explicit error to the second (reject). Any implementation that cancels the first request to admit the second fails this invariant.

## Arbitration

### XR_START_RequestStart_WriteAll_NoDoubleSend

**Invariant:** The START request (source address byte) is sent exactly once per arbitration attempt on the wire. The host MUST NOT send duplicate START frames for the same arbitration attempt (double-send causes the adapter to see two arbitration requests).

**Falsifiable:** Mock transport that captures all bytes written during START. The encoded START command sequence and source address byte must appear exactly once in the captured wire bytes per arbitration attempt.

### XR_START_Cancel_ReleasesOwnership

**Invariant:** If the host cancels an in-progress arbitration (e.g., context cancelled), bus ownership is released cleanly. No pending STARTED response is left unhandled.

**Falsifiable:** Start arbitration, cancel context before STARTED arrives, then start a new arbitration. The new arbitration must succeed without stale STARTED interference.

### XR_Arbitration_Fairness_NoStarvation

> Scope: this invariant is defined for the deprecated standalone proxy. The
> embedded adapter multiplexer does not use FIFO or fair queues: it selects one
> bidder by initiator address priority at an idle SYN, so a lower-priority bidder
> can wait indefinitely behind a higher-priority one
> ([AD06](adapter-direct-multiplexer.md#ad06-owner-arbitration-model)).

**Invariant:** Under proxy-mediated contention (multiple pending northbound bus
requests), no single request is starved indefinitely. Proxy arbitration is fair
across sessions and transports, including clients that use different initiator
addresses; lower initiator address is physical bus priority, not proxy-session
priority.

**Falsifiable:** Queue requests from at least two sessions with different
initiator addresses and from both TCP and UDP northbound paths. Mock adapter
grants `STARTED` to each in proxy FIFO order. All requests must complete without
a lower-address client bypassing an older higher-address contender.

## UDP-PLAIN

### XR_UDP_LeaseTTL_CapRefresh_Bounded

**Invariant:** Bus ownership acquired via UDP-PLAIN is bounded by a maximum TTL. Once the adapter echoes the arbitration byte to indicate the bus win, ownership is released unconditionally if no idle SYN (`0xAA`) is observed within the TTL. Non-SYN raw traffic does not refresh the lease. If a proxy surfaces `STARTED`/`RECEIVED` northbound, those are derived proxy events rather than UDP-PLAIN adapter messages.

**Falsifiable:** Mock UDP-PLAIN adapter echoes the arbitration byte to indicate ownership, then produces only raw bytes other than `0xAA` (no idle SYN). Ownership must be released after TTL expires.

**Scope note:** This invariant ID is strictly for **ownership lease TTL** behavior. Any separate tests that validate UDP client-connection admission caps, concurrent-session limits, or socket accept throttling MUST use a different ID (e.g., `XR_UDP_ClientAdmission_Cap`). Do not overload this ID.

---

## Cross-Reference

**Status legend:**
- `✅` — canonical same-name test exists and passes.
- `⚠️ partial` — test exists but has a documented subcase that deviates (see notes).
- `⚠️ alias` — implementation has an equivalent test under a different (local) name; same-name alias pending.
- `❌ deviation` — implementation behavior deviates from the invariant; documented here.
- `—` — not implemented (no equivalent test).

| Test Name | Primary Spec | ebusgo | VRC Explorer | adaptermux | proxy |
|-----------|-------------|--------|--------------|------------|-------|
| XR_INIT_TimeoutFailOpen_Bounded | [enh.md §INIT](../protocols/enh.md#init-timeout-invariant) | ✅ | ❌ deviation (TransportTimeout = fail-closed) | ✅ | ✅ |
| XR_UpstreamLoss_GracefulShutdown_NoHang | [enh.md §Errors](../protocols/enh.md#errors) | ✅ | ⚠️ alias (no same-name test) | — | ✅ |
| XR_START_ReconnectWait_BoundedDeadline | [enh.md §START](../protocols/enh.md#start--started--failed) | ✅ | ⚠️ alias (no same-name test) | — | ✅ |
| XR_ENH_UnknownCommand_ExplicitError_AdapterToHost | [enh.md §Unknown Command](../protocols/enh.md#unknown-command-contract) | ⚠️ partial (`transport_recovery` subcase expects silent discard) | ⚠️ alias (no same-name test) | — | — |
| XR_ENH_UnknownCommand_ExplicitError_HostToAdapter | [enh.md §Unknown Command](../protocols/enh.md#unknown-command-contract) | — | — | — | ✅ |
| XR_INFO_RESETTED_CachePolicy_Explicit | [enh-info-reference.md](../protocols/enh-info-reference.md) | ✅ | N/A (no INFO cache) | ✅ [`TestXR_INFO_RESETTED_CachePolicy_Explicit`](https://github.com/Project-Helianthus/helianthus-ebusgo/blob/main/adaptermux/info_cache_test.go) | — |
| XR_INFO_FrameLength_AndSerialAccess | [enh.md §INFO](../protocols/enh.md#info-frame-length-and-interleaving) | ✅ (serialize) | — | ⚠️ alias (serialize) | ❌ deviation (evict-old policy — non-conformant) |
| XR_ENH_ParserReset_AfterReadTimeout | [enh.md §Parser](../protocols/enh.md#parser-reset-after-read-timeout) | ✅ | ✅ | — | ✅ |
| XR_ENH_0xAA_DataNotSYN | [ebus-overview.md §SYN](../protocols/ebus-services/ebus-overview.md#acknack-symbols) | ✅ | ✅ | — | ✅ |
| XR_START_RequestStart_WriteAll_NoDoubleSend | [enh.md §START](../protocols/enh.md#start--started--failed) | ✅ | ✅ | — | ✅ |
| XR_START_Cancel_ReleasesOwnership | [enh.md §START](../protocols/enh.md#start--started--failed) | ✅ | — | ⚠️ alias (`XR_BLOCKING_ARB_DEADLINE`) | ✅ |
| XR_Arbitration_Fairness_NoStarvation | [enh.md §START](../protocols/enh.md#start--started--failed) | ✅ | — | ❌ deviation (address priority permits starvation) | — |
| XR_UDP_LeaseTTL_CapRefresh_Bounded | [udp-plain.md §Ownership](../protocols/udp-plain.md#ownership-lease-ttl) | — | — | — | ✅ |

**Notes:**
- `XR_ENH_UnknownCommand_ExplicitError_AdapterToHost` was split from a single bidirectional invariant because proxy currently covers only the host→adapter direction. ebusgo's `transport_recovery` subcase expects silent discard on the adapter→host path; this is marked `⚠️ partial` until the live read path returns explicit errors. Nibble 0x4 in that falsifiable step is the reserved TARGETED encoding sent to an adapter that has no extension, which still takes the existing error. An unreserved nibble takes the same error.
- `⚠️ alias` entries indicate that the implementation has an equivalent test (same protocol behavior) under a local ID. Canonical same-name aliases are pending in those repos.
- `N/A` entries are documented exemptions (e.g., VRC Explorer has no INFO cache, so the cache-invalidation invariant does not apply).
