# Vaillant B524 Structural Decision Catalog

<!-- legacy-role-mapping:begin -->
> Legacy role mapping (for cross-referencing older materials): `master` → `initiator`, `slave` → `target`. Helianthus documentation uses `initiator`/`target`.
<!-- legacy-role-mapping:end -->

This page documents the **implemented structural decisions** of the eBUS driver for B524-backed semantic discovery. The implementation is in helianthus-ebusreg [`driver/vaillant/owner/`](https://github.com/Project-Helianthus/helianthus-ebusreg/tree/main/driver/vaillant/owner); the code anchors below name functions there and in the sibling `driver/vaillant/output/` package. The gateway serves the result. Where a rule below says `gateway`, it is the policy of that driver code; the scope token `GATEWAY_POLICY` keeps its name.

Each entry records:

- the source of evidence;
- any supporting regulator-document statement used to constrain or explain the rule;
- the scope in which the rule is considered valid;
- how the gateway evaluates that evidence;
- what public semantic effect the decision has;
- whether the rule is `PROVEN`, `HEURISTIC`, `COMPOSITE`, or `UNKNOWN`.

This document is authoritative for Phase 1 structural discovery and complements, rather than replaces, the raw register map:

- raw register catalog: [`ebus-vaillant-b524-register-map.md`](../protocols/vaillant/ebus-vaillant-b524-register-map.md)
- architecture flow: [`../architecture/semantic-structure-discovery.md`](../architecture/semantic-structure-discovery.md)
- current vs deferred functional-module architecture: [`../architecture/functional-modules.md`](../architecture/functional-modules.md)
- relation and identity candidates for the common model: [`fixtures/structural-relation-candidates-v1.json`](./fixtures/structural-relation-candidates-v1.json)

## Evidence Status Meanings

| Status | Meaning |
| --- | --- |
| `PROVEN` | Backed directly by current registers, or by an explicitly implemented gateway mechanism whose chain of structural inputs is documented in this catalog and terminates at direct register evidence |
| `HEURISTIC` | Implemented rule is not directly proven by registers; gateway currently uses a convenience or naming rule |
| `COMPOSITE` | Aggregates evidence from constituent decisions; no independent register or mechanism evidence of its own |
| `UNKNOWN` | Gateway intentionally avoids inventing a stronger claim |

## Scope of Validity Meanings

| Scope | Meaning |
| --- | --- |
| `PROTOCOL` | Intended as protocol-level behavior, not tied to one regulator family or one lab topology |
| `PROFILE` | Constrained by regulator-family documentation or family-specific behavior; not protocol-wide by default |
| `LAB` | Confirmed on the current live lab tuple/topology only |
| `GATEWAY_POLICY` | Local gateway policy or publication rule, even when motivated by protocol/profile evidence |

## Regulator-Document Constraint Strength Meanings

| Strength | Meaning |
| --- | --- |
| `DESCRIPTIVE` | Background or terminology only; does not materially constrain the semantic rule |
| `CORROBORATING` | Supports a relationship already visible in registers or code, but does not define it by itself |
| `CONSTRAINING` | Narrows the plausible interpretation space for a profile/configuration |
| `NON_AUTHORITATIVE` | Useful context, but must not be treated as hard proof for the semantic rule |

## B524-SD-01 — B524 Semantic Root Availability

| Field | Value |
| --- | --- |
| Semantic effect | Enables or disables B524-backed structure discovery for zones, circuits, radio devices, FM5, solar, and cylinders |
| Source registers | No single register. This is a capability-discovery rule over B524 request/response behavior on candidate target addresses. |
| Reference | [`ebus-vaillant-B524-register-map.md`](../protocols/vaillant/ebus-vaillant-b524-register-map.md), [`../architecture/b524-semantic-root-discovery.md`](../architecture/b524-semantic-root-discovery.md) |
| Source document title | None. Product identity and regulator branding are not required to prove B524 semantic-root availability. |
| Source section | None |
| Supporting statement | None. Identity enrichment and branding classification are separate from the structural precondition that a target endpoint responds coherently as a B524 semantic root. |
| Constraint strength | None |
| Scope of validity | `PROTOCOL` for the capability gate; `GATEWAY_POLICY` for candidate ordering and multi-root selection policy |
| Evaluation rule | B524-backed structure discovery is allowed once at least one candidate target address responds coherently to B524 discovery probes. Scan may start at `0x15` for convenience, but it must not be limited to `0x15` and must not require known product identity. |
| Fallback / unknown behavior | If no candidate target proves B524 capability, B524-backed families remain unavailable. Unknown identity does not block discovery once capability is proven. |
| Published effect | `zones`, `circuits`, `radioDevices`, `fm5_semantic_mode`, `solar`, and `cylinders` are eligible for structural evaluation once a B524 semantic root is available. |
| Evidence status | `PROVEN` for the capability gate; candidate ordering remains `GATEWAY_POLICY` |


## B524-SD-02 — Zone Instance Discovery

| Field | Value |
| --- | --- |
| Semantic effect | Determines which zone instances exist and are eligible for publication |
| Source registers | `GG=0x03 RR=0x001C` (`zone_index`) |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x03--zones-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance) |
| Source document title | `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica`; `Vaillant VRC 700/6 -- Operating Instructions` |
| Source section | `Distribucion de zonas y circuitos de calefaccion`; `3.3 Zones` |
| Supporting statement | In the section `Distribucion de zonas y circuitos de calefaccion`, the multiMATIC training states "Con un VR 71: Hasta 3 zonas" and "Con un VR 71 + VR 70 (hasta 3): Hasta 9 circuitos de calefaccion de mezcla y 9 zonas". In `3.3 Zones`, the VRC 700 operating instructions state "If more than one zone is available, the system control controls the available zones". These statements constrain plausible zone cardinality but do not replace the direct B524 presence probe. |
| Constraint strength | `CONSTRAINING` |
| Scope of validity | `PROTOCOL` for direct B524 probe path; `GATEWAY_POLICY` for `ebusd grab` fallback |
| Evaluation rule | `refreshDiscovery()` probes instances `0x00..0x0A`; any readable non-`0xFF` index marks the instance as present |
| Fallback / unknown behavior | If direct probes yield no present zones, gateway may hydrate zone presence from `ebusd grab`; that fallback is not a B524-native proof path |
| Published effect | Present instances enter the zone presence FSM and can become `zones[]` entries; absent instances are not published |
| Evidence status | `PROVEN` for direct B524 probes, `HEURISTIC` for `ebusd grab` fallback |
| Code anchors | `refreshDiscovery()`, `reconcileDiscoveryPresence()` |

