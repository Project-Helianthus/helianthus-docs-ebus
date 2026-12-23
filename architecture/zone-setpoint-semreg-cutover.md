# Zone setpoint role preservation before SemReg cutover

This is the proposed, bounded gateway-to-SemReg acceptance contract for zone
manual, computed effective, quick-veto override and holiday temperatures.
It advances [gateway #952](https://github.com/Project-Helianthus/helianthus-gateway/issues/952)
and [docs #700](https://github.com/Project-Helianthus/helianthus-docs-ebus/issues/700)
without closing the parent. It is distinct from Matter source inventory and
other temperature-field cutovers. Nothing here establishes stability before
Helianthus 1.0, a universal setpoint definition, or a new namespace.

## Evidence and current implementation

The following public sources are the claim anchors; sections and function names
identify the reviewed material. Links use public `blob/main` paths, which may
move after review.

- [Native B524 catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md):
  “GG=0x03 — Zones”, “Zone Mode Derivation” and “Open questions”. This is the
  native documentation contract first; naming and catalog constraints do not
  constitute installation qualification or prove a write route.
- [B524 semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md):
  `ebus_v1_semantic_zones_get` and “SemReg thermal v1 read-only Vaillant mapping”.
- [Existing typed thermal mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json):
  `qualification`, `mappings`, `lifecycle`, `nonclaims`. The thermal map covers
  the rows the controller rule declares for the device-id and product-number
  pairs whose register matrix lists the register. This page's `RR=0x0022` row
  is declared for those pairs, grade Hypothesis, hardware test level `declared`.
- [Gateway implementation](https://github.com/Project-Helianthus/helianthus-gateway/blob/main/cmd/gateway/semantic_vaillant.go):
  zone constants, `localZones`, `refreshZoneSlowConfigFields`, `refreshConfig`,
  `publishZones`, `readB524ValueWithMaxAge`, `readB524Float32LE`,
  `resolveAssociatedCircuitInstance`, `deriveZoneModeAndPreset`.
- [Thermal pack definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go):
  `fields`, `services`, `capabilities`, `operations`, `Metadata`.

**Proven (source inspection only):** `refreshZoneSlowConfigFields` tries
`zone_target_temp` at RR=0x0022 first, and tries
`zone_fallback_manual_temp` at RR=0x0014 only if the first read produces no
pointer. Both become `TargetTempC`. The fallback constant's “manual” comment
conflicts with the native catalog's computed effective role. The driver name
is not native proof. Neither successful decode nor equal numbers proves these
roles equivalent. `readB524Float32LE` requires at least four bytes, decodes the
first four little-endian bytes and rejects NaN/infinity; it does not establish
units or installation bounds. A valid zero produces a pointer and prevents
fallback. `readB524ValueWithMaxAge` can use age-bounded scheduler data, so read
success alone does not prove a new acquisition.

**Proven (source inspection only):** quick-veto temperature/duration/end fields
and holiday setpoint/date/time fields are read separately and copied to the
zone snapshot. `publishZones` exposes `target_temp_c`, `quick_veto_setpoint_c`,
`quick_veto_duration_h`, `quick_veto_expiry`, `holiday_setpoint_c` and holiday interval
fields in GraphQL zone config. Its quick-veto Boolean is derived from
`Preset == "quickveto"`; expiry is assembled only when that preset and both
end components are present. This assembly does not perform an expiry check.
`refreshConfig` merges via `mergeZoneSnapshotFields`; this contract does not
claim that helper already provides the proposed role history below. Cooling
manual/effective selectors are not read by this slow-config function.

**Hypothesis / Unknown (native evidence):** the catalog identifies manual and
effective roles below, including the effective values. Correlated behavior for
a target family/installation is still required for admission. The catalog's
Open questions explicitly leave quick-veto and holiday units and date codecs
unestablished, despite °C/time labels in rows. Family mode-code conflicts and
special-function interpretation remain open. The attribute byte of a B524 reply
does not decide about a write: bit 1 has only the
[candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06)
Read/Write. These open points stay visible alongside each candidate, rather than
becoming Proven through code.

## Native selectors and retained provenance

Every row uses `PB=0xB5, SB=0x24, OP=0x02, GG=0x03, II=<native zone instance>`
and the RR shown. II is retained without display-ID renumbering. Requests run
from the binding's initiator to its controller destination; replies run from
target to initiator. Neither endpoint is inferred from `zone-1`. Preserve the
actual selector/payload bytes, direction, endpoints, decoded type, unit and
codec evidence, family context and firmware context when known, and evidence
reference. OP=0x06 and other groups/instances never substitute implicitly.

| Role | RR and catalog interpretation | Current legacy behavior | Proposed disposition |
| --- | --- | --- | --- |
| Heating manual | 0x0022, f32, °C catalog label, `unit.celsius` (SI unit kelvin, degrees Celsius plus 273.15) | Primary `TargetTempC`; catalog gives 15..30 step 0.5 per ebusd | Declared by the controller rule for the device-id and product-number pairs whose register matrix lists RR=0x0022. Grade Hypothesis. Hardware test level `declared`. Written by `thermal.operation.set_temperature`. |
| Heating computed effective | 0x0014, f32, °C, `unit.celsius` (SI unit kelvin, degrees Celsius plus 273.15), the B524 access flag reported for RR=0x0014 is information and forbids no write | Fallback `TargetTempC`, despite constant name | Separate value; never relabel the manual role. The RR=0x0022 route does not advertise `set_temperature` for this selector. This selector has its own write operation, and the regulator decides about each write. |
| Cooling manual | 0x0023, f32, °C; cooling applicability | Not read by the reviewed function | Withheld until independently qualified and role representable; 0x0002 cooling setpoint is another selector, not an alias |
| Cooling computed effective | 0x0015, f32, °C; cooling applicability | Not read by the reviewed function | Separate candidate value, withheld pending qualification/representation |
| Quick-veto override | 0x0008, f32; unit unresolved | Separate `QuickVetoTempC`, with duration 0x0026 and end time/date 0x001E/0x0024 | Withheld: unit, applicability/expiry semantics and role representation need owner evidence |
| Holiday target | 0x0005, f32; °C candidate, unresolved | Separate `HolidaySetpointC`; dates 0x0003/0x0004 and times 0x0021/0x0020 | Withheld: unit, interval semantics and role representation need owner evidence |

Zone modes at 0x0006/0x000E, special-function state at 0x001B, and heating/
cooling schedule flags at 0x0019/0x001A are separate contextual observations.
Do not substitute their meanings, or infer heating versus cooling ownership
from a display label. `resolveAssociatedCircuitInstance` is an implementation
heuristic, not proof of native topology. The zone catalog's raw assignment at
0x001C remains separate evidence. System holiday GG=0x00 selectors and other
families' comfort selectors cannot replace the zone holiday/manual rows.

## Native attachment

- **Native resource.** Every role in the table belongs to the zone instance
  `OP=0x02 GG=0x03 II=zone` of the controller's B524 namespace, at its own
  register: heating manual `RR=0x0022`, heating effective `RR=0x0014`, cooling
  manual `RR=0x0023`, cooling effective `RR=0x0015`, quick-veto `RR=0x0008` and
  holiday `RR=0x0005`. Heating and cooling stay distinct roles of that one
  native resource. System holiday selectors belong to the system group of the
  B524 semantic root, a different native resource.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-controller-zone` (`relation_candidate`). The zone-to-circuit
  attachment is `SRC-SD06-zone-to-circuit` (`unresolved`) and
  `SRC-SD07-zone-to-circuit-fallback` (`absent`), so no candidate joins a zone
  setpoint to a circuit instance, and the raw assignment `RR=0x001C` stays
  native evidence.
- **Element inventory.** `thermal.setpoint.temperature_setpoint`,
  `thermal.operation.set_temperature` and its effect rule are `member`.
  The field's subject dimension is `thermal.dimension.zone` (kind
  `resource.zone`). The fact-key dimension is that of `thermal.service.zone`.

## Proposed FactKey and service decision

The existing pack defines `thermal.setpoint.temperature` as a quantity in
`unit.celsius` (SI unit kelvin, degrees Celsius plus 273.15), dimension `thermal.dimension.temperature`, with numeric bounds
-50..150. It defines `thermal.service.zone` with service FactKey dimension
`thermal.dimension.zone`, plus `thermal.capability.read.zone`.
The service zone identity and the temperature field dimension are distinct.
`thermal.capability.set_temperature` belongs to the zone service and
`thermal.operation.set_temperature` uses this field as argument; their presence
in pack metadata does not advertise either for a particular observation.

No zone, heating/cooling role or manual/effective/override/holiday meaning is
carried in temperature-dimension text. A later fact needs a decided subject
(see [Native attachment](#native-attachment)) and a reviewed definition that
keeps heating and cooling, and the manual, effective, override and holiday
meanings, distinct; the existing pack must validate the complete FactKey and
value. The field reference and its semantic revision, exact dimension set/value,
asset binding and separate zone service identity must all be explicit. A zone
service dimension alone is not the temperature FactKey. Native source identity
remains provenance, not an invented extra FactKey axis. This document allocates
no role tokens, definitions, aliases, or service IDs.

The supplied pack tables have no explicit role selector or override/holiday
interval fact. They establish no encoding of those meanings, and a temperature
dimension never carries one. Therefore **no complete role-preserving zone
FactKey is admitted by this slice today**. Each role remains withheld pending
the owner decision and qualified mapping; do not overload one key with several
roles or mint a universal role definition. Even manual heating is conditional,
not an already accepted mapping. If an existing key can preserve one exact
meaning but cannot represent another, admit only the qualified representable
meaning and retain the other outside current projection accounting.

Qualification, acquisition and admission are independent from Proven,
Hypothesis and Unknown. Admission additionally requires known canonical unit,
finite valid value, coherent source-specific bounds within pack bounds,
qualified topology/role, current source epoch/generation and freshness, and
accepted semantic revision. Unknown unit, reversed bounds, empty intersection,
or a value outside accepted bounds withholds the candidate; never clamp it or
substitute a different role. Zero/false are valid when their own typed contract
and bounds allow them; neither means missing. No new principal, credential or
permission gate is added. Existing trust/admission checks remain intact;
authentication/authorization remain 0.11 work, with no authorization gate
before 0.9.

## Proposed selection, retention and loss contract

Retain observations independently per native selector and role, including
asset, service, source, source epoch, driver generation, evidence reference,
semantic revision, qualification and receipt/freshness context. Preserve original
receipt information separately from evaluation context as in the existing
thermal lifecycle contract; evaluation never refreshes acquisition age.

Selected means currently admitted for a single exact meaning. Retained means
last-known-good evidence/history with explicit non-current status, not a current
selected value. A missing, malformed, stale or unqualified update cannot erase
unaffected admitted roles or refresh retained data. Retain rejected raw evidence
and reasons separately from last-known-good values. Do not carry admission
across source replacement, generation or service changes at the same display
ID. Retain old history under its old identity; requalify the new binding.
Conflicting qualified candidates for the same meaning cause withholding of that
selection until an explicit source policy resolves them, even at equal numbers.
Different roles at equal numbers coexist in history and never resolve conflict
by numeric equality.

Legacy primary/fallback selection remains documented compatibility behavior,
not the proposed semantic policy. An absent primary with a present fallback
may still populate legacy `target_temp_c`, but cannot populate the manual
FactKey. Do not use invalid/stale/unqualified manual data as permission to
relabel effective data. Independently qualified effective data can be selected
only under its own representable key. An expired override retains its target
and interval history but is not a current override selection; an uncertain
expiry remains Unknown. Holiday history likewise survives inactivity. This
contract designs no calendar execution, changes no G5 D1-D5/O8 rule or native
write path, and infers no active role from stored dates alone.

For each requested `(kind,item_id)`, emit one deterministic projection
disposition after aggregating all matching candidates. Source-specific losses
and role qualification remain attached to their evidence; they are not extra
shared-definition dispositions. If a representable fact projects for
`thermal.setpoint.temperature`, an absent holiday/cooling source must not later
overwrite that shared field disposition as withheld. If none projects, the one
item disposition explains withholding and the distinct role losses. Preserve
existing deterministic envelopes and identical MCP/GraphQL selection,
availability, provenance and loss semantics. Legacy names/aliases and partial
last-known-good behavior remain compatibility obligations until a downstream
cutover explicitly resolves each loss. eeBUS output binding remains driver-owned.

## Synthetic acceptance cases (proposed, not executed runtime evidence)

All values and labels below are invented. They establish review expectations,
not native proof or qualification. “Eligible” always includes the owner mapping
and admission conditions above; present-day role projection remains withheld.

| Case | Expected selection, retained history and consumer loss |
| --- | --- |
| Manual heating, effective heating, manual cooling, override and holiday each equal 20 °C | Keep five distinct roles/selectors; no equality-based merge. A one-number legacy target cannot preserve them. Each unrepresentable role is withheld with its own loss reason. |
| RR=0x0022 absent, RR=0x0014 eligible at 20 °C | Legacy fallback target may be 20; manual is missing, effective alone is eligible under its own approved key. Record loss of manual-target equivalence. |
| Override target 21, expiry known elapsed | Retain override history and expiry evidence; no current override selection and no synthetic manual/effective replacement. A stored override value does not imply active override. |
| Holiday/override value 20, unit unknown | Retain raw/decoded evidence; withhold canonical Celsius quantity despite legacy C-suffixed names. |
| Bounds minimum 25, maximum 15, or non-overlapping source/pack bounds | Withhold with invalid-bound reason, retain prior valid history; no widening or clamping. |
| Service A becomes service B; every other axis/value stays fixed | Treat as independent binding change. A's retained evidence cannot qualify B; no service-identity omission from admission comparison. |
| Missing read; malformed/NaN read; stale value; unqualified source | Four distinct reasons, each preserving unaffected roles and old non-current history. None is a zero or fallback authorization. |
| Eligible effective 0 °C; schedule flag false | Accept zero if qualified bounds allow it; preserve typed false as context, not missing and not a temperature. Manual policy may reject zero independently. |
| Same display zone, replacement source/epoch/generation | Fence old admission and retain old provenance; new source requires qualification even at the same value. |
| Two candidates disagree, or agree numerically but lack equivalence evidence | Withhold ambiguous selection; retain both candidates. Do not choose newest receipt or equate sources solely by value. |
| One approved field projects; cooling/holiday facts absent | Exactly one requested field disposition stays projected; list missing source losses separately. |

Source-specific equivalence requires matching native meaning, selector scope,
unit/codec, asset and zone service, semantic revision and lifecycle treatment,
not only equal Celsius values. RR=0x0022 to a qualified manual-only key can be
conditionally lossless for that read. RR=0x0014 to that key is a role loss;
RR=0x0014 to its own approved effective key can preserve a read; its write is
the separate operation of the write route section, not the `RR=0x0022`
`set_temperature` operation. Quick-veto/holiday
flattening loses interval/activation meaning; cooling-to-heating flattening
loses thermal role. Those losses block equivalence, not native evidence retention.

## Write route of the zone temperature operation

`thermal.operation.set_temperature` on a zone resource writes `RR=0x0022` (heating manual) of group `0x03`, `PB=0xB5 SB=0x24 OP=0x02`, at the instance that is the zone's native position under the controller.

The argument is kelvin. The native value is f32 little-endian degrees Celsius, equal to kelvin minus 273.15.

The admitted range is the MIN and MAX the device reports for that register in its B524 description record where that query exists and the device answers it. The range the B524 register-map page documents for that row applies only where no query exists for the register. Where the query exists but the device returns no reply or no result, the limits stay unknown and the documented range is not substituted. No range comes from anywhere else. A value outside the published range is refused and nothing is sent on the bus. Unknown limits do not remove the operation and refuse no value for its range: the write is allowed.

One write per operation. The route adds no retry of its own. eBUS link-layer behaviour is unchanged.

The regulator decides about the write: its reply and the readback are the result. Acknowledgement is the target's response to the initiator-to-target telegram (eBUS data link layer V1.3.1). Readback is one read of `RR=0x0022` in the same lifecycle generation after the response, published as the zone's `thermal.setpoint.temperature_setpoint`. It confirms or contradicts the expected effect.

`thermal.capability.set_temperature` is published on the service of every zone for which the controller rule declares `RR=0x0022`. The B524 access flag of a reply and the description record do not add or remove the capability: both are information, and bit 1 of the attribute byte has only a [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06). A zone without a declared `RR=0x0022` has no such setting to write, so it has no `set_temperature` capability and its service states that it has none. The write goes to the owner of the setting, the heating-manual selector. The effect key is the zone resource.

`RR=0x0014` (heating computed effective) is a separate value with its own write operation: the write of `RR=0x0014` that the existing zone write path in `development/ha-integration.md` performs keeps an operation in the driver. The regulator decides about that write too.

This section is the contract of the write route of `thermal.operation.set_temperature`.

## Acceptance boundary

Manual source/claim, transition, loss, synthetic-case and link-path review is
the contract gate. Readability is not semantic validation, runtime proof or
hardware acceptance. Downstream work must resolve owner representation choices,
qualify family-specific native semantics and units, and demonstrate compatibility
and MCP/GraphQL parity before replacing legacy projections. A write goes to the
regulator, whose reply and the readback are the result. The attribute byte and
the description record are information and forbid no write. `RR=0x0022` is
written by the route above and `RR=0x0014` by its separate operation. The
`RR=0x0022` route alone carries `set_temperature`.
Independent review, committed-head gates and hardware acceptance remain separate.

The emitted `target_temp_c` is provisional and non-compliant with the value grammar: which manual or effective heating or cooling role does the selected value represent?
