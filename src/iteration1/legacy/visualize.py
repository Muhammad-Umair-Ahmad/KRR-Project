"""Draw a readable real subgraph and a self-contained interactive RDF explorer."""
import html
import json
import textwrap
from rdflib.namespace import RDF, RDFS
from .common import KZ, ROOT, graph, write_json


def run():
    g = graph()
    g.parse(ROOT / 'RDF_Knowledge_Graph/structured.ttl')
    out = ROOT / 'Visualization'
    out.mkdir(exist_ok=True)
    # Pick a real source-to-source join, not a fabricated diagram instance.
    query = '''PREFIX kz: <https://w3id.org/kisan-zindabad/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?w ?crop ?zone ?v ?r ?org ?cs ?vs WHERE {
      ?w a kz:PlantingWindow; kz:forCrop ?crop; kz:inZone ?zone; kz:listsVariety ?v; kz:recordOf ?cs.
      ?crop rdfs:label "Wheat". ?zone rdfs:label "Central Punjab".
      ?r a kz:VarietyRecord; kz:describesVariety ?v; kz:bredBy ?org; kz:recordOf ?vs.
    } ORDER BY ?v ?r LIMIT 1'''
    row = list(g.query(query))[0]
    w, crop, zone, var, rec, org, cs, vs = row
    nodespec = [
        (w, 'Planting window', 'Calendar row ' + str(g.value(w, KZ.sourceRow)), 70, 240, '#e4f2e9'),
        (crop, 'Crop', str(g.value(crop, RDFS.label)), 450, 100, '#dbebfa'),
        (zone, 'Agroecological zone', str(g.value(zone, RDFS.label)), 70, 470, '#e4f2e9'),
        (var, 'Seed variety', str(g.value(var, RDFS.label)), 450, 370, '#dbebfa'),
        (rec, 'Variety record', 'Workbook row ' + str(g.value(rec, KZ.sourceRow)), 850, 240, '#fff0d4'),
        (org, 'Breeding organization', str(g.value(org, RDFS.label)), 1240, 240, '#fff0d4'),
        (cs, 'Calendar source', 'Crop calendar workbook', 70, 700, '#f0e7f8'),
        (vs, 'Variety source', 'Registered varieties workbook', 850, 700, '#f0e7f8'),
    ]
    edges = [(w, KZ.forCrop, crop, False), (w, KZ.inZone, zone, False),
             (w, KZ.listsVariety, var, False), (rec, KZ.describesVariety, var, False),
             (var, KZ.varietyOf, crop, False), (rec, KZ.bredBy, org, False),
             (w, KZ.recordOf, cs, False), (rec, KZ.recordOf, vs, False),
             (crop, KZ.hasVariety, var, True)]
    positions = {node: (x, y) for node, _, _, x, y, _ in nodespec}
    width, height, bw, bh = 1600, 920, 280, 98
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Real wheat evidence subgraph">',
           '<defs><marker id="arrow" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8" fill="#63756b"/></marker></defs>',
           '<rect width="1600" height="920" fill="#fbfcfa"/>',
           '<text x="70" y="48" font-family="Arial" font-size="30" font-weight="700" fill="#172d22">Kisan Zindabad</text>',
           '<text x="70" y="80" font-family="Arial" font-size="18" fill="#51645a">Actual wheat calendar and variety records joined through a shared variety entity</text>']
    for s, p, o, inferred in edges:
        x1, y1 = positions[s]
        x2, y2 = positions[o]
        # Vertical links connect top/bottom, horizontal links connect box sides.
        if abs(x2 - x1) < 10:
            x1 += bw / 2
            x2 += bw / 2
            if y2 > y1:
                y1 += bh
            else:
                y2 += bh
        elif x2 > x1:
            x1 += bw
            y1 += bh / 2
            y2 += bh / 2
        else:
            x2 += bw
            y1 += bh / 2
            y2 += bh / 2
        offset = 35 if inferred else 0
        d = f'M{x1+offset},{y1} L{x2+offset},{y2}'
        if s == w and p == KZ.recordOf:
            d = 'M70,289 L30,289 L30,749 L70,749'
        style = 'stroke-dasharray="8 6"' if inferred else ''
        svg.append(f'<path d="{d}" stroke="{"#b16e19" if inferred else "#63756b"}" stroke-width="2" fill="none" {style} marker-end="url(#arrow)"/>')
        label = str(p).split('/')[-1]
        if inferred:
            label += ' (inferred)'
        tx, ty = (x1 + x2) / 2 + offset + 8, (y1 + y2) / 2 - 9
        locations = {KZ.forCrop:(365,200), KZ.inZone:(228,410), KZ.listsVariety:(335,365),
                     KZ.describesVariety:(755,369), KZ.varietyOf:(498,270),
                     KZ.hasVariety:(640,320), KZ.bredBy:(1145,273)}
        tx,ty=locations.get(p,(tx,ty))
        if p == KZ.recordOf:
            tx,ty=(45,640) if s == w else (1008,540)
        svg.append(f'<rect x="{tx-4}" y="{ty-15}" width="{len(label)*7.3+8}" height="20" rx="3" fill="#fbfcfa"/>')
        svg.append(f'<text x="{tx}" y="{ty}" font-family="Arial" font-size="14" fill="#3b5144">{html.escape(label)}</text>')
    for node, cls, label, x, y, color in nodespec:
        svg.append(f'<g><title>{html.escape(str(node))}</title><rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="{color}" stroke="#a9bdb0"/>')
        svg.append(f'<text x="{x+16}" y="{y+26}" font-family="Arial" font-size="13" fill="#51645a">{html.escape(cls.upper())}</text>')
        for i, line in enumerate(textwrap.wrap(label, 31)[:3]):
            svg.append(f'<text x="{x+16}" y="{y+51+i*18}" font-family="Arial" font-size="16" font-weight="600" fill="#172d22">{html.escape(line)}</text>')
        svg.append('</g>')
    svg += ['<text x="70" y="860" font-family="Arial" font-size="16" fill="#51645a">Solid lines are explicit relationships. Dashed hasVariety is inferred from owl:inverseOf.</text>',
            '<text x="70" y="887" font-family="Arial" font-size="16" fill="#51645a">The diagram is a selected subgraph. Full data and source text remain in the RDF files.</text>', '</svg>']
    (out / 'wheat_evidence_subgraph.svg').write_text('\n'.join(svg))
    data = {'nodes': [{'id': str(node), 'kind': cls, 'label': label} for node, cls, label, *_ in nodespec],
            'edges': [{'source': str(s), 'predicate': str(p), 'target': str(o), 'inferred': inferred} for s,p,o,inferred in edges]}
    write_json(out / 'wheat_evidence_subgraph.json', data)
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kisan Zindabad graph explorer</title><style>
body{margin:0;background:#f5f7f3;color:#183528;font:16px system-ui,sans-serif}main{max-width:1600px;margin:24px auto;padding:0 24px}h1{margin:0;font-size:30px}p{color:#496354;line-height:1.5}header{display:flex;justify-content:space-between;align-items:center;gap:24px}input{padding:12px;border:1px solid #8ba492;border-radius:8px;min-width:230px;font:inherit}button{padding:12px;background:#185b38;color:white;border:0;border-radius:8px;font:inherit;cursor:pointer}.canvas{background:white;border:1px solid #d5dfd5;border-radius:14px;overflow:auto;margin:20px 0}svg{min-width:1000px;display:block;width:100%;height:auto}#detail{white-space:pre-wrap;overflow-wrap:anywhere;background:#e7efe5;padding:20px;border-radius:10px;min-height:60px}g{cursor:pointer}g:focus rect{stroke:#185b38;stroke-width:4}.muted{opacity:.15}.selected rect{stroke:#185b38;stroke-width:4}.small{font-size:14px}</style>
<main><header><div><h1>Kisan Zindabad graph explorer</h1><p>A real crop calendar and seed variety evidence path.</p></div><div><input id="search" aria-label="Find graph entity" placeholder="Find an entity…"> <button id="reset">Reset</button></div></header>
<p class="small">Select a node to inspect its RDF identifier and relationships. Search highlights matching entities. Dashed edges show an inferred fact.</p>
<div class="canvas">__SVG__</div><div id="detail" aria-live="polite">Select any node to inspect its source relationships.</div>
<p class="small">This is a selected subgraph, not a rendering of every source record. All data is retained in the accompanying RDF.</p></main>
<script>const data=__DATA__;const nodes=[...document.querySelectorAll('svg g')];
function show(i){nodes.forEach(n=>n.classList.remove('selected'));nodes[i].classList.add('selected');const n=data.nodes[i];const es=data.edges.filter(e=>e.source===n.id||e.target===n.id);document.getElementById('detail').textContent=n.kind+': '+n.label+'\\n'+n.id+'\\n\\n'+es.map(e=>e.source+'\\n  '+e.predicate+(e.inferred?' [inferred]':' [explicit]')+'\\n  '+e.target).join('\\n\\n')}
nodes.forEach((n,i)=>{n.tabIndex=0;n.setAttribute('role','button');n.setAttribute('aria-label',data.nodes[i].kind+': '+data.nodes[i].label);n.addEventListener('click',()=>show(i));n.addEventListener('keydown',e=>{if(e.key==='Enter')show(i)})});
document.getElementById('search').addEventListener('input',e=>{const q=e.target.value.toLowerCase();nodes.forEach((n,i)=>n.classList.toggle('muted',!!q&&!JSON.stringify(data.nodes[i]).toLowerCase().includes(q)))});
document.getElementById('reset').onclick=()=>{document.getElementById('search').value='';nodes.forEach(n=>n.classList.remove('muted','selected'));document.getElementById('detail').textContent='Select any node to inspect its source relationships.'};</script></html>'''
    (out / 'graph_explorer.html').write_text(page.replace('__SVG__', '\n'.join(svg)).replace('__DATA__', payload))
    # Conceptual class hierarchy and relationship inventory is also portable text.
    schema = graph().parse(ROOT / 'Ontology/kisan_zindabad.ttl')
    from rdflib.namespace import OWL
    lines = ['# Ontology class hierarchy', '', '```mermaid', 'classDiagram']
    for child, parent in schema.subject_objects(RDFS.subClassOf):
        if str(child).startswith(str(KZ)) and str(parent).startswith(str(KZ)):
            lines.append(f'    {str(parent).split("/")[-1]} <|-- {str(child).split("/")[-1]}')
    for prop in schema.subjects(RDF.type, OWL.ObjectProperty):
        domain = schema.value(prop, RDFS.domain)
        range_ = schema.value(prop, RDFS.range)
        if domain and range_:
            lines.append(f'    {str(domain).split("/")[-1]} --> {str(range_).split("/")[-1]} : {str(prop).split("/")[-1]}')
    lines += ['```', '', 'The T-Box defines types and rules. The A-Box supplies the real crop, calendar, variety, record and source instances.']
    (out / 'ontology_diagram.md').write_text('\n'.join(lines) + '\n')
    print('Saved SVG subgraph, interactive explorer, source triples and ontology diagram.', flush=True)


if __name__ == '__main__':
    run()
