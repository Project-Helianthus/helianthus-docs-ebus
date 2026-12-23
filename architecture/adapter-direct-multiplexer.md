# Adapter-Direct Multiplexer Architecture

<!-- legacy-role-mapping:begin -->
> Legacy role mapping (for cross-referencing older materials): `master` → `initiator`, `slave` → `target`. Helianthus documentation uses `initiator`/`target`.
<!-- legacy-role-mapping:end -->

Status: Accepted (v0.4.0)

This document defines the canonical architecture of the gateway-embedded adapter
multiplexer introduced in v0.4.0, which replaces the separate proxy for
adapter-direct deployments.

## Problem

The gateway's passive bus tap sees approximately 40% `corrupted_request` events
on a 3-initiator eBUS (0x71 gateway, 0x31 ebusd, 0x10 VRC700). Root causes:

- Passive reconstruction from a raw byte stream lacks echo matching and frame
  boundary knowledge (structural limitation of passive observation).
- Self-echo noise: the gateway reconstructs its own transmitted frames on the
  passive path -- traffic the active path already has with full fidelity.
- Proxy escape encoding bug: `ownerObserverSeen` accumulates wire-level bytes
  (0xA9 escape sequences), replayed to observers that expect logical bytes.

## Solution: Gateway-Embedded Multiplexer

The gateway embeds an adapter multiplexer (`internal/adaptermux/`) that owns a
single ENH/ENS TCP connection to the adapter hardware. This replaces the
separate proxy for adapter-direct deployments.

### Topology

Gateway connects directly to the adapter. The multiplexer demultiplexes the
single upstream connection into three paths:

- **Active path**: `RawTransport` wrapper for `gateway.Bus` (exclusive write
  access during gateway ownership periods)
- **Passive path**: filtered symbol callback delivering third-party traffic only
  (gateway echo suppressed)
- **Proxy endpoint**: optional TCP listener for external ENH clients (ebusd,
  VRC Explorer) with full initiator access

