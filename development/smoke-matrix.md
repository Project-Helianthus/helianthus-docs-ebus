# AdapterMux v2 Smoke Matrix Runner

The [matrix runner in `helianthus-ebusgo`](https://github.com/Project-Helianthus/helianthus-ebusgo/tree/main/cmd/matrix-runner)
plans and runs the `adaptermux-v2` transport conformance matrix on a host
system. It supports the `local` and `ha-addon` targets. The add-on target uses
services started by the add-on supervisor.

## Matrix coverage

Inventory version 4 contains **173 cells**. The grid crosses seven southbound
transport rows (`ENS`, `ENH`, `UDP`, `TCP`, `UARTENS`, `UARTENH`, `UARTRAW`)
with 24 invariants per row (`AD01`–`AD10`, `AD12`, `PX01`–`PX12`, `CX01`).
Grid IDs use `<TRANSPORT>-<INVARIANT>`. Five compatibility cells sit outside
the grid.

| Category | Cells | Count | Outcome and reason |
| --- | --- | ---: | --- |
| Executable grid | ENS and ENH × AD01–AD10, AD12, PX01–PX04, PX09–PX12, CX01 | 40 | Commands run in execute mode |
| Executable compatibility | `ENS-DS01`, `ENH-DS01`, `UDP-DS01`, `TCP-DS01`, `EBUSD-ES01` | 5 | Commands run in execute mode |
| BI-02 | All UART grid cells | 72 | `blocked-infra`, `uart_direct_hardware_absent` |
| PL-01 | All UDP and TCP grid cells | 48 | `planned`, `mux_southbound_plain_not_implemented` |
| PL-04 | ENS and ENH × PX05–PX08 | 8 | `planned`, `fifo_order_superseded_by_address_priority` |

The runner can execute **45 cells**. It records the other **128 cells**
without running commands. Category precedence is BI-02, PL-01, then PL-04.
No cell uses the defined re-specification category `RS`. The fixed
expected-failure inventory contains only `XF-01` for `TCP-CX01`, a grid cell
reserved under PL-01. The four `DS01` cells exercise direct adapter access.
`EBUSD-ES01` exercises the ebusd-tcp composition on the ENH setup.

### Local responder and client workloads

On both ENS and ENH southbound rows, PX09–PX11 open a separate mux target session
at an unused responder-only address chosen with `--local-target-addr`.

- `PX09` verifies that the local target receives the echoed identification
  request and that the contender receives the synthetic reply.
- `PX10` verifies the reply within the responder window and records client
  elapsed time from the final request symbol to ACK.
- `PX11` delays the answer until the request has ended. The target reports a
  late error, the contender sees SYN without a reply, and the late responder
  counter rises.

The runner also executes `AD05` (listen-only broadcast receipt in ebusd),
`AD08` (per-session echo isolation for two synthetic ENH clients), and `AD12`
(escape-pair echo and response CRC checks for guarded register reads) on both
rows. These are runner workloads and pass criteria. Hardware results come from
the verdicts of a specific setup and session.

## Plan and run

From a `helianthus-ebusgo` checkout, create an offline plan:

```sh
go run ./cmd/matrix-runner --output-dir results-plan
```

For host execution, use the [runner flags and setup instructions](https://github.com/Project-Helianthus/helianthus-ebusgo/tree/main/cmd/matrix-runner).
Run one invocation per hardware setup with a shared session, candidate, target
and output directory. With `--execute`, the runner uses the supplied lifecycle
commands and smoke command. Cells with an adapter-side action require
confirmation at the setup. The runner writes each case's `configs/`,
`logs/runner.log` and `verdict.json`, plus the aggregate `index.json` in the
output directory. Client workloads also record their result in
`logs/client.json`.

The [ebusgo transport check](https://github.com/Project-Helianthus/helianthus-ebusgo/blob/main/scripts/transport_gate.sh)
reports matrix evidence from the session index. It runs in report-only mode.

## Observe-First Proof Note

This historical note records the consolidated candidate session's last
`T01..T88` run and the bounded observe-first proof used by `P03` on the
passive suite.

Canonical `P03` bounded proof contract:

- topology: gateway `ENS` → proxy `ENS` → adapter (`proxy-single-client`)
- passive mode: `required`
- proof mode captures the usual `start_*` observability snapshots first
- the canary `start` phase is deferred until the runtime is both smoke-healthy
  and `status.startup.phase == LIVE_READY`
- only the `start` phase may seed `canary_baseline.json`
- later `sample_####` and `end` phases are fail-closed if the seeded baseline is
  missing
- the canonical P03 canary manifest is topology-specific to the proxy-backed
  ENS path and uses a stable mixed B524/B509 set

Canonical proof artifacts for a successful bounded `P03` run:

- `index.json`
- `P03/verdict.json`
- `P03/logs/runner.log`
- `matrix-runner.stdout.log`
- `P03/logs/proof_artifacts/canary_manifest_validation.json`
- `P03/logs/proof_artifacts/canary_baseline.json`
- `P03/logs/proof_artifacts/canary_phase_start.json`
- `P03/logs/proof_artifacts/canary_phase_sample_0001.json`
- `P03/logs/proof_artifacts/canary_phase_end.json`
- `P03/logs/proof_artifacts/canary_summary.json`
- `P03/logs/proof_artifacts/canary_verdict.json`

These artifacts are evidence for the bounded
`proxy-single-client / passive_mode=required / ens / no-ebusd` family only.
They do not imply a universal default flip; the canonical non-promotion
decision for unproven or deployment-ambiguous families lives in
[`Project-Helianthus/helianthus-ebusgateway#439`](https://github.com/Project-Helianthus/helianthus-ebusgateway/issues/439).

Current factual references:

- passive-capability signals and troubleshooting:
  [`../architecture/observability.md`](../architecture/observability.md)
- bounded proof gate and rollout decision:
  [`Project-Helianthus/helianthus-ebusgateway#400`](https://github.com/Project-Helianthus/helianthus-ebusgateway/issues/400),
  [`Project-Helianthus/helianthus-ebusgateway#439`](https://github.com/Project-Helianthus/helianthus-ebusgateway/issues/439)
- canonical bounded proof artifact (outside this docs repo; from a
  `Project-Helianthus/helianthus-ebusgateway` checkout):
  `helianthus-ebusgateway/results-matrix-ha/20260315T070147Z-gw15-proof-p03-canonical-rerun/index.json`
- bounded passive follow-up artifact (outside this docs repo; from the same
  `helianthus-ebusgateway` checkout):
  `helianthus-ebusgateway/results-matrix-ha/20260315T073335Z-passive-suite-followup-gate/index.json`
- transport caveats that decide passive-capable vs unavailable topologies:
  [`../deployment/full-stack.md#passive-observe-first-transport-contract`](../deployment/full-stack.md#passive-observe-first-transport-contract)
- canonical end-to-end smoke order for the matrix `--smoke-command`:
  [`end-to-end-smoke.md`](./end-to-end-smoke.md)
- runtime adversarial scenarios that remain outside the transport gate:
  [`../architecture/adversarial-matrix.md`](https://github.com/Project-Helianthus/helianthus-docs/blob/main/architecture/adversarial-matrix.md)

## Proxy-Semantics Adjunct Gate (`PX01..PX12`)

This section is historical. The adapter proxy repository is archived, and its
`PX01..PX12` case set and runner are no longer a required merge gate. The
[`adaptermux-v2` matrix](https://github.com/Project-Helianthus/helianthus-ebusgo/tree/main/cmd/matrix-runner)
retains these IDs in its transport grid, with the executable and reserved
cells listed under [Matrix coverage](#matrix-coverage). The list below, the
policy and the artifact shape describe the last proxy-backed run of the
consolidated candidate session.

For proxy transport/protocol merges, that run evaluated an adjunct proof subset
in addition to `T01..T88`:

- `PX01`: stale `STARTED` absorb with matching result inside absorb window
- `PX02`: stale `STARTED` absorb expiry with bounded fail path
- `PX03`: `SYN` while waiting for command `ACK` reopens arbitration immediately
- `PX04`: `SYN` while waiting for target response reopens arbitration immediately
- `PX05`: same-boundary competition is resolved by FIFO registration order, not initiator priority
- `PX06`: queued higher initiator keeps its FIFO turn when a lower initiator arrives before the next round closes
- `PX07`: requeue-after-timeout receives a new FIFO position and cannot steal priority from an older contender
- `PX08`: equal-initiator FIFO ordering is preserved
- `PX09`: local target sees request only from echoed `RECEIVED`, never `SEND`
- `PX10`: local emulated target response inside responder window remains coherent
- `PX11`: late local target response is rejected and counted
- `PX12`: non-owner and non-responder send is rejected during active transaction

### Gate policy with `PX` adjunct

- `T01..T88` verdict was the primary merge gate for transport/protocol work in that run.
- `PX01..PX12` was a required adjunct for proxy wire-semantics scope in that run.
- Merge required no unexpected `fail` and no unexpected `xpass` across both
  gate sets.
- `xfail` stayed bound to a documented expected-failure inventory with case
  IDs and reasons.

### Expected artifact shape for proxy-semantics proof runs

The last proxy-backed run included an attached artifact bundle shaped as:

```text
results/
  index.json
  proxy-semantics/
    index.json
    PX01/
      verdict.json
      logs/runner.log
    PX02/
      verdict.json
      logs/runner.log
    ...
    PX12/
      verdict.json
      logs/runner.log
```

`proxy-semantics/index.json` summarized the `PX01..PX12` outcomes and expected
failure annotations used for that run.

### Deferred ESERA passive validation note

Hardware-backed ESERA passive validation remains a deferred follow-up:

- `FOLLOWUP-01` docs lane: [Project-Helianthus/helianthus-docs-ebus#241](https://github.com/Project-Helianthus/helianthus-docs-ebus/issues/241)

## Privacy and secrets

No adapter IPs or credentials are stored in repo artifacts by default. Config files reference environment placeholders (`MATRIX_*`), and command strings must be provided at runtime via local operator context.
