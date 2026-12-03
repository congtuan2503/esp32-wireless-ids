# ESP-IDF passive sensor

This directory contains the ESP-IDF receiver for management-frame metadata and its UART output. The default configuration leaves RF off. The receiver covers one configured primary channel and one authorized AP BSSID. It copies metadata to a bounded FIFO and emits telemetry v1 over UART. A separate UART-only smoke image previously sent a synthetic record from the physical ESP32 to the Python parser. [Scaffold baseline](../docs/PROGRESS.md#day-5-block-1-esp-idf-scaffold-baseline) · [UART run](../docs/PROGRESS.md#uart-only-smoke-test)

The root `CMakeLists.txt` defines the ESP-IDF project. See the [`main` component](main/README.md) for the application entry point and component-level files.

The target is ESP32-WROOM-32U (`esp32`). On Windows, install the SDK with [ESP-IDF Installation Manager](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/get-started/eim-install-idf.html), select the installed version in the VS Code ESP-IDF extension, and open its ESP-IDF terminal.

From the repository root in the ESP-IDF terminal, run the build-only check below. If the terminal opened in `firmware/`, run the two `idf.py` commands directly.

```powershell
Push-Location firmware
idf.py --version
idf.py -DIDF_TARGET=esp32 build
Pop-Location
```

The initial scaffold used a 2 MB flash configuration. A read-only `flash-id` check identified **4 MB** on the test board. On a fresh checkout, match the detected board size under **Serial flasher config → Flash size** in `idf.py menuconfig`. RF testing requires a suitable external antenna and authorized laboratory scope. Keep real BSSIDs in the ignored local SDK configuration. [Wire contract](../docs/ARCHITECTURE.md#firmware-wire-framing)

## Offline sensor checks

From the repository root on Windows PowerShell, use a native C17 compiler and the project Python environment. The example uses Zig's `cc` command. Set `$zig` to the installed executable if it is outside `PATH`.

```powershell
$zig = 'zig'
$checkDir = New-Item -ItemType Directory -Force -Path .\.tmp\sensor-core-check
$testExe = Join-Path $checkDir.FullName 'test_sensor_core.exe'
& $zig cc -std=c17 -Wall -Wextra -Wpedantic -Werror -I firmware/main `
    firmware/main/wids_mgmt.c firmware/main/wids_queue.c firmware/main/wids_telemetry.c `
    tests/firmware/test_sensor_core.c -o $testExe
if ($LASTEXITCODE -ne 0) { throw 'Native C test build failed' }
& .\.venv\Scripts\python.exe -B .\tests\firmware\verify_sensor_wire.py $testExe
```

The native program checks frame decoding, queue overflow and ordering, and serialization boundaries. The Python check feeds its stdout through the existing Live adapter on a simulated serial connection. It adds diagnostic lines and a timeout between serial chunks, then verifies one parsed telemetry event, one UTC reception timestamp, and zero parser rejections.
