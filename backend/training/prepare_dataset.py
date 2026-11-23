"""
Dataset preparation script for CAD-Coder / Text-to-CadQuery training.
Converts parametric CadQuery scripts and CAD prompts into ChatML format with <think> and <code> blocks.
"""

import json
from pathlib import Path
from typing import Dict, List


SYNTHETIC_DATASET: List[Dict[str, str]] = [
    {
        "prompt": "Create an involute spur gear with 20 teeth, module 2.0, face width 15mm, and a 12mm shaft bore.",
        "think": "1. Compute pitch diameter: 2.0 * 20 = 40mm. Addendum = 2mm, dedendum = 2.5mm. Outer dia = 44mm.\n2. Extrude base cylinder of radius 22mm by 15mm on XY plane.\n3. Cut tooth notches polar arrayed at 18-degree intervals.\n4. Cut center bore of diameter 12mm.",
        "code": """import cadquery as cq
import math

num_teeth = 20           # count
module_val = 2.0         # mm
face_width = 15.0        # mm
bore_diameter = 12.0     # mm

pitch_dia = module_val * num_teeth
addendum = module_val
dedendum = 1.25 * module_val
outer_dia = pitch_dia + (2.0 * addendum)

blank = cq.Workplane("XY").circle(outer_dia / 2.0).extrude(face_width)
cutter_w = (math.pi * module_val) / 2.0
cutter_depth = addendum + dedendum

gear = (
    blank.faces(">Z")
    .workplane()
    .polarArray(pitch_dia / 2.0, 0, 360, int(num_teeth))
    .rect(cutter_depth, cutter_w)
    .cutThruAll()
)

gear = gear.faces(">Z").workplane().circle(bore_diameter / 2.0).cutThruAll()
result = gear
""",
    },
    {
        "prompt": "Design a 4-hole square mounting plate 80x80mm, 6mm thick, with 6.5mm clearance holes spaced 60mm apart and a 30mm center hole.",
        "think": "1. Model 80x80x6mm base prism on XY plane.\n2. Bore 30mm central hole.\n3. Create 60x60mm construction rectangle and cut 6.5mm holes at vertices.\n4. Apply 3mm perimeter corner fillets.",
        "code": """import cadquery as cq

plate_length = 80.0      # mm
plate_width = 80.0       # mm
plate_thick = 6.0        # mm
center_hole = 30.0       # mm
hole_spacing = 60.0      # mm
hole_dia = 6.5           # mm
fillet_rad = 3.0         # mm

plate = cq.Workplane("XY").box(plate_length, plate_width, plate_thick)
plate = plate.faces(">Z").workplane().circle(center_hole / 2.0).cutThruAll()
plate = plate.faces(">Z").workplane().rect(hole_spacing, hole_spacing, forConstruction=True).vertices().circle(hole_dia / 2.0).cutThruAll()
plate = plate.edges("|Z").fillet(fillet_rad)
result = plate
""",
    },
    {
        "prompt": "Create a flanged pipe coupling with 50mm inner bore, 65mm outer tube, 100mm flange diameter, 10mm flange thickness, and 4 bolt holes.",
        "think": "1. Base circular flange: 100mm dia, 10mm thickness on XY.\n2. Tube body: 65mm dia, 40mm height extruded from flange.\n3. Bore inner channel: 50mm dia through all.\n4. Flange bolt circle: 4x 8mm holes on 82mm diameter.",
        "code": """import cadquery as cq

flange_dia = 100.0       # mm
flange_thick = 10.0      # mm
tube_dia = 65.0          # mm
tube_height = 40.0       # mm
bore_dia = 50.0          # mm
bolt_pcd = 82.0          # mm
bolt_dia = 8.0           # mm

flange = cq.Workplane("XY").circle(flange_dia / 2.0).extrude(flange_thick)
tube = cq.Workplane("XY").workplane(offset=flange_thick).circle(tube_dia / 2.0).extrude(tube_height)
coupling = flange.union(tube)
coupling = coupling.faces(">Z").workplane().circle(bore_dia / 2.0).cutThruAll()
coupling = coupling.faces("<Z").workplane().polarArray(bolt_pcd / 2.0, 0, 360, 4).circle(bolt_dia / 2.0).cutThruAll()
result = coupling
""",
    },
]


def format_chatml_example(item: Dict[str, str]) -> Dict[str, List[Dict[str, str]]]:
    """Formats an item into ChatML message structure with <think> and <code> tags."""
    content = f"<think>\n{item['think'].strip()}\n</think>\n<code>\n{item['code'].strip()}\n</code>"
    return {
        "messages": [
            {
                "role": "system",
                "content": "You are a CAD Kernel Engineer. Convert natural language mechanical requests into executable Python CadQuery scripts.",
            },
            {"role": "user", "content": item["prompt"]},
            {"role": "assistant", "content": content},
        ]
    }


def main():
    output_dir = Path(__file__).resolve().parent / "data"
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / "cadforge_cot_train.jsonl"

    count = 0
    with open(out_file, "w", encoding="utf-8") as f:
        for item in SYNTHETIC_DATASET:
            record = format_chatml_example(item)
            f.write(json.dumps(record) + "\n")
            count += 1

    print(f"[CADForge Dataset] Formatted {count} ChatML CoT samples at: {out_file}")


if __name__ == "__main__":
    main()
