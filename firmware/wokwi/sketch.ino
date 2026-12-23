#include <Arduino.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <string.h>
#include <time.h>

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASSWORD = "";
const char* DEVICE_ID = "";
const char* SESSION_ID = "";
const char* API_URL = "https://khet-os-api.onrender.com/v1/telemetry/ingest";

constexpr int CURRENT_SENSOR_PIN = 34;
constexpr int SOIL_MOISTURE_PIN = 35;
constexpr int PUMP_LED_PIN = 26;
constexpr int FAULT_LED_PIN = 27;
constexpr int RELAY_PIN = 25;

constexpr float MAX_CURRENT_A = 15.0f;
constexpr float DRY_RUN_THRESHOLD_A = 2.5f;
constexpr float OVERCURRENT_THRESHOLD_A = 12.5f;
constexpr float NOMINAL_VOLTAGE_V = 230.0f;
constexpr float FLOW_ESTIMATE_LPH = 1200.0f;

struct TelemetrySample {
  float currentA;
  float soilMoisturePct;
  bool pumpOn;
};

QueueHandle_t telemetryQueue;

static const char ROOT_CA[] PROGMEM = R"PEM(-----BEGIN CERTIFICATE-----
MIICCTCCAY6gAwIBAgINAgPlwGjvYxqccpBQUjAKBggqhkjOPQQDAzBHMQswCQYD
VQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2VzIExMQzEUMBIG
A1UEAxMLR1RTIFJvb3QgUjQwHhcNMTYwNjIyMDAwMDAwWhcNMzYwNjIyMDAwMDAw
WjBHMQswCQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2Vz
IExMQzEUMBIGA1UEAxMLR1RTIFJvb3QgUjQwdjAQBgcqhkjOPQIBBgUrgQQAIgNi
AATzdHOnaItgrkO4NcWBMHtLSZ37wWHO5t5GvWvVYRg1rkDdc/eJkTBa6zzuhXyi
QHY7qca4R9gq55KRanPpsXI5nymfopjTX15YhmUPoYRlBtHci8nHc8iMai/lxKvR
HYqjQjBAMA4GA1UdDwEB/wQEAwIBhjAPBgNVHRMBAf8EBTADAQH/MB0GA1UdDgQW
BBSATNbrdP9JNqPV2Py1PsVq8JQdjDAKBggqhkjOPQQDAwNpADBmAjEA6ED/g94D
9J+uHXqnLrmvT/aDHQ4thQEd0dlq7A/Cr8deVl5c1RxYIigL9zC2L7F8AjEA8GE8
p/SgguMh1YQdc4acLa/KNJvxn7kjNuK8YAOdgLOaVsjh4rsUecrNIdSUtUlD
-----END CERTIFICATE-----
)PEM";

bool waitForClock() {
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
  const uint32_t startedAt = millis();
  while (time(nullptr) < 1700000000 && millis() - startedAt < 30000) {
    delay(250);
  }
  return time(nullptr) >= 1700000000;
}

void sendTelemetry(float currentA, float soilMoisturePct, bool pumpOn) {
  if (strlen(DEVICE_ID) != 36 || strlen(SESSION_ID) != 36) {
    Serial.println("Set DEVICE_ID and SESSION_ID to the app's UUID values before posting.");
    return;
  }

  WiFiClientSecure tls;
  tls.setCACert(ROOT_CA);
  HTTPClient http;
  if (!http.begin(tls, API_URL)) {
    Serial.println("Could not start the HTTPS request.");
    return;
  }

  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Id", DEVICE_ID);
  http.addHeader("X-Session-Id", SESSION_ID);
  const float flowLph = pumpOn ? FLOW_ESTIMATE_LPH : 0.0f;
  String body = "{\"current_a\":" + String(currentA, 2) +
                ",\"flow_lph\":" + String(flowLph, 1) +
                ",\"voltage_v\":" + String(NOMINAL_VOLTAGE_V, 1) +
                ",\"soil_moisture_pct\":" + String(soilMoisturePct, 1) +
                ",\"source\":\"esp32\"}";

  const int status = http.POST(body);
  Serial.printf("Telemetry POST status: %d\n", status);
  if (status > 0) {
    Serial.println(http.getString());
  } else {
    Serial.printf("Telemetry POST failed: %s\n", http.errorToString(status).c_str());
  }
  http.end();
}

void readSensorsTask(void*) {
  for (;;) {
    const int currentRaw = analogRead(CURRENT_SENSOR_PIN);
    const int soilRaw = analogRead(SOIL_MOISTURE_PIN);
    const float currentA =
        (static_cast<float>(currentRaw) / 4095.0f) * MAX_CURRENT_A;
    const float soilMoisturePct =
        (static_cast<float>(soilRaw) / 4095.0f) * 100.0f;
    const bool dryRun = currentA < DRY_RUN_THRESHOLD_A;
    const bool overcurrent = currentA > OVERCURRENT_THRESHOLD_A;
    const bool fault = dryRun || overcurrent;
    const bool pumpOn = !fault;

    digitalWrite(RELAY_PIN, pumpOn ? LOW : HIGH);
    digitalWrite(PUMP_LED_PIN, pumpOn ? HIGH : LOW);
    digitalWrite(FAULT_LED_PIN, fault ? HIGH : LOW);
    Serial.printf(
        "Current: %.2f A, Soil moisture: %.1f%%, Fault: %s\n",
        currentA,
        soilMoisturePct,
        dryRun ? "dry_run" : overcurrent ? "overcurrent" : "none");

    const TelemetrySample sample = {currentA, soilMoisturePct, pumpOn};
    xQueueOverwrite(telemetryQueue, &sample);
    vTaskDelay(pdMS_TO_TICKS(3000));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(CURRENT_SENSOR_PIN, INPUT);
  pinMode(SOIL_MOISTURE_PIN, INPUT);
  pinMode(PUMP_LED_PIN, OUTPUT);
  pinMode(FAULT_LED_PIN, OUTPUT);
  pinMode(RELAY_PIN, OUTPUT);
  analogReadResolution(12);
  digitalWrite(RELAY_PIN, HIGH);
  digitalWrite(PUMP_LED_PIN, LOW);
  digitalWrite(FAULT_LED_PIN, LOW);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD, 6);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
  }
  Serial.println("\nWi-Fi connected.");
  if (!waitForClock()) {
    Serial.println("Clock sync failed; HTTPS certificate validation is unavailable.");
  }

  telemetryQueue = xQueueCreate(1, sizeof(TelemetrySample));
  if (telemetryQueue == nullptr) {
    Serial.println("Could not create the telemetry sample queue.");
    return;
  }
  if (xTaskCreatePinnedToCore(
          readSensorsTask, "sensor-readings", 4096, nullptr, 1, nullptr, 1) != pdPASS) {
    Serial.println("Could not start the sensor-reading task.");
  }
}

void loop() {
  if (telemetryQueue == nullptr) {
    delay(1000);
    return;
  }
  TelemetrySample sample;
  if (xQueueReceive(telemetryQueue, &sample, pdMS_TO_TICKS(100)) != pdTRUE) {
    return;
  }
  if (WiFi.status() != WL_CONNECTED || time(nullptr) < 1700000000) {
    Serial.println("Wi-Fi or clock is unavailable; telemetry was not sent.");
    return;
  }
  sendTelemetry(sample.currentA, sample.soilMoisturePct, sample.pumpOn);
}
