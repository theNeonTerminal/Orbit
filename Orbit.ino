#include <WiFi.h>
#include <WebSocketsClient.h>
#include <driver/i2s.h>

// WiFi credentials
#define WIFI_SSID "Om Nidhi 4G"
#define WIFI_PASS "WaterFlame@2244"

// INMP441 connections
#define I2S_BCLK 15
#define I2S_WS   7
#define I2S_DOUT 6

// Audio configuration
#define SAMPLE_RATE 16000
#define SAMPLES 320

WebSocketsServer wsServer(80);

int32_t buffer32[SAMPLES];
int16_t buffer16[SAMPLES];

void setup() {
  Serial.begin(115200);

  // WiFi connection
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASS);

  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }

  Serial.println("\nWiFi connected!");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  // WebSocket server
  wsServer.begin();

  wsServer.onEvent([](
    uint8_t client,
    WStype_t type,
    uint8_t * payload,
    size_t length
  ) {
    if (type == WStype_CONNECTED) {
      Serial.println("Audio client connected");
    }

    if (type == WStype_DISCONNECTED) {
      Serial.println("Audio client disconnected");
    }
  });

  // I2S configuration
  i2s_config_t config = {
    .mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
    .sample_rate = SAMPLE_RATE,
    .bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT,
    .channel_format = I2S_CHANNEL_FMT_ONLY_LEFT,
    .communication_format = I2S_COMM_FORMAT_I2S,
    .intr_alloc_flags = ESP_INTR_FLAG_LEVEL1,
    .dma_buf_count = 8,
    .dma_buf_len = SAMPLES,
    .use_apll = false
  };

  // I2S pin configuration
  i2s_pin_config_t pins = {
    .bck_io_num = I2S_BCLK,
    .ws_io_num = I2S_WS,
    .data_out_num = I2S_PIN_NO_CHANGE,
    .data_in_num = I2S_DOUT
  };

  esp_err_t err = i2s_driver_install(
    I2S_NUM_0,
    &config,
    0,
    NULL
  );

  if (err != ESP_OK) {
    Serial.println("I2S driver installation failed!");
    while (true) delay(1000);
  }

  err = i2s_set_pin(I2S_NUM_0, &pins);

  if (err != ESP_OK) {
    Serial.println("I2S pin configuration failed!");
    while (true) delay(1000);
  }

  i2s_zero_dma_buffer(I2S_NUM_0);

  Serial.println("INMP441 ready!");
  Serial.println("WebSocket audio server ready!");
}

void loop() {
  // Handle WebSocket
  wsServer.loop();

  // Don't capture audio without clients
  if (wsServer.connectedClients() == 0) {
    return;
  }

  size_t bytesRead = 0;

  esp_err_t result = i2s_read(
    I2S_NUM_0,
    buffer32,
    sizeof(buffer32),
    &bytesRead,
    portMAX_DELAY
  );

  if (result != ESP_OK || bytesRead == 0) {
    return;
  }

  int samplesRead = bytesRead / sizeof(int32_t);

  // Convert 32-bit I2S samples to 16-bit PCM
  for (int i = 0; i < samplesRead; i++) {
    buffer16[i] = (int16_t)(buffer32[i] >> 16);
  }

  // Broadcast PCM audio
  wsServer.broadcastBIN(
    (uint8_t*)buffer16,
    samplesRead * sizeof(int16_t)
  );
}
