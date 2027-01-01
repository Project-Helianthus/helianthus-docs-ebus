# calorMATIC 470 readings with an emulated VR 81/2

**Proven** here means observed on one controller. The
[contributor's report and telegrams](https://github.com/Project-Helianthus/helianthus-docs-ebus/issues/1273#issuecomment-8030081128)
describe separate identification and measurement trials. No physical VR 81/2
participated. The original trials used ebusd 26.1.11 with an enhanced
C6 adapter. The follow-up observations below come from separate records
contributed with this note.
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
further `3C` transmission through that read.

**Proven at later checks.** The contributor's follow-up extract from
the SQLite recorder covers later checks and the start of a new trial.
The contributor reports the ebusd add-on version as 26.1.11 on this
installation with an enhanced C6 adapter. The extract itself omits the
adapter identity and daemon build. About 24 h 04 min after the last of
the 11 measurements, five successive reads indicated room influence
off, detection, HC1 association, no VR81 association with HC2 and
a reading of 18.31 °C.
The HC2 flag describes the remote's association only. The profile maps
[`0D 34 00`](https://github.com/john30/ebusd-configuration/blob/9c3ed3a0d487dc5898c611ab18f8313792659020/src/vaillant/15.470.tsp#L234-L239)
to `Hc1RoomTempSwitchOn` and [`00` to off](https://github.com/john30/ebusd-configuration/blob/9c3ed3a0d487dc5898c611ab18f8313792659020/src/vaillant/15.470.tsp#L696-L700).

The last direct read before the next recorded measurement came at
24 h 25 min 07 s. Times below are rounded to the nearest second from
the last of the 11 repeated measurements. The final row is the first
measurement of the next trial. Both measurement rows give request data
and recorded CRCs. For the last row, restoring source
`30` reproduces the CRC but the recorder omitted that byte.

| Elapsed | Request | Evidence |
|---|---|---|
| 0 s | `30 → 26 B5 05`, source reconstructed | Data `3C 25 01 25 01`, CRC `F0` |
| 86,664 s | `31 → 15 B5 09`, data `0D 34 00` | Reply data `00` |
| 86,665 s | `31 → 15 B5 09`, data `0D 74 00` | Reply data `01` |
| 86,666 s | `31 → 15 B5 09`, data `0D 5C 00` | Reply data `01` |
| 86,667 s | `31 → 15 B5 09`, data `0D A7 00` | Reply data `00` |
| 86,668 s | `31 → 15 B5 09`, data `0D 80 00` | Reply data `25 01` |
| 87,907 s | `31 → 15 B5 09`, data `0D 80 00` | Reply data `25 01` |
| 87,948 s | `B5 05` to `26`, source missing | Data `3C 17 01 17 01`, CRC `E2` |

**Unknown.** Logger restarts may have left gaps. The read at 24 h 25 min
establishes neither continuous validity nor an expiry interval. A continuous
trace with direct reads would help distinguish retention from a missed
update. The physical display and use of the value for heating control were
outside these trials.

## Follow-up with periodic measurements

The contributor supplied two overlapping records from a later run on
the same 470 with emulator software 0.2.0 and room influence off.
The first is a directional ebusd log (version string `26.1.26.1`,
enhanced adapter). It includes locally sent bytes, including source `30`.
It has some fragmented lines and provides no independent bus capture.
The second is the emulator's session log. The extracts and counts below
are the evidence for this run, separate from the original issue comment.

### Exchanges in the directional log

**Proven in this log.** Four [identification exchanges](#identification-and-circuit-association)
at `35` matched all 20 bytes above, including both ACKs. The successive
intervals were 615.249, 617.106 and 615.044 s. Twelve requests to `75`
had no recorded reply. The 13 reads each of `0D 5C 00` and `0D A7 00`
returned `01` and `00` respectively. These spot checks do not show
a new association at each poll.

There were 65 complete [B505 3C exchanges](../protocols/vaillant/ebus-vaillant-b505.md#observation-status)
from `30` to `26`. The first 59 carried `0A 01` twice, the next six
`09 01` twice. Under the candidate D2C interpretation these are
16.625 °C and 16.5625 °C. No `30 → 26 B5 04` status request with
data `26` appears in this window. This does not rule out missed traffic
or establish when a physical remote needs status.

**Proven for measurement 60.** The table shows selected rows. Offsets
are relative to the measurement log entry. Slashes separate request,
target ACK, response and initiator ACK. Both frames include their CRC.

| Offset | Exchange | Observation |
|---|---|---|
| −188 ms | `31 15 B5 09 03 0D 34 00 94 / 00 / 01 00 9B / 00` | HC1 room influence off |
| 0 ms | `30 26 B5 05 05 3C 09 01 09 01 1D / 00 / 00 00 / 00` | Empty reply |
| +134 ms | `31 15 B5 09 03 0D 80 00 08 / 00 / 02 0A 01 99 / 00` | Previous word |
| +2,142 ms | `31 15 B5 09 03 0D 80 00 08 / 00 / 02 09 01 AF / 00` | New word |
| +2,271 ms | `31 15 B5 09 03 0D 74 00 5C / 00 / 01 01 9A / 00` | Detection flag set |

There was no intervening `B505 3C` in the log. For each of the other
64 measurements the first subsequent `0D 80 00` read already matched.
Of those 64, 63 repeated the preceding measurement. The register also
held `0A 01` before the first measurement in this window. These matches
give no evidence of how quickly a changed value becomes visible.
An empty reply with both ACKs therefore does not establish that the
next read will return the new word.

### Observations in the session log

**Proven in the application record.** The session log contains 950
distinct measurement attempts, all confirmed. Two earlier waiting
entries in the same session have no attempt ID or ACK. The 950 include
the 65 above, matched by order, word and ACK time within 2 ms.
A confirmation records a matching temperature readback. It does not imply
a change. The first sample has no predecessor in the session. Of the
remaining samples, 938 repeated the preceding word and 11 differed.
Of those 11 changes, two matched on the first recorded read. Each of the
other nine attempts has exactly two recorded temperature reads. The
first showed the previous value at 132–145 ms and the second showed the
new value at 2,142–2,177 ms within the same attempt. These offsets start
at the application's ACK timestamp. The application derives the
readback word from a decoded temperature. The session log alone cannot
establish how many transmissions occurred outside the directional log.

**Unknown.** The samples do not locate the instant of change, define
a waiting period or establish a retry policy. Both words in each captured
measurement were equal. Their individual roles, measurement expiry and
the controller's use of the value with room influence enabled remain open.

## Registration and identification after a restart

**Proven in the contributor's records.** In a separate trial on the same
470 (SW `0348`, HW `9502`), the contributor restarted ebusd and the
emulator (0.2.3), then manually enabled measurements for a new session.
The emulator logged three checks with its reply rule registered and
identification still pending. None of the three entries has a measurement
attempt ID, ACK or readback.

A filtered directional ebusd log shows one `10 → 35` identification
exchange matching all 20 bytes [recorded above](#identification-and-circuit-association).
The next two measurement entries, at +11.030 s and +41.053 s relative
to the identification entry, both show this exchange. Slashes separate
the request, target ACK, empty reply and initiator ACK.

```text
30 26 B5 05 05 3C F5 00 F5 00 63 / 00 / 00 00 / 00
```

Both request words decode to 15.3125 °C under the candidate D2C
interpretation. The first three measurement attempts after identification
each had a matching decoded readback of 15.31 °C.
The emulator derived the readback word from the decoded value of
`DisplayedRoomTemp`. It logged the readbacks 141, 183 and 141 ms after
the respective application ACK timestamps. The first two attempts match
the two measurements above by order and word. Their application ACK
timestamps fall within 1 ms of the respective log entries. The two logs
share one adapter. Only the application record covers the third attempt.

Direct, uncached checks before the restart and between attempts two and
three gave the same decoded values. Both checks reported ebusd version
`26.1.26.1`.

| Field on the 470 | Before restart | Between attempts 2 and 3 |
|---|---|---|
| `Hc1RoomTempSwitchOn` | off | off |
| `VR81Detected` | yes | yes |
| `VR81ActiveForHc1` | yes | yes |
| `VR81ActiveForHc2` | no | no |
| `DisplayedRoomTemp` | 15.31 °C | 15.31 °C |

**Unknown.** The temperature and HC1 association were already present
before the restart. These initial matches cannot establish a temperature
change, continuous retention or a new association. The manual restart
trial does not establish automatic recovery or use of the measurement
for heating.

### Readbacks over the same session

**Proven in the application record.** The contributor's Home Assistant
Recorder extract covers 2,517 distinct measurement attempts with emulator
0.2.3 and room influence off. This count includes the first three attempts
above. Each attempt had its own ID, an application ACK and a matching
final readback. The first and last confirmations were about 20 h 59 min
apart. The extract also contains one standby entry and the three waiting
entries described above. None of these four entries had an attempt ID.

For each attempt the emulator obtained an uncached reading of
`Hc1RoomTempSwitchOn` and recorded `off`. These checks cannot establish
the setting between observations.

The first sample has no predecessor in the session. Of the remaining
samples, 2,469 repeated the preceding word and 47 differed. The table
groups those 47 changes by the old and new sample words. The emulator
derived each readback word from the decoded temperature. The three
words `F5 00`, `F6 00` and `F7 00` occurred 609, 709 and 1,199 times
respectively as samples.

| Sample change | First read matched | Previous word first, new word second |
|---|---:|---:|
| `F5 00` to `F6 00` | 0 | 10 |
| `F6 00` to `F5 00` | 1 | 8 |
| `F6 00` to `F7 00` | 1 | 13 |
| `F7 00` to `F6 00` | 0 | 14 |

For 45 changes the first recorded read still showed the previous word
at +131 to +253 ms. The second showed the new word at +2,097 to +2,426 ms
within the same attempt. For the other two changes the first recorded
read already matched at +142 ms for `F6 00` to `F5 00` and +194 ms for
`F6 00` to `F7 00`. These offsets are differences between the emulator's
wall-clock timestamps for each readback and the ACK of its own attempt.

The emulator schedules a second read at a nominal offset of two seconds
from the application ACK if the first value differs from the sample.

**Unknown.** These observations cannot establish when the new value
became readable or how long a reader must wait. The application record
alone cannot establish the number of transmissions on the bus.
