# Source-Selection Public API Correspondence

Status: Normative for the SAS M4 cleanup cycle.

This page records the public naming cleanup from startup-admission terminology
to source-selection terminology. Normal Helianthus-owned paths use only the
active-probe-passed source admitted by the bus owner. Transport-specific
diagnostics may use a caller-supplied source only for one explicit request and
must not mutate active source authority.

## Historical Artifact And MCP JSON Correspondence

Historical names in this table are documentary correspondence only; they are never runtime fallback keys or accepted aliases.

| Old public name | New public name | Required consumer action |
| --- | --- | --- |
| `admission_path_selected` | `source_selection.mode` | Read the nested source-selection mode instead of the legacy flat field. |
| `join` mode | `source_selection` mode | Treat this as gateway automatic source selection plus validation, not an eBUS protocol membership operation. |
| `override` mode | `explicit_validate_only` mode | Treat exact configured source as validation-only; candidate search is bypassed but active validation remains mandatory. |
| `degraded_transport_blind` mode | `degraded_transport_blind` mode under `source_selection.mode` | Preserve the degraded classification; only the field path changes. |
| `degraded_no_events` mode | `degraded_no_events` mode under `source_selection.mode` | Preserve the degraded classification; only the field path changes. |
| `startup_admission_degraded_total` | `startup_source_selection_degraded_total` | Rename metrics dashboards and alert queries. |
| `startup_admission_state` | `startup_source_selection_state` | Rename metrics dashboards and alert queries. |
| `startup_admission_override_active` | `startup_source_selection_explicit_source_active` | Track exact-source validation mode instead of legacy override wording. |
| `startup_admission_warmup_events_seen` | `startup_source_selection_warmup_events_seen` | Track passive observation evidence collected before active validation. |
| `startup_admission_warmup_cycles_total` | `startup_source_selection_warmup_cycles_total` | Track source-selection cycles. |
| `startup_admission_override_bypass_total` | `startup_source_selection_explicit_validate_only_total` | Track exact-source validation cycles. |
| `startup_admission_override_conflict_detected` | `startup_source_selection_explicit_source_conflict_detected` | Track exact-source validation conflict. |
| `startup_admission_degraded_escalated` | `startup_source_selection_degraded_escalated` | Rename degraded escalation flag. |
| `startup_admission_degraded_since_ms` | `startup_source_selection_degraded_since_ms` | Rename degraded entry timestamp. |
| `startup_admission_consecutive_rejoin_failures` | `startup_source_selection_consecutive_failures` | Track failed reselection or validation cycles without protocol rejoin wording. |
| `startup_admission_degraded_cumulative_ms` | `startup_source_selection_degraded_cumulative_ms` | Rename degraded cumulative duration. |

## GraphQL Contract

GraphQL does not expose `source_selection.mode`. Gateway GraphQL consumers that
previously queried the removed `busAdmission` compatibility alias must query
`bus_summary.status.bus_admission.source_selection` instead and use the fields
defined in [`graphql.md`](https://github.com/Project-Helianthus/helianthus-docs/blob/main/api/graphql.md), especially `state`, `outcome`,
`selected_source`, `companion_target`, and `reason`.

## Consumer Rules

- MCP, GraphQL, Portal, semantic pollers, schedulers, and gateway-owned NM
  runtime must use the active source from the current admission. The gateway
  selects and admits that source on gateway-owned bus paths.
- GraphQL uses snake_case, including
  `bus_summary.status.bus_admission.source_selection`.
- The embedded Portal Explorer uses the bus owner's admitted source. The
  standalone VRC Explorer is a separate application with its own transport
  session.
- Transport-specific MCP diagnostics may accept an explicit source address for
  that request only. They must label the request as a diagnostic override and
  must not change the gateway's active source.
- External proxy clients are separate transport sessions. They may choose their
  own source address according to their own protocol handling and adapter-mux
  lease.

## Embedded Portal Explorer

### Current gateway-owned path

The gateway hosts the Explorer UI and API and supplies the bus and a live
source provider. In the existing `source` field, an omitted or zero value uses
the currently admitted source. An explicit nonzero source must match that
admission. Without a current admission, or when the requested source differs,
the read is unavailable. See the [Portal Explorer implementation](https://github.com/Project-Helianthus/helianthus-gateway/blob/main/portal/explorer.go).

The same check applies to B509 and B524 register reads, B524 group and instance
discovery, and identification reads. The Explorer rechecks the resolved source
before each bus send, including retries. If admission is withdrawn, or the
resolved address no longer matches, the next attempt reports source
unavailability and sends nothing. Group discovery, instance discovery, and
register scans stop on that error.

### 0.7 driver-owned contract

When the [gateway transport handoff](https://github.com/Project-Helianthus/helianthus-gateway/issues/1888)
and [driver read path](https://github.com/Project-Helianthus/helianthus-ebusreg/issues/750)
are in place, the gateway still hosts the Portal API and the Portal owns the
Explorer interaction. The active eBUS driver instance owns source selection,
admission, and transport, and performs the read. The Portal uses that
instance's current admitted source through the existing API, without an
independent source or a separate bus connection.

Feature configuration controls whether the Explorer is enabled. Read readiness
requires a running instance with a current admission. An explicit source must
match that admission. The bus owner binds each read to the current admission
and revalidates it before retrying. When the admission is withdrawn or replaced,
the affected read becomes unavailable, even if a replacement admission uses
the same address. See the
[driver admission lifetime](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/acquisition_admission.go).

## Removed Compatibility Surface

Source-selection admission/status surfaces accept the adopted spelling only.
Consumers use `bus_summary.status.bus_admission.source_selection`; aliases are absent.
