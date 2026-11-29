# ESP-IDF scaffold

This directory contains the project CMake entry, the `main` component, and an empty `app_main`. There are no Wi-Fi calls or telemetry emitters. It has not been built or run on ESP32.

The root `CMakeLists.txt` defines the ESP-IDF project. See the [`main` component](main/README.md) for the application entry point and component-level files.

Target: ESP32-WROOM-32U (`esp32`). The installed ESP-IDF version is not yet verified. Open the installed ESP-IDF terminal and record `idf.py --version` before relying on SDK-specific behavior. The scaffold follows the [official ESP-IDF build layout](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/build-system.html); the stable documentation version is not evidence of the local installation.

After verifying the local SDK, a build-only check is:

```powershell
Push-Location firmware
idf.py --version
idf.py -DIDF_TARGET=esp32 build
Pop-Location
```

No flash, monitor, or RF test is required for Task 1. Confirm a suitable external antenna and authorized laboratory scope before any future RF instructions. Future telemetry must contain metadata only and use one `WIDS:{JSON}` record per line, as specified in [ARCHITECTURE.md](../docs/ARCHITECTURE.md).