## B524-SD-03 — Zone Publication Is Controlled by Zone Presence FSM

| Field | Value |
| --- | --- |
| Semantic effect | Prevents transient probe misses from adding/removing zone instances immediately |
| Source registers | Inherited structural input from SD-02, whose primary register is `GG=0x03 RR=0x001C` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x03--zones-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance), [`../architecture/zone-presence-fsm.md`](../architecture/zone-presence-fsm.md) |
| Source document title | `Vaillant VRC 700/6 -- Operating Instructions` |
| Source section | `3.3 Zones` |
| Supporting statement | In `3.3 Zones`, the operating instructions describe zones as installation-level structure that the control manages when available, but they do not document hit/miss hysteresis. The structural input for this FSM is the zone-presence evidence described in SD-02; the hysteresis behavior itself remains an explicit gateway mechanism rather than a regulator-documented rule. |
| Constraint strength | `DESCRIPTIVE` |
| Scope of validity | `GATEWAY_POLICY` |
| Evaluation rule | `markZonePresentLocked()` and `markZoneMissingLocked()` apply hit/miss hysteresis to the zone-presence evidence established by SD-02 before creating or deleting `p.zones[instance]` |
| Fallback / unknown behavior | Thresholds are runtime configuration, not protocol data |
| Published effect | `zones[]` reflects stable semantic presence, not one-shot probe results |
| Evidence status | `PROVEN` for the implemented FSM behavior |
| Code anchors | `applyZonePresenceProbes()`, `markZonePresentLocked()`, `markZoneMissingLocked()` |

## B524-SD-04 — Zone Name Resolution and Fallback

| Field | Value |
| --- | --- |
| Semantic effect | Determines `zones[].name` |
| Source registers | `GG=0x03 RR=0x0016` (`name`), `RR=0x0017` (`name_prefix`), `RR=0x0018` (`name_suffix`) |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x03--zones-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance) |
| Source document title | `Vaillant VRC 700/6 -- Operating Instructions`; `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica` |
| Source section | `5.2.15 Changing a zone name`; `Menu Ajustes basicos` |
| Supporting statement | In `5.2.15 Changing a zone name`, the VRC 700 operating instructions say "You can now modify the factory-set zone names as you wish". In `Menu Ajustes basicos`, the multiMATIC training lists "Introducir nombre de zona (por zona)". This supports the existence of user-configurable zone names, but the fallback label `Zone N` remains a local publication convenience. |
| Constraint strength | `CORROBORATING` |
| Scope of validity | `PROTOCOL` for register-backed names; `GATEWAY_POLICY` for the `Zone N` fallback |
| Evaluation rule | `refreshConfig()` prefers `RR=0x0016`; otherwise it composes `prefix + suffix`; `publishZones()` falls back to `Zone N` if the merged name is still blank |
| Fallback / unknown behavior | `Zone N` is a local publication fallback, not a protocol-provided name |
| Published effect | Every published zone has a stable display name even when no B524 name string is available |
| Evidence status | `PROVEN` for register reads, `HEURISTIC` for `Zone N` fallback |
| Code anchors | `refreshConfig()`, `composeZoneName()`, `publishZones()` |

## B524-SD-05 — Room Temperature Zone Mapping

