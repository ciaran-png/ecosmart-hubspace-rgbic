# 3D-Printed Snap-Fit Enclosure (EcoSmart PCB + Inland 38-Pin ESP32)

A single-plate, zero-fastener snap-fit enclosure (`84.4 × 133.8 × 32.5 mm` closed) that houses the bare EcoSmart Hubspace RGBIC controller PCB (`AL-TP-RGBICTW-1` / `AL-HSTL-RGBICTW`), an Inland 38-pin ESP32 DevKit (`ESP32-WROOM-32`, Pins-UP so standard female DuPont jumpers plug straight onto the top pins with zero ground Y-splices), and the `1000 µF` decoupling capacitor.

<table>
  <tr>
    <td align="center" width="50%">
      <a href="../photos/enclosure-open-wired.jpg"><img src="../photos/enclosure-open-wired.jpg" width="400" alt="Open 3D-printed 3-bay enclosure with the EcoSmart PCB, 1000 uF capacitor and Inland 38-pin ESP32 installed"></a><br>
      <sub><b>Installed in the 3-bay base</b> (setup QR code painted over).</sub>
    </td>
    <td align="center" width="50%">
      <a href="../photos/enclosure-closed-running.jpg"><img src="../photos/enclosure-closed-running.jpg" width="400" alt="Closed vented snap-fit enclosure driving the 20-segment RGBIC strip"></a><br>
      <sub><b>Vented lid snapped shut</b>, driving all 20 RGBIC segments on board power.</sub>
    </td>
  </tr>
</table>

<p align="center">
  <a href="../photos/minimal-solder-wiring-guide.png"><img src="../photos/web/minimal-solder-wiring-guide.jpg" width="820" alt="Minimal-solder permanent wiring guide for the 3D-printed enclosure: four solder points on the EcoSmart PCB and six direct female DuPont pin connections on the Inland 38-pin ESP32"></a>
  <br>
  <sub>Minimal-solder permanent hookup inside the enclosure: 4 solder joints on the EcoSmart PCB, 0 Y-splices (uses two separate <code>GND</code> pins on the 38-pin ESP32 plus the capacitor across <code>3V3</code> and the third <code>GND</code> pin).</sub>
</p>

<p align="center">
  <img src="enclosure-cad-layout.png" width="820" alt="Top-down and cross-section CAD verification view of the 3-bay enclosure">
  <br>
  <sub>Three-bay layout: Bay 1 holds the EcoSmart PCB and traps both factory molded cable strain-relief boots inside the end walls; Bay 2 holds the jumper service loop and 1000 µF capacitor; Bay 3 supports the Pins-UP Inland 38-pin ESP32 strictly on its four bare corner pads.</sub>
</p>

## Files

| File | Dimensions | Description |
|---|---|---|
| [`ecosmart_p2s_plate_both.stl`](ecosmart_p2s_plate_both.stl) | `176.4 × 133.8 × 30.5 mm` | **Single-plate print** — case body and print-oriented lid side by side (fits Bambu Lab P2S / P1S / X1C / A1 `256 × 256 mm` plates in one run) |
| [`ecosmart_p2s_case_body.stl`](ecosmart_p2s_case_body.stl) | `84.4 × 133.8 × 30.5 mm` | Three-bay base with cable U-saddles, boot pull-stop vestibules, capacitor cradle and four-corner PCB ledges |
| [`ecosmart_p2s_case_lid.stl`](ecosmart_p2s_case_lid.stl) | `84.4 × 133.8 × 23.6 mm` | Vented snap-fit lid (already flipped flat on its outer top face for support-free printing) with bare-FR4 PCB hold-downs and cable keeper tongues |
| [`build_and_verify_case.py`](build_and_verify_case.py) | — | Parametric `manifold3d` + `trimesh` CSG generator and Boolean collision audit (`0.000 mm³` interference across all seven hardware checks) |

## Print Settings (Verified on Bambu Lab P2S)

- **Material:** PLA or PETG
- **Nozzle / Layer height:** `0.4 mm` nozzle, `0.20 mm` Standard layer height
- **Wall loops:** `3`
- **Infill:** `15%` Gyroid or Grid
- **Supports / Brim:** **None required** (both parts sit flat with 45° lead-in chamfers and upright features)

## Assembly & Minimal-Solder Hookup

1. **Flash the ESP32 over USB first** ([`../esphome/ecosmart-rgbic-takeover.yaml`](../esphome/ecosmart-rgbic-takeover.yaml)) before connecting the `3.3V` power lead, then unplug USB for good: never plug it in while the `3.3V` lead is on the ESP32.
2. **Unplug the 24 V adapter, open the stock plastic EcoSmart shell** and lift out the bare green controller PCB with its factory 24 V input cord and 5-wire LED output whip still soldered on.
3. **Solder 4 leads on the EcoSmart PCB** (cut two female-to-female DuPont jumpers in half and strip/tin the cut ends):
   - **Header `#7` (`3.3V`, square pad)** → female DuPont socket onto ESP32 **`3V3`** (`Left Pin 1`)
   - **Header `#6` (`GND`)** → female DuPont socket onto ESP32 **`GND`** (`Right Pin 1`)
   - **Header `#1` (`RST`)** → female DuPont socket onto ESP32 **`GND`** (`Left Pin 14`, holds the onboard Afero ESP32 cleanly in reset with zero wire Y-splices)
   - **`U2` Pad 6 (`TX1`)** → series **`1 kΩ` resistor** (heat-shrunk inline) → female DuPont socket onto ESP32 **`GPIO25`** (`Left Pin 9`)
4. **Decoupling capacitor (`1000 µF`, ≥ 6.3 V electrolytic) & strain insulation:** insulate the inline `1 kΩ` resistor leads with heat-shrink or electrical tape, tie the capacitor across `3V3` and `GND` (stripe on `GND`) and lay the capacitor body horizontally into the **Bay 2** center cradle. A small dab of hot glue on the underside of the `3V3`/`GND` and `RST` connections keeps them from shifting when tucking the service loop.
5. **Seat both boards & snap the lid:**
   - Drop the EcoSmart PCB component-side UP into **Bay 1** (`left`), resting both white molded strain-relief boots *inside* the front and rear vestibules and dropping the round cords through the end U-slots.
   - Drop the Inland 38-pin ESP32 **Pins-UP** into **Bay 3** (`right`) on its four corner ledges, tuck the jumper loop through the **Bay 2** floor windows, and press the vented lid straight down until the side detents click.
