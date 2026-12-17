# NFR Validation Matrix - TaxLens AI

Target vs. actual, from the benchmark and coverage evidence of the make check run on 2026-12-15.

| NFR target | Source | Target | Actual | Verdict |
|---|---|---|---|---|
| Ingestion latency | team.md Testing Posture | < 15 s | integration path asserted in tests_u2; sample PDFs absent so no live figure | Partially validated |
| Tax calculation latency | team.md Testing Posture | < 100 ms p95 | benchmark assertion passed | Met |
| Slab/diff read latency | U2 NFR1.2 | < 50 ms p95 | benchmark assertion passed | Met |
| Chat budget | Contract 1 | 60 s total incl. retry | timeout test passed | Met |
| UI slider-to-KPI | U3 NFR1.2 | < 100 ms after reply | Vitest interaction assertion passed | Met |
| Coverage floor | team.md Testing Posture | >= 80% line + branch | 92.63 / 90.84 / 96.66-92.23 | Met |
| Accessibility (automated) | NFR4 | 0 serious/critical axe violations | 0 in jsdom | Met (jsdom) |
| Real-browser behaviour | NFR4 | verified in a browser engine | not run | Unverified |
| Golden eval | team.md Testing Posture | 15/15 | no dataset yet | Unverified |

## Notes

- "Met" rows are asserted by executable tests, not spot-checked.
- Unverified rows are recorded, not silently dropped: they need a real browser and the sample documents respectively.
