import math
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import ezdxf
from ezdxf.addons import odafc


def generate_engineering_drawing(
    solid_or_assembly: Any,
    dxf_path: Union[str, Path],
    dwg_path: Optional[Union[str, Path]] = None,
    params: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Generates a genuine multi-view 2D engineering drawing (Top, Front, Section, Detail)
    with dimensions, centerlines, title block, and BOM table using ezdxf.
    Replicates the exact design and measurements from the reference image:
    BBB-on-Chip Design: Two-Layer Straight Channel with Mixed Port Orientation.
    """
    dxf_p = Path(dxf_path)
    dwg_p = Path(dwg_path) if dwg_path else None
    dxf_p.parent.mkdir(parents=True, exist_ok=True)

    p = params or {}
    # Detect if fixture or standalone chip
    is_fixture = ("plate_length" in p and float(p.get("plate_length", 0)) >= 50.0) or ("screw_spacing_x" in p)

    if is_fixture:
        l_val = float(p.get("plate_length", 75.0))
        w_val = float(p.get("plate_width", 45.0))
        t_top_pmma = float(p.get("top_pmma_thick", 4.0))
        t_top_pdms = float(p.get("top_pdms_thick", 2.5))
        t_bot_pdms = float(p.get("bottom_pdms_thick", 2.5))
        t_bot_pmma = float(p.get("bottom_pmma_thick", 4.0))
        total_thick = t_top_pmma + t_top_pdms + t_bot_pdms + t_bot_pmma
        sx = float(p.get("screw_spacing_x", 62.0))
        sy = float(p.get("screw_spacing_y", 32.0))
        hole_d = float(p.get("screw_hole_dia", 3.4))
    else:
        l_val = float(p.get("chip_length", 28.0))
        w_val = float(p.get("chip_width", 16.0))
        t_top_pdms = float(p.get("top_pdms_thick", 3.0))
        t_bot_pdms = float(p.get("bottom_pdms_thick", 3.0))
        t_oring = float(p.get("oring_thick", 0.4))
        total_thick = t_top_pdms + t_bot_pdms + (t_oring * 2.0)
        sx, sy, hole_d = 0.0, 0.0, 0.0

    port_spacing = float(p.get("port_spacing", 18.0 if not is_fixture else 20.0))
    v_port_d = float(p.get("vertical_port_dia", 2.0 if not is_fixture else 2.4))
    ch_len = float(p.get("chamber_length", 10.0))    # L = 10 mm (Panel D)
    ch_w = float(p.get("chamber_width", 4.0))        # W = 4 mm (Panel D)
    wc = float(p.get("lead_channel_w", 0.5))         # wc = 0.5 mm (Panel D)
    ch_depth = float(p.get("channel_depth", 0.4))

    # Create AutoCAD R2018 Drawing
    doc = ezdxf.new("R2018")
    doc.header["$MEASUREMENT"] = 1
    doc.header["$INSUNITS"] = 4  # Millimeters

    # Add standard CAD layers with standard AutoCAD color indices
    layers = [
        ("BORDER", 7),       # White/Black
        ("TITLE_BLOCK", 2),  # Yellow
        ("VISIBLE", 7),      # Continuous white
        ("HIDDEN", 8),       # Gray hidden lines
        ("CENTER", 1),       # Red centerlines
        ("DIMENSION", 3),    # Green dimensions
        ("TEXT", 7),         # White text
        ("HATCH", 9),        # Gray hatch
        ("VASCULAR", 1),     # Red/Pink flow
        ("BRAIN_SIDE", 4),   # Cyan/Blue flow
    ]
    for name, col in layers:
        doc.layers.add(name, color=col)

    msp = doc.modelspace()

    # 1. Standard A4 Landscape Sheet (297 x 210 mm)
    msp.add_lwpolyline([(0, 0), (297, 0), (297, 210), (0, 210), (0, 0)], dxfattribs={"layer": "BORDER"})
    msp.add_lwpolyline([(10, 10), (287, 10), (287, 200), (10, 200), (10, 10)], dxfattribs={"layer": "BORDER"})

    # 2. Title Block (Bottom Right: 162 to 287, 10 to 45)
    tb_x0, tb_y0 = 162, 10
    msp.add_lwpolyline([(tb_x0, tb_y0), (287, tb_y0), (287, tb_y0 + 35), (tb_x0, tb_y0 + 35), (tb_x0, tb_y0)], dxfattribs={"layer": "TITLE_BLOCK"})
    msp.add_line((tb_x0, tb_y0 + 23), (287, tb_y0 + 23), dxfattribs={"layer": "TITLE_BLOCK"})
    msp.add_line((tb_x0, tb_y0 + 12), (287, tb_y0 + 12), dxfattribs={"layer": "TITLE_BLOCK"})
    msp.add_line((tb_x0 + 65, tb_y0), (tb_x0 + 65, tb_y0 + 23), dxfattribs={"layer": "TITLE_BLOCK"})

    msp.add_text("CadForge-3D Precision BioMEMS Studio", dxfattribs={"layer": "TITLE_BLOCK", "height": 3.0}).set_placement((tb_x0 + 4, tb_y0 + 26))
    title_str = "BBB-ON-CHIP FIXTURE ASSEMBLY" if is_fixture else "BBB-ON-CHIP: TWO-LAYER STRAIGHT CHANNEL"
    msp.add_text(f"PROJECT: {title_str}", dxfattribs={"layer": "TITLE_BLOCK", "height": 2.3}).set_placement((tb_x0 + 4, tb_y0 + 15))
    msp.add_text("DWG NO: CF-BBB-2026-REF | REV: B.1", dxfattribs={"layer": "TITLE_BLOCK", "height": 2.0}).set_placement((tb_x0 + 4, tb_y0 + 5))
    msp.add_text("SCALE: 1:1 | UNITS: MM (AUTOCAD)", dxfattribs={"layer": "TITLE_BLOCK", "height": 2.0}).set_placement((tb_x0 + 68, tb_y0 + 5))

    # 3. Bill of Materials (BOM) Table (Top Right: 162 to 287, 142 to 198)
    bom_x0, bom_y0 = 162, 142
    msp.add_lwpolyline([(bom_x0, bom_y0), (287, bom_y0), (287, bom_y0 + 53), (bom_x0, bom_y0 + 53), (bom_x0, bom_y0)], dxfattribs={"layer": "TITLE_BLOCK"})
    msp.add_line((bom_x0, bom_y0 + 45), (287, bom_y0 + 45), dxfattribs={"layer": "TITLE_BLOCK"})
    msp.add_line((bom_x0 + 16, bom_y0), (bom_x0 + 16, bom_y0 + 53), dxfattribs={"layer": "TITLE_BLOCK"})
    msp.add_line((bom_x0 + 82, bom_y0), (bom_x0 + 82, bom_y0 + 53), dxfattribs={"layer": "TITLE_BLOCK"})

    msp.add_text("ITEM", dxfattribs={"layer": "TITLE_BLOCK", "height": 2.2}).set_placement((bom_x0 + 2, bom_y0 + 47))
    msp.add_text("COMPONENT NAME", dxfattribs={"layer": "TITLE_BLOCK", "height": 2.2}).set_placement((bom_x0 + 18, bom_y0 + 47))
    msp.add_text("MATERIAL / SPEC", dxfattribs={"layer": "TITLE_BLOCK", "height": 2.2}).set_placement((bom_x0 + 84, bom_y0 + 47))

    if is_fixture:
        bom_items = [
            ("1", "Top PMMA Plate", f"PMMA {t_top_pmma}mm"),
            ("2", "Top PDMS Vascular", f"PDMS {t_top_pdms}mm (V-IN, V-OUT)"),
            ("3", "PET Porous Membrane", "PET 0.4 um (Selective Barrier)"),
            ("4", "Bottom PDMS Brain", f"PDMS {t_bot_pdms}mm (B-IN, B-OUT)"),
            ("5", "Bottom PMMA Base", f"PMMA {t_bot_pmma}mm"),
            ("6", "Fasteners (x4)", "M3x18mm Screw + Nut"),
        ]
    else:
        bom_items = [
            ("1", "PDMS Top Layer", f"PDMS {t_top_pdms}mm (V-IN, V-OUT ports)"),
            ("2", "Top O-Ring Gasket", "Silicone/FKM (Sealing)"),
            ("3", "PET Porous Membrane", "PET 0.4 um (Selective Barrier)"),
            ("4", "Bottom O-Ring Gasket", "Silicone/FKM (Sealing)"),
            ("5", "PDMS Bottom Layer", f"PDMS {t_bot_pdms}mm (B-IN, B-OUT side)"),
            ("6", "Culture Area (L x W)", f"{ch_len} x {ch_w} mm (wc = {wc} mm)"),
        ]

    for idx, (it_num, it_name, it_mat) in enumerate(bom_items):
        y_pos = bom_y0 + 38 - (idx * 6.5)
        msp.add_line((bom_x0, y_pos - 1), (287, y_pos - 1), dxfattribs={"layer": "TITLE_BLOCK"})
        msp.add_text(it_num, dxfattribs={"layer": "TEXT", "height": 1.9}).set_placement((bom_x0 + 6, y_pos))
        msp.add_text(it_name, dxfattribs={"layer": "TEXT", "height": 1.9}).set_placement((bom_x0 + 18, y_pos))
        msp.add_text(it_mat, dxfattribs={"layer": "TEXT", "height": 1.9}).set_placement((bom_x0 + 84, y_pos))

    # ==========================================
    # VIEW 1: TOP VIEW (Plan View) - Center at (82, 142)
    # ==========================================
    tv_cx, tv_cy = 82.0, 142.0
    half_l, half_w = l_val / 2.0, w_val / 2.0

    # Outer boundary rectangle
    msp.add_lwpolyline([
        (tv_cx - half_l, tv_cy - half_w),
        (tv_cx + half_l, tv_cy - half_w),
        (tv_cx + half_l, tv_cy + half_w),
        (tv_cx - half_l, tv_cy + half_w),
        (tv_cx - half_l, tv_cy - half_w),
    ], dxfattribs={"layer": "VISIBLE"})

    if is_fixture:
        # 4 Corner Screw Holes
        for dx in (-sx / 2.0, sx / 2.0):
            for dy in (-sy / 2.0, sy / 2.0):
                hx, hy = tv_cx + dx, tv_cy + dy
                msp.add_circle((hx, hy), hole_d / 2.0, dxfattribs={"layer": "VISIBLE"})
                msp.add_line((hx - 2.5, hy), (hx + 2.5, hy), dxfattribs={"layer": "CENTER"})
                msp.add_line((hx, hy - 2.5), (hx, hy + 2.5), dxfattribs={"layer": "CENTER"})

    # 2 Vertical Fluid Ports (V-IN and V-OUT)
    for dx in (-port_spacing / 2.0, port_spacing / 2.0):
        px, py = tv_cx + dx, tv_cy
        msp.add_circle((px, py), v_port_d / 2.0, dxfattribs={"layer": "VISIBLE"})
        msp.add_circle((px, py), 0.8 / 2.0, dxfattribs={"layer": "VISIBLE"})
        msp.add_line((px - 2.0, py), (px + 2.0, py), dxfattribs={"layer": "CENTER"})
        msp.add_line((px, py - 2.0), (px, py + 2.0), dxfattribs={"layer": "CENTER"})

    # 2 Lateral Side Ports (B-IN and B-OUT) projecting from side faces
    lat_tube_len = 4.0
    msp.add_lwpolyline([
        (tv_cx - half_l, tv_cy - 0.8),
        (tv_cx - half_l - lat_tube_len, tv_cy - 0.8),
        (tv_cx - half_l - lat_tube_len, tv_cy + 0.8),
        (tv_cx - half_l, tv_cy + 0.8),
    ], dxfattribs={"layer": "VISIBLE"})
    msp.add_lwpolyline([
        (tv_cx + half_l, tv_cy - 0.8),
        (tv_cx + half_l + lat_tube_len, tv_cy - 0.8),
        (tv_cx + half_l + lat_tube_len, tv_cy + 0.8),
        (tv_cx + half_l, tv_cy + 0.8),
    ], dxfattribs={"layer": "VISIBLE"})

    # Stadium Cell Chamber (Panel D: L=10, W=4, wc=0.5)
    r_cham = ch_w / 2.0
    half_ch_l = ch_len / 2.0
    # Straight parallel lines
    msp.add_line((tv_cx - half_ch_l, tv_cy - r_cham), (tv_cx + half_ch_l, tv_cy - r_cham), dxfattribs={"layer": "HIDDEN"})
    msp.add_line((tv_cx - half_ch_l, tv_cy + r_cham), (tv_cx + half_ch_l, tv_cy + r_cham), dxfattribs={"layer": "HIDDEN"})
    # Rounded semicircular ends
    msp.add_arc((tv_cx - half_ch_l, tv_cy), r_cham, 90, 270, dxfattribs={"layer": "HIDDEN"})
    msp.add_arc((tv_cx + half_ch_l, tv_cy), r_cham, -90, 90, dxfattribs={"layer": "HIDDEN"})

    # Narrow connecting channel wc = 0.5 mm to ports
    msp.add_line((tv_cx - half_l, tv_cy - wc / 2.0), (tv_cx + half_l, tv_cy - wc / 2.0), dxfattribs={"layer": "HIDDEN"})
    msp.add_line((tv_cx - half_l, tv_cy + wc / 2.0), (tv_cx + half_l, tv_cy + wc / 2.0), dxfattribs={"layer": "HIDDEN"})

    # O-ring groove outline
    msp.add_line((tv_cx - half_ch_l, tv_cy - r_cham - 1.2), (tv_cx + half_ch_l, tv_cy - r_cham - 1.2), dxfattribs={"layer": "HIDDEN"})
    msp.add_line((tv_cx - half_ch_l, tv_cy + r_cham + 1.2), (tv_cx + half_ch_l, tv_cy + r_cham + 1.2), dxfattribs={"layer": "HIDDEN"})
    msp.add_arc((tv_cx - half_ch_l, tv_cy), r_cham + 1.2, 90, 270, dxfattribs={"layer": "HIDDEN"})
    msp.add_arc((tv_cx + half_ch_l, tv_cy), r_cham + 1.2, -90, 90, dxfattribs={"layer": "HIDDEN"})

    # Top View Labels & Dimensions
    msp.add_text("VIEW A: TOP VIEW (PLAN)", dxfattribs={"layer": "TEXT", "height": 2.8}).set_placement((tv_cx - 20, tv_cy - half_w - 9))
    msp.add_text(f"LENGTH: {l_val} mm", dxfattribs={"layer": "DIMENSION", "height": 2.0}).set_placement((tv_cx - 15, tv_cy + half_w + 3))
    msp.add_text(f"WIDTH: {w_val} mm", dxfattribs={"layer": "DIMENSION", "height": 2.0}).set_placement((tv_cx + half_l + 5, tv_cy))
    msp.add_text("V-IN (Top)", dxfattribs={"layer": "VASCULAR", "height": 1.8}).set_placement((tv_cx - port_spacing / 2.0 - 5, tv_cy + 3))
    msp.add_text("V-OUT (Top)", dxfattribs={"layer": "VASCULAR", "height": 1.8}).set_placement((tv_cx + port_spacing / 2.0 + 1, tv_cy + 3))
    msp.add_text("B-IN (Side)", dxfattribs={"layer": "BRAIN_SIDE", "height": 1.8}).set_placement((tv_cx - half_l - lat_tube_len - 11, tv_cy - 1))
    msp.add_text("B-OUT (Side)", dxfattribs={"layer": "BRAIN_SIDE", "height": 1.8}).set_placement((tv_cx + half_l + lat_tube_len + 2, tv_cy - 1))

    # ==========================================
    # VIEW 2: FRONT ELEVATION STACK - Center at (82, 55)
    # ==========================================
    fv_cx, fv_cy = 82.0, 55.0
    y_cursor = fv_cy - (total_thick / 2.0)

    if is_fixture:
        # Bottom PMMA
        msp.add_lwpolyline([
            (fv_cx - half_l, y_cursor), (fv_cx + half_l, y_cursor),
            (fv_cx + half_l, y_cursor + t_bot_pmma), (fv_cx - half_l, y_cursor + t_bot_pmma),
            (fv_cx - half_l, y_cursor),
        ], dxfattribs={"layer": "VISIBLE"})
        y_cursor += t_bot_pmma

    # Bottom PDMS
    msp.add_lwpolyline([
        (fv_cx - half_l, y_cursor), (fv_cx + half_l, y_cursor),
        (fv_cx + half_l, y_cursor + t_bot_pdms), (fv_cx - half_l, y_cursor + t_bot_pdms),
        (fv_cx - half_l, y_cursor),
    ], dxfattribs={"layer": "VISIBLE"})
    # Lateral ports at side
    lat_y = y_cursor + (t_bot_pdms / 2.0)
    msp.add_lwpolyline([
        (fv_cx - half_l, lat_y - 0.8), (fv_cx - half_l - lat_tube_len, lat_y - 0.8),
        (fv_cx - half_l - lat_tube_len, lat_y + 0.8), (fv_cx - half_l, lat_y + 0.8),
    ], dxfattribs={"layer": "VISIBLE"})
    msp.add_lwpolyline([
        (fv_cx + half_l, lat_y - 0.8), (fv_cx + half_l + lat_tube_len, lat_y - 0.8),
        (fv_cx + half_l + lat_tube_len, lat_y + 0.8), (fv_cx + half_l, lat_y + 0.8),
    ], dxfattribs={"layer": "VISIBLE"})
    y_cursor += t_bot_pdms

    # PET Membrane line
    msp.add_line((fv_cx - half_ch_l - 2.0, y_cursor), (fv_cx + half_ch_l + 2.0, y_cursor), dxfattribs={"layer": "CENTER"})
    msp.add_text("PET 0.4 um Membrane", dxfattribs={"layer": "TEXT", "height": 1.6}).set_placement((fv_cx + half_ch_l + 4.0, y_cursor - 0.5))

    # Top PDMS
    msp.add_lwpolyline([
        (fv_cx - half_l, y_cursor), (fv_cx + half_l, y_cursor),
        (fv_cx + half_l, y_cursor + t_top_pdms), (fv_cx - half_l, y_cursor + t_top_pdms),
        (fv_cx - half_l, y_cursor),
    ], dxfattribs={"layer": "VISIBLE"})
    y_cursor += t_top_pdms

    if is_fixture:
        # Top PMMA
        msp.add_lwpolyline([
            (fv_cx - half_l, y_cursor), (fv_cx + half_l, y_cursor),
            (fv_cx + half_l, y_cursor + t_top_pmma), (fv_cx - half_l, y_cursor + t_top_pmma),
            (fv_cx - half_l, y_cursor),
        ], dxfattribs={"layer": "VISIBLE"})
        y_cursor += t_top_pmma

    # Protruding vertical port nipples on top
    for dx in (-port_spacing / 2.0, port_spacing / 2.0):
        px = fv_cx + dx
        msp.add_lwpolyline([
            (px - v_port_d / 2.0, y_cursor),
            (px - v_port_d / 2.0, y_cursor + 3.0),
            (px + v_port_d / 2.0, y_cursor + 3.0),
            (px + v_port_d / 2.0, y_cursor),
        ], dxfattribs={"layer": "VISIBLE"})

    msp.add_text("VIEW B: FRONT ELEVATION STACK", dxfattribs={"layer": "TEXT", "height": 2.8}).set_placement((fv_cx - 25, fv_cy - total_thick / 2.0 - 7))
    msp.add_text(f"STACK H: {total_thick:.1f} mm", dxfattribs={"layer": "DIMENSION", "height": 2.0}).set_placement((fv_cx + half_l + 4, fv_cy))

    # ==========================================
    # VIEW 3: LONGITUDINAL SECTION (Flow & Cell Architecture) - Center at (200, 95)
    # ==========================================
    sv_cx, sv_cy = 205.0, 92.0
    msp.add_text("SECTION C-C: FLOW & CELL ARCHITECTURE", dxfattribs={"layer": "TEXT", "height": 2.5}).set_placement((sv_cx - 38, sv_cy + 27))

    sec_len = min(40.0, l_val)
    sec_bot = sv_cy - 6.0
    sec_top = sv_cy + 6.0

    # Cross section block
    msp.add_lwpolyline([
        (sv_cx - sec_len / 2.0, sec_bot),
        (sv_cx + sec_len / 2.0, sec_bot),
        (sv_cx + sec_len / 2.0, sec_top),
        (sv_cx - sec_len / 2.0, sec_top),
        (sv_cx - sec_len / 2.0, sec_bot),
    ], dxfattribs={"layer": "VISIBLE"})

    # Membrane dividing line
    msp.add_line((sv_cx - 15.0, sv_cy), (sv_cx + 15.0, sv_cy), dxfattribs={"layer": "CENTER"})

    # Upper vascular channel recess (pink)
    msp.add_lwpolyline([
        (sv_cx - ch_len / 2.0, sv_cy),
        (sv_cx - ch_len / 2.0, sv_cy + 1.8),
        (sv_cx + ch_len / 2.0, sv_cy + 1.8),
        (sv_cx + ch_len / 2.0, sv_cy),
    ], dxfattribs={"layer": "VASCULAR"})

    # Lower brain-side channel recess (cyan)
    msp.add_lwpolyline([
        (sv_cx - ch_len / 2.0, sv_cy),
        (sv_cx - ch_len / 2.0, sv_cy - 1.8),
        (sv_cx + ch_len / 2.0, sv_cy - 1.8),
        (sv_cx + ch_len / 2.0, sv_cy),
    ], dxfattribs={"layer": "BRAIN_SIDE"})

    # Vertical inlet / outlet ports in section
    msp.add_line((sv_cx - port_spacing / 2.0, sv_cy + 1.8), (sv_cx - port_spacing / 2.0, sec_top + 3.0), dxfattribs={"layer": "VASCULAR"})
    msp.add_line((sv_cx + port_spacing / 2.0, sv_cy + 1.8), (sv_cx + port_spacing / 2.0, sec_top + 3.0), dxfattribs={"layer": "VASCULAR"})

    # Section annotations
    msp.add_text("V-IN", dxfattribs={"layer": "VASCULAR", "height": 1.8}).set_placement((sv_cx - port_spacing / 2.0 - 2, sec_top + 4.0))
    msp.add_text("V-OUT", dxfattribs={"layer": "VASCULAR", "height": 1.8}).set_placement((sv_cx + port_spacing / 2.0 - 2, sec_top + 4.0))
    msp.add_text("Vascular flow: Endothelial cells (hCMEC/D3)", dxfattribs={"layer": "VASCULAR", "height": 1.7}).set_placement((sv_cx - 28, sv_cy + 3.5))
    msp.add_text("PET Porous Membrane (0.4 um)", dxfattribs={"layer": "TEXT", "height": 1.7}).set_placement((sv_cx - 20, sv_cy - 0.4))
    msp.add_text("Brain-side flow: Cell-free medium (B-IN -> B-OUT)", dxfattribs={"layer": "BRAIN_SIDE", "height": 1.7}).set_placement((sv_cx - 30, sv_cy - 4.5))

    # ==========================================
    # VIEW 4: DETAIL OF HOLLOW CELL CHAMBER (Panel D Exact Dimensions) - Center at (225, 40)
    # ==========================================
    dv_cx, dv_cy = 225.0, 38.0
    msp.add_text("PANEL D: HOLLOW CELL CHAMBER (DETAIL)", dxfattribs={"layer": "TEXT", "height": 2.2}).set_placement((dv_cx - 30, dv_cy + 15))

    # Enlarged scale (1.5x) for chamber detail
    scale = 1.5
    e_l = ch_len * scale
    e_w = ch_w * scale
    e_wc = wc * scale
    e_r = e_w / 2.0

    # Draw chamber contour
    msp.add_line((dv_cx - e_l / 2.0, dv_cy - e_r), (dv_cx + e_l / 2.0, dv_cy - e_r), dxfattribs={"layer": "VISIBLE"})
    msp.add_line((dv_cx - e_l / 2.0, dv_cy + e_r), (dv_cx + e_l / 2.0, dv_cy + e_r), dxfattribs={"layer": "VISIBLE"})
    msp.add_arc((dv_cx - e_l / 2.0, dv_cy), e_r, 90, 270, dxfattribs={"layer": "VISIBLE"})
    msp.add_arc((dv_cx + e_l / 2.0, dv_cy), e_r, -90, 90, dxfattribs={"layer": "VISIBLE"})

    # Connecting lead channels (wc = 0.5 mm)
    msp.add_line((dv_cx - e_l / 2.0 - 10.0, dv_cy - e_wc / 2.0), (dv_cx - e_l / 2.0 - e_r, dv_cy - e_wc / 2.0), dxfattribs={"layer": "VISIBLE"})
    msp.add_line((dv_cx - e_l / 2.0 - 10.0, dv_cy + e_wc / 2.0), (dv_cx - e_l / 2.0 - e_r, dv_cy + e_wc / 2.0), dxfattribs={"layer": "VISIBLE"})
    msp.add_line((dv_cx + e_l / 2.0 + e_r, dv_cy - e_wc / 2.0), (dv_cx + e_l / 2.0 + 10.0, dv_cy - e_wc / 2.0), dxfattribs={"layer": "VISIBLE"})
    msp.add_line((dv_cx + e_l / 2.0 + e_r, dv_cy + e_wc / 2.0), (dv_cx + e_l / 2.0 + 10.0, dv_cy + e_wc / 2.0), dxfattribs={"layer": "VISIBLE"})

    # Measurements callouts matching reference Panel D
    msp.add_text(f"L = {ch_len:.0f} mm", dxfattribs={"layer": "DIMENSION", "height": 2.0}).set_placement((dv_cx - 5, dv_cy + e_r + 2.0))
    msp.add_text(f"W = {ch_w:.0f} mm", dxfattribs={"layer": "DIMENSION", "height": 2.0}).set_placement((dv_cx + 1, dv_cy - 1.0))
    msp.add_text(f"wc = {wc:.1f} mm", dxfattribs={"layer": "DIMENSION", "height": 1.8}).set_placement((dv_cx - e_l / 2.0 - 12.0, dv_cy + 2.5))

    # Save verified DXF file
    doc.saveas(str(dxf_p))

    # Check for ODA File Converter for genuine DWG
    dwg_converted = False
    dwg_error = None
    if dwg_p:
        try:
            if hasattr(odafc, "is_installed") and odafc.is_installed():
                odafc.export_dwg(doc, str(dwg_p))
                dwg_converted = True
            else:
                dwg_error = "ODA File Converter is not installed. Genuine AutoCAD DXF drawing generated. Install ODA File Converter from opendesign.com to enable direct DWG binary generation."
        except Exception as exc:
            dwg_error = str(exc)

    return {
        "dxf_path": str(dxf_p),
        "dwg_path": str(dwg_p) if (dwg_p and dwg_converted) else None,
        "dwg_status": "converted" if dwg_converted else (dwg_error or "ODA File Converter not installed"),
    }
