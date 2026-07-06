"""
SPI Slave Test — Raspberry Pi Pico 2
Run with Thonny (MicroPython firmware required).

Wiring from Nicla Voice:
  SCLK → GP18 (SPI0 SCK)
  COPI → GP16 (SPI0 RX)
  CIPO ← GP19 (SPI0 TX)
  CS   → GP17 (SPI0 CSn)
  GND  — GND

Start this script BEFORE the Arduino master.
"""

from machine import Pin, SPI, mem32
import sys
import time

print("\n" + "=" * 40)
print("  SPI Slave — Raspberry Pi Pico 2")
print("=" * 40)

# --- Chip detection for correct register addresses ---
_mach = getattr(sys.implementation, '_machine', '')
print("Board:", _mach)

if 'RP2350' in _mach:
    SPI0       = 0x40080000
    IO_BANK0   = 0x40028000
    PADS_BANK0 = 0x40038000
elif 'RP2040' in _mach:
    SPI0       = 0x4003C000
    IO_BANK0   = 0x40014000
    PADS_BANK0 = 0x4001C000
else:
    SPI0       = 0x40080000
    IO_BANK0   = 0x40028000
    PADS_BANK0 = 0x40038000
    print("  (unknown chip — using RP2350 defaults)")

# Verify register access
try:
    _ = mem32[SPI0 + 0x00C]
except Exception as e:
    print(f"ERROR: Cannot access SPI0 at 0x{SPI0:08X}: {e}")
    print("Check that MicroPython firmware matches your board.")
    raise SystemExit

# PL022 SSP register offsets
CR1 = 0x004   # Control Register 1
DR  = 0x008   # Data Register (FIFO)
SR  = 0x00C   # Status Register

# Status-register bits
RNE = 1 << 2  # RX FIFO Not Empty
TNF = 1 << 1  # TX FIFO Not Full

# ---- 1. Pin muxing via machine.SPI (sets GP16/18/19 to SPI0) ----
spi = SPI(0, baudrate=1_000_000, polarity=0, phase=0,
          sck=Pin(18), mosi=Pin(19), miso=Pin(16))
print("Pins: GP16=RX  GP18=SCK  GP19=TX")

# ---- 2. Switch SPI0 to slave mode via registers ----
mem32[SPI0 + CR1] &= ~(1 << 1)           # Disable peripheral (SSE=0)
cr1 = mem32[SPI0 + CR1]
cr1 |=  (1 << 2)                          # Slave mode   (MS=1)
cr1 &= ~(1 << 3)                          # Output on    (SOD=0)
mem32[SPI0 + CR1] = cr1
mem32[SPI0 + CR1] |= (1 << 1)            # Re-enable    (SSE=1)
print("SPI0 -> slave mode")

# ---- 3. Configure GP17 as hardware SPI0 CSn ----
# Set FUNCSEL=1 (SPI) in IO_BANK0 GPIO17_CTRL
gpio17_ctrl = IO_BANK0 + 17 * 8 + 4
mem32[gpio17_ctrl] = (mem32[gpio17_ctrl] & ~0x1F) | 1
# Enable input on the pad
pad17 = PADS_BANK0 + 4 + 17 * 4
mem32[pad17] |= (1 << 6)                 # IE=1
print("GP17 -> SPI0 CSn (hardware chip-select)")

# ---- 4. Drain stale data & pre-load initial response ----
while mem32[SPI0 + SR] & RNE:
    _ = mem32[SPI0 + DR]

INIT_RESPONSE = 0xAA
mem32[SPI0 + DR] = INIT_RESPONSE
print(f"Initial response loaded: 0x{INIT_RESPONSE:02X}")

print("\n" + "=" * 40)
print("  READY — waiting for master...")
print("=" * 40 + "\n")

# ---- Main loop: receive bytes, send complement back ----
n = 0
while True:
    if mem32[SPI0 + SR] & RNE:
        rx = mem32[SPI0 + DR] & 0xFF
        n += 1

        # Next response = bitwise complement of what we just received
        resp = (~rx) & 0xFF
        if mem32[SPI0 + SR] & TNF:
            mem32[SPI0 + DR] = resp

        print(f"#{n:3d}  RX=0x{rx:02X} ({rx:3d})  ->  next TX=0x{resp:02X}")

    time.sleep_ms(1)
