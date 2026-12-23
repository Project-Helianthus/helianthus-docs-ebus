# Vaillant B511 Boiler-to-Controller Status / Remote Control Data

`PB=0xB5`, `SB=0x11`.

## Status

`B511` is modeled by john30 TypeSpec as a read/status family. Historical
Vaillant notes describe it as boiler/burner operational data back to the
room/controller. Observed source/target roles are topology-dependent and
involve a boiler, a room-controller family and an internet gateway (see the
Direction Caveat).

Evidence labels:

- `PUBLIC_CONFIG`: public john30 `ebusd-configuration` repository.
- `PUBLIC_CAPTURE`: public Pittnerovi eBUS trace examples.
- `CANDIDATE`: a layout, a request or a reply that is not confirmed on the
  wire. Every `CANDIDATE` statement is **Hypothesis**, unconfirmed on the wire.

## Known Selectors

| Selector | TypeSpec name | Response shape | Evidence | Falsification test |
|---:|---|---|---|---|
| `0x01` | `Status01` | flow temp, return temp, outside temp, DHW temp, storage temp, pump state | `PUBLIC_CAPTURE` | Capture `B511 01` and prove it does not return the modeled temperatures/pump state on a target claiming this profile. |
| `0x02` | `Status02` | DHW mode, max/current temperature pairs | `PUBLIC_CAPTURE` | Change DHW mode or target temperatures and show `B511 02` bytes do not track the changes. |
| `0x03` | `Status` | temperature, pressures, mode, hex/status byte | | Capture `B511 03` and show it cannot decode to the modeled fields. |
| `0x07` | HMU `State` in `08.hmu.tsp` | 6-field payload including `State` UCH enum (see state table below) | `PUBLIC_CONFIG` (P4, issue #335) | Query HMU target and show the selector is unsupported or maps to a different field set. |
| `0x18 0x01/0x02` | compressor runtime/cycles on HW5103+ | runtime and cycles | | Query matching firmware and show payload does not contain runtime/cycle counters. |

### Selector 0x07 State Enum (HMU Only)

> Hypothesis from public community sources; no publishable capture is included here.

Selector `0x07` returns a 6-field response payload when targeting HMU at address `0x08`. The `State` field is a UCH enum with the following values. This selector and enum are **HMU/heat-pump-specific** — a boiler at address `0x08` does NOT use selector `0x07` for this purpose.

| Value | snake_case | ebusd label | Description |
|-------|------------|-------------|-------------|
| `0x01` | `ready` | `ready` | Heat pump powered and ready, no active cycle |
| `0x09` | `heating` | `heating` | Active heating cycle |
| `0x0b` | `error` | `error` | Fault condition active |
| `0x11` | `cooling` | `cooling` | Active cooling cycle (reversible HP only) |
| `0x81` | `heating_water` | `heatingWater` | DHW (domestic hot water) heating cycle |

On one observed HMU, byte 0 of the selector `0x07` reply follows the compressor
output, which contradicts this table for that byte (see
[Observed replies](#observed-replies)).

**Transitions:** ready -> heating (heating demand), ready -> heating_water (DHW demand), ready -> cooling (cooling demand, reversible HP). All active states -> ready (setpoint reached). Any state -> error (fault condition). error -> ready (fault cleared). These transitions mirror the `heat_pump_status` FSM (B509 `0xD000`) via a different protocol path.

**Related registers:** B509 `0xD000` HeatPumpStatus (parallel representation), B524 GG=0x00 RR=0x0048 `energy_manager_state`.

**Confidence:** HIGH for enum values (live HMU hardware, P4 source). The 6-field response shape applies to HMU target only; the field count and layout may differ on other device types at address `0x08`.

## Operating-data classes (candidate)

> **Hypothesis**, unconfirmed on the wire: the table lists the B511 sub-commands
> (the first payload byte where an OP is explicitly declared) with a candidate
> layout. Partial names `10` and `11` do not supply operation bytes. Quoted
> names are Vaillant names, kept as correspondence names only.

| `OP` | Candidate name | Reply content (candidate) |
|---:|---|---|
| `00` | detailed operational data | separate historical nine-byte interpretation: flow temperature s16 /16 °C (bytes 0..1), pressure u8 /10 bar (2), modulation value 1 u8 raw/2 (3), burner status ASCII (4), three status bytes (5..7), modulation value 2 u8 raw/2 percent (8) |
| `01` | compressor operating data | see the next section |
| `02` | upper/lower limits of CH and DHW setpoint, operating-mode info | six data bytes: status info (0), lower and upper CH setpoint limit (1, 2; u8 raw/2 °C), lower and upper DHW setpoint limit (3, 4; u8 raw/2 °C), current DHW setpoint (5; u8 raw/2 °C) — this differs from the community `Status02` reading (DHW mode, maximum/current temperature pairs); the discrepancy is unresolved. |
| `03` | operational data from a heat pump | flow temperature s16 /16 °C, pressures of the CH and brine circuits (u16, mbar), heat-up basic status number, status info, message number |
| `04` | zeolite data | status info, flow and return temperature; request declaration below |
| `05` | data for `p2` (a Vaillant name; expansion unknown) | CH and DHW setpoints, status infos |
| `06` | operational data AI-BMU | minimum/maximum CH, DHW, water pressure and cooling setpoints, status infos |
| `07` | operational data AI-HMU | current power, energy per day (u16 kWh), actual states, status info |
| `08` | fresh-water station | current DHW setpoint, current tapping volume, status |
| `09` | operational data for solar station AI | collector temperature, solar yield of the current day (u16 kWh), current solar power, status |
| `0A` | operational data for solar station BMU | status byte (solar station error, solar loading active) |
| `0B` | recovery ventilation | current airflow (u16 m³/h), bargraph value (u8 %), status |
| `0C` | standby information | operating state, switch-on information |
| `0D` | shift-load storage | DHW state byte (system error, circulation function, DHW function, legionella-protection function) |
| `0E` | communication-module status | one status byte |
| `0F` | operational data of an appliance controller | binding of a zone to the remote controller, special-function status, heating mode, display wish temperature, quick-veto end time |
| name `10` (selector Unknown) | operational data of the burner control and interface electronics | partial prefix only; declaration below |
| name `11` (selector Unknown) | retrieve setpoints | partial prefix only; declaration below |

### Bounded request and response-variant declarations

All declarations below are **Hypothesis**, unconfirmed on the wire. Their
finite scope consists only of the declarations below; no
broader catalog completion or installed support follows.
A logical position is not a wire offset. Extents count abstract positions,
not bytes. Physical prefixes, all unprovided widths, defaults and variant
selection remain **Unknown**. Request/positive denotes logical direction;
source and destination are Unknown. No universal empty poll or default control
arguments follow; absent arguments remain absent.

The twelve-position OP00 alternatives below do not replace or validate the
separate historical nine-byte interpretation above. The OP07 alternatives do
not establish equivalence with the six-field State profile. Overlapping fields
at position 7 are alternatives; their extents must not be summed. Special-function
sets remain independent, without inventing labels for their members.

Synthetic examples: [bounded B511 candidates](fixtures/ae16_b511_candidates.json).
These examples do not qualify physical behavior. Claim grade is separate from
physical qualification, which remains **Unknown**; no Proven wire claim follows.

| Grade | Identity | Direction | Logical position/extent | Raw type/domain | Scale | Meaning | Sentinel/default/conflict | Unresolved |
|---|---|---|---|---|---|---|---|---|
| Hypothesis | OP04 / Boolean | request | 3; extent Unknown | Boolean 0/1 | Unknown | 0/1; labels Unknown | sentinel/default Unknown | width and physical prefix Unknown |
| Hypothesis | OP07 / flags | request | 3; extent Unknown | flags byte 0..255 | none | bit 0 assistant; bit 1 factory-initialization; bits 2..7 reserved | sentinel/default Unknown | reserved values retained; physical prefix Unknown |
| Hypothesis | OP09 / flags | request | 3; extent Unknown | flags byte 0..255 | none | bit 0 assistant; bit 1 factory-initialization; bits 2..7 reserved | sentinel/default Unknown | reserved values retained; physical prefix Unknown |
| Hypothesis | OP0B / assistant | request | 3; extent Unknown | bit 0; carrier width Unknown | none | bit 0 assistant; other bits Unknown | sentinel/default Unknown | factory-initialization not declared; physical prefix Unknown |
| Hypothesis | OP0C / mode | request | 3; extent Unknown | 0..3; width Unknown | none | 0 not-in-standby; 1 in-standby; 2 request-enter; 3 request-exit | sentinel/default Unknown | other values unmapped; physical prefix Unknown |
| Hypothesis | OP0A / temperature | request | 3; extent Unknown | Unknown | Unknown | temperature | sentinel/default Unknown | width, unit and physical prefix Unknown |
| Hypothesis | OP0A / actuator | request | 5; extent Unknown | Unknown | Unknown | actuator | sentinel/default Unknown | width, bits and physical prefix Unknown |
| Hypothesis | OP0D / setpoint | request | 3; extent Unknown | Unknown | Unknown | setpoint | sentinel/default Unknown | width, unit and physical prefix Unknown |
| Hypothesis | OP0D / configuration | request | 4; extent Unknown | Unknown | Unknown | configuration | sentinel/default Unknown | width, bits and physical prefix Unknown |
| Hypothesis | OP0F / first special-function | positive | 4; extent Unknown | {0,1,3,4,5,6,7,8,10}; width Unknown | none | membership only; labels Unknown | sentinel/default Unknown | variant selection Unknown; no union; other codes unmapped |
| Hypothesis | OP0F / second special-function | positive | 4; extent Unknown | {0,1,4,7,10,11}; width Unknown | none | membership only; labels Unknown | sentinel/default Unknown | variant selection Unknown; no union; other codes unmapped |
| Hypothesis | OP0F / third special-function | positive | 4; extent Unknown | {0,1,4,7,10}; width Unknown | none | membership only; labels Unknown | sentinel/default Unknown | variant selection Unknown; no union; other codes unmapped |
| Hypothesis | OP0F / binding | positive | 3; extent Unknown | Unknown | Unknown | binding | sentinel/default Unknown | width and physical prefix Unknown |
| Hypothesis | OP0F / heating | positive | 5; extent Unknown | Unknown | Unknown | heating | sentinel/default Unknown | width and physical prefix Unknown |
| Hypothesis | OP0F / error/maintenance/cooling-allowed | positive | 6; extent Unknown | Unknown | Unknown | error/maintenance/cooling-allowed | sentinel/default Unknown | width and physical prefix Unknown |
| Hypothesis | OP0F / wish-temperature | positive | 7; extent Unknown | u8 0..255 | raw/2 degrees | wish-temperature | sentinel/default Unknown | physical prefix Unknown |
| Hypothesis | OP0F / quick-veto hour | positive | 8; extent Unknown | 0..255; width Unknown | none | raw carrier retained | sentinel/default Unknown | clock validation and physical prefix Unknown |
| Hypothesis | OP0F / quick-veto minute | positive | 9; extent Unknown | 0..255; width Unknown | none | raw carrier retained | sentinel/default Unknown | clock validation and physical prefix Unknown |
| Hypothesis | OP0F / event-end hour | positive | 10; extent Unknown | 0..255; width Unknown | none | raw carrier retained | sentinel/default Unknown | clock validation and physical prefix Unknown |
| Hypothesis | OP0F / event-end minute | positive | 11; extent Unknown | 0..255; width Unknown | none | raw carrier retained | sentinel/default Unknown | clock validation and physical prefix Unknown |
| Hypothesis | OP00 / reserved status-byte-one | positive | 8; extent 12 abstract positions | status byte 0..255 | none | bit 7 reserved; raw retained | sentinel/default Unknown | two independent variants; selection and physical prefix Unknown |
| Hypothesis | OP00 / fan status-byte-one | positive | 8; extent 12 abstract positions | status byte 0..255 | none | bit 7 fan-running 0/1 | sentinel/default Unknown | two independent variants; selection and physical prefix Unknown |
| Hypothesis | OP07 / base | positive | positions 0..7; extent 8 abstract positions | Unknown | Unknown | base form | sentinel/default Unknown | physical prefix and widths Unknown; separate from six-field State profile |
| Hypothesis | OP07 / extended pressure | positive | 8; maximum extent 9 abstract positions | 0..100; width Unknown | percent | building-circuit-pressure | sentinel/default Unknown | not bar; physical prefix Unknown; separate from six-field State profile |
| Hypothesis | OP07 / overlapping room-setpoint | positive | 7; maximum extent 9 abstract positions | u8 0..255 | raw/2 degrees | room-setpoint | sentinel/default Unknown | other structures overlap 7; do not concatenate; selection Unknown |
| Hypothesis | name 10 / partial prefix | request | 0; extent Unknown | B5; width Unknown | none | encoded selector absent; body absent | sentinel/default Unknown | suffix is not an operation byte; physical prefix and installed support Unknown |
| Hypothesis | name 10 / partial prefix | positive | 0; extent Unknown | F5; width Unknown | none | encoded selector absent; body absent | sentinel/default Unknown | suffix is not an operation byte; physical prefix and installed support Unknown |
| Hypothesis | name 11 / partial prefix | request | 0; extent Unknown | B5; width Unknown | none | encoded selector absent; body absent | sentinel/default Unknown | suffix is not an operation byte; physical prefix and installed support Unknown |
| Hypothesis | name 11 / partial prefix | positive | 0; extent Unknown | F5; width Unknown | none | encoded selector absent; body absent | sentinel/default Unknown | suffix is not an operation byte; physical prefix and installed support Unknown |

Candidate codec notes (unconfirmed on the wire):

- Classes `08` (DHW setpoint) and `09` (collector temperature) choose a
  variant from the same bytes as the value (candidate): raw `8000` is a
  candidate replacement value (no value available) in place of the signed
  little-endian s16 /16 °C value. Class `0B` airflow uses raw `8000` before
  u16 m³/h and bargraph raw `FF` before u8 % (candidate). Whether raw `8000`
  means "invalid" or "unavailable" is not established.
- Class `0E` status byte (candidate, unconfirmed on the wire): bit 0 LAN, 1
  WLAN, 2 eBUS, 3 PeBUS, 4 backend, 5 scan available, 6 firmware update, 7
  reserved.
- The six-field heat-pump payload with the `State` enumeration documented
  above for selector `0x07` and the candidate class `07` (current power,
  energy per day, actual states, status info) may or may not describe the
  same reply; the relationship is unresolved.

Profile availability and installed support of the bounded declarations are
**Unknown**; neither eBUS nor PeBUS support follows from a declaration.

## B5 11 01 failure-mode read (candidate)

> **Hypothesis**, unconfirmed on the wire. The request is the one sent by a
> Vaillant requester that polls heat-pump targets. A heat pump reply to the
> payload `01` is shown under [Observed replies](#observed-replies); the
> requester's use of it is not confirmed.

```text
QQ ZZ B5 11 01 01
```

`QQ` is the requester's address, `NN` = `0x01`, payload `01` = class `01`
(compressor operating data) (candidate, unconfirmed on the wire). The requester reads
nine reply bytes and uses bit 0 of the eighth data byte (index 7) as the
target's failure indication (`0` or `1`) (candidate, unconfirmed on the wire).

Candidate layout of the nine reply data bytes of class `01` (index 0 is the
first byte after the length byte):

| Index | Candidate meaning | Encoding |
|---:|---|---|
| 0 | flow temperature | u8, raw/2 °C |
| 1 | return temperature | u8, raw/2 °C |
| 2..3 | outdoor temperature (direct sensor value, no offset included) | s16 LE, raw/256 °C |
| 4 | DHW temperature | u8, raw/2 °C |
| 5 | tank temperature | u8, raw/2 °C |
| 6 | status info 4 | bit 0 flame on in heating, 1 flame on in DHW tapping, 2 flame on in tank loading, 3 chimney-sweep/test, 4 solar pump running, 5 flame on in warm start, 6 DHW active, 7 cooling test mode |
| 7 | status info 5 | bit 0 boiler error, 1 maintenance status, 2 legionella-protection status, 3 end-user-resettable error, 4 refill heating water, 5 enable remote reset screen, 6..7 reserved |
| 8 | external flow/return sensor | u8, raw/2 °C; `FF` = sensor error |

The nine-byte length matches the second capture in "Local Captures" below.
Whether a heat pump answers with this layout, and whether bit 0 of index 7
is the bit the requester treats as a failure, is unresolved.

## Observed replies

### Selector `01` from HMU and VWZIO

The request payload is `01` (`NN=1`). Both replies have nine bytes in the
candidate layout of class `01` above; temperatures are unsigned 8 bit values
divided by 2.

| Answering unit | Reply bytes | Decoded |
|---|---|---|
| HMU at `0x08` | `46 42 00 80 FF FF 01 00 FF` | flow 35.0 °C (`46`), return 33.0 °C (`42`), no outdoor value (`00 80`) |
| VWZIO at `0x76` | `47 FF 00 80 FF 5F 00 00 FF` | flow 35.5 °C (`47`), no return value, store temperature 47.5 °C (`5F`) |

Byte 7 of both replies is `00`.

### Selector `07` from HMU

The reply has `NN=10`: `01 53 00 E1 08 2D 00 00 00 00`. Byte 0 follows the
compressor output and fits the candidate quantity "current power" of class
`07`. It contradicts the [table of states](#selector-0x07-state-enum-hmu-only)
for that byte on this unit. Bytes 1, 4 and 5 stay open.

## Local Captures

No publishable capture is included; the following shape was reported as:

```text
REQ:  10 08 b5 11 01 00
RESP: 09 8f 01 1e 00 00 10 11 80 00

REQ:  10 08 b5 11 01 01
RESP: 09 31 30 00 80 30 ff 00 01 ff

REQ:  10 08 b5 11 01 02
RESP: 06 03 3c 96 46 82 78
```

The first response has nine data bytes in the separate historical class `00` interpretation,
not evidence for the twelve abstract positions of either bounded OP00 variant,
and the third response has the six data bytes of the candidate class `02`
reply (candidate, unconfirmed on the wire). The second response is consistent
with `Status01` length. The third response does not match the simple `Status02`
length exactly; treat it as target/profile specific until correlated with
product ID and firmware.

## Direction Caveat

The top-level Vaillant overview records these observed roles:

- A boiler can initiate `B511` toward an internet gateway.
- A room-controller family can initiate related control/status traffic
  toward the boiler.
- The boiler can also respond as a target.

The interface unit VWZIO at address `0x76` takes part: it answers selector
`01`, as shown under [Observed replies](#observed-replies).

Therefore, do not infer semantics from `PB/SB` alone. Keep source, target,
selector, and response length in every specimen.

## Open questions

- The observed class `01` replies have data byte 7 = `00`; a heat pump reply
  with the failure bit set has not been observed.
- Selector `07`: the meaning of bytes 1, 4 and 5 is open, no reading here
  assigns one to bytes 2 and 3, and how byte 0 scales is not established.
- Whether bit 0 of data byte 7 of class `01` is what the requester treats as
  the failure flag on every target that answers.
- The bit meanings of the class `0E` status byte are unconfirmed on the wire;
  the bit order in the codec notes is a candidate.
- Class `02`: the candidate layout and the community `Status02` reading
  differ. The 6-byte capture in Local Captures has the length of the candidate
  class `02` reply (candidate, unconfirmed on the wire); its relation to the
  community `Status02` reading is not established.
- The relationship between the six-field heat-pump payload of selector `0x07`
  and the candidate class `07`.
- The classes beyond `00`..`03` have candidate layouts only; no exchange and
  no sender or responder implementation is known either way.
- Physical prefixes, encoded selectors, bodies and installed support of the
  partial names `10` and `11` remain Unknown; the suffixes do not encode operations.
- Selection between the two OP00 status-byte-one alternatives, the independent
  OP0F membership sets, and the overlapping OP07 structures remains Unknown.
  Clock validation for OP0F hour/minute carriers is Unknown; raw 255 stays raw.
- The initiator and responder roles of the Direction Caveat were observed on
  one topology; other installations were not observed.

## References

- Public TypeSpec: [hcmode_inc.tsp](https://github.com/john30/ebusd-configuration/blob/23a460b8fe1cc6e7a7e6d549190573ccfcfc450f/src/vaillant/hcmode_inc.tsp)
- Public TypeSpec: [08.hmu.tsp](https://github.com/john30/ebusd-configuration/blob/23a460b8fe1cc6e7a7e6d549190573ccfcfc450f/src/vaillant/08.hmu.tsp)
- Public TypeSpec: [08.hmu.HW5103.tsp](https://github.com/john30/ebusd-configuration/blob/23a460b8fe1cc6e7a7e6d549190573ccfcfc450f/src/vaillant/08.hmu.HW5103.tsp)
- Public capture/reference: [Pittnerovi eBUS page](https://www.pittnerovi.com/jiri/hobby/electronics/ebus/)
- Historical PDF: [Vaillant_ebus.pdf](https://www.pittnerovi.com/jiri/hobby/electronics/ebus/Vaillant_ebus.pdf)
