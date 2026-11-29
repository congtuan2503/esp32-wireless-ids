# ESP-IDF scaffold

This directory contains the project CMake entry, the `main` component, and an empty `app_main`. The scaffold compiled on Windows with ESP-IDF v6.1.1 and target `esp32`. A separate UART-only smoke image sent a synthetic record from the physical ESP32 to the Python parser via COM4. [Build evidence](../docs/PROGRESS.md#esp-idf-and-esp32-scaffold-build) · [UART run](../docs/PROGRESS.md#uart-only-smoke-test)

The root `CMakeLists.txt` defines the ESP-IDF project. See the [`main` component](main/README.md) for the application entry point and component-level files.

The target is ESP32-WROOM-32U (`esp32`). On Windows, install the SDK with [ESP-IDF Installation Manager](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/get-started/eim-install-idf.html), select the installed version in the VS Code ESP-IDF extension, and open its ESP-IDF terminal.

From the repository root in the ESP-IDF terminal, run the build-only check below. If the terminal opened in `firmware/`, run the two `idf.py` commands directly.

```powershell
Push-Location firmware
idf.py --version
idf.py -DIDF_TARGET=esp32 build
Pop-Location
```

The initial build used a 2 MB flash configuration. A read-only `flash-id` check identified **4 MB** on the test board, and the scaffold was rebuilt with **4 MB**. On a fresh checkout, select the board's detected size under **Serial flasher config → Flash size** in `idf.py menuconfig` and rebuild. RF testing requires a suitable external antenna and authorized laboratory scope. Future telemetry must contain metadata only and use one `WIDS:{JSON}` record per line, as specified in [ARCHITECTURE.md](../docs/ARCHITECTURE.md).
