# Interrupted brake release before departure

**Supplement to the [Baghdad station trials](STATION-BENCH.md) · 29 December 2026**

A brake may start to release, apply again and then release a second time. If the timer keeps the first timestamp, a report can show plenty of time between release and first motion even when the two events occurred almost together. Review the last uninterrupted release and retain the earlier interruption as a fault to investigate.

## Review the trace

Use the [station handover procedure](README.md#review-a-recorded-brake-handover) and its evidence requirements. Match the station visit, train and direction. Align the independent speed, holding force, parking indication and effort channels on one clock. Keep the original samples, including those before the last release.

| Simulated trace | What the report must show |
|---|---|
| Holding force returns or the parking indication changes before motion, followed by a second release | Time departure from the second release. Keep the interruption visible and hold the run for review. |
| Brake release remains interrupted through attempted departure | Report the missing release and observed fault. Do not substitute an earlier successful sample. |
| The sampling interval leaves the order of release and motion uncertain | Record the uncertainty. Retain the hold until the timing can be resolved. |
| The brake applies after a normal departure | Preserve the first departure time. Assess subsequent braking separately. |

The [trace reader](bench_trace.py) and [regression tests](test_bench_trace.py) exercise these cases with simulated signals. They cannot authorise movement. The test lead and independent assessor still need an approved method, calibrated equipment, safe isolation and an authenticated record for the actual installation.

The Airport dossier, prototype and enquiry archives retain the original station procedure issued with their drawings. Use this supplement with the current reader. The [standards register](../../../../docs/certification/README.md) records the review responsibilities.
