import math
import cadquery as cq

diameter = 120.0       # mm
height = 38.0          # mm
bore_diameter = 16.0   # mm
blade_count = 12       # count
sweep_angle = 58.0     # deg
base_thickness = 7.0   # mm

radius = diameter / 2
hub = radius * 0.28
bore = bore_diameter / 2
base = base_thickness

# Turn the disk, stepped hub, recessed bore and rim grooves in one operation.
profile = [
    (bore + 0.7, 0), (radius - 1, 0), (radius, 1),
    (radius, base * 0.38), (radius - 0.55, base * 0.44),
    (radius - 0.55, base * 0.55), (radius, base * 0.61),
    (radius, base - 0.6), (radius - 0.6, base),
    (hub + 4, base), (hub, base + 4),
    (hub, height - 3.5), (hub - 0.6, height - 2.9),
    (hub * 0.91, height - 2.9), (hub * 0.91, height - 0.7),
    (hub * 0.91 - 0.7, height), (bore + 2.2, height),
    (bore + 1.7, height - 0.5), (bore + 1.7, height - 1.8),
    (bore + 0.5, height - 1.8), (bore, height - 2.3), (bore, 0.7),
]
body = cq.Workplane("XZ").polyline(profile).close().revolve()
body = (body.faces(">Z").workplane()
        .polarArray((hub * 0.91 + bore + 1.7) / 2, 0, 360, 6)
        .cskHole(2.2, 3.1, 90, depth=height * 0.32))

# Loft a backward-swept vane from radial sections, tapering toward the rim.
def vane_section(t):
    r = hub - 0.65 + t * (radius - hub - 0.65)
    a = math.radians(sweep_angle) * (0.35 * t + 0.65 * t**2)
    tip = base + (height - base) * (0.30 + 0.51 * (1 - t)**2)
    half = radius * (0.033 - t * 0.012)
    outline = [(-half, base - 0.4), (half, base - 0.4),
               (half, tip - 0.4), (half - 0.4, tip),
               (-half + 0.4, tip), (-half, tip - 0.4)]
    points = [cq.Vector(r * math.cos(a) - w * math.sin(a),
                        r * math.sin(a) + w * math.cos(a), z) for w, z in outline]
    return cq.Wire.makePolygon(points, close=True)

blade = cq.Solid.makeLoft([vane_section(i / 10) for i in range(11)])
vanes = [blade.rotate((0, 0, 0), (0, 0, 1), i * 360 / blade_count)
         for i in range(blade_count)]
result = body.union(cq.Compound.makeCompound(vanes))
