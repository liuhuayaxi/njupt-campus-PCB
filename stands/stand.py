"""NJUPT minimal desk stands. All measurements are mm. numpy + manifold3d 4.x."""
import argparse
import itertools
import json
import math
from pathlib import Path
import struct

import manifold3d as m3d
import numpy as np


BOARD_WIDTH = 61.092
BOARD_HEIGHT = 88.981
BOARD_RADIUS = 3.0
BOARD_THICKNESS = 1.60
PCB_EDGE_CLEARANCE = 0.30  # each side
PCB_SLOT = 2.10
DEPTH = 5.60
FIT = 0.22  # socket clearance per face
ORIENTATIONS = {
    "portrait": (BOARD_WIDTH, BOARD_HEIGHT),
    "landscape": (BOARD_HEIGHT, BOARD_WIDTH),
}


def arc(cx, cy, rx, ry, start, end, divisions):
    return [(cx + rx * math.cos(a), cy + ry * math.sin(a))
            for a in np.linspace(math.radians(start), math.radians(end), divisions + 1)]


def rounded_rect(width, bottom, top, radius, center_x=0.0):
    right, left = center_x + width / 2, center_x - width / 2
    return (arc(right - radius, bottom + radius, radius, radius, -90, 0, 12)
            + arc(right - radius, top - radius, radius, radius, 0, 90, 12)
            + arc(left + radius, top - radius, radius, radius, 90, 180, 12)
            + arc(left + radius, bottom + radius, radius, radius, 180, 270, 12))


def loft(sections):
    """Join matching CCW profiles and cap the two ends."""
    contours = [np.asarray(loop, dtype=np.float64) for _, loop in sections]
    count = len(contours[0])
    vertices = np.vstack([np.column_stack((loop, np.full(count, z)))
                          for (z, _), loop in zip(sections, contours)])
    faces = []
    for level in range(len(sections) - 1):
        for i in range(count):
            a = level * count + i
            b = level * count + (i + 1) % count
            faces.extend(((a, b, b + count), (a, b + count, a + count)))
    for top in (False, True):
        for tri in m3d.triangulate([contours[-1 if top else 0]]):
            faces.append(tuple(tri + count * (len(sections) - 1)) if top else tuple(tri[::-1]))
    solid = m3d.Manifold(m3d.Mesh64(vertices, np.array(faces, dtype=np.uint64)))
    if solid.status() != m3d.Error.NoError or solid.is_empty():
        raise ValueError(f"Could not loft a solid: {solid.status()}")
    return solid


def box(x0, x1, y0, y1, z0, z1):
    return m3d.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def board(w, h, orientation, clearance=0):
    middle = 0
    edge = clearance
    loop = rounded_rect(w + 2 * edge, -h / 2 - edge, h / 2 + edge, BOARD_RADIUS + edge)
    thickness = BOARD_THICKNESS + clearance
    result = loft([(middle - thickness / 2, loop), (middle + thickness / 2, loop)])
    if clearance:
        return result, None
    if orientation == "portrait":
        hole = (-w / 2 + 3.863, h / 2 - 3.714)
    else:
        hole = (-w / 2 + 3.714, -h / 2 + 3.863)
    bore = m3d.Manifold.cylinder(DEPTH + 2, 1.53, quality=64).translate((*hole, -DEPTH / 2 - 1))
    return result - bore, hole


def arrays(part):
    mesh = part.to_mesh64()
    return mesh.vert_properties[:, :3], mesh.tri_verts


def write_stl(part, path):
    vertices, faces = arrays(part)
    vertices = vertices.copy()
    vertices[:, :2] -= (vertices[:, :2].max(axis=0) + vertices[:, :2].min(axis=0)) / 2
    vertices[:, 2] -= vertices[:, 2].min()
    triangles = vertices[faces]
    normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    records = np.zeros(len(faces), dtype=[("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attribute", "<u2")])
    records["normal"], records["vertices"] = normal, triangles
    with path.open("wb") as file:
        file.write(b"NJUPT PCB desk display | millimetres".ljust(80, b"\0"))
        file.write(struct.pack("<I", len(faces)))
        file.write(records.tobytes())


def dock(tilt, height, offset, bottom):
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return ((1, 0, 0, 0), (0, s, -c, offset - s * bottom), (0, c, s, height - c * bottom))


def shell(profile, radius):
    # 45 degree first layer bevel, rounded top edge.
    z0, z1 = -DEPTH / 2, DEPTH / 2
    rim = [(z0, radius * .62), (z0 + radius * .62, 0)]
    rim.extend((z1 - radius + radius * math.sin(a), radius * (1 - math.cos(a)))
               for a in np.linspace(0, math.pi / 2, 8))
    return loft([(z, profile(cut)) for z, cut in rim])