| Field | Value |
| --- | --- |
| Semantic effect | Defines `zones[].config.roomTemperatureZoneMapping` and feeds later attachment decisions |
| Source registers | `GG=0x03 RR=0x0013` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x03--zones-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance), [`ebus-vaillant-B524-register-map.md#zmapping--zone-room-temperature-sensor-mapping`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#zmapping--zone-room-temperature-sensor-mapping) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document` |
| Source section | `4.2.1 VR 92 Remote Control Unit` |
| Supporting statement | In `4.2.1 VR 92 Remote Control Unit`, the VRC 720 training says "Each VR 92 is assigned to a specific zone". This corroborates the existence of explicit zone-to-room-sensor attachment semantics, but the authoritative proof path remains the B524 register `GG=0x03 RR=0x0013`. The remote-side `zone_assignment` on `GG=0x09/0x0A RR=0x0025` is documented as a corroboration opportunity, not as a formal validation gate. |
| Constraint strength | `CORROBORATING` |
| Scope of validity | `PROTOCOL` |
| Evaluation rule | `refreshState()` reads the raw value; `publishZones()` exposes the decoded integer via `decodeRoomTemperatureZoneMapping()` |
| Fallback / unknown behavior | Missing or undecodable mapping values are published as absent rather than synthesized. When the mapping is known and direct zone room-state values are absent, the gateway may project room temperature/humidity from the already refreshed radio-device snapshot: `1 -> GG=0x09 regulator sensor`, `>=2 -> GG=0x0A thermostat instance mapping - 1`. Direct zone-state register values remain authoritative. |
| Published effect | Consumers receive explicit zone-to-room-sensor mapping data instead of guessing |
| Evidence status | `PROVEN` |
| Common-model candidate | `zone_room_unit_binding`, from a zone instance to a controller-mediated room-unit slot: `relation_candidate`, `Proven`, `PROTOCOL` for the zone end. The step from the raw value to one slot instance is gateway policy, so the room-unit end is a gateway-policy resolution. Row `SRC-SD05-zone-room-unit` of the [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json). |
| Code anchors | `refreshState()`, `decodeRoomTemperatureZoneMapping()`, `publishZones()` |

## B524-SD-06 — Zone-to-Circuit Index Derivation

| Field | Value |
| --- | --- |
| Semantic effect | Derives `zones[].config.associatedCircuit` from the raw zone mapping value when the current lab-backed conversion applies |
| Source registers | Primary source `GG=0x03 RR=0x0013` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x03--zones-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance) |
| Source document title | `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica`; `Vaillant sensoCOMFORT (VRC 720) -- Training Document` |
| Source section | `Zonas 1 a 9`; `Installer Level -- Zones 1 to 9` |
| Supporting statement | In `Zonas 1 a 9`, the multiMATIC training exposes `Asignacion de zona` for each zone. In `Installer Level -- Zones 1 to 9`, the VRC 720 training also exposes `Zone assignment`. These statements corroborate the existence of explicit zone-to-circuit assignment, but they do not prove the current `value - 1` zero-based circuit-index derivation formula. |
| Constraint strength | `CORROBORATING` |
| Scope of validity | `LAB` |
| Evaluation rule | `resolveAssociatedCircuitInstance()` reuses the same `GG=0x03 RR=0x0013` value documented in SD-05 and currently interprets values `1..0x20` as one-based circuit assignments, mapped to zero-based circuit instances via `value - 1`. |
| Fallback / unknown behavior | If the current derivation does not yield a usable circuit instance, control passes to SD-07. |
| Published effect | `associatedCircuit` becomes explicit without consumer-side re-derivation when the current lab-backed formula applies |
| Evidence status | `PROVEN` |
| Common-model candidate | `zone_to_circuit`, from a zone instance to a circuit instance: `relation_candidate`, `Hypothesis`, `PROFILE`, verification level `specification`. The relation is `thermal.relation.fluid_supply` from the thermal circuit to the zone, and its basis is the register the register map names as the assignment, `GG=0x03 RR=0x001C` (`zone_circuit_assignment`), a raw index without renumbering. `RR=0x0013` is also the SD-05 room-unit binding and is no basis; the offset formula above is a gateway reading of that register and is no basis either. Row `SRC-SD06-zone-to-circuit` of the [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json). |
| Code anchors | `refreshState()`, `resolveAssociatedCircuitInstance()`, `publishZones()` |

## B524-SD-07 — Zone-to-Circuit Fallback

| Field | Value |
| --- | --- |
| Semantic effect | Provides `zones[].config.associatedCircuit` when SD-06 does not yield a usable circuit instance |
| Source registers | No independent register. This decision consumes the outcome of SD-06. |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x03--zones-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance) |
| Source document title | `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica`; `Vaillant sensoCOMFORT (VRC 720) -- Training Document` |
| Source section | `Zonas 1 a 9`; `Installer Level -- Zones 1 to 9` |
| Supporting statement | The regulator documents corroborate explicit zone assignment, but they do not define a universal default when the gateway cannot confidently resolve a circuit instance from the raw mapping value. The fallback-to-zone-instance branch is therefore an explicit gateway policy. |
| Constraint strength | `NON_AUTHORITATIVE` |
| Scope of validity | `GATEWAY_POLICY` |
| Evaluation rule | For `nil`, `0`, `0xFF`, or out-of-range mapping values, `resolveAssociatedCircuitInstance()` falls back to the zone instance. |
| Fallback / unknown behavior | Falling back to the zone instance is a local convenience rule and may not reflect physical topology on every installation. |
| Published effect | `associatedCircuit` remains populated even when the current lab-backed derivation does not apply |
| Evidence status | `HEURISTIC` |
| Common-model candidate | `zone_to_circuit` fallback: `absent`. The same-number fallback is gateway policy, and equal instance numbers are never a relation basis, so it offers no candidate. Row `SRC-SD07-zone-to-circuit-fallback` of the [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json). |
| Code anchors | `resolveAssociatedCircuitInstance()`, `publishZones()` |

