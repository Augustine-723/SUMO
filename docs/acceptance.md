# Acceptance gates

P0 migration complete. P1–P6 candidate implementation / validation pending. P7 six-model training and P8 140-case independent tests not executed or verified at time of implementation. P9 report generator exists; final report requires real data. Do not mark accepted without pilot_passed.json and acceptance.json, model checkpoints, test.csv and REPORT.md. Existing safety regression fixtures have not yet been migrated or replayed. CI default runs pilot only; full workflow requires explicit dispatch or local formal command.

Compact default: 300 training episodes, 120 validation simulations, 140 independent tests; old protocol retained separately. Do not mix checkpoints or outputs across budgets. New runner has not been executed in this update.