def channel(w, h, opening, lip):
    # Straight slot through one end. Sloping flanks keep the visible lip printable.
    back, front = -PCB_SLOT / 2, PCB_SLOT / 2
    gap = PCB_EDGE_CLEARANCE
    side = gap + lip
    levels = [(-DEPTH / 2 - .1, -lip + .38), (-DEPTH / 2 + .28, -lip),
              (back - side, -lip), (back, gap), (front, gap), (front + side, -lip),
              (DEPTH / 2 - .28, -lip), (DEPTH / 2 + .1, -lip + .38)]
    sections = []
    for z, d in levels:
        y_min = -h / 2 - d - (14 if opening == 'bottom' else 0)
        y_max = h / 2 + d + (14 if opening == 'top' else 0)
        sections.append((z, rounded_rect(w + 2 * d, y_min, y_max, BOARD_RADIUS + d)))
    return loft(sections)


def line(w, h):
    # The bottom ends of the slim U disappear entirely inside the plinth.
    edge = 2.10
    half = w / 2 + edge
    b = -h / 2
    tr = dock(8, 6.05, -4.8, b)
    def contour(cut):
        x, y, r = half - cut, h / 2 + edge - cut, BOARD_RADIUS + edge - cut
        return ([(x, b - 4.55 + cut)] + arc(x-r, y-r, r, r, 0, 90, 20)
                + arc(-x+r, y-r, r, r, 90, 180, 20) + [(-x, b - 4.55 + cut)])
    bezel = shell(contour, .44) - channel(w, h, 'bottom', .74)
    levels = [(0, 1.9), (1.45, .45), (1.95, .1), (2.38, 0)]
    levels.extend((5.45 + 1.55 * math.sin(a), 1.55 * (1 - math.cos(a)))
                  for a in np.linspace(0, math.pi/2, 12))
    base = loft([(z, rounded_rect(w + 11.6 - 2*d, -18.5 + d, 18.5 - d, 8.1 - d))
                 for z, d in levels])
    # Separate blind pockets for the two rails, connected by a shallow seat for the board.
    gap = DEPTH / 2 + FIT
    for x in [-1, 1]:
        pocket = box(w/2 - 1.05, half + FIT, b - 4.55, b + 4, -gap, gap)
        base -= (pocket if x > 0 else pocket.mirror((1,0,0))).transform(tr)
    base -= box(-w/2, w/2, b, b+4, -PCB_SLOT/2, PCB_SLOT/2).transform(tr)
    return tr, {'01-rim': bezel, '02-slab': base}, 'bottom'


def float_stand(w, h):
    b, rim, neck_half = -h/2, 3.4, 6.9
    tr = dock(6, 27, -3.9, b)
    # One continuous profile: short corner supports, lower rail, radiused neck and tenon.
    def contour(d):
        x, y, r = w/2 + rim - d, b - rim + d, BOARD_RADIUS + rim - d
        k, fillet = neck_half - d, 4.3 + d
        a, t = b - 25.6 + d, b + 15
        rt = 2.75 - d
        return ([(k - .62, a), (k, a + .62)]
                + arc(k+fillet, y-fillet, fillet, fillet, 180, 90, 18)
                + arc(x-r, y+r, r, r, -90, 0, 20)
                + arc(x-rt, t, rt, rt, 0, 90, 16)
                + arc(-x+rt, t, rt, rt, 90, 180, 16)
                + arc(-x+r, y+r, r, r, 180, 270, 20)
                + arc(-k-fillet, y-fillet, fillet, fillet, 90, 0, 18)
                + [(-k, a + .62), (-k + .62, a)])
    frame = shell(contour, .87) - channel(w,h,'top',.85)
    # Small circular platform with a smoothly rolled perimeter.
    profile = [(0,0),(26.0,0),(28.45,2.45)]
    profile += arc(27.6,3.30,1.20,1.20,-45,0,8)[1:]
    profile += arc(25.6,4.15,3.2,3.2,0,90,18)
    profile += [(0,7.35)]
    disc = m3d.Manifold.revolve(m3d.CrossSection([profile]),quality=164)
    block = box(-neck_half-FIT,neck_half+FIT,b-25.6,b-15,-DEPTH/2-FIT,DEPTH/2+FIT)
    return tr, {'01-cradle': frame, '02-disc': disc - block.transform(tr)}, 'top'


def bezier(a, b, c, d, n=28):
    return [(1-t)**3*np.array(a)+3*t*(1-t)**2*np.array(b)+3*t*t*(1-t)*np.array(c)+t**3*np.array(d)
            for t in np.linspace(0,1,n+1)]


