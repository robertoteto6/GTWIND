"""C3 route-study geometry. Circular fillets never silently reduce their radius.

Solid swept envelopes include the tube lumen conservatively. They describe
space occupied by commercial items, not printable or electrically valid parts.
"""
import math
import numpy as np
import trimesh


def fillet_path(points, radius, spacing=.6):
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 2 or radius <= 0:
        raise ValueError('Puntos/radio inválidos')
    lengths = np.linalg.norm(np.diff(p, axis=0), axis=1)
    if np.min(lengths) < 1e-8:
        raise ValueError('Puntos consecutivos repetidos')
    directions = np.diff(p, axis=0) / lengths[:, None]
    turns = np.zeros(len(p)); trim = np.zeros(len(p))
    for i in range(1, len(p)-1):
        turns[i] = math.acos(float(np.clip(directions[i-1] @ directions[i], -1, 1)))
        if turns[i] > math.pi-1e-6:
            raise ValueError('Retorno de 180 grados: añadir un recorrido de retorno')
        trim[i] = radius * math.tan(turns[i]/2)
    ratios = [lengths[i] / (math.tan(turns[i]/2)+math.tan(turns[i+1]/2))
              for i in range(len(lengths)) if turns[i]+turns[i+1] > 1e-8]
    maximum = min(ratios, default=float('inf'))
    if any(trim[i]+trim[i+1] > lengths[i]+1e-7 for i in range(len(lengths))):
        raise ValueError(f'Radio {radius:g} mm no cabe; máximo de esta polilínea {maximum:.6f} mm')
    samples = [p[0]]; tangents = [directions[0]]; arcs = []
    def straight(a, b, direction):
        distance = np.linalg.norm(b-a)
        for f in np.linspace(0, 1, max(1, math.ceil(distance/spacing))+1)[1:]:
            q = a+(b-a)*f
            if np.linalg.norm(q-samples[-1]) > 1e-8:
                samples.append(q); tangents.append(direction)
    cursor = p[0]
    for i in range(1, len(p)-1):
        u, v = directions[i-1:i+1]; theta = turns[i]
        if theta < 1e-8:
            straight(cursor, p[i], u); cursor = p[i]; continue
        start, end = p[i]-u*trim[i], p[i]+v*trim[i]
        normal = (v-u*math.cos(theta))/math.sin(theta)
        center = start+normal*radius
        axis = np.cross(u, v); axis /= np.linalg.norm(axis)
        radial = start-center
        straight(cursor, start, u)
        count = max(1, math.ceil(radius*theta/spacing), math.ceil(theta/math.radians(4)))
        for angle in np.linspace(0, theta, count+1)[1:]:
            q = center + radial*math.cos(angle) + np.cross(axis, radial)*math.sin(angle)
            tangent = u*math.cos(angle) + np.cross(axis, u)*math.sin(angle)
            samples.append(q); tangents.append(tangent)
        assert np.allclose(samples[-1], end, atol=1e-6)
        arcs.append(dict(vertice=i,radio_mm=radius,angulo_rad=theta,
                         centro_mm=center.tolist(),inicio_mm=start.tolist(),fin_mm=end.tolist()))
        cursor = end
    straight(cursor, p[-1], directions[-1])
    length = float(sum(lengths)-2*sum(trim)+radius*sum(turns))
    return np.asarray(samples), np.asarray(tangents), dict(
        longitud_mm=length,radio_mm=radius,radio_maximo_polilinea_mm=maximum,
        arcos=arcs,paso_maximo_muestreo_mm=spacing,
        error_cuerda_maximo_mm=radius*(1-math.cos(math.radians(2))))


def envelope(points, tangents, diameter, sections=24):
    """Parallel-transport rings; caps make a closed conservative envelope."""
    basis = np.eye(3)[int(np.argmin(np.abs(tangents[0])))]
    normal = np.cross(tangents[0], basis); normal /= np.linalg.norm(normal)
    rings = []; angles = np.linspace(0, 2*math.pi, sections, endpoint=False)
    previous = tangents[0]
    for point, tangent in zip(points, tangents):
        transform = trimesh.geometry.align_vectors(previous, tangent)
        normal = transform[:3, :3] @ normal
        normal -= tangent * (normal @ tangent); normal /= np.linalg.norm(normal)
        binormal = np.cross(tangent, normal)
        rings.extend(point+(diameter/2)*(math.cos(a)*normal+math.sin(a)*binormal) for a in angles)
        previous = tangent
    vertices = np.asarray(rings).tolist()+[points[0].tolist(), points[-1].tolist()]
    faces = []; n = len(points)
    for i in range(n-1):
        for j in range(sections):
            a=i*sections+j; b=i*sections+(j+1)%sections; c=b+sections; d=a+sections
            faces.extend(((a,b,c),(a,c,d)))
    first, last = n*sections, n*sections+1
    for j in range(sections):
        faces.extend(((first,(j+1)%sections,j),
                      (last,(n-1)*sections+j,(n-1)*sections+(j+1)%sections)))
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    if not mesh.is_volume:
        raise ValueError('Envolvente no cerrada')
    return mesh


def intersections(mesh, targets, threshold=.02):
    hits = []
    for name, target in targets.items():
        overlap = np.minimum(mesh.bounds[1], target.bounds[1])-np.maximum(mesh.bounds[0], target.bounds[0])
        if np.min(overlap) <= 1e-5:
            continue
        part = trimesh.boolean.intersection([mesh,target], engine='manifold')
        volume = abs(float(part.volume)) if len(part.faces) else 0
        if volume > threshold:
            hits.append(dict(pieza=name,volumen_interseccion_mm3=round(volume,4)))
    return hits
