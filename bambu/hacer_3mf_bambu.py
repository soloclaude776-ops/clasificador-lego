# Arma .3mf con formato de Bambu Studio: un objeto con 2 partes, cada una asignada a un filamento con su color.
import zipfile, json, trimesh, numpy as np, sys

def mesh_xml(m, oid, name):
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f'<object id="{oid}" name="{name}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'

def build(out, nombre, partes, centro=(128, 128)):
    # partes: [(nombre, trimesh, "#RRGGBB")]
    objs, comps, cfg_parts = [], [], []
    for i, (n, m, _) in enumerate(partes, start=1):
        objs.append(mesh_xml(m, i, n))
        comps.append(f'<component objectid="{i}"/>')
        cfg_parts.append(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{n}"/>'
                         f'<metadata key="extruder" value="{i}"/></part>')
    pid = len(partes) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
             'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
             '<metadata name="Application">BambuStudio-01.10.00.00</metadata>'
             '<metadata name="BambuStudio:3mfVersion">1</metadata>'
             f'<metadata name="Title">{nombre}</metadata><resources>' + "".join(objs) +
             f'<object id="{pid}" name="{nombre}" type="model"><components>{"".join(comps)}</components></object>'
             f'</resources><build><item objectid="{pid}" transform="1 0 0 0 1 0 0 0 1 {centro[0]} {centro[1]} 0" printable="1"/></build></model>')
    cfg = ('<?xml version="1.0" encoding="UTF-8"?><config>'
           f'<object id="{pid}"><metadata key="name" value="{nombre}"/><metadata key="extruder" value="1"/>'
           + "".join(cfg_parts) + '</object>'
           f'<plate><metadata key="plater_id" value="1"/><model_instance><metadata key="object_id" value="{pid}"/>'
           '<metadata key="instance_id" value="0"/></model_instance></plate></config>')
    cols = [c for _, _, c in partes]
    proj = {"filament_colour": cols, "filament_type": ["PLA"] * len(cols),
            "filament_settings_id": ["Bambu PLA Basic @BBL A1"] * len(cols),
            "printer_settings_id": "Bambu Lab A1 0.4 nozzle", "print_settings_id": "0.20mm Standard @BBL A1",
            "printer_model": "Bambu Lab A1", "nozzle_diameter": ["0.4"], "layer_height": "0.2"}
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", cfg)
        z.writestr("Metadata/project_settings.config", json.dumps(proj, indent=2))
    print("ok", out)
