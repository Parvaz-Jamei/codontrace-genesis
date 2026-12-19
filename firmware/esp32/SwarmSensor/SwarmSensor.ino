// ESP32 input only. One request per sample, UTC supplied by the serial host.
// Use a board with ADC1 GPIO35 and stored WiFi credentials.
#include <Arduino.h>
#include <WiFi.h>
#include <CodonTraceSwarm.h>
#include <esp_system.h>

static cts::Device device;
static char frame[cts::TxBytes];
static char line[16];
static size_t used;
static bool discard, defined, ready;

void setup() {
  Serial.begin(115200);
  WiFi.begin();
  analogReadResolution(12);
  cts::ChannelSpec channel;
  channel.name = "adc35";
  channel.quantity = "adc_code";
  channel.unit = "count";
  channel.descriptor.featureId = "adc35";
  channel.descriptor.configId = "adc12";
  channel.descriptor.sourceUnit = "count";
  channel.descriptor.model = cts::MeasurementModel::Raw;
  channel.descriptor.hasRange = true;
  channel.descriptor.minimum = 0;
  channel.descriptor.maximum = 4095;
  defined = device.define(channel) == cts::Error::Ok;
}

static void request() {
  if (!defined || WiFi.status() != WL_CONNECTED) return;
  if (used == 1 && line[0] == 'H') {
    ready = false;
    device.end();
    char boot[24];
    snprintf(boot, sizeof boot, "boot%08lx%08lx", (unsigned long)esp_random(),
             (unsigned long)esp_random());
    cts::SessionConfig cfg;
    cfg.swarmId = "genesis";
    cfg.nodeId = "esp32";
    cfg.bootId = boot;
    if (device.begin(cfg) != cts::Error::Ok ||
        device.hello(frame, sizeof frame) != cts::Error::Ok) return;
    Serial.println(frame);
    ready = true;
  } else if (ready && used == 15 && line[0] == 'S' && line[1] == ' ') {
    uint64_t utc = 0;
    for (size_t i = 2; i < used; ++i) {
      if (line[i] < '0' || line[i] > '9') return;
      utc = utc * 10 + (line[i] - '0');
    }
    const auto sample = cts::Sample::scalar(analogRead(35), utc);
    if (device.reading("adc35", sample, frame, sizeof frame) == cts::Error::Ok)
      Serial.println(frame);
  }
}

void loop() {
  while (Serial.available()) {
    const int c = Serial.read();
    if (c == '\n') {
      if (!discard) request();
      used = 0;
      discard = false;
    } else if (used < sizeof line) {
      line[used++] = (char)c;
    } else {
      discard = true;
    }
  }
}
