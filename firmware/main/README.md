# ESP-IDF application component

`main.c` contains `app_main`, the ESP-IDF application entry point. The adjacent `CMakeLists.txt` registers the component with ESP-IDF. This is currently an empty application scaffold.

Put application startup and component wiring here. When adding a sensor feature, refer to the [firmware setup](../README.md) and the [serial telemetry contract](../../docs/ARCHITECTURE.md). Host-side parsing belongs in the [collector package](../../collector/README.md).
