# Windows offline CI

[ESP32-WIDS CI](ci.yml) runs on pushes to `main` and pull requests targeting `main`. Manual dispatch is available once the workflow is on the default branch. A feature branch push alone does not trigger this workflow unless it updates an open PR. For a PR, record the head SHA and the distinct merge revision tested by checkout.

The job uses `windows-2025`, PowerShell 7 and Python 3.14 in a virtual environment. Checkout and dependency installation need network access. The tests exercise synthetic fixtures and simulated Serial without a physical sensor, project secrets or a live SIEM. ESP-IDF builds and native C tests are separate.

1. Check out the event revision with read-only repository permissions and no persisted Git credentials. Both official actions are pinned by commit.
2. Install `.[dev,live]` and run `pip check`. The runner must support hard links and isolated Windows consoles.
3. Run the [complete Python suite](../../tests/README.md#windows-ci-reproduction) in a fresh temporary directory. Preserve the pytest exit status.
4. Run the [JUnit validator](../../scripts/README.md#check-windows-ci-results). Only aggregate counts and fixed messages go into the Job Summary. The job never uploads the XML, temporary logs or telemetry. Console logs remain visible on this public repository. Use only synthetic input.

## Reading a check

Open the PR check **Windows offline regression**. Look for the pytest totals and the validator table. The known PowerShell pipeline XFAIL is permitted only for the exact case, result type and reason listed in the validator. A clean pass on that test is also valid. See [Windows shutdown evidence](../../docs/evidence/live-to-wazuh-f07.md#windows-shutdown).

Any other skip or XFAIL, missing required coverage, malformed report, nonzero pytest exit or validator error fails the job. If setup fails before pytest, inspect the failed setup step. If console coverage is missing, check the OS, PowerShell and ability to create an isolated console. If the alias test fails at `os.link`, check temporary-directory permissions. Keep the tests enabled.

The ten-minute timeout bounds the job. The workflow neither publishes a release nor changes branch protection. [G02 evidence](../../docs/evidence/github-actions-g02.md) records the reviewed run.
