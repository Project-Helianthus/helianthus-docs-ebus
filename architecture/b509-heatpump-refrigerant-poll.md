# B509 heat pump refrigerant poll

Status: implemented. The eBUS driver schedules a read-only poll for identified
heat pumps and heat-pump interface units. The
[heat-pump register map](../protocols/vaillant/ebus-vaillant-b509-heatpump-register-map.md)
defines the wire selectors, codecs, units and evidence grades.

## Selectors and cadence

| Identified class | Scheduled B509 request bodies |
| --- | --- |
| `heat_pump` | `0D 8D 00`, `0D 8E 00`, `0D 14 00`, `0D 15 00`, `0D A8 00`, `0D B4 00` |
| `heat_pump_interface_unit` | `54 02 00 0D 0A`, `54 02 00 6A 09`, `54 02 00 98 08`, `54 02 00 A2 08`, `54 02 00 A7 0E`, `54 02 00 C2 0B`, `54 02 00 C3 0B` |

The acquisition scheduler makes the task eligible at startup and again at
60-second intervals measured from the start of polling. Each eligible
device gets at most one scheduled read per selector in a cycle. The
register sweep leaves these selectors to this task. The driver requires
a current source admission and identified routing target for reads.
The task sends the B509 `0D` and `54` read forms. Clients read retained
observations through the [driver namespace](../api/ebus-driver-namespace.md).
Reading the API or scraping metrics does not trigger a poll.

## Retention and shared graph publication

The driver keeps the logical response with its decoded value, subject to
current identity and source checks. A failed refresh marks that selector's
retained value stale and leaves the other readings independent. One cycle
is the shared-graph freshness window for a successful read.

The interface unit's high-side gauge pressure, evaporating temperature and
compressor speed have active shared-graph feeds. The direct pressure pair
stays native because its reference is unknown. The declared condensing
temperature element stays held because the selector's meaning is unresolved,
and its selector is outside the scheduled set. See the
[SemReg publication table](b524-semantic-mapping.md#semreg-publication) for
subjects, grades and SI conversion.
