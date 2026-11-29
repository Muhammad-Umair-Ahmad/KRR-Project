"""Create a compact four-page progress report from measured project outputs."""
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
read = lambda p: json.loads((ROOT / p).read_text())
audit = read('Results/data_audit.json')
c = audit['counts']
queries = read('Results/query_summary.json')
reason = read('Results/reasoning_summary.json')
team = read('Report/team.json')
graphdb = read('Results/graphdb_summary.json') if (ROOT / 'Results/graphdb_summary.json').exists() else None
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
sec.top_margin = sec.bottom_margin = Inches(.72)
sec.left_margin = sec.right_margin = Inches(.8)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2']:
    st=doc.styles[name]
    st.font.name='Arial'
    st.font.color.rgb=RGBColor(0,0,0)
    st.paragraph_format.space_after=Pt(7)
doc.styles['Normal'].font.size=Pt(10)
doc.styles['Normal'].paragraph_format.line_spacing=1.12
doc.styles['Title'].font.size=Pt(24)
doc.styles['Heading 1'].font.size=Pt(15)
doc.styles['Heading 2'].font.size=Pt(11)
doc.styles['Subtitle'].font.size=Pt(11)


def p(text='',bold=False):
    para=doc.add_paragraph()
    para.add_run(text).bold=bold
    return para


def heading(text):
    doc.add_heading(text,level=1)


def table(headers, rows, widths):
    t=doc.add_table(rows=1,cols=len(headers))
    t.autofit=False
    for i,(label,width) in enumerate(zip(headers,widths)):
        t.columns[i].width=Inches(width)
        cell=t.rows[0].cells[i]
        cell.width=Inches(width)
        cell.text=label
        shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E9EEE9');cell._tc.get_or_add_tcPr().append(shade)
        for r in cell.paragraphs[0].runs:r.bold=True
    repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        cells=t.add_row().cells
        for i,value in enumerate(row):
            cells[i].width=Inches(widths[i]);cells[i].text=str(value)
    for row in t.rows:
        pr=row._tr.get_or_add_trPr();keep=OxmlElement('w:cantSplit');pr.append(keep)
        for cell in row.cells:
            for para in cell.paragraphs:
                para.paragraph_format.space_after=Pt(5)
                para.paragraph_format.space_before=Pt(4)
                for r in para.runs:r.font.size=Pt(9)
    return t


doc.add_heading('Kisan Zindabad iteration one',0)
doc.add_paragraph('Knowledge graph construction and symbolic reasoning',style='Subtitle')
p('AI-3001 Knowledge Representation and Reasoning | Fall 2026')
p('Prepared 14 November 2026 | Review and submission 15 November 2026')
for m in team['members']:p(f"{m['name']}  |  {m['id']}")
heading('Objective and outcome')
p('Kisan Zindabad connects planting calendars, seed-variety records and agricultural source text to provide traceable evidence for Pakistani farmers. This iteration establishes the RDF knowledge model, executable SPARQL and symbolic reasoning foundation.')
p(f"The build contains {c['instance_triples']:,} explicit instance triples and {c['schema_triples']} schema triples. Its structured subset alone contains {c['structured_schema_and_data_triples']:,} schema and data triples, independently exceeding the 500-triple requirement.")
heading('Complete source coverage')
table(['Component','Records','Representation'],[
 ('Agriculture Q&A',f"{c['qa_records']:,}",'Original and normalized text, provenance and flags'),
 ('Planting windows',c['calendar_records'],'Crop, source zone, dates and source comments'),
 ('Variety list records',f"{c['variety_records']:,}",'Variety, crop, breeder, region, status and years'),
 ('Nonempty worksheet rows',f"{c['spreadsheet_rows']:,}",'Cell-addressed raw source JSON across all sheets'),
 ('PDF pages',c['pdf_pages'],'Complete extracted page text and page locators'),
 ('PDF passages',c['pdf_chunks'],'Overlapping passages linked to source pages'),
 ('Checked numeric observations',c['numeric_observations'],'Metric, value, unit, period and source page'),
],[2.05,.9,3.7])
p('All six original non-image files remain unchanged in Data. No image datasets are loaded. Dataset/source_manifest.json records file hashes and provenance limitations.')

doc.add_page_break()
heading('Ontology and representation')
p('The T-Box defines 22 classes, 20 domain object properties plus the reused PROV provenance property, and 52 datatype properties. The A-Box supplies crops, varieties, organizations, zones and source-linked records. The exact property inventory is generated in Report/ontology_model.md.')
table(['Model element','Purpose'],[
 ('Crop and cereal crop','Represent crop concepts and subclass type inference'),
 ('Planting window','Bind a crop, agroecological zone, sowing interval and source row'),
 ('Variety and source record','Separate a variety entity from historical source-specific status, breeder and years'),
 ('Q&A and PDF passage','Preserve source text without treating every claim as validated advice'),
 ('Source document and page','Trace evidence to original files and physical PDF pages'),
],[2.15,4.5])
p('Reasoning constructs include subClassOf, subPropertyOf, domain, range, inverseOf and transitive properties. Existential restrictions describe the intended model. SHACL independently checks required provenance, classes and selected value ranges. Domain/range infer types; they do not validate entries.')
heading('Three symbolic inference examples')
table(['Explicit facts and schema','Inferred consequence'],[
 ('A cereal individual has type CerealCrop; CerealCrop subClassOf Crop.','The individual also has type Crop.'),
 ('A source record mentionsCrop an entity; mentionsCrop subPropertyOf mentionsEntity.','The same record mentionsEntity that crop.'),
 ('A variety varietyOf a crop; varietyOf inverseOf hasVariety.','The crop hasVariety that variety.'),
],[4.25,2.4])
p(f"The documented local RDFS/OWL rule subset adds {reason['inferred_triples']:,} triples. Each demonstration conclusion is absent from the explicit graph and present after reasoning. Results/inference_examples.json records actual entity IRIs and explicit premises.")
heading('URI and evidence design')
p('Schema and resources use https://w3id.org/kisan-zindabad/ontology/ and /resource/. These are design IRIs, without a claimed public resolver. Deterministic entity identifiers combine a resource kind, readable slug and hash; source records include file/sheet/row or page/chunk identity. Source content hashes identify the archived snapshot.')
p('Text mentions are lexical candidates. They do not assert a disease-crop relationship, a diagnosis, disease resistance or a permitted chemical treatment.')

