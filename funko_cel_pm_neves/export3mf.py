import pickle, zipfile, numpy as np, sys, io
D = pickle.load(open('meshes.pkl','rb'))
order = [("teal","Uniforme (azul-petróleo)",1,"#1C3E48"),("black","Preto (base, sapatos, cabelo, olhos, viseira)",2,"#151515"),
         ("skin","Pele",3,"#DEA06E"),("gold","Dourado",4,"#D4A83C"),("lblue","Azul claro (camisa)",5,"#78A0D7"),
         ("red","Vermelho",6,"#C81E23"),("white","Branco",7,"#EBEBEB")]
objs=[]; comps=[]
for i,(k,name,ext,col) in enumerate(order, start=1):
    v,f = D[k]
    vs="".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a,b,c in v)
    ts="".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in f)
    objs.append(f'<object id="{i}" type="model"><mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>')
    comps.append(f'<component objectid="{i}"/>')
N=len(order)+1
model=('<?xml version="1.0" encoding="UTF-8"?>\n'
 '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
 'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
 '<metadata name="Application">BambuStudio-01.10.00.00</metadata><metadata name="BambuStudio:3mfVersion">1</metadata>'
 '<metadata name="Title">Funko CEL PM NEVES</metadata>'
 '<resources>'+"".join(objs)+f'<object id="{N}" type="model"><components>'+"".join(comps)+'</components></object>'
 f'</resources><build><item objectid="{N}" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/></build></model>')
cfg=['<?xml version="1.0" encoding="UTF-8"?>\n<config>',f'  <object id="{N}">','    <metadata key="name" value="Funko CEL PM NEVES"/>','    <metadata key="extruder" value="1"/>']
for i,(k,name,ext,col) in enumerate(order, start=1):
    cfg += [f'    <part id="{i}" subtype="normal_part">',f'      <metadata key="name" value="{ext} - {name}"/>',
            f'      <metadata key="extruder" value="{ext}"/>','    </part>']
cfg += ['  </object>','  <plate>','    <metadata key="plater_id" value="1"/>','    <metadata key="locked" value="false"/>',
        '    <model_instance>',f'      <metadata key="object_id" value="{N}"/>','      <metadata key="instance_id" value="0"/>','    </model_instance>','  </plate>','</config>']
ct=('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    '<Default Extension="png" ContentType="image/png"/>'
    '<Default Extension="config" ContentType="text/xml"/></Types>')
rels=('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
out=sys.argv[1]
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml',ct); z.writestr('_rels/.rels',rels)
    z.writestr('3D/3dmodel.model',model); z.writestr('Metadata/model_settings.config',"\n".join(cfg))
print('ok')
