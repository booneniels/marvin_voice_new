/*
 * SPI Master Test — Arduino Nicla Voice
 *
 * Sends incrementing bytes to the SPI slave (Pico 2) and validates responses.
 * The slave responds with the bitwise complement (~) of the previously received byte.
 *
 * Wiring to Pico 2:
 *   SCLK  → GP18 (SPI0 SCK)
 *   COPI  → GP16 (SPI0 RX)
 *   CIPO  ← GP19 (SPI0 TX)
 *   CS    → GP17 (SPI0 CSn)
 *   GND   — GND
 *
 * *** Start the Pico 2 slave script BEFORE uploading this sketch ***
 */

#include <SPI.h>

// === CONFIGURATION ===
// Set this to the digital pin you wired to the Pico's GP17.
// On the Nicla Voice this is typically the SS pin on the SPI header.
const int CS_PIN = SS;

void printHex(uint8_t val) {
  if (val < 0x10) Serial.print('0');
  Serial.print(val, HEX);
}

void setup() {
  Serial.begin(115200);
  while (!Serial && millis() < 5000) delay(100);

  Serial.println(F("\n================================"));
  Serial.println(F("  SPI Master — Nicla Voice"));
  Serial.println(F("================================"));
  Serial.print(F("CS pin: ")); Serial.println(CS_PIN);
  Serial.println(F("SPI: Mode 0, MSB first, 1 MHz\n"));

  pinMode(CS_PIN, OUTPUT);
  digitalWrite(CS_PIN, HIGH);   // idle high
  SPI.begin();

  Serial.println(F("Waiting 3 s for slave to be ready..."));
  delay(3000);
  Serial.println(F("Starting transfers:\n"));
}

void loop() {
  static uint8_t seq     = 1;
  static uint8_t prevTx  = 0;
  static bool    first   = true;

  // --- Perform one SPI byte transfer ---
  SPI.beginTransaction(SPISettings(1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(CS_PIN, LOW);
  delayMicroseconds(50);          // give slave time after CS assert

  uint8_t rx = SPI.transfer(seq);

  delayMicroseconds(10);
  digitalWrite(CS_PIN, HIGH);
  SPI.endTransaction();

  // --- Log ---
  Serial.print(F("#"));
  if (seq < 100) Serial.print(' ');
  if (seq <  10) Serial.print(' ');
  Serial.print(seq);
  Serial.print(F("  TX=0x")); printHex(seq);
  Serial.print(F("  RX=0x")); printHex(rx);

  if (first) {
    // First transfer: slave has 0xAA pre-loaded
    Serial.print(F("  "));
    Serial.println(rx == 0xAA ? F("[OK initial 0xAA]")
                              : F("[WARN expected 0xAA]"));
    first = false;
  } else {
    // Subsequent: slave responds with ~(previous byte it received)
    uint8_t expected = (uint8_t)(~prevTx);
    Serial.print(F("  "));
    if (rx == expected) {
      Serial.println(F("[OK]"));
    } else {
      Serial.print(F("[FAIL exp 0x")); printHex(expected);
      Serial.println(F("]"));
    }
  }

  prevTx = seq;
  seq++;
  if (seq == 0) seq = 1;         // skip 0 to keep logs readable

  delay(1000);                    // one transfer per second
}