## B524-SD-08 — Circuit Instance Discovery

| Field | Value |
| --- | --- |
| Semantic effect | Determines which heating circuit instances exist and whether they are active or inactive |
| Source registers | `GG=0x02 RR=0x0002` (`circuit_type`), with `II=0x09` DHW pseudo-circuit corroboration from `RR=0x0008` (`current_circuit_flow_temperature`) or `RR=0x0020` (`calculated_flow_temperature`) |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x02--heating-circuits-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x02--heating-circuits-multi-instance), [`ebus-vaillant-B524-register-map.md#mctype--circuit-type`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#mctype--circuit-type) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document`; `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica` |
| Source section | `6.2.2 Settings in the Installation Wizard`; `Distribucion de zonas y circuitos de calefaccion` |
| Supporting statement | In `6.2.2 Settings in the Installation Wizard`, the VRC 720 training documents "Enter the number of heating circuits" as `0-3` with VR 71 and up to `0-9` with VR 71 plus VR 70 expansion. In `Distribucion de zonas y circuitos de calefaccion`, the multiMATIC training states "Hasta 9 circuitos de calefaccion de mezcla y 9 zonas". This constrains expected circuit cardinality, while the gateway still relies on direct `circuit_type` probes for actual publication. |
| Constraint strength | `CONSTRAINING` |
| Scope of validity | `PROTOCOL` |
| Evaluation rule | `refreshCircuits()` probes instances `0x00..0x0A`; readable `0x00FF` and `0xFFFF` are treated as inactive, and any non-zero/non-invalid value creates/keeps an active circuit snapshot. A readable ordinary-circuit `0x0000` is inactive unless a correlated active, visible zero supplies the family-qualified exception. `II=0x09` is promoted to active DHW (`mctype=3`) only when plausible live temperature evidence exists at `RR=0x0008` or `RR=0x0020`. |
| Fallback / unknown behavior | No synthetic circuit count is invented if type reads never succeed. Helianthus intentionally does **not** derive primary circuit inventory from functional-module topology or hydraulic-scheme inference, because B524 is treated as the authoritative aggregation surface for this structure. The inactive markers `0x00FF` and `0xFFFF` align with common invalid/uninitialized conventions. Ordinary `0x0000` circuit instances remain inactive without the active-visible-zero exception; the `II=0x09` exception is evidence-gated so empty inactive slots are not published. |
| Published effect | `circuits[]` contains active discovered instances, including the `II=0x09` DHW pseudo-circuit when live evidence exists |
| Evidence status | `PROVEN` |
| Code anchors | `refreshCircuits()`, `mergeCircuitSnapshotNonDestructive()`, `publishCircuits()` |

## B524-SD-09 — Circuit Ownership via `managing_device`

| Field | Value |
| --- | --- |
| Semantic effect | Defines `circuits[].managing_device` instead of using a global FM5 threshold |
| Source registers | `GG=0x00 RR=0x0036` (`hydraulic_scheme_code`), `GG=0x00 RR=0x002F` (`functional_module_configuration_code`) plus the evaluated `fm5_semantic_mode` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x00--systemregulator`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x00--systemregulator), [`ebus-vaillant-B524-register-map.md#ebusv1semanticcircuitsget`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#ebusv1semanticcircuitsget) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document` |
| Source section | `4.3.1 VR 71 Main Connection Center`; `5.2 System Requirements` |
| Supporting statement | In `4.3.1 VR 71 Main Connection Center`, the VRC 720 training says the VR 71 is the "main wiring center" that provides relay outputs for pumps and mixing valves. In `5.2 System Requirements`, the same document says VR 71 is required for systems with more than one heating circuit. This supports the architectural role of VR 71 as a circuit-managing function module, but it does not prove ownership for every controller tuple; unvalidated tuples therefore remain `UNKNOWN`. |
| Constraint strength | `CONSTRAINING` |
| Scope of validity | `LAB` for the currently validated live tuple; `PROFILE` for the documented VR71 role model; broader tuples remain `UNKNOWN` |
| Evaluation rule | `DeriveCircuitManagingDevice()` emits `FUNCTION_MODULE / VR_71 / 0x26` only when `systemScheme == 1`, `moduleConfigurationVR71 == 2`, and `fm5SemanticMode == INTERPRETED`; otherwise it emits `UNKNOWN` |
| Fallback / unknown behavior | Gateway intentionally does not guess another owner for unproven topologies. A documented profile such as `moduleConfigurationVR71 = 3` ("3x mixer circuit") still implies VR 71 circuit ownership in regulator documentation, but the current implementation emits `UNKNOWN` because ownership is presently coupled to `fm5_semantic_mode == INTERPRETED`. This is a known implementation gap, not an evidence-free topology. |
| Published effect | GraphQL/MCP/Portal expose explicit per-circuit ownership; HA can parent circuits without global threshold heuristics |
| Evidence status | `PROVEN` for the current live tuple, `UNKNOWN` for all other tuples |
| Common-model candidate | `circuit_managing_module`, from a circuit instance to a functional module: `configuration_only`, `Proven`, `LAB` and `PROFILE`, verification level `specification`. The relation is `relation.thermal_control` from the module's equipment resource to the thermal circuit, and its basis is the installer-configuration tuple (`GG=0x00 RR=0x0036` and `GG=0x00 RR=0x002F`). A tuple that does not assign the module to the circuit leaves the relation unknown, with no absence stated. The module end is reached through a slot class address, which only interprets the module end and is never the basis or an identity. Row `SRC-SD09-circuit-managing-module` of the [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json). |
| Code anchors | `refreshSystem()`, `DeriveCircuitManagingDevice()`, `publishCircuits()` |

## B524-SD-10 — Radio Device Inclusion and `slot_mode`

| Field | Value |
| --- | --- |
| Semantic effect | Determines which OP=0x06 device slots appear in the published device slot list and how they are classified |
| Source registers | `GG=0x01/0x02/0x09/0x0A/0x0C/0x0E/0x0F RR=0x0001` (`device_connected`), with identity reads `0x0002`, `0x0004`, `0x0023`, and telemetry `0x0019`, `0x0025`, `0x000F`, `0x0007` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x09--radio-sensors-vrc7xx-multi-instance-dual-opcode`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x09--radio-sensors-vrc7xx-multi-instance-dual-opcode), [`ebus-vaillant-B524-register-map.md#gg0x0a--radio-sensors-vr92-multi-instance-dual-opcode`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x0a--radio-sensors-vr92-multi-instance-dual-opcode), [`ebus-vaillant-B524-register-map.md#gg0x0c--remote-accessories-vr71fm5-multi-instance-remote-only`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x0c--remote-accessories-vr71fm5-multi-instance-remote-only) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document`; `Vaillant VRC 430f -- Operating and Installation Manual` |
| Source section | `4.2.1 VR 92 Remote Control Unit`; `Learn` screen note in expert-technician material |
| Supporting statement | In `4.2.1 VR 92 Remote Control Unit`, the VRC 720 training documents the VR 92 as a zone-assigned remote control with room temperature and humidity measurement. In the VRC 430f expert-technician material, the note for the `Learn` screen says it is used for training replacement components in the wireless network. This supports the existence of connected remote inventory, but not the gateway-specific heuristic that disconnected `0x0C` entries with identity evidence should be published as inventory. |
| Constraint strength | `CORROBORATING` for connected remote roles; `NON_AUTHORITATIVE` for disconnected inventory inference |
| Scope of validity | `PROTOCOL` for connected-slot publication; `GATEWAY_POLICY` for disconnected inventory inclusion |
| Evaluation rule | `refreshRadioDevices()` includes all connected OP=0x06 slots across `GG=0x01/0x02/0x09/0x0A/0x0C/0x0E/0x0F`; for `0x0C` (Functional Modules) it also includes disconnected entries when `hasRemoteIdentityEvidence()` succeeds; disconnected `0x0C` entries become `slot_mode = "inventory"` |
| Fallback / unknown behavior | `hasRemoteIdentityEvidence()` accepts non-empty firmware or non-zero/non-`0xFFFF` hardware as identity evidence, which is stronger than pure connection state but still heuristic as a “real device” proof. Group-to-device-type assignments used by consumers should be read through the B524 register map, where those mappings are explicitly qualified as current-lab correlations rather than standalone protocol specification. |
| Published effect | `radioDevices[]` contains both active remotes and inventory-evidenced FM5-related accessories. The parent of a controller-mediated device belongs to the common model, which takes the relay from the controller to each connected slot as a relation candidate; consumers read that parent from the common model and do not resolve it themselves |
| Evidence status | `PROVEN` for connected slots, `HEURISTIC` for inventory inclusion |
| Common-model candidate | `controller_relays_device_slot`, from the B524 semantic root to a device slot: `relation_candidate`, `Proven`, `PROTOCOL`, verification level `specification`, for a connected slot, which carries `relation.relays` with the presence selector `RR=0x0001` reading connected as its basis (row `SRC-SD10-connected-device-slot`); `absent`, with no relation published, for a disconnected slot kept as inventory, which is gateway policy (row `SRC-SD10-inventory-device-slot`). A slot and the same unit's direct bus entry share no anchor key source: the slot carries a slot number local to the controller, a class address, a firmware version and, in the room-unit groups, a raw hardware identifier, and the direct entry's identification reply carries no documented unit token. Both views therefore stay two, with the disposition `two_views_unresolved`, until a unit token or an operator declaration joins them; an equal address value is never an identity basis (rows `SRI-functional-module-slot`, `SRI-heat-source-slots`, `SRI-room-unit-slots` and `SRI-uncharacterized-slots` of the [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json)). |
| Code anchors | `refreshRadioDevices()`, `DiscoverDeviceSlots()`, `hasRemoteIdentityEvidence()`, `publishRadioDevices()` |

## B524-SD-11 — FM5 Semantic Mode

| Field | Value |
| --- | --- |
| Semantic effect | Determines whether FM5-backed families are absent, partially evidenced, or fully interpretable |
| Source registers | `GG=0x00 RR=0x002F` (`functional_module_configuration_code`), radio inventory/evidence from `GG=0x09/0x0A/0x0C`, plus solar/cylinder readability checks in `GG=0x04` and `GG=0x05` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x00--systemregulator`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x00--systemregulator), [`ebus-vaillant-B524-register-map.md#gg0x04--solar-circuit`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x04--solar-circuit), [`ebus-vaillant-B524-register-map.md#gg0x05--cylinders-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x05--cylinders-multi-instance) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document` |
| Source section | `4.3.1 VR 71 Main Connection Center`; `Installer Level -- Solar Circuit` |
| Supporting statement | In `4.3.1 VR 71 Main Connection Center`, the VRC 720 training gives explicit VR 71 configuration meanings: `1` and `2` are solar-related, `3` is "3x mixer circuit", and `6` is `allSTOR exclusive`. In `Installer Level -- Solar Circuit`, it also documents that the solar circuit is shown only for `VR 71 = 1, 2`. This materially strengthens the semantic interpretation of the FM5 tuple, but does not prove all possible controller/profile combinations beyond the documented configurations. |
| Constraint strength | `CONSTRAINING` |
| Scope of validity | `GATEWAY_POLICY` for the current decision tree; `PROFILE` for the documented VR71 configuration meanings; unvalidated controller tuples remain `UNKNOWN` |
| Evaluation rule | The provider returns one mode/reason/revision verdict, but structural mode and acquisition health are independent. Fresh coherent identity plus an interpretable configuration establishes `INTERPRETED`; fresh coherent identity plus a known unsupported configuration establishes `GPIO_ONLY`; fresh coherent absence establishes `ABSENT`. A transient acquisition failure does not produce a new structural classification, so the previous coherent `INTERPRETED` mode remains unchanged. |
| Coherence / linearization rule | Relevant device-registry identity mutations advance a monotonic observation generation. The provider's final registry-generation comparison and semantic verdict commit execute in one registry read critical section, so a registry writer linearizes either before both operations or after both operations. A generation mismatch records `INCOHERENT_ACQUISITION` against retained state and does not commit a structural verdict from a detached registry snapshot. |
| Fallback / unknown behavior | The provider emits `GPIO_ONLY` only from fresh coherent `CONFIGURATION_NOT_INTERPRETABLE` evidence. Failed controller, configuration, solar, or cylinder acquisition retains the previous coherent structural mode and values without refreshing them. Before the first coherent classification, incomplete evidence leaves the structural verdict unpublished rather than inventing `GPIO_ONLY` or `ABSENT`. The full closed reason and precedence contract is [`../api/eebus-operator-admin.md#fm5-behavioral-verdict`](https://github.com/Project-Helianthus/helianthus-docs-eebus/blob/main/api/eebus-operator-admin.md#fm5-behavioral-verdict). |
| Published effect | Controls `fm5_semantic_mode`, `fm5SemanticDegradedReason`, `fm5SemanticEvidenceRevision`, and gates publication of `solar`, `cylinders`, and FM5-backed circuit ownership. |
| Evidence status | `PROVEN` for the implemented decision tree, `UNKNOWN` for unvalidated controller tuples |
| Code anchors | `refreshFunctionModuleSemantic()`, provider-owned verdict derivation, `publishFunctionModuleSemantic()` |

## B524-SD-12 — Solar Family Publication Gate

| Field | Value |
| --- | --- |
| Semantic effect | Determines whether the `solar` family is published at all |
| Source registers | `GG=0x04 RR=0x0001`, `0x0002`, `0x0003`, `0x0007`, `0x0008`, `0x0009`, `0x000B`, gated by FM5 mode |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x04--solar-circuit`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x04--solar-circuit), [`ebus-vaillant-B524-register-map.md#ebusv1semanticsolarget`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#ebusv1semanticsolarget) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document`; `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica` |
| Source section | `Installer Level -- Solar Circuit`; `Circuito solar 1` |
| Supporting statement | In `Installer Level -- Solar Circuit`, the VRC 720 training says the `Solar circuit` screen is shown only for `VR 71 = 1, 2`. In `Circuito solar 1`, the multiMATIC training documents solar pump, collector, and solar tank parameters under VR 71-based systems. This strongly supports the family gate for solar-capable VR 71 configurations. |
| Constraint strength | `CONSTRAINING` |
| Scope of validity | `GATEWAY_POLICY` for the publication gate; `PROFILE` for the documented solar-capable VR71 configurations |
| Evaluation rule | A coherent `INTERPRETED` acquisition may create or update `solar`. A transient acquisition reason (`CONTROLLER_UNREACHABLE`, `CONFIGURATION_UNAVAILABLE`, `SOLAR_ACQUISITION_FAILED`, `CYLINDER_ACQUISITION_FAILED`, `EVIDENCE_STALE`, or `INCOHERENT_ACQUISITION`) retains the last coherent solar snapshot without updating it and leaves the previous coherent structural mode unchanged; the reason/revision marks the retained values non-current. Fresh coherent `ABSENT` or `GPIO_ONLY / CONFIGURATION_NOT_INTERPRETABLE` withdraws the family because the structural gate is no longer admissible. |
| Fallback / unknown behavior | No partial or synthetic solar snapshot is created from a failed acquisition. Transient failure may retain only an already coherent snapshot and must not present it as a new live acquisition. |
| Published effect | `solar` is newly published only from coherent interpretation, retained read-only across transient acquisition degradation, or absent after a structural withdrawal. |
| Evidence status | `PROVEN` |
| Code anchors | `readSolarSnapshot()`, `publishFunctionModuleSemantic()` |

## B524-SD-13 — Cylinder Family Gate

| Field | Value |
| --- | --- |
| Semantic effect | Determines whether `cylinders[]` may be published at all |
| Source registers | Cylinder family reads come from `GG=0x05`, but family publication is gated by `fm5_semantic_mode` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x05--cylinders-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x05--cylinders-multi-instance), [`ebus-vaillant-B524-register-map.md#ebusv1semanticcylindersget`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#ebusv1semanticcylindersget) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document`; `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica` |
| Source section | `Installer Level -- Solar Circuit`; `Deposito solar 1`; ACS/accumulator sections in multiMATIC training |
| Supporting statement | In `Installer Level -- Solar Circuit`, the VRC 720 training states `Solar accumulator 1 if VR 71 = 2, solar accumulator 1 and solar accumulator 2 if VR 71 = 1`. In `Deposito solar 1` and the ACS/accumulator sections, the multiMATIC training documents solar tank and accumulator parameters under VR 71-based solar configurations. This supports using the FM5/VR71 tuple as the family gate for cylinder-related solar storage semantics. |
| Constraint strength | `CONSTRAINING` |
| Scope of validity | `GATEWAY_POLICY` for the publication gate; `PROFILE` for the documented accumulator-capable VR71 configurations |
| Evaluation rule | A coherent `INTERPRETED` acquisition may create/update cylinder instances. A transient acquisition reason retains the last coherent instance set without updating it and leaves the previous coherent structural mode unchanged; the verdict marks retained values non-current. Fresh coherent `ABSENT` or `GPIO_ONLY / CONFIGURATION_NOT_INTERPRETABLE` withdraws the family because the structural gate is no longer admissible. |
| Fallback / unknown behavior | No synthetic “potential cylinders” family is exposed. Transient failure may retain only previously coherent instances and must not manufacture or zero an instance. |
| Published effect | `cylinders[]` is newly published only from coherent interpretation, retained read-only across transient acquisition degradation, or absent after a structural withdrawal. |
| Evidence status | `PROVEN` |
| Code anchors | `refreshFunctionModuleSemantic()`, `publishFunctionModuleSemantic()` |

## B524-SD-14 — Individual Cylinder Instance Publication

| Field | Value |
| --- | --- |
| Semantic effect | Determines whether a specific cylinder instance is real enough to appear in `cylinders[]` |
| Source registers | `GG=0x05 RR=0x0004` (`temperatureC`), with optional config from `RR=0x0001..0x0003` |
| Reference | [`ebus-vaillant-B524-register-map.md#gg0x05--cylinders-multi-instance`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x05--cylinders-multi-instance), [`ebus-vaillant-B524-register-map.md#ebusv1semanticcylindersget`](../protocols/vaillant/ebus-vaillant-b524-register-map.md#ebusv1semanticcylindersget) |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document` |
| Source section | `Installer Level -- Solar Circuit` |
| Supporting statement | In `Installer Level -- Solar Circuit`, the VRC 720 training constrains cardinality at configuration level (`solar accumulator 1` vs `1 and 2` depending on VR 71 config), but it does not document a "config-only cylinder" publication concept. The gateway's stronger rule that creating or updating a cylinder requires live `temperatureC` evidence remains the actual semantic proof path. |
| Constraint strength | `NON_AUTHORITATIVE` |
| Scope of validity | `GATEWAY_POLICY` |
| Evaluation rule | `HasLiveCylinderEvidence()` requires a decodable `temperatureC` to create or update an instance; config-only payloads do not create one. During an SD-13 transient acquisition reason, an already coherent instance may be retained unchanged without satisfying a new live-temperature read. |
| Fallback / unknown behavior | Gateway does not publish “config-only cylinders” as maybe-present. Retention is limited to an instance previously proven coherent and does not refresh its values. |
| Published effect | `Cylinder 2`-style ghost instances do not appear from config-only evidence; a real prior instance can remain non-current during explicit transient degradation and is withdrawn with its family under the SD-13 structural conditions. |
| Evidence status | `PROVEN` |
| Code anchors | `readCylinderSnapshots()`, `HasLiveCylinderEvidence()`, `publishFunctionModuleSemantic()` |

## B524-SD-15 — Structural Subordination Contract

| Field | Value |
| --- | --- |
| Semantic effect | Defines the structure-bearing public fields that the common model takes as relation and identity candidates for hierarchy and parenting |
| Source registers | Composite of SD-05, SD-06, SD-07, SD-09, SD-10, SD-11, SD-12, SD-13, and SD-14 |
| Reference | See the source decision entries above |
| Source document title | `Vaillant sensoCOMFORT (VRC 720) -- Training Document`; `Vaillant multiMATIC VRC 700/4f, VRC 700/5 - Control por compensacion climatica` |
| Source section | `4.2.1 VR 92 Remote Control Unit`; `4.3.1 VR 71 Main Connection Center`; `Installer Level -- Zones 1 to 9`; `Installer Level -- Solar Circuit`; `Distribucion de zonas y circuitos de calefaccion`; `Zonas 1 a 9`; `Circuito solar 1`; `Deposito solar 1` |
| Supporting statement | Across `4.2.1 VR 92 Remote Control Unit`, `4.3.1 VR 71 Main Connection Center`, `Installer Level -- Zones 1 to 9`, `Installer Level -- Solar Circuit`, and the multiMATIC sections `Distribucion de zonas y circuitos de calefaccion`, `Zonas 1 a 9`, `Circuito solar 1`, and `Deposito solar 1`, the regulator documents consistently present structure as explicit relationships: zones have room controls and circuit assignments, circuits have types and actuator state, VR 71 owns relay-backed functions, and solar/cylinder screens appear only for certain configurations. This matches the gateway design choice to publish explicit structural fields instead of hidden thresholds, but it does not widen the scope beyond the underlying decisions. This entry is exhaustive only for the currently published structure-bearing fields named below. |
| Constraint strength | `CORROBORATING` |
| Scope of validity | `GATEWAY_POLICY`; each constituent field inherits the narrower scope of its underlying decision |
| Evaluation rule | Gateway publishes structure-bearing fields instead of hidden thresholds: `roomTemperatureZoneMapping`, `associatedCircuit`, `radioDevices[]`, `fm5_semantic_mode`, `circuits[].managing_device`, and gated `solar`/`cylinders` (including per-instance cylinder evidence from SD-14) |
| Fallback / unknown behavior | Parent and child trees belong to the common model. Each structure-bearing field enters it as a relation candidate for a stated scope, as configuration, or with a stated reason that no candidate is offered; an attachment without such a row stays unknown there, never "none". Consumers read the trees from the common model and build none of their own |
| Published effect | GraphQL/MCP/Portal keep exposing the fields above unchanged; the parent-child hierarchy that consumers such as HA show comes from the common model, not from local thresholds or consumer-side trees |
| Evidence status | `COMPOSITE` |
| Common-model candidate | The zone and circuit instances exist only inside the controller's B524 namespace, with instance numbers local to it: `relation_candidate`, `Proven`, `PROTOCOL`, verification level `specification` (rows `SRC-SD15-controller-zone` and `SRC-SD15-controller-circuit`): each states `thermal.relation.system_member` from the thermal system and `relation.thermal_control` from the controller to the thermal system, with the controller's B524 namespace as the basis. The solar circuit and the cylinders follow the installer's module configuration code, and no register attaches them to a module unit: `configuration_only`, `PROFILE` (rows `SRC-SD15-module-solar-circuit` and `SRC-SD15-module-cylinder`). The solar row publishes no relation, so the module and the solar circuit stay separate. The cylinder row keeps the configured cylinder slot and the system membership that a separate statement supports, and publishes no `thermal.relation.fluid_supply`: the module class address with the presence and cardinality of `GG=0x00 RR=0x002F` assigns no generator to a cylinder. The constituent attachments keep the rows of their own entries. See the [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json). |
| Code anchors | `publishZones()`, `publishCircuits()`, `publishRadioDevices()`, `publishFunctionModuleSemantic()` |

## Relation and Identity Candidates for the Common Model

The [relation-candidate fixture](./fixtures/structural-relation-candidates-v1.json)
answers, as the native owner, the questions the common model asks of each
attachment above and of the functional-module page. Each row names the two
endpoint kinds in native terms, the native identity evidence of each end and
how each piece of it is classified, the evidence grade (`Proven`,
`Hypothesis` or `Unknown`), the validity scope, one disposition, and the
relation statements it carries. Each relation statement names the common
relation definition, the kinds of both ends, the basis class (`gate_rule` only
where a named protocol gate establishes the relation), the native selectors of
the basis and a verification level, `specification` or `tested_on_hardware`
where a page records such a result. The level is recorded and never conditions
the statement:

| Disposition | Meaning |
| --- | --- |
| `relation_candidate` | The attachment is observable natively for the stated scope. |
| `configuration_only` | The attachment follows an installer configuration code that the controller reports; no register states the attachment itself. |
| `absent` | No candidate is offered, for the stated reason. This is not a statement that the relation does not exist; the relation stays unknown. |
| `unresolved` | Native statements disagree; the row names them and the review that settles them. |

Evidence classification follows one rule: a slot or instance number is a
native position local to the controller; a class address, a configuration
code and the identification reply of a direct bus entry select an
interpretation; a bus address is never an identity; firmware versions and
raw hardware identifiers are attributes. No native unit token is documented
for any controller-mediated slot, so a slot and the same unit's direct bus
entry remain two views with the disposition `two_views_unresolved`.

The rows place no quantity on any endpoint. Relation identifiers are SemReg
structure; a row names one and defines none. `python3 scripts/validate_structural_relation_candidates.py`
checks the row shape, the closed vocabularies, the coverage of SD-05, SD-06,
SD-07, SD-09, SD-10, SD-15 and the functional-module page, and that each row
is cited in its entry.

## Explicit Out of Scope

These are intentionally **not** structural decisions for Phase 1:

- zone operating mode / preset / HVAC action
- DHW mode derivation
- energy merge semantics
- direct-boiler B509 logic

If a future decision touches instance discovery, family gating, or parent/ownership fields, it should be added here instead of remaining implicit in code.
