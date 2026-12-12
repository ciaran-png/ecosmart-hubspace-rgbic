#!/usr/bin/env python3
"""Parametric 3D-printable snap-fit enclosure for the EcoSmart RGBIC controller + Inland 38-pin ESP32.

Envelope: 84.4 x 133.8 x 32.5 mm closed (fits a single 256 x 256 mm build plate with lid beside body).
  - Bay 1 (left): 57.0 mm cradle for the bare EcoSmart controller PCB (30.5 x 56.2 mm), with a 38.5 mm front
    vestibule and 33.5 mm rear vestibule so both molded white cable strain-relief boots sit inside the case walls
    as internal pull-stops while only the round cables exit through 5.2 mm / 6.0 mm U-saddles with lid keeper tongues.
  - Bay 2 (center): open jumper-routing channel with S-curve guide posts and a captive cradle for the 1000 uF
    electrolytic decoupling capacitor.
  - Bay 3 (right): Pins-UP cradle for an Inland 38-pin ESP32 DevKit (55.2 x 26.0 mm), supported strictly on its
    four bare corner mounting-hole pads so bottom-side components (Q1, Q2, AMS1117, WROOM castellations and header
    solder pins) hang clear in open air.
  - Lid: snap-fit perimeter lip (0.52 mm cylindrical detents), vented slots over both boards, and PCB hold-down
    pillars bearing only on bare FR4 edges.

Run with manifold3d + trimesh installed to verify zero Boolean interference across all virtual hardware bodies
and regenerate the three watertight binary STL files in this directory.
"""
from __future__ import annotations

import math
import struct
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh

OUT_DIR = Path(__file__).resolve().parent


