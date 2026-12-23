# Khet-OS Wokwi ESP32 telemetry

1. Open [Wokwi's ESP32 project](https://wokwi.com/projects/new/esp32), then import `diagram.json` and `sketch.ino`.
2. In `sketch.ino`, set `DEVICE_ID` and `SESSION_ID` to the UUIDs stored by the Khet-OS app, and set both current thresholds to the compiled plan's simulator profile. The firmware expects the session to exist. The demo reports nominal voltage and estimated flow because this wiring has no voltage or flow sensor.
3. Start the simulation and turn the current and soil-moisture potentiometers to test the readings, relay, and LEDs. For a physical ESP32, replace `Wokwi-GUEST` and the empty Wi-Fi password with your network credentials, then have a licensed electrician verify the low-voltage relay control wiring and sensor calibration before connecting any pump equipment.