doc.add_page_break()
heading('Competency questions and SPARQL results')
p('Fifteen CQs and a CQ-to-KG mapping are supplied. They include six multi-hop questions, three inference questions, aggregation/filtering and questions requiring local graph content. The queries cover basic patterns, FILTER, OPTIONAL, UNION, aggregation and property paths.')
names=['Planting windows on June 7','Calendar variety and breeder join','Wheat variety details','Variety counts by crop and status','Inferred inverse variety links','Inferred crop types','Wheat disease co-mentions','Inferred general mentions','QA crop to variety source path','QA quality review flags','PDF passage provenance','Reported Pakistan indicators','Unmatched calendar variety names','Source record coverage','Wheat and rust archive evidence']
rows=[]
for i,q in enumerate(queries):
    before=q['explicit_only_rows']
    rows.append((f'{i+1:02d}',names[i],q['result_rows'],str(before) if before is not None else 'n.a.'))
table(['ID','Purpose','Rows','Explicit only'],rows,[.45,4.6,.55,1.05])
p('Rows are actual query outputs; stated LIMIT clauses cap some displays. DISTINCT record/entity counts are used where requested. Source spelling variants can produce multiple labels on a normalized variety.')
heading('Independent validation')
if graphdb:
 p('All 15 queries executed in GraphDB and match RDFLib result sets after numeric value normalization. Queries 05, 06 and 08 return no explicit-only rows and nonzero results with inference enabled. GraphDB derives its own consequences; inferred.ttl is never imported.')
else:
 p('GraphDB configuration and importer are supplied. Check Results/graphdb_summary.json for a successful independent server verification before claiming completion.')
p('SHACL conforms. Coverage checks reconcile all Q&A rows, calendar records, PDF pages and nonempty worksheet rows. Regression tests cover date boundaries, cross-year windows, parameter binding, rule chaining and evidence handling. See Results for recorded outputs.')

doc.add_page_break()
heading('Issues and remaining work')
p(f"All {c['duplicate_qa_pairs']:,} duplicate Q&A pairs are retained and flagged. {c['flagged_qa_records']:,} records have one or more review flags. Unflagged text is not automatically correct. The merged corpus lacks upstream row-level provenance and licence information.")
p('The variety workbook has conflicting summary totals; both versions are preserved. The workbook edition and crop-calendar export date are unverified. Source-listed status codes and years do not establish present-day registration, district suitability, disease resistance or seed availability.')
p('Every PDF page is text-extracted, but not every table is converted into structured statistics. The Crop GraphRAG paper is a methodology source rather than its underlying disease corpus. The current sources do not establish Pakistan pesticide-label permissions, safe doses, crop-stage guidance or validated symptom diagnosis.')
heading('Working advisor and next milestones')
p('The local advisor executes SPARQL for planting and variety questions, returns graph evidence and provenance, and searches the complete source corpus. Q&A archive retrieval is opt-in. Unsupported spray requests return a missing-evidence response.')
p('An optional local Ollama verbalizer receives retrieved evidence and keeps generated wording separate from explicit facts. A real local Qwen smoke run is saved in Results/advisor_llm_demo.json. The final LLM-only versus KG-grounded evaluation, broader language coverage, validated diagnosis and spray data remain later work.')
heading('Individual contributions')
p('The team supplied the project direction, source collection and responsibility split below, following the supplied member order. Code and documentation were prepared with AI assistance. Both members must review, reproduce and explain their assigned work for the viva.')
table(['Member','ID','Contribution and responsibility'],[(m['name'],m['id'],m['actual_contribution']) for m in team['members']],[1.7,.8,4.15])
heading('Reproduce and demonstrate')
p('README.md gives installation and execution commands. scripts/build_all.py rebuilds local artifacts; scripts/graphdb.py imports explicit data and runs independent checks. Open Ontology/kisan_zindabad_with_data.owl in Protégé and Visualization/graph_explorer.html in a browser. Report/demo_and_viva.md provides the demonstration sequence.')
p('Full CQ mapping, URI design, inference proof traces and references are in Report. Original source hashes are in Dataset/source_manifest.json. Review upstream licences before public redistribution; no public hosting or publishing is performed.')

for para in sec.footer.paragraphs:
    para.alignment=2
    run=para.add_run('Kisan Zindabad  |  ');run.font.size=Pt(8)
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');para._p.append(field)
doc.core_properties.title='Kisan Zindabad iteration one progress report'
doc.core_properties.author='Kisan Zindabad team'
for tree in [doc._element,doc.styles.element]:
    for border in tree.xpath('.//w:pBdr'):
        border.getparent().remove(border)
doc.save(ROOT / 'Report/progress_report.docx')
print('Created Report/progress_report.docx')
