import trimesh, zipfile, sys, numpy as np
def build(out, name, parts):  # parts: [(stl, label, slot)]
    meshes=[trimesh.load(p) for p,_,_ in parts]
    allv=np.vstack([m.vertices for m in meshes]); c=(allv.min(0)+allv.max(0))/2
    objs=[]; comps=[]
    for i,m in enumerate(meshes,1):
        v=m.vertices-[c[0],c[1],allv.min(0)[2]]
        vs="".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{d:.4f}"/>' for a,b,d in v)
        ts="".join(f'<triangle v1="{a}" v2="{b}" v3="{d}"/>' for a,b,d in m.faces)
        objs.append(f'<object id="{i}" type="model"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
        comps.append(f'<component objectid="{i}"/>')
    pid=len(meshes)+1
    model=('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
      '<metadata name="Application">BambuStudio-01.09.07.52</metadata><metadata name="BambuStudio:3mfVersion">1</metadata>'
      f'<metadata name="Title">{name}</metadata><resources>{"".join(objs)}'
      f'<object id="{pid}" type="model"><components>{"".join(comps)}</components></object></resources>'
      f'<build><item objectid="{pid}" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/></build></model>')
    ps="".join(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{lab}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><metadata key="extruder" value="{slot}"/></part>' for i,(_,lab,slot) in enumerate(parts,1))
    cfg=('<?xml version="1.0" encoding="UTF-8"?>\n<config>'
      f'<object id="{pid}"><metadata key="name" value="{name}"/><metadata key="extruder" value="1"/>{ps}</object>'
      '<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value=""/><metadata key="locked" value="false"/>'
      f'<model_instance><metadata key="object_id" value="{pid}"/><metadata key="instance_id" value="0"/><metadata key="identify_id" value="{pid*10}"/></model_instance></plate>'
      '</config>')
    ct=('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels=('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
          '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',ct); z.writestr('_rels/.rels',rels)
        z.writestr('3D/3dmodel.model',model); z.writestr('Metadata/model_settings.config',cfg)
D='/home/user/clasificador-lego/modelos-3d/trofeo-boca/'
build(D+'TROFEO_BAMBU.3mf','Trofeo Boca',[(D+'trofeo/trofeo_amarillo_PETG.stl','amarillo',1),(D+'trofeo/trofeo_azul.stl','azul',2),(D+'trofeo/trofeo_base_marron.stl','marron',3)])
build(D+'COLUMNA_BAMBU.3mf','Columna Boca',[(D+'solo-columna/columna_amarillo_PETG.stl','amarillo',1),(D+'solo-columna/columna_azul.stl','azul',2)])