def pair(w,h):
    # A pair of identical skids. Their crowns provide rear contact; only a short toe is in front.
    b = -h/2
    tr = dock(13, 4.25, 0, b)
    # Curved side elevation clipped by a capsule in plan. Cross section +X is desk depth.
    side = [(-14,0),(33,0),(33,2.85)]
    side += bezier((31,2.85),(14,2.85),(12,15.65),(4.6,15.65),40)
    side += bezier((4.6,15.65),(3.7,15.65),(2.96,15.3),(2.1,13.35),14)[1:]
    side += [(0,5.73),(-8.65,5.73)]
    side += arc(-8.65,2.38,3.35,3.35,90,180,20)[1:]
    side += [(-14,2.38)]
    outer = m3d.Manifold.extrude(m3d.CrossSection([np.array(side)]), 14).translate((0,0,-7))
    outer = outer.transform(((0,0,1,0),(1,0,0,0),(0,1,0,0)))
    outline = [(z,rounded_rect(11.6-2*d,-11.8+d,31.6-d,5.48-d))
               for z,d in [(0,.72),(.72,0),(17,0)]]
    rail = outer ^ loft(outline)
    bore = box(-9,9,b,b+28,-PCB_SLOT/2, PCB_SLOT/2).transform(tr)
    rail -= bore
    # Reference spacing for the independent legs, measured from board centre.
    dx = round(w*.297,1)
    return tr, {'01-foot-L':rail.translate((-dx,0,0)), '01-foot-R':rail.translate((dx,0,0))}, 'top'


STYLES = {'01-line':line, '02-float':float_stand, '03-pair':pair}


def check(parts, posed, direction, tr, w,h, orientation):
    for name,obj in parts.items():
        if obj.status()!=m3d.Error.NoError or len(obj.decompose())!=1 or obj.volume()<=0:
            raise ValueError(f'Not a solid: {name}, {obj.status()}, {len(obj.decompose())}')
    for a,b in itertools.combinations(posed, 2):
        if (posed[a] ^ posed[b]).volume() > .0001:
            raise ValueError(f'Intersection: {a}, {b}')
    # Check board insertion, and check the frame/board assembly sliding into its base.
    frame, base, pcb = parts.values()
    bare = parts.get('01-foot-L') is not None
    for motion in np.linspace(0, h+12, 27):
        if direction=='bottom':
            tested = frame ^ pcb.translate((0,-motion,0))
        elif bare:
            tested = (frame + base) ^ pcb.translate((0,motion,0)).transform(tr)
        else:
            tested = frame ^ pcb.translate((0,motion,0))
        assert tested.volume()<.0001, ('insertion', motion, tested.volume())
    if not bare:
        for motion in np.linspace(0,10,18):
            tested = (frame+pcb).translate((0,motion,0)).transform(tr) ^ base
            assert tested.volume()<.0001, ('assembly', motion, tested.volume())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'STL')
    parser.add_argument('--scene-data',type=Path)
    args=parser.parse_args()
    scenes={}
    for style, create in STYLES.items():
        for orientation,(w,h) in ORIENTATIONS.items():
            key=style+'/'+orientation
            tr, parts, opening = create(w,h)
            pcb,hole=board(w,h,orientation)
            parts['pcb']=pcb
            pose_keys=['pcb'] if style=='03-pair' else [next(iter(parts)), 'pcb']
            posed={name:obj.transform(tr) if name in pose_keys else obj for name,obj in parts.items()}
            print(key,flush=True)
            check(parts, posed, opening, tr, w,h,orientation)
            folder=args.output/style/('universal' if style=='03-pair' else orientation)
            folder.mkdir(parents=True,exist_ok=True)
            for name,obj in parts.items():
                if name=='pcb' or name=='01-foot-R': continue
                if style=='03-pair':
                    if orientation=='landscape': continue
                    name='foot-print-twice'
                write_stl(obj,folder/(name+'.stl'))
            all_bounds=np.array([obj.bounding_box() for obj in posed.values()])
            dimensions=(all_bounds[:,3:].max(axis=0)-all_bounds[:,:3].min(axis=0)).round(2).tolist()
            print('  mm:',dimensions,flush=True)
            if args.scene_data:
                scenes[key]=dict(transform=tr,pose_keys=pose_keys,dimensions=dimensions,board=[w,h,hole],
                                 parts={name:[a.tolist() for a in arrays(obj)] for name,obj in parts.items()})
    if args.scene_data:
        args.scene_data.write_text(json.dumps(scenes,separators=(',',':')))


if __name__=='__main__':
    main()


