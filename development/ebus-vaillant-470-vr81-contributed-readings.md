# calorMATIC 470 readings with an emulated VR 81/2

**Proven** here means observed on one controller. The
[contributor's report and telegrams](https://github.com/Project-Helianthus/helianthus-docs-ebus/issues/1273#issuecomment-8030081128)
describe separate identification and measurement trials. No physical VR 81/2
participated. Recording and direct reads used ebusd 26.1.11 with an
enhanced C6 adapter.
Addresses and byte strings are hexadecimal. Times are relative.

The contributor [reports room influence off](https://github.com/Project-Helianthus/helianthus-ebus-vdev/issues/24)
for the measurement trial. The setting during identification is not
documented separately. These trials leave open how the controller
uses a remote reading with room influence enabled.

| Participant | Role in the observations |
|---|---|
| Vaillant calorMATIC 470, product `0020108128`, ID `47000`, SW `0348`, HW `9502` | Initiator `10`, register target `15` and operational target `26`. Both targets returned the same controller identity. |
| Emulated remote | Identification target `35` advertising `V8100`, SW `0202`, HW `2502`. Later, initiator `30` for measurements and status queries. |
| Register reader | Initiator `31` for direct, uncached register reads at `15`. |

## Origin of the emulated identity

The contributor describes the identity emulated at `35` as a VR 81/2.
A [public FHEM scan](https://forum.fhem.de/index.php?topic=46098.300)
reported `V8100` SW `0202` HW `2502` at `75` on another installation.
That scan lists a `47000` with SW `0420` and HW `1403`. The matching
fields corroborate the family and versions only. They do not establish
a commercial model, a circuit assignment for `75` or compatibility with
the 470 under test. The ten identity bytes contain no serial number.

The [local responder contract](../api/ebus-local-responder.md#minimal-synthetic-read-only-scope-and-ordinary-surfaces)
defines a synthetic identification example. This report documents a
separate observation using public family data. The contract stays unchanged.
A target reply on a live bus is a write and can affect circuit association.

## Identification and circuit association

**Proven.** Before emulation, about ten days of observations contained
4,215 unanswered [identification requests](../protocols/ebus-services/ebus-service-07h.md#service-0x07-0x04--identification)
from `10` to **each** of `35` and `75`. Grouping requests separately by
destination, with a gap over one second starting a new group, gave 1,405
triples per destination. Their median start-to-start interval was 615.853 s.
The request to `75` was `10 75 07 04 00 E7`.

In a separate trial, the recorder and the ebusd log agreed on one
successful exchange. The four parts are the request, target ACK, response
and initiator ACK. Both frames include length and CRC.

```text
10 35 07 04 00 A2 / 00 / 0A B5 56 38 31 30 30 02 02 25 02 E6 / 00
```

The ten response data bytes are `B5`, ASCII `V8100` and four BCD bytes
`02 02 25 02`. Initiator `30` sent no room temperature during identification.
The first
[B509](../protocols/vaillant/ebus-vaillant-b509.md#observation-status)
checks followed about 7–9 s later. The table gives request payloads and
extracted values. The linked profile names aid interpretation.

| `31 → 15 B5 09` data | Before | After | Profile name |
|---|---|---|---|
| `0D 74 00` | `00` | `01` | [VR81Detected](https://github.com/john30/ebusd-configuration/blob/9c3ed3a0d487dc5898c611ab18f8313792659020/src/vaillant/15.470.tsp#L373-L375) |
| `0D 5C 00` | `00` | `01` | [VR81ActiveForHc1](https://github.com/john30/ebusd-configuration/blob/9c3ed3a0d487dc5898c611ab18f8313792659020/src/vaillant/15.470.tsp#L503-L505) |
| `0D A7 00` | `00` | `00` | [VR81ActiveForHc2](https://github.com/john30/ebusd-configuration/blob/9c3ed3a0d487dc5898c611ab18f8313792659020/src/vaillant/15.470.tsp#L507-L509) |

A later `B509 24` query to `35` came from `31` and timed out. After the
responder stopped, three more groups of three identification requests went
unanswered. HC1 association was still reported more than seven hours later.
The emulator offered no identity at `75`.

**Hypothesis.** Identification alone may have sufficed for HC1 association
under these conditions.

**Unknown.** The circuit assignment at `75` and any additional steps taken
by a physical remote remain open. A trace from a physical remote on the
same firmware could reveal such steps.

## Measurement and direct readback

The responder at `35` was silent in this trial. For the first three rows the
adapter omitted the local source address and the recorder flagged the
requests as invalid. **Reconstructed source.** Restoring `30` from the
transmitter log reproduces the request CRCs in all three rows. The contributor
also checked the original response CRCs and both ACKs. Only the published
suffixes of the two status replies are shown.

| Order | Request including length and CRC | Response |
|---|---|---|
| 1 | `30 26 B5 04 01 26 B5` | Seven data bytes ending in `00 40 01` |
| 2 | `30 26 B5 05 05 3C 25 01 25 01 F0` | `00 00` (length zero and CRC) |
| 3 | `30 26 B5 04 01 26 B5` | Seven data bytes ending in `00 25 01` |

The complete reconstructed measurement exchange has two ACKs around the
empty reply. There is no status byte in its data.

```text
30 26 B5 05 05 3C 25 01 25 01 F0 / 00 / 00 00 / 00
```

**Proven.** A direct `31 → 15 B5 09` read of `0D 80 00`
([DisplayedRoomTemp](https://github.com/john30/ebusd-configuration/blob/9c3ed3a0d487dc5898c611ab18f8313792659020/src/vaillant/15.470.tsp#L584-L586))
returned `25 01`, previously `40 01`, with no source reconstruction.
This was a separate, uncached transaction through the same adapter.
The two internal sensor readings stayed at 24.75 °C. With the candidate
signed little-endian D2C interpretation the two words give 293/16 =
18.3125 °C and 320/16 = 20 °C respectively.

**Hypothesis.** The last two [B504 26](../protocols/vaillant/ebus-vaillant-b504.md#observation-status)
reply data bytes and the register value tracked the
[B505 3C](../protocols/vaillant/ebus-vaillant-b505.md#observation-status)
measurement. Both request words were identical. A capture with different
words could distinguish their roles. Diverging readbacks would challenge
the interpretation.

## Retention

**Proven.** A later run repeated the same two words 11 times over
299.56 s, at intervals of 28.95–30.70 s. Each exchange had both ACKs
and an empty reply, with request CRCs checked after restoring the source.
The value was already present when this run began.
After the final recorded measurement, 18 identification requests in six
groups at `35` went unanswered. Subsequent checks still indicated detection
and HC1 association. These flags alone cannot establish measurement
freshness. A direct read about 3,630 s after that measurement
still reported 18.31 °C. At that point the local sensor showed 25.25 °C.
The external source corresponded to 18.25 °C in D2C. The contributor
reported that this new value had not been sent. The capture showed no
further `3C` transmission.

**Unknown.** Logger restarts may have left gaps. This last observation
establishes neither continuous validity nor an expiry interval. A continuous
trace with direct reads would help distinguish retention from a missed
update. The physical display and use of the value for heating control were
outside these trials.
