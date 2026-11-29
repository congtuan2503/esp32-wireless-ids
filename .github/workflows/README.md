# Planned automated checks

This directory is reserved for GitHub Actions workflows. Task 1 provides local schema tests only; no workflow has been implemented or run. Future checks must use synthetic fixtures and run without ESP32, secrets, or a live SIEM.

Use the [local test commands](../../tests/README.md) as the starting point when adding a workflow. Put test data in [`tests/fixtures/`](../../tests/fixtures/README.md).
