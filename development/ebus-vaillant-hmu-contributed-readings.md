# HMU contributed readings

Status: observations. This page lists the readings that support the statements
added to the B509, B510, B511, B512, B513, B514, B516, B51A, service `07` and
B524 pages. They are observations on the wire of one or two installations of the
heat pump family HMU, with the interface unit VWZIO, a CTLV2-family controller
and a NETX3-family gateway. They qualify no other device, and support does not
depend on them.

The protocol pages hold the wire contract. This page adds no name, codec or
write path. Where a statement has no reply bytes below, the decoded value is
what is stated and the bytes are not available here.

## B509

Page: [heat pump register map](../protocols/vaillant/ebus-vaillant-b509-heatpump-register-map.md#observed-readings).
Reply with a value: `02 01 REG TYPE` and 4 value bytes (`NN=8`); without a
value: `02 08 REG TYPE` (`NN=4`).

| Statement | Reading |
|---|---|
| `DE 08` is float32 little endian, °C | `02 01 DE 08 76 23 80 40` = 4.004 °C |
| `0D 0A` is in revolutions per second | `02 01 0D 0A E1 FA 6A 42` = 58.745 while B514 `0x5D` shows 58.6; T.0.93 has the same unit; 35,209 samples have a maximum of 117 |
| `C5 09` is in percent | `02 01 C5 09 30 96 9E 42` = 79.293 while B514 `0x01` shows 79 % |
| `5B 0D` is the electrical input power in watts | `02 01 5B 0D CB 6F FF 43` = 510.87 |
| `5B 09` has no value | `02 08 5B 09` |
| `53 0D` is an operating state, `NN=14` | `02 01 53 0D 68 FF FF FF FF FF FF FF FF FF`: 104 in normal heating; 100 in standby |
| `A7 0E` is float32 | 279 of 279 exported values encode again exactly |
| `C5 09` and `C5 0B` both answer | `C5 0B` read 1055 starts |
| Two-byte reads are not answered | `0D D0 00` and `0D CE 01` got no reply |
| Fan 2 counters on a unit with one fan | `D9 0B` and `DA 0B` answer 0 |

The high pressure `6A 09` behaves as a gauge pressure. Median absolute errors
against the R290 saturation line at the temperature of `A6 0E`:

| Installation | State | Samples | As gauge | As absolute |
|---|---|---|---|---|
| first | heating | 549 | 0.10 K | 3.28 K |
| first | hot water | 68 | 0.12 K | 2.24 K |
| first | other | 1334 | 0.22 K | 6.07 K |
| second | running | 21 | 0.42 K | 2.90 K |

With the compressor off, 4.4 bar is 4.4 °C as gauge and -2.4 °C as absolute, at
an outdoor air of 4.0 to 4.2 °C. The service menu text calls T.0.63 `bar(abs)`.
Absolute pressure in pascal = reported value in pascal + 101 325 Pa.

## B514

Page: [B514](../protocols/vaillant/ebus-vaillant-b514.md#observed-reply-format).
The reply is `[REG] 00 lo hi`, signed 16 bit little endian divided by 10.

| Statement | Reading |
|---|---|
| High pressure `0x3F` | `3F 00 7A 00` = 12.2 bar (divided by 256: 0.48) |
| Low pressure `0x40` | `40 00 25 00` = 3.7 bar (divided by 256: 0.14) |
| `22 FC` = -99.0 is no value | `45 00 22 FC`, `46 00 22 FC` |
| No service mode is needed | the registers answer without one |
| VWZIO answers at `0x76` | observed |
| Fan 2 on a unit with one fan | `0x12` = 0 |

## B516 and B51A

Pages: [B516](../protocols/vaillant/ebus-vaillant-b516-energy.md#observed-reply),
[B51A](../protocols/vaillant/ebus-vaillant-b51a.md#observed-replies).

| Statement | Reading |
|---|---|
| B516 `14` reply: `NN=9`, `01` and two float32 | first value 511.87 W and 518.88 W, second 0.0 |
| Corrected outdoor temperature broadcast | `01 B5 03` = 949/256 = 3.71 °C; `01 DB 03` = 987/256 = 3.86 °C |
| System time broadcast | seconds, minutes, hours, day, month, weekday, year |
| Daily and total counters update slowly | unchanged within 3 hours while about 2 kWh were used |
| B51A reply `[IDX] 08 [class] [value]` | classes `27` hours, `28` counts, `19` COP, `26` kWh, `35` kW, `3E` temperature, `2C` pressure, `38` utilization, `0E` flow |
| Not available | `[IDX] 01` (`NN=2`) |
| Divisors | pressure 64, COP 10, utilization 16 |
| Page `34` counters | both IDX sets answer |

Operation `04` of B51A is `04 [sequence] [page]`; the reply (`NN=14`) is the
sequence byte and 13 bytes, one bit for each register of the page, lowest bit of
the first byte first.

| Page | 13 bytes |
|---|---|
| `32` | `07 C0 CF C0 7B 3C 00 B0 1B 20 00 00 00` |
| `33` | `00 00 C0 8B 02 00 00 00 00 00 00 00 00` |
| `34` | `CF 20 00 C0 02 21 01 00 18 00 06 18 00` |
| `35` | `00 00 00 00 00 01 00 90 01 00 00 10 00` |
| `36` and others | all `00` |

Page `32` has 31 bits set, 30 of them for documented registers and one for
`3F`. `27` and `3E` are not set and answered "not available"; `5E` and `5F` of
page `34` are not set and answered "not available".

## B510, B511, B512, B513 and service 07

| Page | Statement | Reading |
|---|---|---|
| [B510](../protocols/vaillant/ebus-vaillant-b510.md#observed-op00-requests) | controller to heat pump, automatic, heating setpoint | `00 00 45 FF FF FF 06 00 00`, reply `01`: 34.5 °C, disable bits `06` |
| B510 | forced hot water, flow setpoint | `00 03 FF FF 90 FF 07 00 01`, reply `01`: 72.0 °C, disable bits `07`, argument 7 bit 0 set |
| B510 | requests to VWZIO | `00 00 00 FF FF FF 05 00 00` or `... 01 00 00`; unchanged by a hot water load started on the unit |
| [B511](../protocols/vaillant/ebus-vaillant-b511.md#observed-replies) | HMU selector `01` | `46 42 00 80 FF FF 01 00 FF`: flow 35.0 °C, return 33.0 °C, no outdoor value |
| B511 | VWZIO selector `01` | `47 FF 00 80 FF 5F 00 00 FF`: store 47.5 °C |
| B511 | HMU selector `07`, `NN=10` | `01 53 00 E1 08 2D 00 00 00 00`: byte 0 follows the compressor output |
| [B512](../protocols/vaillant/ebus-vaillant-b512.md#observed-exchanges) | `0x10` to VWZIO every 10 s | request `0F 02 01`, reply `FA 02 00 3A 02 0F FF` |
| B512 | `0x03` to VWZIO | request `13 00 0F 5A 03 00` (fourth byte up to `5D`), reply `02 FF`; HMU does not answer `13 00` |
| [B513](../protocols/vaillant/ebus-vaillant-b513.md#observed-exchange) | operation `05` with bit 5 set | `05 28`, reply `01` |
| [Service 07](../protocols/ebus-services/ebus-service-07h.md#service-0x07-0x04--identification) | polling of unused addresses | a controller sends `07 04` every 15 minutes, three requests each, without a reply |

## B524

The register `OP=0x02, GG=0x02, RR=0x000E` is `circuit_frost_protection_mode`
with 0 = Eco and 1 = SetBack in the VRC700 and VRC720 families. The sensoCOMFORT
installation manual 0020334315_06, page 8, describes the two behaviours outside
the time windows, and a value of 1 has been observed. See the
[value table](../protocols/vaillant/ebus-vaillant-b524-register-map.md#offmode--auto-off-behavior).

## Open items

The open items are listed under the open questions of each protocol page. These
readings do not settle:

- the flow of `BD 09` (1693 to 1695 l/h) against B514 `0x2B` (859 to 863), a
  ratio of 1.962 to 1.971;
- the pressure reference of `0x1400` and `0x1500`;
- the divisor of the B514 rows without reply bytes;
- bytes 1, 4 and 5 of the B511 selector `07` reply;
- the second value of the B516 `14` reply.
