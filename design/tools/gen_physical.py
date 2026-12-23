"""Build five editable diagrams.net pages and a port schedule from link-map."""
import csv
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

BASE = Path(__file__).resolve().parents[1]
with (BASE/'addressing/link-map.csv').open() as stream:
    links = list(csv.DictReader(stream))

book = Element('mxfile', host='app.diagrams.net')
for page in ('WAN','HQ','HN','DN','DC'):
    selected = []
    for row in links:
        key = row['link_id']
        if key.startswith('TUN-'):
            continue
        if page == ('DC' if '-OOB-' in key else 'WAN' if '-WAN-' in key or key.startswith('ISP-') else key.split('-')[0]):
            selected.append(row)
    diagram = SubElement(book,'diagram', name=page)
    graph = SubElement(diagram,'mxGraphModel',pageWidth='1550',pageHeight='1000',grid='0')
    root = SubElement(graph,'root')
    SubElement(root,'mxCell',id='0')
    SubElement(root,'mxCell',id='1',parent='0')

    def box(label,x,y,w,h,style,uid=None):
        cell = SubElement(root,'mxCell',id=uid or f't{len(root)}',parent='1',vertex='1',
                          value=label,style=style+';fontFamily=Helvetica;')
        SubElement(cell,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})

    title = 'text;align=left;fontStyle=1;fontSize=28;fontColor=#153651'
    box('TVI   /   '+page+'     •     Physical topology',40,24,880,48,title)
    box('TARGET DESIGN     /     Port schedule at right     /     Logical tunnels excluded',40,78,850,26,
        'text;align=left;fontSize=15;fontColor=#497087')
    loc = {}
    if page == 'WAN':
        loc = {'TVI-ISPA-R01':(275,330),'TVI-ISPB-R01':(665,330),'TVI-INET-SRV01':(275,155)}
        for j,s in enumerate(('HQ','HN','DN')):
            for i in (1,2):
                loc[f'TVI-{s}-EDGE0{i}'] = (275+(i-1)*390,500+155*j)
    elif page == 'DC':
        for j,role in enumerate(('SPINE','LEAF','DCHOST')):
            for i in (1,2):
                loc[f'TVI-HQ-{role}0{i}'] = (280+(i-1)*380,305+230*j)
        loc['TVI-HQ-ACC02'] = (470,165)
        loc.update({'TVI-HQ-DIST01':(92,535),'TVI-HQ-DIST02':(848,535)})
    else:
        for j,role in enumerate(('EDGE','DIST','ACC')):
            for i in (1,2):
                loc[f'TVI-{page}-{role}0{i}'] = (255+(i-1)*440,165+205*j)
        for i in (1,2):
            hosts = [r['device_b'] for r in selected if r['device_a'].endswith(f'ACC0{i}')]
            for k,node in enumerate(hosts):
                if page == 'HQ':
                    loc[node] = (69 + 100*k + (510 if i == 2 else 0), 793)
                else:
                    loc[node] = (255+(i-1)*440+148*(k-1),760)
    for name,(x,y) in loc.items():
        role = name.split('-')[-1]
        color = '#144269' if role.startswith(('EDGE','SPINE','R01')) else '#087B79' if role.startswith(('DIST','LEAF','ACC')) else '#53657C'
        label = name.removeprefix('TVI-') if page in ('WAN','DC') else role
        width = 92 if page == 'HQ' and y == 793 else 134
        box(label,x-width//2,y-24,width,48,f'rounded=1;strokeColor=none;fillColor={color};fontColor=#FFFFFF;fontSize=15;fontStyle=1',name)
    if page == 'DC':
        box('Dashed amber links carry out-of-band management traffic.',40,850,860,32,
            'text;align=left;fontSize=15;fontColor=#995514')
    table = 'strokeColor=none;align=left;spacingLeft=8;fontSize=13;'
    for i,row in enumerate([None]+selected):
        if row:
            a,b = row['device_a'],row['device_b']
            values = [row['link_id'],a[4:]+'   '+row['port_a'],b[4:]+'   '+row['port_b']]
            style = 'endArrow=none;strokeWidth=2;strokeColor=#5484A7;'
            if a.endswith('DIST01') and b.endswith('DIST02'):
                offset = {'Gi0/0':0.25,'Gi0/1':0.5,'Gi0/2':0.75}[row['port_a']]
                style += f'exitX=1;entryX=0;exitY={offset};entryY={offset};'
            if '-OOB-' in row['link_id']:
                style = 'endArrow=none;strokeWidth=2;strokeColor=#B46A13;dashed=1;rounded=1;'
            cell = SubElement(root,'mxCell',id=row['link_id'],edge='1',source=a,target=b,
                              parent='1',style=style)
            geo = SubElement(cell,'mxGeometry',relative='1',**{'as':'geometry'})
            if '-OOB-' in row['link_id']:
                points = SubElement(geo,'Array',**{'as':'points'})
                if 'SPINE' in b:
                    route = [(loc[b][0], 165)]
                else:
                    x = 157 if b.endswith('01') else 783
                    # Reach the outer top corner, clear of the vertical fabric link.
                    entry = 0.15 if b.endswith('01') else 0.85
                    cell.set('style', style + f'entryX={entry};entryY=0;')
                    route = [(x, 217), (x, 441), (loc[b][0] + round(134*(entry-0.5)), 441)]
                for x,y in route:
                    SubElement(points,'mxPoint',x=str(x),y=str(y))
            if page == 'WAN' and a.startswith('TVI-ISP') and b.endswith(('EDGE01','EDGE02')):
                x = loc[a][0] + (-1 if b.endswith('01') else 1)*(110+int(row['port_a'][-1])*50)
                points = SubElement(geo,'Array',**{'as':'points'})
                for y in (loc[a][1]+50,loc[b][1]):
                    SubElement(points,'mxPoint',x=str(x),y=str(y))
        else:
            values = ['LINK','END A','END B']
        fill = ('#EEF4F8' if i%2 else '#F8FAFC') if i else '#144269'
        for value,x,w in zip(values,[960,1070,1290],[110,220,230]):
            box(value,x,130+i*34,w,34,table+'fillColor='+fill+';fontColor='+('#153651' if i else '#FFFFFF'))
ElementTree(book).write(BASE/'diagrams/physical-topology.drawio',encoding='utf-8',xml_declaration=True)