def rounded_box_xy(
    x0: float, y0: float, x1: float, y1: float, z0: float, z1: float, r: float, segs: int = 32
) -> m3d.Manifold:
    w, d, h = x1 - x0, y1 - y0, z1 - z0
    r = max(0.0, min(r, 0.49 * min(w, d)))
    if r < 1e-4:
        return m3d.Manifold.cube([w, d, h]).translate([x0, y0, z0])
    pts = []
    corners = [
        (x1 - r, y1 - r, 0.0),
        (x0 + r, y1 - r, 0.5 * math.pi),
        (x0 + r, y0 + r, math.pi),
        (x1 - r, y0 + r, 1.5 * math.pi),
    ]
    n_q = max(4, segs // 4)
    for cx, cy, a0 in corners:
        for i in range(n_q + 1):
            ang = a0 + (0.5 * math.pi) * (i / n_q)
            pts.append([cx + r * math.cos(ang), cy + r * math.sin(ang)])
    return m3d.Manifold.extrude(m3d.CrossSection([pts]), h).translate([0.0, 0.0, z0])


def box(x0: float, y0: float, x1: float, y1: float, z0: float, z1: float) -> m3d.Manifold:
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_z(cx: float, cy: float, z0: float, z1: float, r: float, segs: int = 28) -> m3d.Manifold:
    return m3d.Manifold.cylinder(z1 - z0, r, r, segs).translate([cx, cy, z0])


def manifold_to_trimesh(m: m3d.Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.array(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.array(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def save_clean_stl(m: m3d.Manifold, path: Path, header_label: str) -> trimesh.Trimesh:
    tm = manifold_to_trimesh(m)
    hdr = header_label.encode("ascii")[:80].ljust(80, b"\x00")
    tris = tm.triangles
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    normals = normals / norms

    buf = bytearray(hdr)
    buf += struct.pack("<I", len(tris))
    rec_dtype = np.dtype(
        [
            ("n", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )
    recs = np.zeros(len(tris), dtype=rec_dtype)
    recs["n"] = normals.astype(np.float32)
    recs["v0"] = v0.astype(np.float32)
    recs["v1"] = v1.astype(np.float32)
    recs["v2"] = v2.astype(np.float32)
    buf += recs.tobytes()
    path.write_bytes(bytes(buf))
    return tm


# ---------------------------------------------------------------------------
# 1. Enclosure envelope & bay coordinates (mm)
# ---------------------------------------------------------------------------
WX = 84.4
WY = 133.8
H_BODY = 30.5
WALL = 2.4
FLOOR = 2.0
R_OUT = 3.6
R_IN = 1.6
Z_LEDGE = 6.8

X_ECO_0, X_ECO_1 = WALL, 33.9
X_ECO_CTR = 0.5 * (X_ECO_0 + X_ECO_1)  # 18.15 mm
X_D1_0, X_D1_1 = 33.9, 35.5
X_CTR_0, X_CTR_1 = 35.5, 51.4
X_D2_0, X_D2_1 = 51.4, 53.0
X_ESP_0, X_ESP_1 = 53.0, WX - WALL
X_ESP_CTR = 0.5 * (X_ESP_0 + X_ESP_1)  # 67.50 mm

Y_IN_0, Y_IN_1 = WALL, WY - WALL
Y_ECO_0, Y_ECO_1 = 40.9, 97.9
Y_ESP_0, Y_ESP_1 = 40.9, 97.1

# ---------------------------------------------------------------------------
# 2. Case body
# ---------------------------------------------------------------------------
outer_shell = rounded_box_xy(0.0, 0.0, WX, WY, 0.0, H_BODY, R_OUT)
inner_cavity = rounded_box_xy(WALL, WALL, WX - WALL, WY - WALL, FLOOR, H_BODY + 1.0, R_IN)
body = outer_shell - inner_cavity

chamfer_l = (
    m3d.Manifold.cylinder(WY - 12.0, 0.78, 0.78, 4)
    .rotate([0.0, 0.0, 45.0])
    .rotate([-90.0, 0.0, 0.0])
    .translate([WALL, 6.0, H_BODY])
)
chamfer_r = (
    m3d.Manifold.cylinder(WY - 12.0, 0.78, 0.78, 4)
    .rotate([0.0, 0.0, 45.0])
    .rotate([-90.0, 0.0, 0.0])
    .translate([WX - WALL, 6.0, H_BODY])
)
body -= chamfer_l + chamfer_r

# Bay 1: EcoSmart PCB cradle (Y = 40.9 .. 97.9)
body += box(X_ECO_0, Y_ECO_0 - 1.8, X_ECO_CTR - 8.0, Y_ECO_0, FLOOR, 11.0)
body += box(X_ECO_CTR + 8.0, Y_ECO_0 - 1.8, X_ECO_1, Y_ECO_0, FLOOR, 11.0)
body += box(X_ECO_0, Y_ECO_1, X_ECO_CTR - 9.6, Y_ECO_1 + 1.8, FLOOR, 11.0)
body += box(X_ECO_CTR + 9.6, Y_ECO_1, X_ECO_1, Y_ECO_1 + 1.8, FLOOR, 11.0)

for yc0, yc1, z_cr, z_cl in [(Y_ECO_0, Y_ECO_0 + 4.8, 8.3, 11.0), (Y_ECO_1 - 4.8, Y_ECO_1, 11.0, 11.0)]:
    body += box(X_ECO_0, yc0, 4.9, yc1, FLOOR, z_cl)
    body += box(31.4, yc0, X_ECO_1, yc1, FLOOR, z_cr)
    body += box(4.9, yc0, 6.5, yc1, FLOOR, Z_LEDGE)
    body += box(29.8, yc0, 31.4, yc1, FLOOR, Z_LEDGE)

body += box(X_ECO_0, Y_ECO_0 + 5.0, X_ECO_0 + 1.8, Y_ECO_1 - 5.2, FLOOR, Z_LEDGE)
body += box(X_ECO_1 - 1.8, Y_ECO_0 + 8.0, X_ECO_1, Y_ECO_0 + 15.5, FLOOR, Z_LEDGE)
body += box(X_ECO_1 - 1.8, Y_ECO_1 - 15.0, X_ECO_1, Y_ECO_1 - 5.2, FLOOR, Z_LEDGE)

# Divider 1 (central wire window Y = 46.0 .. 92.0 open to floor)
body += box(X_D1_0, Y_IN_0, X_D1_1, 46.0, FLOOR, 16.0)
body += box(X_D1_0, 92.0, X_D1_1, Y_IN_1, FLOOR, 16.0)

# Bay 2: jumper guide posts & captive 1000 uF capacitor cradle
body += cyl_z(40.5, 60.0, FLOOR, 15.0, 1.7)
body += cyl_z(40.5, 66.5, FLOOR, 15.0, 1.7)
body += box(36.4, 83.0, 37.8, 107.0, FLOOR, 10.2)
body += box(49.4, 83.0, 50.8, 107.0, FLOOR, 10.2)
body += box(36.4, 81.6, 50.8, 83.0, FLOOR, 8.0)
body += box(36.4, 107.0, 50.8, 108.4, FLOOR, 10.2)

# Divider 2 (central wire window Y = 40.0 .. 102.0 open to floor)
body += box(X_D2_0, Y_IN_0, X_D2_1, 40.0, FLOOR, 16.0)
body += box(X_D2_0, 102.0, X_D2_1, Y_IN_1, FLOOR, 16.0)

# Bay 3: Inland 38-pin ESP32 (55.2 x 26.0 mm, Pins-UP, four corner pads only)
body += box(X_ESP_0, Y_ESP_0, 54.10, Y_ESP_1, FLOOR, 10.5)
body += box(80.90, Y_ESP_0, X_ESP_1, Y_ESP_1, FLOOR, 10.5)
for xa, xb in [(54.10, 56.70), (78.30, 80.90)]:
    body += box(xa, Y_ESP_0, xb, Y_ESP_0 + 2.4, FLOOR, Z_LEDGE)
    body += box(xa, Y_ESP_1 - 3.6, xb, Y_ESP_1, FLOOR, Z_LEDGE)
body += box(X_ESP_0, Y_ESP_0 - 1.8, X_ESP_CTR - 5.0, Y_ESP_0, FLOOR, 11.5)
body += box(X_ESP_CTR + 5.0, Y_ESP_0 - 1.8, X_ESP_1, Y_ESP_0, FLOOR, 11.5)
body += box(X_ESP_0, Y_ESP_1, X_ESP_1, Y_ESP_1 + 1.8, FLOOR, 11.5)


def u_slot_y(x_ctr: float, y0: float, y1: float, width: float, z_bottom: float, z_top: float) -> m3d.Manifold:
    r = 0.5 * width
    z_cyl = z_bottom + r
    rect = box(x_ctr - r, y0, x_ctr + r, y1, z_cyl, z_top)
    cyl = m3d.Manifold.cylinder(y1 - y0, r, r, 28).rotate([-90.0, 0.0, 0.0]).translate([x_ctr, y0, z_cyl])
    return rect + cyl


body -= u_slot_y(X_ECO_CTR, -0.5, WALL + 0.5, 5.2, 7.6, H_BODY + 1.0)
body -= u_slot_y(X_ECO_CTR, WY - WALL - 0.5, WY + 0.5, 6.0, 7.6, H_BODY + 1.0)

det_groove_l = (
    m3d.Manifold.cylinder(24.0, 0.50, 0.50, 24)
    .rotate([-90.0, 0.0, 0.0])
    .translate([WALL, 55.0, H_BODY - 2.3])
)
det_groove_r = (
    m3d.Manifold.cylinder(24.0, 0.50, 0.50, 24)
    .rotate([-90.0, 0.0, 0.0])
    .translate([WX - WALL, 55.0, H_BODY - 2.3])
)
body -= det_groove_l + det_groove_r

# ---------------------------------------------------------------------------
# 3. Snap-fit vented lid with bare-FR4 hold-downs & cable keeper tongues
# ---------------------------------------------------------------------------
H_LID_TOP = 2.0
LIP_CLEAR = 0.20
LIP_THICK = 1.6
LIP_H = 3.4
Z_CEIL = H_BODY
Z_TOP = H_BODY + H_LID_TOP

lip_x0, lip_y0 = WALL + LIP_CLEAR, WALL + LIP_CLEAR
lip_x1, lip_y1 = WX - WALL - LIP_CLEAR, WY - WALL - LIP_CLEAR

lid_asm = rounded_box_xy(0.0, 0.0, WX, WY, Z_CEIL, Z_TOP, R_OUT)
lip_ring_asm = rounded_box_xy(
    lip_x0, lip_y0, lip_x1, lip_y1, Z_CEIL - LIP_H, Z_CEIL, max(0.4, R_IN - LIP_CLEAR)
) - rounded_box_xy(
    lip_x0 + LIP_THICK,
    lip_y0 + LIP_THICK,
    lip_x1 - LIP_THICK,
    lip_y1 - LIP_THICK,
    Z_CEIL - LIP_H - 0.5,
    Z_CEIL + 0.1,
    0.4,
)
lip_notches_asm = (
    box(X_D1_0 - 0.6, 0.0, X_D1_1 + 0.6, WY, Z_CEIL - LIP_H - 1.0, Z_CEIL + 0.1)
    + box(X_D2_0 - 0.6, 0.0, X_D2_1 + 0.6, WY, Z_CEIL - LIP_H - 1.0, Z_CEIL + 0.1)
    + box(X_ECO_CTR - 4.4, 0.0, X_ECO_CTR + 4.4, 7.0, Z_CEIL - LIP_H - 1.0, Z_CEIL + 0.1)
    + box(X_ECO_CTR - 4.4, WY - 7.0, X_ECO_CTR + 4.4, WY, Z_CEIL - LIP_H - 1.0, Z_CEIL + 0.1)
)
lid_asm += lip_ring_asm - lip_notches_asm

lid_asm += m3d.Manifold.cylinder(22.0, 0.52, 0.52, 24).rotate([-90.0, 0.0, 0.0]).translate([lip_x0, 56.0, Z_CEIL - 2.3])
lid_asm += m3d.Manifold.cylinder(22.0, 0.52, 0.52, 24).rotate([-90.0, 0.0, 0.0]).translate([lip_x1, 56.0, Z_CEIL - 2.3])

lid_asm += box(X_ECO_CTR - 2.35, 0.0, X_ECO_CTR + 2.35, WALL, 12.8, Z_CEIL)
lid_asm += box(X_ECO_CTR - 2.75, WY - WALL, X_ECO_CTR + 2.75, WY, 13.6, Z_CEIL)

Z_HOLD_PCB = 8.9
for hx0, hx1, hy0, hy1 in [
    (5.5, 9.0, Y_ECO_0 + 0.6, Y_ECO_0 + 3.2),
    (2.6, 5.8, Y_ECO_1 - 8.2, Y_ECO_1 - 5.0),
    (27.8, 30.8, Y_ECO_1 - 3.8, Y_ECO_1 - 0.8),
    (30.4, 33.4, Y_ECO_0 + 11.2, Y_ECO_0 + 14.4),
]:
    lid_asm += box(hx0, hy0, hx1, hy1, Z_HOLD_PCB, Z_CEIL)

lid_asm += box(X_ESP_CTR - 2.0, Y_ESP_0 + 0.6, X_ESP_CTR + 2.0, Y_ESP_0 + 3.4, Z_HOLD_PCB, Z_CEIL)
lid_asm += box(X_ESP_CTR - 3.5, Y_ESP_1 - 3.6, X_ESP_CTR + 3.5, Y_ESP_1 - 0.6, Z_HOLD_PCB, Z_CEIL)
lid_asm += box(41.4, 92.0, 45.8, 98.0, 13.0, Z_CEIL)

lid_asm -= box(-0.2, 60.0, 1.2, 74.0, Z_CEIL, Z_CEIL + 0.9)
lid_asm -= box(WX - 1.2, 60.0, WX + 0.2, 74.0, Z_CEIL, Z_CEIL + 0.9)

for vy in [55.0, 61.0, 67.0, 73.0, 79.0]:
    lid_asm -= rounded_box_xy(8.5, vy - 1.1, 27.5, vy + 1.1, Z_CEIL - 0.5, Z_TOP + 0.5, 1.05, 20)
    lid_asm -= rounded_box_xy(60.0, vy - 1.1, 75.0, vy + 1.1, Z_CEIL - 0.5, Z_TOP + 0.5, 1.05, 20)

lid_print = lid_asm.rotate([0.0, 180.0, 0.0]).translate([WX, 0.0, Z_TOP])

# ---------------------------------------------------------------------------
# 4. Virtual hardware interference & retention audit
# ---------------------------------------------------------------------------
eco_x0, eco_y0 = X_ECO_CTR - 15.25, Y_ECO_0 + 0.4
virt_eco = (
    box(eco_x0, eco_y0 + 5.05, eco_x0 + 30.5, eco_y0 + 56.2 - 5.05, Z_LEDGE, Z_LEDGE + 1.6)
    + box(X_ECO_CTR - 12.58, eco_y0, X_ECO_CTR + 12.58, eco_y0 + 56.2, Z_LEDGE, Z_LEDGE + 1.6)
    + box(eco_x0 + 19.0, eco_y0 + 3.5, eco_x0 + 30.5, eco_y0 + 10.5, Z_LEDGE + 1.6, Z_LEDGE + 1.6 + 7.0)
    + box(eco_x0 + 9.0, eco_y0 + 18.0, eco_x0 + 30.4, eco_y0 + 38.0, Z_LEDGE + 1.6, Z_LEDGE + 1.6 + 3.4)
    + box(eco_x0 + 26.5, eco_y0 + 41.5, eco_x0 + 30.2, eco_y0 + 46.5, Z_LEDGE + 1.6, Z_LEDGE + 1.6 + 0.7)
    + box(X_ECO_CTR - 6.0, eco_y0 + 10.0, X_ECO_CTR + 6.0, eco_y0 + 46.0, Z_LEDGE - 3.0, Z_LEDGE)
    + box(eco_x0 + 2.0, eco_y0 + 16.0, X_D1_1 + 0.8, eco_y0 + 38.0, Z_LEDGE - 3.5, Z_LEDGE)
    + box(X_ECO_CTR - 6.0, eco_y0 - 15.0, X_ECO_CTR + 6.0, eco_y0, Z_LEDGE + 0.5, Z_LEDGE + 4.5)
    + m3d.Manifold.cylinder(21.0, 4.85, 3.9, 24).rotate([90.0, 0.0, 0.0]).translate([X_ECO_CTR, eco_y0 - 15.0, 10.2])
    + m3d.Manifold.cylinder(12.0, 2.2, 2.2, 20).rotate([-90.0, 0.0, 0.0]).translate([X_ECO_CTR, -4.0, 10.0])
    + box(X_ECO_CTR - 7.5, eco_y0 + 56.2, X_ECO_CTR + 7.5, eco_y0 + 56.2 + 17.0, Z_LEDGE + 0.5, Z_LEDGE + 5.0)
    + m3d.Manifold.cylinder(14.0, 3.8, 3.7, 24).rotate([-90.0, 0.0, 0.0]).translate([X_ECO_CTR, eco_y0 + 56.2 + 17.0, 10.4])
    + m3d.Manifold.cylinder(12.0, 2.6, 2.6, 20).rotate([-90.0, 0.0, 0.0]).translate([X_ECO_CTR, WY - 6.0, 10.4])
)

esp_x0, esp_y0 = X_ESP_CTR - 13.0, Y_ESP_0 + 0.5
Z_DUPONT_TOP = Z_LEDGE + 1.6 + 2.3 + 14.0
virt_esp = (
    box(esp_x0, esp_y0, esp_x0 + 26.0, esp_y0 + 55.2, Z_LEDGE, Z_LEDGE + 1.6)
    + box(X_ESP_CTR - 11.43 - 1.0, esp_y0 + 3.0, X_ESP_CTR - 11.43 + 1.0, esp_y0 + 51.5, Z_LEDGE - 1.5, Z_LEDGE)
    + box(X_ESP_CTR + 11.43 - 1.0, esp_y0 + 3.0, X_ESP_CTR + 11.43 + 1.0, esp_y0 + 51.5, Z_LEDGE - 1.5, Z_LEDGE)
    + box(X_ESP_CTR - 10.2, esp_y0 + 3.2, X_ESP_CTR + 10.2, esp_y0 + 28.5, Z_LEDGE - 1.8, Z_LEDGE)
    + box(X_ESP_CTR - 9.2, esp_y0 + 28.5, X_ESP_CTR + 9.2, esp_y0 + 51.2, Z_LEDGE - 3.2, Z_LEDGE)
    + box(X_ESP_CTR - 4.0, esp_y0 - 1.2, X_ESP_CTR + 4.0, esp_y0 + 5.3, Z_LEDGE - 3.0, Z_LEDGE)
    + box(X_ESP_CTR - 11.43 - 1.25, esp_y0 + 3.0, X_ESP_CTR - 11.43 + 1.25, esp_y0 + 51.5, Z_LEDGE + 1.6, Z_LEDGE + 1.6 + 8.0)
    + box(X_ESP_CTR + 11.43 - 1.25, esp_y0 + 3.0, X_ESP_CTR + 11.43 + 1.25, esp_y0 + 51.5, Z_LEDGE + 1.6, Z_LEDGE + 1.6 + 8.0)
    + box(X_ESP_CTR - 11.43 - 1.35, esp_y0 + 32.0, X_ESP_CTR - 11.43 + 1.35, esp_y0 + 51.5, Z_LEDGE + 1.6 + 2.3, Z_DUPONT_TOP)
    + box(X_ESP_CTR + 11.43 - 1.35, esp_y0 + 14.0, X_ESP_CTR + 11.43 + 1.35, esp_y0 + 51.5, Z_LEDGE + 1.6 + 2.3, Z_DUPONT_TOP)
    + box(X_ESP_CTR - 13.0, esp_y0 + 14.0, X_ESP_CTR + 11.0, esp_y0 + 51.5, Z_DUPONT_TOP, Z_DUPONT_TOP + 4.0)
)

virt_cap = m3d.Manifold.cylinder(21.0, 5.25, 5.25, 28).rotate([-90.0, 0.0, 0.0]).translate([43.6, 84.5, FLOOR + 5.35])

if __name__ == "__main__":
    print("=== ENCLOSURE GEOMETRY & COLLISION AUDIT ===")
    for name, part in [
        ("Case Body vs Snapped Lid (seated)", body ^ lid_asm),
        ("EcoSmart + 0805s + Full 21mm/14mm Boots vs Body", virt_eco ^ body),
        ("EcoSmart + 0805s + Full 21mm/14mm Boots vs Lid", virt_eco ^ lid_asm),
        ("Inland ESP32 + Q1/Q2/AMS1117 + DuPonts vs Body", virt_esp ^ body),
        ("Inland ESP32 + Q1/Q2/AMS1117 + DuPonts vs Lid", virt_esp ^ lid_asm),
        ("1000 uF Capacitor vs Body", virt_cap ^ body),
        ("1000 uF Capacitor vs Lid", virt_cap ^ lid_asm),
    ]:
        vol = part.volume()
        print(f"  Interference [{name:49s}]: {vol:.6f} mm^3")
        assert abs(vol) < 1e-6, f"COLLISION on {name}: {vol} mm^3!"

    boot_24v_only = m3d.Manifold.cylinder(21.0, 4.85, 3.9, 24).rotate([90.0, 0.0, 0.0]).translate([X_ECO_CTR, eco_y0 - 15.0, 10.2])
    boot_5w_only = m3d.Manifold.cylinder(14.0, 3.8, 3.7, 24).rotate([-90.0, 0.0, 0.0]).translate([X_ECO_CTR, eco_y0 + 56.2 + 17.0, 10.4])
    assert (boot_24v_only.translate([0.0, -5.0, 0.0]) ^ body).volume() > 10.0, "24V boot not blocked by front wall!"
    assert (boot_5w_only.translate([0.0, +5.0, 0.0]) ^ body).volume() > 10.0, "5-wire boot not blocked by back wall!"
    print("  Cable boot pull-stop retention                        : PASSED")

    for dx_test in (-0.38, 0.38):
        assert abs((virt_esp.translate([dx_test, 0.0, 0.0]) ^ body).volume()) < 1e-6
    print("  ESP32 4-corner seating across +-0.38 mm shift         : PASSED")

    tm_body = save_clean_stl(body, OUT_DIR / "ecosmart_p2s_case_body.stl", "EcoSmart + Inland ESP32 Case Body v2.2")
    tm_lid = save_clean_stl(lid_print, OUT_DIR / "ecosmart_p2s_case_lid.stl", "EcoSmart + Inland ESP32 Snap Lid v2.2")
    plate_m = body + lid_print.translate([92.0, 0.0, 0.0])
    tm_plate = save_clean_stl(plate_m, OUT_DIR / "ecosmart_p2s_plate_both.stl", "EcoSmart + Inland ESP32 Full Plate v2.2")

    for label, tm in [("Body v2.2", tm_body), ("Lid v2.2", tm_lid), ("Combined Plate v2.2", tm_plate)]:
        ext = tm.bounds[1] - tm.bounds[0]
        print(f"  {label:20s}: watertight={tm.is_watertight} | tris={len(tm.faces):4d} | size={ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm")
        assert tm.is_watertight and tm.is_winding_consistent
