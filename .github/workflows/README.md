# Planned automated checks

This directory is reserved for GitHub Actions workflows. The repository currently runs contract and unit tests locally. No workflow is defined here. [G02](../../docs/PROGRESS.md#block-2b-delivery-evidence) needs a successful run linked to its commit. Future checks must use synthetic fixtures and run without ESP32, secrets, or a live SIEM.

Use the [local test commands](../../tests/README.md) as the starting point when adding a workflow. Put test data in [`tests/fixtures/`](../../tests/fixtures/README.md).
