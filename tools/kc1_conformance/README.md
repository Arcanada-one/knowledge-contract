# KC-1 conformance pack

Offline checks for the KC-1 co-delivered decision table and WorkMem provenance rules, run by CI.

- `catch_evaluator.py` with `catch_counterfactual_pairs.json`: 24 CATCH counterfactual pairs.
- `workmem_provenance_checker.py` with `workmem_adverse_cases.json`: 30 adverse WorkMem cases.
- `test_kc1_conformance_hardening.py`: the C399 hardening cases (an explicit role beats an earlier wildcard; a wildcard still applies alone; an invalid provenance kind abstains) and a zero-regression run of both suites.

Source: KC-Brain packages c665, c666 and c670 in `Arcanada-one/collective-mailbox` at `f9917e80b138fa612dec2bc7dcb6c8a765bcdefa`. The only changes are the licence header and the test's folder paths.

Run: `python3 -I -B tools/kc1_conformance/test_kc1_conformance_hardening.py`
