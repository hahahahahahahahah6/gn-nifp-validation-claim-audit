# Guinea NIFp claim audit

This tool compares selected documentation statements about Guinea's permanent tax identifier with static Python call evidence. It does not execute the inspected project or establish ownership of an identifier. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m gn_nifp_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.gn.nifp` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate nifp number
no nifp validation
documented-gn-nifp-validation-claim-false
documented-no-gn-nifp-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, NIFp means Numero d'Identification Fiscale Permanent. It has nine digits: eight pseudorandom digits followed by a Luhn check digit, usually grouped in threes with hyphens. Checks run in order: length, digit format, then checksum. Compaction removes spaces and hyphens and strips the ends; dots and slashes remain. Formatting groups characters with hyphens without judging validity. The module exposes `validate`, `is_valid`, `compact`, `clean` and `format`, but neither `calc_check_digit` nor a public `checksum`. Although `InvalidComponent` is exported, the validator does not raise it. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
