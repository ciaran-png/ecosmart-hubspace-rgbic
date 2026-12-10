"""EcoSmart Hubspace RGBIC strip: drive the strip's LED-driver chip over its serial link.

Local component, 2026-12-09. The strip's controller has an LED-driver chip that takes a simple
checksummed serial frame at 115200 8N1 from the stock radio. This component sends the same frame
from an ESP32, so the 20 segments become an ESPHome addressable light. See light.py.
"""

CODEOWNERS = []
