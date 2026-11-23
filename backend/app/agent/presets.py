from typing import Dict

PRESET_MODELS: Dict[str, Dict[str, str]] = {
    "spur_gear": {
        "title": "Parametric Involute Spur Gear",
        "category": "Transmission",
        "description": "Standard 20-tooth spur gear with center shaft bore, keyway, and pitch diameter.",
        "prompt": "Create a parametric spur gear with 20 teeth, module 2.0, face width 15mm, and a 12mm keyed bore.",
        "code": '''import cadquery as cq
import math

# --- Geometric Parameters ---
num_teeth = 20           # count
module_val = 2.0         # mm
face_width = 15.0        # mm
bore_diameter = 12.0     # mm
pressure_angle = 20.0    # deg
key_width = 3.0          # mm
key_depth = 1.5          # mm

# --- Pitch & Dedendum Calculations ---
pitch_dia = module_val * num_teeth
addendum = module_val
dedendum = 1.25 * module_val
outer_dia = pitch_dia + (2.0 * addendum)
root_dia = max(4.0, pitch_dia - (2.0 * dedendum))

# Base blank cylinder
blank = cq.Workplane("XY").circle(outer_dia / 2.0).extrude(face_width)

# Cut tooth spaces around perimeter using vector polar array (sub-second single-pass boolean)
cutter_w = (math.pi * module_val) / 2.0
cutter_depth = addendum + dedendum

gear = (
    blank.faces(">Z")
    .workplane()
    .polarArray(pitch_dia / 2.0, 0, 360, int(num_teeth))
    .rect(cutter_depth, cutter_w)
    .cutThruAll()
)

# Cut center bore and keyway
gear = gear.faces(">Z").workplane().circle(bore_diameter / 2.0).cutThruAll()
gear = (
    gear.faces(">Z")
    .workplane()
    .moveTo(0, bore_diameter / 2.0)
    .rect(key_width, key_depth * 2.0)
    .cutThruAll()
)

result = gear
''',
    },
    "bearing_housing": {
        "title": "Flanged Bearing Housing",
        "category": "Bearings & Mounts",
        "description": "4-bolt flanged bearing housing unit with internal bearing shoulder and retention stop.",
        "prompt": "Design a 4-bolt flanged bearing housing for a 52mm OD bearing with 72mm bolt circle.",
        "code": '''import cadquery as cq

# --- Geometric Parameters ---
bearing_dia = 52.0       # mm
bearing_depth = 15.0     # mm
flange_dia = 90.0        # mm
flange_thick = 10.0      # mm
boss_dia = 64.0          # mm
boss_height = 20.0       # mm
through_bore = 40.0      # mm
bolt_hole_dia = 6.5      # mm
bolt_circle_dia = 72.0   # mm
fillet_radius = 2.0      # mm

# 1. Base Flange Plate
housing = cq.Workplane("XY").circle(flange_dia / 2.0).extrude(flange_thick)
housing = housing.faces("<Z").edges().fillet(fillet_radius)

# 2. Main Boss
boss = cq.Workplane("XY").workplane(offset=flange_thick).circle(boss_dia / 2.0).extrude(boss_height)
housing = housing.union(boss)

# 3. Bearing Pocket and Through Bore
total_h = flange_thick + boss_height
housing = housing.faces(">Z").workplane().circle(bearing_dia / 2.0).cutBlind(-bearing_depth)
housing = housing.faces("<Z").workplane().circle(through_bore / 2.0).cutThruAll()

# 4. 4-Hole Bolt Circle on Flange
housing = (
    housing.faces("<Z")
    .workplane()
    .polarArray(bolt_circle_dia / 2.0, 0, 360, 4)
    .circle(bolt_hole_dia / 2.0)
    .cutThruAll()
)

result = housing
''',
    },
    "nema17_mount": {
        "title": "NEMA-17 Stepper Motor Mount",
        "category": "Motion & Robotics",
        "description": "Precision right-angle mounting bracket for NEMA-17 stepper motor with slotted chassis slots.",
        "prompt": "Create a rigid right-angle NEMA-17 stepper motor mount with slotted mounting holes and heat dissipation cutout.",
        "code": '''import cadquery as cq

# --- Geometric Parameters ---
face_width = 42.3        # mm (standard NEMA-17)
face_height = 42.3       # mm
plate_thick = 4.0        # mm
center_hole = 22.5       # mm (boss clearance)
hole_spacing = 31.0      # mm
bolt_dia = 3.5           # mm (M3 clearance)
base_depth = 35.0        # mm
reinforce_rib = 3.0      # mm

# 1. Right Angle L-Profile Base
vert_plate = cq.Workplane("XY").box(face_width, plate_thick, face_height)
horiz_plate = (
    cq.Workplane("XY")
    .workplane(offset=-face_height / 2.0 + plate_thick / 2.0)
    .moveTo(0, base_depth / 2.0 - plate_thick / 2.0)
    .box(face_width, base_depth, plate_thick)
)
bracket = vert_plate.union(horiz_plate)

# 2. Motor Pilot Hole
bracket = bracket.faces(">Y").workplane().circle(center_hole / 2.0).cutThruAll()

# 3. 4x M3 Mounting Holes (31mm square pattern)
bracket = (
    bracket.faces(">Y")
    .workplane()
    .rect(hole_spacing, hole_spacing, forConstruction=True)
    .vertices()
    .circle(bolt_dia / 2.0)
    .cutThruAll()
)

# 4. Chassis Base Mounting Slots
bracket = (
    bracket.faces("<Z")
    .workplane()
    .pushPoints([(-12.0, 15.0), (12.0, 15.0)])
    .rect(4.0, 10.0)
    .cutThruAll()
)

result = bracket
''',
    },
    "l_bracket": {
        "title": "Countersunk Heavy-Duty L-Bracket",
        "category": "Structural Fasteners",
        "description": "Right-angle bracket with countersunk screw holes and structural fillets for machine framing.",
        "prompt": "Build a heavy-duty 50x50mm structural L-bracket, 30mm wide, 5mm thick with M5 countersunk holes.",
        "code": '''import cadquery as cq

# --- Geometric Parameters ---
leg_length = 50.0        # mm
leg_width = 30.0         # mm
thickness = 5.0          # mm
hole_dia = 5.5           # mm (M5 clearance)
csk_dia = 10.0           # mm
csk_angle = 90.0         # deg
fillet_rad = 2.0         # mm

# 1. Base L Profile Extrusion
profile = (
    cq.Workplane("YZ")
    .lineTo(0, leg_length)
    .lineTo(thickness, leg_length)
    .lineTo(thickness, thickness)
    .lineTo(leg_length, thickness)
    .lineTo(leg_length, 0)
    .close()
    .extrude(leg_width)
)

# 2. Countersunk Mounting Hole on Vertical Leg
bracket = (
    profile.faces("<X")
    .workplane()
    .moveTo(leg_width / 2.0, leg_length * 0.65)
    .cskHole(hole_dia, csk_dia, csk_angle)
)

# 3. Countersunk Mounting Hole on Horizontal Leg
bracket = (
    bracket.faces("<Z")
    .workplane()
    .moveTo(leg_width / 2.0, leg_length * 0.65)
    .cskHole(hole_dia, csk_dia, csk_angle)
)

# 4. Outer Fillet for Safe Handling
bracket = bracket.edges("|X and >Z").fillet(fillet_rad)

result = bracket
''',
    },
    "heatsink": {
        "title": "Extruded Fin Heat Sink Enclosure",
        "category": "Thermal & Electronics",
        "description": "High-efficiency thermal heat sink with dense vertical convection fins and PCB mounting lugs.",
        "prompt": "Create an extruded aluminum heat sink with 8 cooling fins, 80x50mm base, 20mm fin height.",
        "code": '''import cadquery as cq

# --- Geometric Parameters ---
base_length = 80.0       # mm
base_width = 50.0        # mm
base_thick = 4.0         # mm
fin_height = 20.0        # mm
fin_thick = 2.0          # mm
num_fins = 8             # count
mount_hole_dia = 3.5     # mm

# 1. Solid Base Plate
heatsink = cq.Workplane("XY").box(base_length, base_width, base_thick)

# 2. Array of Cooling Fins on Top Face (single-pass pushPoints array)
fin_spacing = (base_width - (num_fins * fin_thick)) / max(1, num_fins - 1)
start_y = -(base_width / 2.0) + (fin_thick / 2.0)
fin_points = [(0, start_y + i * (fin_thick + fin_spacing)) for i in range(int(num_fins))]

fins = (
    cq.Workplane("XY")
    .workplane(offset=base_thick / 2.0)
    .pushPoints(fin_points)
    .box(base_length, fin_thick, fin_height, centered=(True, True, False))
)
heatsink = heatsink.union(fins)

# 3. Corner Mounting Holes for PCB Standoffs
heatsink = (
    heatsink.faces("<Z")
    .workplane()
    .rect(base_length - 12.0, base_width - 12.0, forConstruction=True)
    .vertices()
    .circle(mount_hole_dia / 2.0)
    .cutThruAll()
)

result = heatsink
''',
    },
    "bbb_chip_two_layer": {
        "title": "BBB-on-Chip (Exact Reference Image Replica)",
        "category": "BioMEMS & Microfluidics",
        "description": "Two-layer straight channel BBB-on-chip with mixed port orientation matching reference: L=10mm, W=4mm, wc=0.5mm, vertical V-IN/V-OUT, side B-IN/B-OUT, 0.4um PET membrane, and sealing O-rings.",
        "prompt": "Replicate the BBB-on-chip design: two-layer straight channel with mixed port orientation, L=10mm, W=4mm, wc=0.5mm, vertical ports V-IN and V-OUT, side-facing ports B-IN and B-OUT, 0.4um PET membrane, and sealing O-rings.",
        "code": '''import cadquery as cq

# --- Geometric & Microfluidic Parameters from Reference Image ---
chip_length = 28.0           # mm (PDMS chip length along X)
chip_width = 16.0            # mm (PDMS chip width along Y)
top_pdms_thick = 3.0         # mm (PDMS top vascular layer thickness)
bottom_pdms_thick = 3.0      # mm (PDMS bottom brain-side layer thickness)
membrane_thick = 0.05        # mm (CAD visual representation; physical spec = 0.4 um)
oring_thick = 0.4            # mm (sealing gasket thickness)

# --- Micro-Channel & Cell Chamber (Panel D Measurements) ---
chamber_length = 10.0        # mm (L = 10 mm central cell chamber length)
chamber_width = 4.0          # mm (W = 4 mm expanded cell chamber width)
lead_channel_w = 0.5         # mm (wc = 0.5 mm connecting channel width)
channel_depth = 0.4          # mm (micro-channel etch depth in PDMS)

# --- Mixed Port Orientation (Panels B & C Specs) ---
port_spacing = 18.0          # mm (vertical vascular ports V-IN to V-OUT spacing)
vertical_port_dia = 2.0      # mm (vertical port tube outer diameter)
vertical_port_inner = 0.8    # mm (vertical port fluidic lumen inner diameter)
vertical_port_h = 3.0        # mm (vertical port tube height above PDMS)
lateral_port_dia = 1.6       # mm (lateral side-facing port outer diameter)
lateral_port_inner = 0.8     # mm (lateral side-facing port lumen inner diameter)
lateral_port_len = 4.0       # mm (lateral port tube protrusion length)
exploded_view = 0.0          # toggle (0.0 = assembled 3D view, 1.0 = exploded view)


def build_top_pdms():
    """PDMS Top layer (Vascular channel with vertical inlet/outlet ports)."""
    base = (
        cq.Workplane("XY")
        .box(chip_length, chip_width, top_pdms_thick)
        .edges("|Z").fillet(2.0)
        # Recessed hollow cell chamber (L=10, W=4, wc=0.5) on bottom mating face (<Z)
        .faces("<Z").workplane()
        .slot2D(chamber_length, chamber_width)
        .cutBlind(-channel_depth)
        .faces("<Z").workplane()
        .rect(port_spacing, lead_channel_w)
        .cutBlind(-channel_depth)
        # O-ring sealing groove recess around chamber
        .faces("<Z").workplane()
        .slot2D(chamber_length + 3.8, chamber_width + 2.8)
        .cutBlind(-oring_thick / 2.0)
    )
    # Vertical port tube bosses (V-IN and V-OUT)
    tubes = (
        cq.Workplane("XY")
        .workplane(offset=top_pdms_thick / 2.0)
        .pushPoints([(-port_spacing / 2.0, 0), (port_spacing / 2.0, 0)])
        .circle(vertical_port_dia / 2.0)
        .extrude(vertical_port_h)
    )
    fused = base.union(tubes)
    # Fluidic lumens drilled through bosses into channel
    lumens = (
        cq.Workplane("XY")
        .workplane(offset=-top_pdms_thick / 2.0)
        .pushPoints([(-port_spacing / 2.0, 0), (port_spacing / 2.0, 0)])
        .circle(vertical_port_inner / 2.0)
        .extrude(top_pdms_thick + vertical_port_h + 1.0)
    )
    return fused.cut(lumens)


def build_top_oring():
    """O-ring gasket (Sealing) for top vascular layer."""
    return (
        cq.Workplane("XY")
        .slot2D(chamber_length + 3.6, chamber_width + 2.6)
        .extrude(oring_thick)
        .faces(">Z").workplane()
        .slot2D(chamber_length + 2.4, chamber_width + 1.4)
        .cutThruAll()
    )


def build_pet_membrane():
    """PET porous membrane (0.4 um physical specification) selective barrier."""
    return (
        cq.Workplane("XY")
        .slot2D(chamber_length + 2.0, chamber_width + 1.2)
        .extrude(membrane_thick)
    )


def build_bottom_oring():
    """O-ring gasket (Sealing) for bottom brain-side layer."""
    return (
        cq.Workplane("XY")
        .slot2D(chamber_length + 3.6, chamber_width + 2.6)
        .extrude(oring_thick)
        .faces(">Z").workplane()
        .slot2D(chamber_length + 2.4, chamber_width + 1.4)
        .cutThruAll()
    )


def build_bottom_pdms():
    """PDMS Bottom layer (Brain-side channel with side-facing ports B-IN and B-OUT)."""
    base = (
        cq.Workplane("XY")
        .box(chip_length, chip_width, bottom_pdms_thick)
        .edges("|Z").fillet(2.0)
        # Recessed brain-side cell chamber on top mating face (>Z)
        .faces(">Z").workplane()
        .slot2D(chamber_length, chamber_width)
        .cutBlind(-channel_depth)
        .faces(">Z").workplane()
        .rect(chip_length, lead_channel_w)
        .cutBlind(-channel_depth)
        # O-ring sealing groove recess around chamber
        .faces(">Z").workplane()
        .slot2D(chamber_length + 3.8, chamber_width + 2.8)
        .cutBlind(-oring_thick / 2.0)
    )
    # Lateral horizontal port tubes (B-IN and B-OUT) on -X and +X faces
    tube_l = cq.Workplane("YZ").workplane(offset=-chip_length / 2.0).circle(lateral_port_dia / 2.0).extrude(-lateral_port_len)
    tube_r = cq.Workplane("YZ").workplane(offset=chip_length / 2.0).circle(lateral_port_dia / 2.0).extrude(lateral_port_len)
    fused = base.union(tube_l).union(tube_r)
    # Fluidic lumens drilled through side ports into channel
    bore_l = cq.Workplane("YZ").workplane(offset=-chip_length / 2.0 - lateral_port_len - 1.0).circle(lateral_port_inner / 2.0).extrude(lateral_port_len + 3.0)
    bore_r = cq.Workplane("YZ").workplane(offset=chip_length / 2.0 + lateral_port_len + 1.0).circle(lateral_port_inner / 2.0).extrude(-lateral_port_len - 3.0)
    return fused.cut(bore_l).cut(bore_r)


def build_assembly(exploded=False):
    """Assembles all layers matching Panel A (exploded) or Panel B (assembled 3D view)."""
    assy = cq.Assembly(name="BBB_on_Chip_Two_Layer")
    gap = 8.0 if (exploded or exploded_view > 0.5) else 0.0

    z_bot = 0.0
    z_bot_oring = z_bot + bottom_pdms_thick / 2.0 + (gap * 0.5)
    z_mem = z_bot_oring + oring_thick + (gap * 0.5)
    z_top_oring = z_mem + membrane_thick + (gap * 0.5)
    z_top = z_top_oring + oring_thick + top_pdms_thick / 2.0 + (gap * 0.5)

    assy.add(build_bottom_pdms(), name="PDMS_Bottom_Layer_Brain", loc=cq.Location(cq.Vector(0, 0, z_bot)), color=cq.Color(0.7, 0.88, 1.0, 0.7))
    assy.add(build_bottom_oring(), name="Bottom_O_Ring_Gasket", loc=cq.Location(cq.Vector(0, 0, z_bot_oring)), color=cq.Color(0.12, 0.12, 0.12, 1.0))
    assy.add(build_pet_membrane(), name="PET_Porous_Membrane_0_4um", loc=cq.Location(cq.Vector(0, 0, z_mem)), color=cq.Color(0.98, 0.98, 0.95, 0.92))
    assy.add(build_top_oring(), name="Top_O_Ring_Gasket", loc=cq.Location(cq.Vector(0, 0, z_top_oring)), color=cq.Color(0.12, 0.12, 0.12, 1.0))
    assy.add(build_top_pdms(), name="PDMS_Top_Layer_Vascular", loc=cq.Location(cq.Vector(0, 0, z_top)), color=cq.Color(1.0, 0.75, 0.8, 0.7))

    return assy


result = build_assembly(exploded=(exploded_view > 0.5))
''',
    },
    "bbb_microfluidic": {
        "title": "BBB Microfluidic PMMA Fixture",
        "category": "BioMEMS & Microfluidics",
        "description": "5-layer PMMA-PDMS Blood-Brain Barrier (BBB) microfluidic chip with vertical vascular ports, lateral brain ports, 0.4um PET membrane, and M3 fasteners.",
        "prompt": "Create a 5-layer PMMA fixture for a Blood-Brain Barrier (BBB) microfluidic chip with 4 M3 corner screws, 2 vertical vascular ports, and 2 lateral brain ports.",
        "code": '''import cadquery as cq

# --- Blood-Brain Barrier (BBB) Chip & PMMA Fixture Parameters ---
plate_length = 75.0          # mm (overall fixture length)
plate_width = 45.0           # mm (overall fixture width)
top_pmma_thick = 4.0         # mm (upper clamping acrylic plate thickness)
bottom_pmma_thick = 4.0      # mm (lower base acrylic plate thickness)
top_pdms_thick = 2.5         # mm (vascular PDMS layer thickness)
bottom_pdms_thick = 2.5      # mm (brain-side PDMS layer thickness)
membrane_thick = 0.1         # mm (CAD visual representation; physical spec = 0.4 um)

# --- Fastener Parameters (4x Corner M3 Screws & Nuts) ---
screw_spacing_x = 62.0       # mm (center-to-center hole distance along X)
screw_spacing_y = 32.0       # mm (center-to-center hole distance along Y)
screw_hole_dia = 3.4         # mm (M3 clearance through-hole diameter)
screw_head_dia = 5.5         # mm (M3 socket cap screw head diameter)
screw_head_h = 3.0           # mm (screw head height)
screw_shaft_len = 18.0       # mm (screw threaded shaft length)

# --- Microfluidic Port Parameters ---
port_spacing = 20.0          # mm (vascular inlet/outlet port center-to-center spacing)
vertical_port_dia = 2.4      # mm (vascular port tube outer diameter)
vertical_port_inner = 1.0    # mm (vascular port fluidic lumen inner diameter)
vertical_port_h = 4.5        # mm (vertical port protrusion height above PDMS)
lateral_port_dia = 2.0       # mm (brain-side lateral port outer diameter)
lateral_port_inner = 0.8     # mm (brain-side lateral port lumen inner diameter)
cutout_w = 6.0               # mm (PMMA base lateral tubing cutout width)
cutout_h = 2.5               # mm (PMMA base lateral tubing cutout height)

# --- Micro-Channel & Cell Chamber Parameters (Panel D Reference) ---
chamber_length = 10.0        # mm (expanded cell culture chamber length L = 10mm)
chamber_width = 4.0          # mm (expanded cell culture chamber width W = 4mm)
channel_w = 0.5              # mm (connecting channel width wc = 0.5mm)
channel_depth = 0.5          # mm (micro-channel etch depth in PDMS)
exploded_view = 0.0          # toggle (0.0 = assembled, 1.0 = exploded view)


def build_top_pmma():
    """Component 1: Top PMMA clamping plate with 4 corner holes and 2 vertical fluid port holes."""
    return (
        cq.Workplane("XY")
        .rect(plate_length, plate_width)
        .extrude(top_pmma_thick)
        .edges("|Z").fillet(3.0)
        .faces(">Z").workplane()
        .rect(screw_spacing_x, screw_spacing_y, forConstruction=True)
        .vertices().circle(screw_hole_dia / 2.0).cutThruAll()
        .faces(">Z").workplane()
        .pushPoints([(-port_spacing / 2.0, 0), (port_spacing / 2.0, 0)])
        .circle((vertical_port_dia + 0.6) / 2.0).cutThruAll()
    )


def build_top_pdms():
    """Component 2: Top PDMS vascular layer with cell chamber recess and 2 vertical fluid access ports."""
    layer = (
        cq.Workplane("XY")
        .rect(plate_length, plate_width)
        .extrude(top_pdms_thick)
        .edges("|Z").fillet(2.5)
        .faces(">Z").workplane()
        .rect(screw_spacing_x, screw_spacing_y, forConstruction=True)
        .vertices().circle(screw_hole_dia / 2.0).cutThruAll()
        .faces("<Z").workplane()
        .slot2D(chamber_length, chamber_width)
        .cutBlind(-channel_depth)
        .faces("<Z").workplane()
        .moveTo(-port_spacing / 2.0, 0).lineTo(port_spacing / 2.0, 0)
        .rect(port_spacing, channel_w)
        .cutBlind(-channel_depth)
        .faces(">Z").workplane()
        .pushPoints([(-port_spacing / 2.0, 0), (port_spacing / 2.0, 0)])
        .circle(vertical_port_inner / 2.0).cutThruAll()
    )
    tubes = (
        cq.Workplane("XY")
        .workplane(offset=top_pdms_thick)
        .pushPoints([(-port_spacing / 2.0, 0), (port_spacing / 2.0, 0)])
        .circle(vertical_port_dia / 2.0)
        .circle(vertical_port_inner / 2.0)
        .extrude(vertical_port_h)
    )
    return layer.union(tubes)


def build_pet_membrane():
    """Component 3: PET porous membrane (0.4 um physical) positioned between vascular and brain layers."""
    return (
        cq.Workplane("XY")
        .rect(chamber_length + 6.0, chamber_width + 4.0)
        .extrude(membrane_thick)
        .edges("|Z").fillet(2.0)
    )


def build_bottom_pdms():
    """Component 4: Bottom PDMS brain-side layer with cell chamber recess and 2 lateral fluid ports."""
    layer = (
        cq.Workplane("XY")
        .rect(plate_length, plate_width)
        .extrude(bottom_pdms_thick)
        .edges("|Z").fillet(2.5)
        .faces(">Z").workplane()
        .rect(screw_spacing_x, screw_spacing_y, forConstruction=True)
        .vertices().circle(screw_hole_dia / 2.0).cutThruAll()
        .faces(">Z").workplane()
        .slot2D(chamber_length, chamber_width)
        .cutBlind(-channel_depth)
        .faces(">Z").workplane()
        .moveTo(-port_spacing / 2.0, 0).lineTo(port_spacing / 2.0, 0)
        .rect(port_spacing, channel_w)
        .cutBlind(-channel_depth)
    )
    lat_tube_l = 8.0
    t_left = (
        cq.Workplane("YZ")
        .workplane(offset=-plate_length / 2.0)
        .circle(lateral_port_dia / 2.0)
        .extrude(-lat_tube_l)
        .translate((0, 0, bottom_pdms_thick / 2.0))
    )
    t_right = (
        cq.Workplane("YZ")
        .workplane(offset=plate_length / 2.0)
        .circle(lateral_port_dia / 2.0)
        .extrude(lat_tube_l)
        .translate((0, 0, bottom_pdms_thick / 2.0))
    )
    base_solid = layer.val().Solids()[0]
    fused = base_solid.fuse(t_left.val()).fuse(t_right.val())
    return cq.Workplane(fused)


def build_bottom_pmma():
    """Component 5: Bottom PMMA plate with 4 corner holes and lateral tubing-access cutouts."""
    return (
        cq.Workplane("XY")
        .rect(plate_length, plate_width)
        .extrude(bottom_pmma_thick)
        .edges("|Z").fillet(3.0)
        .faces(">Z").workplane()
        .rect(screw_spacing_x, screw_spacing_y, forConstruction=True)
        .vertices().circle(screw_hole_dia / 2.0).cutThruAll()
        .faces(">Z").workplane()
        .pushPoints([(-plate_length / 2.0, 0), (plate_length / 2.0, 0)])
        .rect(cutout_w * 2.0, cutout_w)
        .cutBlind(-cutout_h)
    )


def build_screw():
    """Independent M3 socket head cap screw."""
    return (
        cq.Workplane("XY")
        .circle(screw_head_dia / 2.0).extrude(screw_head_h)
        .faces("<Z").workplane().circle(3.0 / 2.0).extrude(screw_shaft_len)
        .faces(">Z").workplane().polygon(6, 2.5).cutBlind(-1.8)
    )


def build_nut():
    """Independent M3 hexagonal nut."""
    return (
        cq.Workplane("XY")
        .polygon(6, 5.5).extrude(2.4)
        .faces(">Z").workplane().circle(3.0 / 2.0).cutThruAll()
    )


def build_assembly(exploded=False):
    """Assembles all 5 layers, 4 corner screws, and 4 nuts into a unified CadQuery Assembly."""
    assy = cq.Assembly(name="BBB_Microfluidic_Fixture")
    gap = 14.0 if (exploded or exploded_view > 0.5) else 0.0

    z_bot_pmma = 0.0
    z_bot_pdms = bottom_pmma_thick + gap
    z_membrane = z_bot_pdms + bottom_pdms_thick + gap * 0.5
    z_top_pdms = z_bot_pdms + bottom_pdms_thick + (gap if (exploded or exploded_view > 0.5) else 0.0)
    z_top_pmma = z_top_pdms + top_pdms_thick + gap

    assy.add(build_bottom_pmma(), name="Bottom_PMMA_Plate", loc=cq.Location(cq.Vector(0, 0, z_bot_pmma)), color=cq.Color(0.85, 0.92, 1.0, 0.4))
    assy.add(build_bottom_pdms(), name="Bottom_PDMS_Brain_Layer", loc=cq.Location(cq.Vector(0, 0, z_bot_pdms)), color=cq.Color(0.7, 0.88, 1.0, 0.65))
    assy.add(build_pet_membrane(), name="PET_Porous_Membrane", loc=cq.Location(cq.Vector(0, 0, z_membrane)), color=cq.Color(0.98, 0.98, 0.95, 0.9))
    assy.add(build_top_pdms(), name="Top_PDMS_Vascular_Layer", loc=cq.Location(cq.Vector(0, 0, z_top_pdms)), color=cq.Color(1.0, 0.75, 0.8, 0.65))
    assy.add(build_top_pmma(), name="Top_PMMA_Plate", loc=cq.Location(cq.Vector(0, 0, z_top_pmma)), color=cq.Color(0.85, 0.92, 1.0, 0.4))

    screw_z = z_top_pmma + top_pmma_thick + (gap * 1.5 if (exploded or exploded_view > 0.5) else 0.0)
    nut_z = z_bot_pmma - 2.4 - (gap * 1.5 if (exploded or exploded_view > 0.5) else 0.0)

    for i, (sx, sy) in enumerate([
        (-screw_spacing_x / 2.0, -screw_spacing_y / 2.0),
        (-screw_spacing_x / 2.0, screw_spacing_y / 2.0),
        (screw_spacing_x / 2.0, -screw_spacing_y / 2.0),
        (screw_spacing_x / 2.0, screw_spacing_y / 2.0),
    ]):
        assy.add(build_screw(), name=f"Screw_{i+1}", loc=cq.Location(cq.Vector(sx, sy, screw_z)), color=cq.Color(0.75, 0.78, 0.82, 1.0))
        assy.add(build_nut(), name=f"Nut_{i+1}", loc=cq.Location(cq.Vector(sx, sy, nut_z)), color=cq.Color(0.82, 0.75, 0.6, 1.0))

    return assy


result = build_assembly(exploded=(exploded_view > 0.5))
''',
    },
}
