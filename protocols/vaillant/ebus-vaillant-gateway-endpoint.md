# Vaillant internet gateway on the bus

This page describes the Vaillant internet gateway, family NETX3, as a device on
the bus: how it identifies itself, which services it answers, what it asks other
devices and what it writes. Message layouts are on the linked pages and are not
repeated here.

The statements come from observations of single installations, not all of them
the same one. That other gateway models, software versions or installations
behave alike is not established. **Hypothesis** and **Unknown** mark what is not
established.

## Identity

| Statement | Grade | Layout |
|---|---|---|
| The gateway is listed as the family NETX3, a Vaillant internet gateway ([address table](ebus-vaillant.md#devices-tested)) | observed on one installation | — |
| It answers `07 04` as a target with a 10-byte identification reply ([observed services](ebus-vaillant.md#standard-ebus-protocols)) | **Proven** for the observed target only | [Identification](../ebus-services/ebus-service-07h.md#service-0x07-0x04--identification) |
| The values it returns in that reply (manufacturer, device ID, software and hardware version) | **Unknown** | [Identification](../ebus-services/ebus-service-07h.md#service-0x07-0x04--identification) |
| Whether it answers the serial-number reads `B5 09 24` to `27` | **Unknown** | [B509 serial windows](ebus-vaillant-b509.md#serial-number-windows-24-to-27) |

The eeBUS side of this device is described in the
[eeBUS documentation repository](https://github.com/Project-Helianthus/helianthus-docs-eebus).

## Bus addresses

| Address | Role | Source |
|---|---|---|
| `0xF1` | initiator address of the gateway | [address table](ebus-vaillant.md#devices-tested) |
| `0xF6` | target address of the gateway | [address table](ebus-vaillant.md#devices-tested) |
| `0x04` | further target address attributed to this family (**Hypothesis**); no exchange with it is described here | not listed in the [address table](ebus-vaillant.md#devices-tested) |

The other addresses on this page are `0x15` (controller), `0x08` (heat pump or
boiler) and `0x76` (hydraulic station VWZIO); see the
[device-type table](ebus-vaillant.md#device-type-protocol-support-matrix) and the
[address warning](ebus-vaillant.md#ebus-address-collision-warning).

## Services answered

These are the services the gateway answers as a target in the
[per-device observation](ebus-vaillant.md#protocol-support-matrix-observed-per-device)
of one installation.
Which operations or selectors of a `B5` service it answers is not recorded
there.

| Service | What was observed | Layout |
|---|---|---|
| `07 04` | identification reply, see [Identity](#identity) | [Service 07](../ebus-services/ebus-service-07h.md#service-0x07-0x04--identification) |
| `B5 04` | answered as a target | [B504](ebus-vaillant-b504.md) |
| `B5 05` | answered as a target | [B505](ebus-vaillant-b505.md) |
| `B5 09` | answered as a target (12 received) | [B509](ebus-vaillant-b509.md) |
| `B5 11` | target of requests that the boiler sends from `0x03` | [B511](ebus-vaillant-b511.md#direction-caveat) |
| `03 04` to `03 10` | acknowledged with response `00`, no data | [Service 03](../ebus-services/ebus-service-03h.md) |
| `05 00` to `05 0D` | acknowledged with response `00`, no data | [Service 05](../ebus-services/ebus-service-05h.md) |
| `07 xx` other than `07 04` | acknowledged with response `00`, no data | [Service 07](../ebus-services/ebus-service-07h.md) |
| `09 00`, `09 02` | acknowledged with response `00`, no data | [Service 09](../ebus-services/ebus-service-09h.md) |

An acknowledgement without data does not show whether the gateway supports the
service.

## Requests sent

The requests in the first two tables below were observed on one installation
with a controller, a heat pump and a hydraulic station VWZIO. Intervals are
approximate. Seeing the gateway send a request does not show that the request is
safe to send or that the addressed device answers it with a value.

### Poll table

| Request | To | Observed interval | Observed on | Layout |
|---|---|---|---|---|
| `B5 24`, OP `0x02`: the registers in [Controller registers](#controller-registers) | controller | about every 10 s; whether per register or between successive requests is not established | one installation | [B524](ebus-vaillant-b524.md#43-0x02--0x06-register-readwrite) |
| `B5 03 00 01` | controller | about once a minute | one installation | [B503](ebus-vaillant-b503.md#selector-catalog) |
| `B5 03 00 02` | controller | about once a minute | one installation | [B503](ebus-vaillant-b503.md#selector-catalog) |
| `B5 09`, `5B 0D` (`electrical_input_power`) | heat pump | about once a minute | one installation | [B509 heat pump registers](ebus-vaillant-b509-heatpump-register-map.md#2-heat-pump-interface-unit-registers-54-02-00-reg-type-selectors) |
| `B5 16`, sub-ID `14` | heat pump | about every 75 s | one installation | [B516](ebus-vaillant-b516-energy.md), section 9 (sub-ID `0x14`) |

### Requests without an established interval

These requests were seen on the same installation. How often the gateway sends
them is **Unknown**.

| Request | To | What is known of the request | Layout |
|---|---|---|---|
| `B5 55`, `A5 00 03 xx 00` | controller | timer read, zone byte `00`, circulation pump program, slot 0; the day byte `xx` varies | [B555 timer read](ebus-vaillant-b555-timer-protocol.md#53-timer_read-0xa5) |
| `B5 31` | controller | sub-command not recorded; see [Open questions](#open-questions) | [B531](ebus-vaillant-b531-hem-power-limit.md) |
| `B5 03`, `00 01` to `00 04` | heat pump | `00 03` is state-changing in the public catalog, see [Writes](#writes) | [B503](ebus-vaillant-b503.md#category-form) |
| `B5 09`, further selectors | heat pump | see [Heat pump selectors](#heat-pump-selectors) | [B509](ebus-vaillant-b509.md) |
| `B5 11` | heat pump | selector not recorded | [B511](ebus-vaillant-b511.md) |
| `B5 1A` | heat pump | selectors not recorded | [B51A](ebus-vaillant-b51a.md) |
| `B5 03` | VWZIO | selectors not recorded | [B503](ebus-vaillant-b503.md) |
| `B5 16`, sub-ID `14` | VWZIO | current electrical power | [B516](ebus-vaillant-b516-energy.md), section 9 (sub-ID `0x14`) |
| `B5 09`, `FC 08`, `C5 09`, `B8 0D`, `0D 0A` | VWZIO | the register pages name none of these for this station | [B509](ebus-vaillant-b509.md) |

### Controller registers

The names are those of the
[B524 register map](ebus-vaillant-b524-register-map.md#op0x02--local-parameter-registers).
The instances the gateway asks for and the operation-type byte are not recorded;
that these periodic requests are reads is a **Hypothesis**.

| GG | RR | Name |
|---|---|---|
| `0x03` | `0x001B` | `zone_special_function_state` |
| `0x01` | `0x000F` | `dhw_special_function_state` |
| `0x03` | `0x0022` | `heating_zone_room_manual_temperature_setpoint` |
| `0x03` | `0x0014` | `heating_zone_room_effective_temperature_setpoint` |
| `0x03` | `0x0006` | `heating_zone_operating_mode` |
| `0x02` | `0x001E` | `circuit_state` |

These are some of the registers asked; the full list is not established.

### Heat pump selectors

A pair such as `DE 08` is the register and type byte of a `54 02 00` selector on
the
[heat pump register page](ebus-vaillant-b509-heatpump-register-map.md#2-heat-pump-interface-unit-registers-54-02-00-reg-type-selectors).
A dash means that page gives no name.

| Selector | Name |
|---|---|
| `DE 08` | `air_inlet_temperature` |
| `C5 09` | `building_pump_output_level` |
| `53 0D` | `operating_status_code` |
| `0D 0A` | `compressor_speed` |
| `FC 08` | — |
| `56 0D` | — |
| `06 09` | — |
| `E5 0B` | — |
| `E6 0B` | — |
| `04 0A` | — |

The gateway also sends `29 98 08` and `29 A2 08`, that is, the B509
[operation `29`](ebus-vaillant-b509.md#symbolic-address-reads-and-writes-0d-0e-0f-10-and-29)
with the address bytes `98 08` and `A2 08`. The `54 02 00` selectors with those
bytes are `compressor_inlet_temperature` and `compressor_outlet_temperature`;
that operation `29` returns the same quantities is not established.

### Roles on a boiler installation

A [separate observation](ebus-vaillant.md#vaillant-proprietary-protocols-0xb5xx)
on an installation with a boiler shows the gateway as initiator of
[B524](ebus-vaillant-b524.md) (2 transmissions) and
[B555](ebus-vaillant-b555-timer-protocol.md) requests to the controller, and as
target of the boiler's [B511](ebus-vaillant-b511.md) requests. It states no
interval.

## Writes

### Time programs

The gateway writes weekly time programs to the controller with the B555
[timer write](ebus-vaillant-b555-timer-protocol.md#54-timer_write-0xa6) (`A6`),
one message for each slot.

| Statement | Source |
|---|---|
| Writes go from `0xF1` to the controller at `0x15` | [observed write examples](ebus-vaillant-b555-timer-protocol.md#54-timer_write-0xa6) |
| Hot water and circulation pump programs carry zone byte `0xFF`; a zone 1 heating program carries zone byte `0x00` | [zone byte](ebus-vaillant-b555-timer-protocol.md#41-zone-zone-index) |
| A full write of a heating week with 12 slots a day is 84 messages | [temperature cardinality](ebus-vaillant-b555-timer-protocol.md#511-byte-5-num_setpoints-formerly-temp_slots--temperature-cardinality) |
| In a hot water program the gateway writes the temperature `0xFFFF`, which means no change: the hot water setpoint stays as it is | [temperature encoding](ebus-vaillant-b555-timer-protocol.md#53-timer_read-0xa5) |
| In a circulation pump program `0xFFFF` means that the program has no temperature; a heating write with `0xFFFF` is rejected | [temperature encoding](ebus-vaillant-b555-timer-protocol.md#53-timer_read-0xa5) |
| An accepted reply does not by itself show that the data persisted | [response](ebus-vaillant-b555-timer-protocol.md#54-timer_write-0xa6) |

### Other writes

- The [B555 page](ebus-vaillant-b555-timer-protocol.md#511-byte-5-num_setpoints-formerly-temp_slots--temperature-cardinality)
  states that the vendor's app manages the hot water temperature through
  [B524](ebus-vaillant-b524.md#43-0x02--0x06-register-readwrite) only. No B524
  write message from `0xF1` is published, and the register number is disputed
  (see [Open questions](#open-questions)).
- `B5 03 00 03`, which the gateway sends to the heat pump, is classed as a
  state-changing service write in the
  [B503 selector catalog](ebus-vaillant-b503.md#selector-catalog). A second,
  candidate reading of the same bytes is a status list read
  ([category form](ebus-vaillant-b503.md#category-form)); which applies here is
  unresolved.

No other write by the gateway is recorded. That it sends none is not
established.

## Open questions

- No published source states how the gateway accepts a request that a remote
  peer forwards to it for the bus, or how it answers that peer.
- The values of its `07 04` identification reply, and whether it answers the
  `B5 09` serial-number reads.
- Which operations and selectors of B504, B505 and B509 it answers, and whether
  it answers anything at `0x04`.
- The intervals of the requests listed without one, and whether the 10 s of the
  B524 requests is per register.
- The instances and operation-type byte of the B524 requests, and the rest of
  the register list.
- The selectors of the B511 and B51A requests to the heat pump and of the B503
  requests to VWZIO, and the sub-command of the B531 request.
- The gateway was seen sending B531 to the controller, while the
  [B531 page](ebus-vaillant-b531-hem-power-limit.md#status) states that no B531
  frame has been captured. Which B531 message was seen is unresolved.
- The meaning of the B509 selectors without a name, and the names of the
  selectors sent to VWZIO.
- The B555 page gives `GG=0x01, RR=0x0006` for the hot water setpoint, while the
  [B524 register map](ebus-vaillant-b524-register-map.md#gg0x01--native-domestic-hot-water)
  has `dhw_pump_active` there and `dhw_temperature_setpoint` at `RR=0x0004`.
  The disagreement is unresolved.
- Whether the gateway of the request observations, of the time-program writes and
  of the boiler installation behave alike.