The standalone proxy (`helianthus-ebus-adapter-proxy`) is deprecated and kept
only as a read-only historical reference; its multiplexing role is carried by
this multiplexer. Pages that still describe the proxy-based topology (the
[architecture overview](overview.md#transport-modes) and the UDP-plain
guidance in [full-stack deployment](../deployment/full-stack.md)) describe the
deprecated topology and are superseded by this lifecycle statement until they
are updated.

## Key Architectural Decisions

### AD01: Dual-Transport Pattern

INFO cache population uses a separate transport lifecycle: 2-second deadline
for INIT + INFO retrieval, then the transport is reconfigured with a 50ms
readLoop deadline for normal bus operation. At startup the mux reads the INFO
version and then the fields that version advertises, except WiFi RSSI (`0x07`).
Every adapter `RESETTED` clears the stored adapter information (INFO), and it is
read from the adapter again without a new `INIT` (see
[AD04](#ad04-info-cache)).

### AD02: Wire Phase Tracking During Gateway Ownership

Wire phase tracking is skipped during gateway ownership periods. The gateway's
active path has full protocol-level awareness through ENH echo matching and does
not need the multiplexer's wire phase tracker. Phase tracking resumes when
ownership is released, including on transaction failure or a foreign initiator
byte; release does not require waiting for a SYN boundary (see AD11).

### AD03: ArbitrationSendsSource

For both ENH and ENS protocols, the adapter sends the SRC byte during the START
phase of arbitration. The multiplexer accounts for this in echo tracking: the
SRC byte is part of the arbitration handshake, not a data byte to be suppressed
from the passive stream.

### AD04: INFO Cache

The adapter INFO fields read at startup (see
[AD01](#ad01-dual-transport-pattern)) are cached after INIT. The cache is served
to the active path and external sessions without hitting the upstream
transport's readMu.

Every adapter `RESETTED` clears the stored adapter information (INFO), and it is
read from the adapter again without a new `INIT`. This also applies when the
connection stays open. The read is on demand:

- A cleared field is read from the adapter on the next request for it, from an
  external session or through the active transport. Nothing is requested while
  nobody asks, and the read loop keeps running during the read.
- Until then `Mux.CachedInfo`, which never reads from the adapter, returns an
  error for that field.
- A request that a reset overtakes ends at the `RESETTED` boundary. The active
  transport returns an error wrapping `ErrAdapterReset`; a session receives the
  `RESETTED` and no additional error frame. The mux waits at most 500 ms for the
  overtaken reply, and discards it, before it sends the next INFO request.
- A caller waits at most 2 s for a field. An unanswered request keeps the
  adapter's single INFO exchange for 4 s, unless a reset shortens that, so that a
  late reply is not taken for another field.
- A `RESETTED` during the startup read drops what was read before it, and those
  fields are read on request in the same way.

A reconnect is a different boundary: the mux drops the whole cache, and the new
connection repeats INIT and the startup read.

Evidence status: **Proven** as the implementation contract of the
`helianthus-ebusgo` multiplexer, covered by synthetic offline tests in
[`info_cache_test.go`](https://github.com/Project-Helianthus/helianthus-ebusgo/blob/main/adaptermux/info_cache_test.go).
It builds on the native invalidation rule in
[ENH](../protocols/enh.md#info-frame-length-and-interleaving). Live-equipment
behaviour is **Unknown** here.

### AD05: Re-INIT Suppression on In-Band RESETTED

In-band RESETTED events do not trigger a full re-INIT. Every adapter `RESETTED`
clears the stored adapter information (INFO), and it is read from the adapter
again without a new `INIT` (see [AD04](#ad04-info-cache)). Re-INIT would cause a
reset loop on adapters that RESETTED as part of their normal startup sequence.

### AD06: Owner Arbitration Model

The embedded mux does not queue START requests. Every session, including
gateway session 0 (used by `gateway.Bus`) and each external session (ebusd or
VRC Explorer clients on the compatibility listener), submits a bid and waits
for the bus to reach an idle SYN. The decision is taken from the initiator
address alone, the way the wire would take it.

#### Selection at an idle SYN

- **Bids accumulate.** A session holds at most one bid. A new bid from the same
  session withdraws the old one; the old waiter is cancelled and receives
  neither STARTED nor FAILED.
- **One winner per SYN.** When the mux observes a SYN, nobody owns the bus and no
  barrier below is outstanding, it selects exactly one bidder and forwards
  exactly one native START, carrying the winner's initiator address, to the
  adapter. Only bids present while that SYN is processed are eligible; a bid
  submitted afterwards, or a replacement, waits for the next SYN.
- **Barriers that postpone selection.** A SYN does not select while an earlier
  START still has an unconsumed adapter response, while a blocking START call
  is in flight, or while an abandoned win is fenced until the next SYN (see
  [Undeliverable wins](#undeliverable-wins)). Bids stay queued and are
  reconsidered at the following SYN.
- **Priority order.** The mux compares the low nibble of the initiator address
  first (smaller wins), then the high nibble (smaller wins). If two sessions bid
  the identical address, the lower session ID wins; this is only a
  deterministic local tie-break, and deployments should give every initiator a
  distinct address. Gateway session 0 has no special rank. For example, a bid
  from `0x31` beats `0x7f` (low nibbles `1` and `f`), and `0x10` beats `0x30`
  (equal low nibble, high nibbles `1` and `3`).
- **Losers.** Every other eligible bidder is told it lost, with the winner's
  address in the FAILED, in the same SYN interval, and re-bids on its own
  schedule. An external loser's FAILED is queued before the next wire byte; if
  the START then cannot be sent to the adapter, that local loss is undone. The
  gateway session's loss is different: the gateway bus cannot take back a
  collision, so it is reported only once the START outcome is known, and the
  mux then delivers the fixed number of resynchronization SYNs the gateway bus
  waits for before it bids again.
- **Source byte.** A losing session is given the winner's source byte once, so
  the telegram that follows parses correctly. After the next observed SYN, a
  later STARTED supplies the source again for losing sessions so their view of
  the telegram stays complete. The synthesized byte is a session-local
  boundary and is never emitted as passive wire evidence.
- **Physical loss.** A selection can still lose on the wire to an initiator
  outside the mux. The adapter then answers the selected bidder with a FAILED
  naming that initiator, and the local losers see the actual winner's source
  instead.
- **Deadlines.** A gateway bid that never sees a SYN expires after the START
  deadline with a timeout error. Once the bid is selected, a separate START
  deadline bounds the adapter response, and expiry of the admission wait never
  cancels a selected win that can still be delivered.

#### Starvation is address priority

The gateway's selected initiator address is its priority control. For example,
a configured address of `0x7f` is in the lowest priority class, so a
higher-priority initiator that bids at every SYN can legitimately keep the
gateway waiting, exactly as it would on a shared
physical bus. This is standard eBUS behaviour, not a scheduling fault, and the
mux adds no rotation, age-based preference or queue to compensate for it. A
deliverable STARTED always reaches its session, however long the bid waited.

This is local selection among the mux's own sessions. It does not change
physical arbitration: initiators outside the mux still arbitrate on the wire.

#### Undeliverable wins

A won STARTED can become undeliverable only when the winner is gone before the
mux commits it: its bid was cancelled or replaced after selection, or its session
closed or disconnected before it received the grant. The mux then:

1. does not deliver STARTED and does not commit (or immediately releases) the
   ownership;
2. fences selection until the next logical structural SYN, so queued bids are
   reconsidered at that SYN without an upstream reconnect;
3. increments `ActiveTxnSnapshot.UndeliverableStarted`.

The same applies when the STARTED arrives after its waiter was already retired
(the outstanding response is absorbed and counted). A lifecycle boundary (reset,
reconnect, close) retires the response without being counted.

#### Post-arbitration recovery

Whenever a START ends without a clean ownership, the mux fences selection until
the next SYN and also has to bring two trackers back in step: the wire-phase
tracker and the AA-injection classifier (see the
[frame-atomic visibility design](adaptermux/frame-atomic-visibility.md#wire-phase-state-machine)). A fence is raised by
cancellation, replacement or expiry of the selected bid before its result, an
undeliverable STARTED, a STARTED naming a different address than the pending
bid, a FAILED naming a foreign winner or a bit-arbitration artifact, a START
deadline expiry, the abandon watchdog's release of an external grant its client
never used, and an ownership release at a SYN the classifier withholds.

- **Abandon-watchdog release.** An external grant whose client sends nothing
  within the 75 ms abandon deadline is released and fences selection until the
  next SYN like a cancel, so both trackers are reset at that SYN and the
  waiting bid is selected there; a quiet bus no longer stops idle SYN delivery
  and arbitration until other traffic arrives. The watchdog decides under the
  same lock that counts an accepted SEND: a SEND that passed its owner check
  keeps its grant, and a SEND after the release is refused with a host error.
  A STARTED that arrives with no pending request after such a release is
  treated like a cancelled selection: it is counted in
  `ActiveTxnSnapshot.UndeliverableStarted` and is not an out-of-step answer
  (see [AD10](#ad10-connection-management)).
- **Withheld SYN symbols.** The 250 ms external idle gap and the 10 s ownership
  cap (the 1.5 s gateway ownership guard for the gateway's own grant) also
  apply to SYN symbols the classifier withholds in enforce mode. Such a release
  also fences selection until SYN, and the withheld SYN stays withheld from
  sessions and the passive stream. An owner with wire activity inside the grace
  keeps the bus, and an injected AA inside a live telegram is still withheld.
  The release logs
  `adaptermux: ownership released for session <id> remote=<addr> (classifier withheld SYN: idle gap <gap> >= grace <grace>)`
  or the same line ending in `(classifier withheld SYN: maximum ownership <limit> reached)`.
- **Off and shadow modes.** With the classifier off or in shadow mode nothing
  is withheld, and the waiting bid is selected at the first SYN after a
  watchdog release.

Recovery is a small state machine. It is advanced only by the read loop, which
is the single producer of the classifier; timers and cancellations only request
a state under the mux state lock.

| State | Meaning | Leaves the state when |
| --- | --- | --- |
| none | No recovery pending. | A fence is raised. |
| at SYN | Selection is fenced and no telegram is expected. | The first logical structural SYN arrives. Before the classifier can filter that SYN, the abandoned header and the wire-phase tracker are reset; the SYN is then processed normally and clears the fence. |
| foreign | A telegram is live on the wire and its bytes follow. | See the exits below. |
| foreign after AA | As foreign, and the previous item was an unescaped AA. | See the exits below. |
| reset | A lifecycle boundary ended the stream. | Applied before the next item. |

The foreign states are entered in two cases, and only the first needs the
classifier in enforce mode:

- a response (STARTED or FAILED) named a real foreign winner. A winner counts
  as real when it differs from the selected bidder's own source and is not
  rejected by the configured phantom-initiator predicate (bit-arbitration
  artifacts are not initiators);
- an external owner wrote at least one request byte after its source, then
  cancelled or disconnected. The wire-phase tracker keeps following that
  telegram, so the first SYN of an at-SYN fence could equally be the
  telegram's terminator or an injected AA inside it, and is judged like a
  foreign winner's.

While in a foreign state the AA filter keeps running for the live telegram: an
unescaped AA inside it is subject to the filter and can be dropped as an
injected symbol, because idle repeats SYN and an injected AA is followed by
telegram bytes. A raw-only AA and
an escaped payload AA are never SYNs and never clear a fence.

Exits from the foreign states:

| Exit | Condition | Effect |
| --- | --- | --- |
| Telegram terminator | The classifier completes the telegram and the SYN is not dropped. | The SYN reaches the mux SYN handling, which clears the fence and the recovery state. |
| Second consecutive AA | Two unescaped AA items with nothing between them. | The classifier and wire-phase tracker are reset and the second AA is processed as an idle SYN. |
| First SYN with an aborted classifier | The classifier already aborted the telegram; an aborted classifier filters nothing and only a reset revives it. | The first SYN resets the classifier and wire-phase tracker. |
| Lifecycle reset | Adapter reset, reconnect or close. | State, selection, local-loser bookkeeping and barriers are retired and the classifier reset is requested before the next item. A result from an earlier lifecycle cannot restore ownership, a fence or a synthesized source. |

Recovery resets are local state changes. They are never presented as a RESETTED
observation from the wire.

Known limits:

- **Two adjacent injected AAs look like idle.** Two consecutive unescaped AAs
  inside a live telegram are indistinguishable from an idle bus, so recovery
  ends early and the rest of that telegram is no longer protected by the
  filter.
- **Shadow mode.** The classifier observes and counts but drops nothing, and it
  does not enter the foreign states for a foreign winner. No item is dropped, so
  the first SYN reaches the mux SYN handling and ends the fence.
- **Off mode (the default when no mode is configured).** There is no classifier;
  selection is still fenced until the next SYN, and that SYN ends the fence.
- **Owner telegrams are recognised only for external sessions** that wrote at
  least one request byte; a grant that wrote nothing is not a live telegram.

#### Timing knobs

| Knob | Default | Meaning |
| --- | --- | --- |
| `--adapter-mux-idle-release-grace` | 200 ms | Time after bus acquisition before an idle SYN may release a gateway ownership. The grace is skipped when an external bid is already pending. |
| `--adapter-mux-max-ownership-duration` | 10 s | Hard limit on continuous ownership, measured from the grant. |
| `--adapter-mux-read-timeout` | 50 ms | Adapter read timeout. It is separate from the generic transport `--read-timeout`. |

Each flag must be positive. Three limits are fixed and have no flag: the START
deadline (5 s, for both the gateway admission wait and the adapter response),
the gateway ownership guard (1.5 s, see [AD11](#ad11-ownership-lifecycle-and-duration-guard)),
and the wire-silence grace before an idle SYN releases an external owner (250 ms).
A mux configuration embedded elsewhere that leaves the read timeout unset falls
back to 200 ms; the gateway always supplies the flag value.

A waiting external bid has no age limit, and no expiry, age field, option or
timer bounds it. Only the gateway's own bid is bounded by its admission wait.
While the mux and its upstream adapter connection stay up, a waiting external
bid is withdrawn only by its client: a SYN cancel, a newer request of the same
session with a different initiator, or the session closing. A repeat START
with the same initiator replaces the waiting notification but keeps the queued
bid, its position and its age. An adapter disconnect or reset, or mux shutdown,
fails every pending bid regardless of its client. A bid whose client stopped
waiting is still selected at its SYN boundary and costs one START request and
one grant held for at most the abandon deadline (75 ms after STARTED reached
the client); the abandon-watchdog release fences selection, and the next
waiting bid gets its START request at the next SYN. While active arbitration
is held for an out-of-step adapter (see [AD10](#ad10-connection-management)),
no START request is written for a waiting bid.

The fairness ratio, the external-start staleness budget, the post-external-release
grace and the pending-start TTL no longer exist, neither as configuration
fields nor as flags.

Evidence status: **Proven** as the gateway implementation contract described by
[gateway issue #1402](https://github.com/Project-Helianthus/helianthus-gateway/issues/1402)
and its code change in gateway
[PR #1410](https://github.com/Project-Helianthus/helianthus-gateway/pull/1410),
and, for the abandon-watchdog fence, the withheld-SYN limits, the undeliverable
STARTED count and the waiting-bid rules, by
[gateway issue #1543](https://github.com/Project-Helianthus/helianthus-gateway/issues/1543),
covered by synthetic unit fixtures. These are gateway scheduling rules built on the native
START/STARTED/FAILED contract in [ENH](../protocols/enh.md#start--started--failed);
they are not a native eBUS wire contract. Scanner latency and live-transport
behaviour under this model are **Unknown** here.

### AD07: Echo Suppression

Internal passive path uses byte-by-byte tracking. External observer sessions
use frame-level tracking. This eliminates the proxy's escape encoding bug by
design -- no wire-level byte accumulation in observer streams.

### AD08: Proxy Listener Compatibility

The optional proxy listener (`--proxy-listen`) provides backward compatibility
for ebusd and VRC Explorer. External sessions get full ENH initiator access through
the multiplexer's arbitration system.

### AD09: RESETTED Propagation

When the adapter sends ENHResResetted:

1. Active path: transport reset event, clear pending operations
2. Passive path: emit `PassiveEventReset` (discontinuity marker)
3. External sessions: broadcast ENHResResetted frame
4. Wire phase tracker: reset to Idle

An adapter RESETTED also ends a hold of active arbitration for an out-of-step
adapter (see [AD10](#ad10-connection-management)).

### AD10: Connection Management

Single ENH/ENS TCP connection with TCP_NODELAY + KeepAlive. Reconnection loop
on disconnect with exponential backoff (1s initial, 30s cap).

#### Out-of-step adapter

The enhanced protocol does not tag answers. An adapter that runs one host
command behind answers each START only when the next host write arrives, so
the START deadline, the stale-answer barrier and the mismatch rule never
converge with it. The mux detects this state from its START cycles:

- **START cycle.** A cycle runs from one START request to the next. It is bad
  when, before the next START request, a STARTED names another initiator than
  the pending one, a stale-answer barrier armed for a deadline or a mismatched
  STARTED gives up without its answer, or a STARTED arrives with nothing
  pending, no barrier and no retired selection. Each cycle counts once.
- **Detection.** Three consecutive bad START cycles, without an in-step answer
  and without a completed transaction, are a detection. The run ends at a
  completed transaction (a gateway transaction ending with `syn_terminator` or
  `transaction_done`, or an external owner released at its terminal SYN), at an
  answer the barrier consumed, and at every lifecycle boundary.
- **Single link reset.** The first detection of an episode resets the adapter
  link once: the mux closes its adapter connection, the read loop's reconnect
  reopens it and repeats INIT; under the eBUS driver this replaces the driver
  generation. The log shows
  `adaptermux: adapter_out_of_step bad_start_cycles=3 action=link_reset`.
- **Hold of active arbitration.** A further detection, while that reset is
  spent, holds active arbitration with the reason `adapter_out_of_step` and
  logs
  `adaptermux: active_arbitration_hold state=set reason=adapter_out_of_step bad_start_cycles=3`.
  During the hold selection is skipped and no START request is written;
  external clients' START requests get no answer, and a gateway read ends at
  its usual admission bound with an error naming the hold. Passive reception,
  session delivery, ownership releases and lifecycle handling continue.
- **End of the hold.** The hold ends only when the adapter reports a reset
  (RESETTED), the link reconnects, or the mux closes, for example on a gateway
  restart; the log shows
  `adaptermux: active_arbitration_hold state=cleared trigger=adapter_reset|reconnect|close`.
  There is no automatic retry of arbitration. The single link reset becomes
  available again after the next completed transaction, in any driver
  generation, because `AdapterStepMemory` carries it across generations.

Until a detection the detector only observes and never adds a write: the link
reset closes a connection and the hold only skips selection. Healthy, slow and
contended adapters are not detected in the offline fixtures.

Known limit: an adapter that is one command behind and answers FAILED instead
of STARTED is not counted. Because answers are untagged, a lagging FAILED
cannot be told apart from an ordinary lost arbitration, and counting it would
hold arbitration on a healthy contended bus. Detection rests on STARTED answers
that do not match the pending request or arrive with none pending.

Evidence status: **Proven** as the gateway implementation contract of
[gateway issue #1543](https://github.com/Project-Helianthus/helianthus-gateway/issues/1543),
covered by synthetic offline fixtures. It is a gateway recovery rule built on
the native START/STARTED/FAILED contract in
[ENH](../protocols/enh.md#start--started--failed), not a native eBUS wire
contract. Live-transport behaviour of the detection is **Unknown** here.

### AD11: Ownership Lifecycle and Duration Guard

The gateway releases its own ownership when its transaction fails: on a read
timeout, write error, or context cancellation. A new bid over a live gateway
grant also releases the previous ownership, with reason `abandoned_on_rebid`.
A foreign initiator byte during gateway ownership releases that ownership with
reason `arbitration_collision`. These abnormal endings do not hold ownership
until the next idle SYN or until the duration guard expires.

For a normal transaction, idle SYN release retains the 200 ms grace period
following bus acquisition. The grace is skipped when an external bid is already
pending. The hard limit on continuous ownership defaults to 10 s; gateway grants
are additionally bounded by a 1.5 s guard, and the shorter limit applies. Both
are last-resort guards, rather than the normal release mechanism for a failed
transaction.

Stale active-path bytes belonging to a finished or failed transaction are
discarded and counted. They are never drained into the next grant; the next
transaction must receive only its own active-path bytes.

Mux diagnostics expose these lifecycle counters in `ActiveTxnSnapshot`:

| Field | Meaning |
| --- | --- |
| `InactiveReasonCounts` | Abnormal transaction endings counted by reason, including `abandoned_on_rebid` and `arbitration_collision`. |
| `StaleActiveBytesDiscarded` | Stale active-path bytes discarded after a transaction finishes or fails, rather than carried into the next grant. |
| `ForeignInitiatorReleases` | Gateway ownership releases caused by a foreign initiator byte. |
| `ActiveArbitrationHoldReason` | The reason this mux holds active arbitration for (`adapter_out_of_step`), or empty when not held. |
| `OutOfStepDetections` | Out-of-step detections of this mux (see [AD10](#ad10-connection-management)). |
| `AdapterLinkResets` | Link resets this mux requested on a detection. |

While active arbitration is held, the reason `adapter_out_of_step` also appears
in `bus_summary.status.degraded.reasons` (GraphQL and MCP), and the gauge
`ebus_adaptermux_active_arbitration_held` reads 1; it reads 0 when the hold is
not set.

Evidence status: **Proven** as the gateway implementation contract described by
[gateway issue #1401](https://github.com/Project-Helianthus/helianthus-gateway/issues/1401)
and its companion [PR #1407](https://github.com/Project-Helianthus/helianthus-gateway/pull/1407),
and, for the hold diagnostics (snapshot fields, degraded reason and gauge), by
[gateway issue #1543](https://github.com/Project-Helianthus/helianthus-gateway/issues/1543).
These are gateway ownership rules, not a native eBUS wire contract or a device
family qualification claim. Live-equipment validation of this lifecycle is
**Unknown** here.

### AD12: Passive Path Delivery

The multiplexer boundary carries raw wire symbols. An ENH `RECEIVED` event
carries one physical wire byte, so an escaped data or CRC byte arrives as two
symbols (`0xA9 0x00` or `0xA9 0x01`) and only an unescaped `0xAA` is a
structural SYN (see the [ENH receive path](../protocols/enh.md#send)).
Escaping is host-side on both paths: every `SEND`, from the gateway or from an
external session, supplies one physical wire byte that the sending host has
already expanded, and each receiving host decodes the pairs itself.

External ENH sessions receive each raw symbol immediately and in order,
without waiting for an escape suffix. The active `RawTransport` also carries the raw symbol sequence unchanged, so
`gateway.Bus` performs the one escape decoding itself. Only mux-internal
tracking (wire phase tracking, echo tracking) and passive consumers use a
separately decoded logical view that records whether each logical byte came
from an escape pair. That logical view is a host projection, not the wire
contract, and is never fed to the active path.

The passive path callback receives third-party symbols only, from the logical
view. Connected/disconnected/reset lifecycle events are delivered alongside
data symbols.

## Operational Notes

- Adapter-direct transport and proxy-based transport are mutually exclusive at
  the gateway level. Only one may be active at a time.
- Migration and rollback procedures are documented in
  [`../deployment/adapter-direct-migration.md`](../deployment/adapter-direct-migration.md).
- The standalone proxy is deprecated. A return from adapter-direct to a proxy
  topology is not an accepted rollback target; leaving adapter-direct for a
  direct adapter transport or for ebusd-tcp remains a configuration change.

## Live Validation (v0.4.0)

The adapter-direct multiplexer is running live on production hardware with
verified results:

- Device scan: 4 devices discovered (BAI00, BASV2, VR_71, SOL00)
- B524 register access: coherent responses across all groups
- Semantic planes: zones=2, dhw=true, INFO=7 of 8 IDs cached (Bus Voltage unsupported by adapter)
- Passive path: third-party traffic delivered without self-echo corruption

## References

- Implementation: `helianthus-ebusgateway/internal/adaptermux/`
- Migration guide: [`../deployment/adapter-direct-migration.md`](../deployment/adapter-direct-migration.md)
