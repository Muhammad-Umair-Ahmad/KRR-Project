"""Deterministic ingestion of ALL supplied non-image files into RDF and a search index."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import openpyxl
from pypdf import PdfReader
from rdflib import Literal
from rdflib.namespace import DCTERMS, RDF, RDFS, SKOS, XSD

from .common import KZ, PROV, ROOT, clean, fixed, graph, key, uri, write_json
from .ontology import build_schema

CROP_ALIASES = {
    'wheatbread': 'Wheat', 'wheat': 'Wheat', 'ricepaddy': 'Rice', 'rice': 'Rice',
    'maizegrain': 'Maize', 'maize': 'Maize', 'cornsweet': 'Sweet corn',
    'chickpeagram': 'Chickpea', 'chickpea': 'Chickpea', 'gram': 'Chickpea',
    'mungbean': 'Mung bean', 'mung': 'Mung bean', 'sesamum': 'Sesame',
    'sesame': 'Sesame', 'lucerne': 'Alfalfa', 'alfalfa': 'Alfalfa',
    'cabbagecommon': 'Cabbage', 'cottonuplandvarieties': 'Cotton',
    'desicottonvarieties': 'Cotton', 'btcottonvarieties': 'Cotton',
    'fodderandforageberseem': 'Berseem', 'sudaxs adabahar': 'Sorghum-sudan hybrid',
    'sudaxsadabahar': 'Sorghum-sudan hybrid', 'sshybridsadabahar': 'Sorghum-sudan hybrid',
    'corriander': 'Coriander', 'mothbean': 'Moth bean',
    'frenchbean': 'French bean', 'commonkidneybean': 'Common bean',
    'rapeseedmustard': 'Rapeseed and mustard', 'dry peas': 'Dry peas',
    'maizefodder': 'Fodder maize', 'vetchforagelegumes': 'Vetch',
    'mazentamaizemakcharicross': 'Mazenta', 'olivezaitoon': 'Olive',
}
CEREALS = {'Wheat', 'Rice', 'Maize', 'Sweet corn', 'Barley', 'Oats', 'Sorghum', 'Millet'}
SOURCE_META = {
 'Crop_Calendar_Data_All.xlsx': ('Crop calendar export supplied by the team', 'https://cropcalendar.apps.fao.org/', 'source-export', 'Export date not supplied. Historical source windows, not current weather forecasts.'),
 'FSCRD _List of Registered and Realeased Varieties.xlsx': ('Registered and released varieties workbook supplied by the team', '', 'source-export', 'Workbook edition is unverified; do not equate this file with the separately linked July 2026 PDF. Rec/Disc codes are preserved without claiming current legal status.'),
 'merged_agriculture_dataset.csv': ('Merged agriculture question answer corpus', '', 'unvalidated-qa', 'Original upstream row provenance, jurisdiction, date and licence are not supplied. Archive examples require review; not a Pakistan pesticide registration source.'),
 'Year Book 23-24.pdf': ('Pakistan Ministry of National Food Security and Research Year Book 2023-24', 'https://mnfsr.gov.pk/SiteImage/Publication/Year%20Book%2023-24.pdf', 'official-report', 'Historical ministry report; page numbers in this graph are physical PDF pages.'),
 'ce0954en.pdf': ('FAOSTAT Analytical Brief 131 Pesticides use and trade 1990–2024', 'https://www.fao.org/4/ce0954en/ce0954en.pdf', 'statistical-report', 'Global use/trade statistics, not product registration or pesticide labels.'),
 'fpls-16-1696872.pdf': ('Crop GraphRAG pest and disease knowledge base Q&A system for sustainable crop protection', 'https://doi.org/10.3389/fpls.2025.1696872', 'research-paper', 'Research methodology paper. The paper is not its underlying disease corpus. No images or image datasets are ingested.'),
}


def crop_name(value):
    return CROP_ALIASES.get(key(value), clean(value).capitalize())


def ordinal(month, day):
    """Leap-year ordinal for recurring windows, allowing February 29."""
    return date(2000, int(month), int(day)).timetuple().tm_yday


def within_window(month, day, start, end, all_year=False):
    n = ordinal(month, day)
    return all_year or (start <= n <= end if start <= end else n >= start or n <= end)


def numeric_year(value):
    text = clean(value)
    return int(text) if re.fullmatch(r'(18|19|20)\d{2}', text) else None


class Builder:
    def __init__(self):
        self.g = graph()
        self.audit = {'sources': [], 'counts': {}, 'issues': [], 'sheet_coverage': [], 'normalization': []}
        self.crops = {}
        self.varieties = {}
        self.search = []
        self.country = uri('country', 'Pakistan')
        self.g.add((self.country, RDF.type, KZ.Country))
        self.g.add((self.country, RDFS.label, Literal('Pakistan')))
        self.sources = {}
        self.source_rows = {}

    def add(self, s, p, value, datatype=None):
        if value is not None and str(value) != '':
            self.g.add((s, p, Literal(value, datatype=datatype)))

    def crop(self, raw):
        label = crop_name(raw)
        node = uri('crop', label)
        self.crops[label] = node
        self.g.add((node, RDF.type, KZ.CerealCrop if label in CEREALS else KZ.Crop))
        self.add(node, RDFS.label, label)
        self.add(node, SKOS.altLabel, clean(raw))
        return node

    def variety(self, crop, name):
        identity = f'{crop}|{key(name)}'
        node = uri('variety', identity)
        self.g.add((node, RDF.type, KZ.SeedVariety))
        self.g.add((node, KZ.varietyOf, crop))
        self.add(node, RDFS.label, clean(name))
        self.varieties[(crop, key(name))] = node
        return node

    def record(self, node, cls, source, row=None, sheet=None, status=None):
        self.g.add((node, RDF.type, cls))
        self.g.add((node, KZ.recordOf, source))
        self.g.add((node, PROV.wasDerivedFrom, source))
        if row is not None:
            self.add(node, KZ.sourceRow, row, XSD.integer)
        if sheet:
            self.add(node, KZ.sheetName, sheet)
        if status:
            self.add(node, KZ.evidenceStatus, status)

    def index(self, node, kind, text, source, locator, status):
        self.search.append((str(node), kind, clean(text), str(source), locator, status))

    def sources_and_rows(self):
        """Keep every source and every nonempty spreadsheet row, including notes/totals."""
        for p in sorted((ROOT / 'Data').iterdir()):
            if p.suffix.lower() not in ['.csv', '.xlsx', '.pdf']:
                continue
            src = fixed('source', hashlib.sha256(p.name.encode()).hexdigest()[:12])
            self.sources[p.name] = src
            title, url, status, note = SOURCE_META.get(p.name, (p.name, '', 'unreviewed-source', 'User supplied source.'))
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            self.g.add((src, RDF.type, KZ.SourceDocument))
            for pred, value in [(RDFS.label, title), (KZ.sourcePath, 'Data/' + p.name),
                                (KZ.sha256, sha), (KZ.evidenceStatus, status), (KZ.sourceNote, note)]:
                self.add(src, pred, value)
            self.add(src, KZ.sourceURL, url, XSD.anyURI)
            self.audit['sources'].append({'file': p.name, 'bytes': p.stat().st_size, 'sha256': sha,
                                          'source': str(src), 'title': title, 'url': url, 'status': status, 'note': note})
            if p.suffix != '.xlsx':
                continue
            wb = openpyxl.load_workbook(p, data_only=False)
            cached = openpyxl.load_workbook(p, data_only=True)
            for ws in wb:
                n = 0
                for rownum, row in enumerate(ws.iter_rows(values_only=True), 1):
                    if not any(v is not None and str(v).strip() for v in row):
                        continue
                    n += 1
                    node = uri('sheet-row', f'{p.name}|{ws.title}|{rownum}')
                    self.source_rows[(p.name, ws.title, rownum)] = node
                    self.record(node, KZ.SpreadsheetRow, src, rownum, ws.title, 'raw-source-row')
                    # Retain cell coordinates and literal values/formulas, plus cached values.
                    raw = {openpyxl.utils.get_column_letter(i): v for i, v in enumerate(row, 1) if v is not None}
                    self.add(node, KZ.rawJSON, json.dumps(raw, ensure_ascii=False, default=str))
                    cached_row = [cached[ws.title].cell(rownum, i).value for i in range(1, ws.max_column + 1)]
                    self.index(node, 'spreadsheet', ' | '.join(clean(v) for v in cached_row if v is not None), src,
                               f'{ws.title}!{rownum}', 'raw-source-row')
                self.audit['sheet_coverage'].append({'file': p.name, 'sheet': ws.title,
                                                       'rows': ws.max_row, 'nonempty_rows_preserved': n})

    def varieties_ingest(self):
        filename = 'FSCRD _List of Registered and Realeased Varieties.xlsx'
        src = self.sources[filename]
        wb = openpyxl.load_workbook(ROOT / 'Data' / filename, data_only=True)
        count = 0
        statuses = Counter()
        for ws in wb:
            if ws.title.strip() in ['Summary', 'Graphical']:
                continue
            heading = ''
            for rownum, row in enumerate(ws.iter_rows(values_only=True), 1):
                vals = list(row) + [None] * max(0, 8 - len(row))
                a, b, name, breeding, region, release, registration, status = vals[:8]
                nonempty = [clean(v) for v in vals if clean(v)]
                if len(nonempty) == 1:
                    text = nonempty[0]
                    if not re.search(r'total|variet(?:y|ies)|approved|^\d+$|^\*|:', text, re.I):
                        heading = text
                    # These headings are meaningful despite containing "varieties".
                    if key(text) in ['cottonuplandvarieties', 'desicottonvarieties', 'btcottonvarieties']:
                        heading = text
                    continue
                # Tabular records are identified by numeric within-section index + name.
                if not clean(name) or not re.fullmatch(r'\d+(?:\.0)?', clean(b)):
                    continue
                rawcrop = heading or ws.title
                if ws.title.strip() in ['WHEAT', 'RICE', 'Barley', 'SUGARCANE', 'MAIZE (GRAIN)']:
                    rawcrop = ws.title
                if ws.title == 'COTTON':
                    rawcrop = 'Cotton'
                if ws.title == 'Fiber Crop' and key(heading) == 'fibrecrops':
                    rawcrop = 'Jute'
                crop = self.crop(rawcrop)
                var = self.variety(crop, name)
                record = uri('variety-record', f'{ws.title}|{rownum}')
                self.record(record, KZ.VarietyRecord, src, rownum, ws.title, 'source-listed-variety')
                self.g.add((record, KZ.describesVariety, var))
                self.g.add((record, KZ.forCrop, crop))
                self.g.add((record, KZ.rawRow, self.source_rows[(filename, ws.title, rownum)]))
                self.add(record, KZ.cropHeadingRaw, rawcrop)
                for pred, value in [(KZ.statusRaw, status), (KZ.releaseYearRaw, release),
                                    (KZ.registrationYearRaw, registration)]:
                    self.add(record, pred, clean(value))
                status_code = re.sub(r'[^a-z]', '', clean(status).casefold())
                status_code = 'rec' if status_code.startswith('rec') else 'disc' if status_code.startswith('disc') else 'unknown'
                self.add(record, KZ.statusCode, status_code)
                statuses[status_code] += 1
                for pred, value in [(KZ.releaseYear, release), (KZ.registrationYear, registration)]:
                    year = numeric_year(value)
                    if year:
                        self.add(record, pred, year, XSD.integer)
                if clean(breeding):
                    org = uri('organization', clean(breeding))
                    self.g.add((org, RDF.type, KZ.Organization))
                    self.add(org, RDFS.label, clean(breeding))
                    self.g.add((record, KZ.bredBy, org))
                regiontext = clean(region)
                if regiontext:
                    regionlabel = {'nwfp': 'Khyber Pakhtunkhwa', 'kp': 'Khyber Pakhtunkhwa', 'kpk': 'Khyber Pakhtunkhwa'}.get(key(regiontext), regiontext)
                    regionnode = uri('location', regionlabel)
                    self.g.add((regionnode, RDF.type, KZ.Location))
                    self.g.add((regionnode, KZ.inCountry, self.country))
                    self.add(regionnode, RDFS.label, regionlabel)
                    self.add(regionnode, SKOS.altLabel, regiontext)
                    self.g.add((record, KZ.listedForRegion, regionnode))
                count += 1
        self.audit['counts']['variety_records'] = count
        self.audit['counts']['variety_status_codes'] = dict(statuses)
        self.audit['issues'].append('Summary and Graphical sheets disagree on oilseed counts and totals; both are preserved as source rows, not silently reconciled.')

    def calendar_ingest(self):
        filename = 'Crop_Calendar_Data_All.xlsx'
        src = self.sources[filename]
        ws = openpyxl.load_workbook(ROOT / 'Data' / filename, data_only=True).active
        records, joins = 0, 0
        for rownum, row in enumerate(ws.iter_rows(values_only=True), 1):
            if rownum <= 2 or not clean(row[1]):
                continue
            records += 1
            crop = self.crop(row[1])
            zone = uri('zone', clean(row[2]))
            self.g.add((zone, RDF.type, KZ.AgroEcologicalZone))
            self.add(zone, RDFS.label, clean(row[2]))
            self.g.add((zone, KZ.inCountry, self.country))
            node = fixed('calendar', f'row-{rownum:04d}')
            self.record(node, KZ.PlantingWindow, src, rownum, ws.title, 'source-calendar')
            self.g.add((node, KZ.forCrop, crop))
            self.g.add((node, KZ.inZone, zone))
            self.g.add((node, KZ.rawRow, self.source_rows[(filename, ws.title, rownum)]))
            self.add(node, KZ.allYear, clean(row[8]).casefold() == 'yes', XSD.boolean)
            for pred, col in [(KZ.startDay, 4), (KZ.startMonth, 5), (KZ.endDay, 6), (KZ.endMonth, 7)]:
                if re.fullmatch(r'\d+', clean(row[col])):
                    self.add(node, pred, int(clean(row[col])), XSD.integer)
            try:
                self.add(node, KZ.startOrdinal, ordinal(row[5], row[4]), XSD.integer)
                self.add(node, KZ.endOrdinal, ordinal(row[7], row[6]), XSD.integer)
            except (ValueError, TypeError):
                self.audit['issues'].append(f'Calendar row {rownum}: invalid/incomplete date; retained, excluded from date matching.')
                self.add(node, KZ.qualityFlags, 'invalid-or-incomplete-window')
            for pred, col in [(KZ.additionalInformation, 3), (KZ.sowingRate, 9), (KZ.sowingRateUnit, 10),
                              (KZ.growingPeriod, 11), (KZ.growingPeriodUnit, 12), (KZ.zoneDescription, 17),
                              (KZ.zonePractices, 18), (KZ.zoneUnits, 19), (KZ.commentsEN, 20),
                              (KZ.commentsES, 21), (KZ.commentsFR, 22), (KZ.commentsZH, 23),
                              (KZ.commentsAR, 24), (KZ.commentsRU, 25)]:
                self.add(node, pred, clean(row[col]))
            for pred, m, d in [(KZ.harvestStart, 14, 13), (KZ.harvestEnd, 16, 15)]:
                if clean(row[m]) or clean(row[d]):
                    self.add(node, pred, f'{clean(row[m])}-{clean(row[d])}')
            # Link only unambiguous comma-delimited names; grouped names stay as source text.
            text = clean(row[3])
            match = re.search(r'variet(?:y|ies)\s+(?:is|are)\s*:?\s*(.*)', text, re.I)
            if match:
                for part in match.group(1).split(','):
                    name = re.sub(r'\betc\.?$', '', part.strip(), flags=re.I).strip(' .;')
                    if not name or any(c in name for c in '():') or len(name.split()) > 7:
                        continue
                    existed = (crop, key(name)) in self.varieties
                    var = self.variety(crop, name)
                    self.g.add((node, KZ.listsVariety, var))
                    joins += int(existed)
        self.audit['counts']['calendar_records'] = records
        self.audit['counts']['calendar_variety_exact_matches'] = joins

    def lexicon(self):
        # Term matching creates mentions only. It never asserts disease causation or diagnosis.
        aliases = defaultdict(set)
        for label, node in self.crops.items():
            if len(label) >= 3:
                aliases[node].add(label.casefold())
        additional = {'Wheat': ['wheat', 'gandum'], 'Rice': ['rice', 'paddy'],
                      'Maize': ['maize', 'corn'], 'Chickpea': ['chickpea', 'chick pea', 'gram'],
                      'Eggplant': ['brinjal', 'eggplant'], 'Mung bean': ['mung', 'moong', 'green gram'],
                      'Sugarcane': ['sugarcane', 'sugar cane'], 'Cotton': ['cotton'],
                      'Mustard': ['mustard'], 'Potato': ['potato'], 'Tomato': ['tomato']}
        for label, words in additional.items():
            node = self.crop(label)
            aliases[node].update(words)
        terms = []
        for node, words in aliases.items():
            terms.append((re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + r')(?!\w)', re.I), node, KZ.mentionsCrop))
        vocab = {
            'disease': ('Disease', KZ.mentionsDisease, ['yellow rust', 'stripe rust', 'leaf rust', 'stem rust', 'powdery mildew', 'downy mildew', 'late blight', 'early blight', 'bacterial blight', 'leaf spot', 'root rot', 'wilt', 'anthracnose', 'smut']),
            'pest': ('Pest', KZ.mentionsPest, ['aphid', 'aphids', 'thrips', 'whitefly', 'whiteflies', 'bollworm', 'stem borer', 'armyworm', 'jassid', 'jassids']),
            'symptom': ('Symptom', KZ.mentionsSymptom, ['yellow stripes', 'yellowing', 'brown spots', 'wilting', 'leaf curling']),
        }
        for kind, (cls, pred, names) in vocab.items():
            for name in names:
                node = uri(kind, name)
                self.g.add((node, RDF.type, KZ[cls]))
                self.add(node, RDFS.label, name)
                terms.append((re.compile(r'(?<!\w)' + re.escape(name) + r'(?!\w)', re.I), node, pred))
        return terms

    def add_mentions(self, node, text, lexicon):
        for pattern, entity, pred in lexicon:
            if pattern.search(text):
                self.g.add((node, pred, entity))

    def qa_ingest(self, lexicon):
        # CSV locators are logical record rows including the header. Quoted
        # multiline fields can span several physical text-file lines.
        filename = 'merged_agriculture_dataset.csv'
        src = self.sources[filename]
        seen = {}
        count = duplicates = flagged = 0
        normalized = ROOT / 'Dataset/processed/qa_records.jsonl'
        with (ROOT / 'Data' / filename).open(encoding='utf-8-sig', newline='') as f, normalized.open('w') as out:
            for physical_row, row in enumerate(csv.DictReader(f), 2):
                count += 1
                node = fixed('qa', f'row-{physical_row:06d}')
                q, a = clean(row['question']), clean(row['answer'])
                self.record(node, KZ.QAPair, src, physical_row, status='unvalidated-qa')
                for pred, value in [(KZ.question, q), (KZ.answer, a), (KZ.rawQuestion, row['question']), (KZ.rawAnswer, row['answer'])]:
                    # Empty source fields are retained as explicit empty strings.
                    self.g.add((node, pred, Literal(value)))
                flags = []
                signature = (q.casefold(), a.casefold())
                if signature in seen:
                    self.add(node, KZ.duplicateOfRow, seen[signature], XSD.integer)
                    duplicates += 1
                    flags.append('duplicate-qa-pair')
                else:
                    seen[signature] = physical_row
                if not q or not a:
                    flags.append('empty-question-or-answer')
                if re.search(r'\brainfall\(mm\)|temp\(max/min\)|humidity\(max/min\)', a, re.I):
                    flags.append('weather-template-answer-review')
                if 'Â' in row['answer'] or 'Ã' in row['answer']:
                    flags.append('encoding-review')
                if re.search(r'\bspray\b|\bpesticide\b|\bfungicide\b|\binsecticide\b', q + ' ' + a, re.I):
                    flags.append('chemical-advice-unverified')
                if flags:
                    flagged += 1
                    self.add(node, KZ.qualityFlags, '|'.join(flags))
                self.add_mentions(node, q + ' ' + a, lexicon)
                self.index(node, 'qa', q + ' ' + a, src, f'CSV row {physical_row}', 'unvalidated-qa')
                out.write(json.dumps({'uri': str(node), 'row': physical_row, 'question': q, 'answer': a, 'flags': flags}, ensure_ascii=False) + '\n')
        self.audit['counts'].update(qa_records=count, duplicate_qa_pairs=duplicates, flagged_qa_records=flagged)

    def pdf_ingest(self, lexicon):
        pages = chunks = 0
        for p in sorted((ROOT / 'Data').glob('*.pdf')):
            src = self.sources[p.name]
            reader = PdfReader(p)
            stem = p.stem.replace(' ', '_')
            output = ROOT / 'Dataset/processed/pdf_text' / stem
            output.mkdir(parents=True, exist_ok=True)
            blank_pages = []
            for page_num, page in enumerate(reader.pages, 1):
                pages += 1
                raw = page.extract_text(extraction_mode='layout') or ''
                node = uri('pdf-page', f'{p.name}|{page_num}')
                self.record(node, KZ.DocumentPage, src, status='source-text-unstructured')
                self.g.add((node, KZ.pageOf, src))
                self.add(node, KZ.pageNumber, page_num, XSD.integer)
                self.g.add((node, KZ.text, Literal(raw)))
                self.add(node, KZ.extractionMethod, 'pypdf-layout; no OCR or image extraction')
                (output / f'page-{page_num:03d}.txt').write_text(raw)
                if not raw.strip():
                    blank_pages.append(page_num)
                words = clean(raw).split()
                for n, start in enumerate(range(0, len(words), 260), 1):
                    text = ' '.join(words[start:start + 300])
                    chunk = uri('pdf-chunk', f'{p.name}|{page_num}|{n}')
                    self.record(chunk, KZ.DocumentChunk, src, status='source-text-unstructured')
                    self.g.add((chunk, KZ.chunkOf, node))
                    self.add(chunk, KZ.chunkIndex, n, XSD.integer)
                    self.add(chunk, KZ.text, text)
                    self.add_mentions(chunk, text, lexicon)
                    self.index(chunk, 'pdf', text, src, f'PDF page {page_num}, passage {n}', 'source-text-unstructured')
                    chunks += 1
            for source in self.audit['sources']:
                if source['file'] == p.name:
                    source['pdf_pages'] = len(reader.pages)
                    source['pages_without_extracted_text'] = blank_pages
        self.audit['counts'].update(pdf_pages=pages, pdf_chunks=chunks)
        # Small manually checked numeric observations are tied to exact source pages.
        observations = [
            ('Year Book 23-24.pdf', 3, 'Agriculture share of GDP', '24', 'percent', '2023-24', 'Pakistan'),
            ('Year Book 23-24.pdf', 3, 'Labour force employed in agriculture', '37.4', 'percent', '2023-24', 'Pakistan'),
            ('Year Book 23-24.pdf', 3, 'Agriculture sector growth', '6.25', 'percent', '2023-24', 'Pakistan'),
            ('ce0954en.pdf', 2, 'Global agricultural pesticide use', '3.92', 'million tonnes active ingredients', '2024', 'World'),
            ('ce0954en.pdf', 2, 'Global pesticides use per cropland area', '2.49', 'kg/ha', '2024', 'World'),
        ]
        for filename, pg, metric, value, unit, period, location in observations:
            node = uri('observation', f'{filename}|{pg}|{metric}')
            self.record(node, KZ.NumericObservation, self.sources[filename], status='manually-checked-report-value')
            self.g.add((node, PROV.wasDerivedFrom, uri('pdf-page', f'{filename}|{pg}')))
            for pred, val in [(KZ.metric, metric), (KZ.unit, unit), (KZ.period, period)]:
                self.add(node, pred, val)
            self.add(node, KZ.numericValue, value, XSD.decimal)
            loc = self.country if location == 'Pakistan' else uri('location', 'World')
            self.g.add((loc, RDF.type, KZ.Location))
            self.add(loc, RDFS.label, location)
            self.g.add((node, KZ.observationLocation, loc))
        self.audit['counts']['numeric_observations'] = len(observations)

    def run(self):
        for d in ['Dataset/processed', 'Ontology', 'RDF_Knowledge_Graph', 'Results']:
            (ROOT / d).mkdir(parents=True, exist_ok=True)
        schema = build_schema()
        schema.serialize(ROOT / 'Ontology/kisan_zindabad.ttl', format='turtle')
        schema.serialize(ROOT / 'Ontology/kisan_zindabad.owl', format='xml')
        print('Preserving all sources and spreadsheet rows...', flush=True)
        self.sources_and_rows()
        print('Building variety and planting-window relationships...', flush=True)
        self.varieties_ingest()
        self.calendar_ingest()
        # Ensure all crops exist before the shared entity lexicon is compiled.
        lexicon = self.lexicon()
        print('Ingesting every Q&A row...', flush=True)
        self.qa_ingest(lexicon)
        print('Extracting every PDF page as text...', flush=True)
        self.pdf_ingest(lexicon)
        print('Serializing RDF...', flush=True)
        self.g.serialize(ROOT / 'RDF_Knowledge_Graph/instances.ttl', format='turtle')
        self.g.serialize(ROOT / 'RDF_Knowledge_Graph/instances.nt', format='nt')
        # Small domain graph for Protégé: schema plus source/structured records, no QA/PDF text.
        core = graph()
        core += schema
        excluded = {KZ.QAPair, KZ.DocumentPage, KZ.DocumentChunk, KZ.SpreadsheetRow}
        excluded_subjects = {s for cls in excluded for s in self.g.subjects(RDF.type, cls)}
        for s, p, o in self.g:
            if s not in excluded_subjects and p != KZ.rawRow:
                core.add((s, p, o))
        core.serialize(ROOT / 'Ontology/kisan_zindabad_with_data.owl', format='xml')
        core.serialize(ROOT / 'RDF_Knowledge_Graph/structured.ttl', format='turtle')
        self.audit['counts'].update(instance_triples=len(self.g), schema_triples=len(schema),
                                     structured_schema_and_data_triples=len(core), crops=len(self.crops),
                                     seed_varieties=len(set(self.varieties.values())),
                                     spreadsheet_rows=len(self.source_rows))
        dbpath = ROOT / 'Dataset/processed/search.sqlite'
        if dbpath.exists():
            dbpath.unlink()
        with sqlite3.connect(dbpath) as conn:
            conn.execute('CREATE VIRTUAL TABLE passages USING fts5(uri UNINDEXED, kind UNINDEXED, text, source UNINDEXED, locator UNINDEXED, status UNINDEXED)')
            conn.executemany('INSERT INTO passages VALUES (?,?,?,?,?,?)', self.search)
        self.audit['counts']['search_records'] = len(self.search)
        self.audit['normalization'] = [
            'All 25,410 Q&A rows retained including duplicates; original and normalized fields both stored. CSV locators are logical record numbers including the header, not physical text-file lines.',
            'All nonempty rows of every worksheet retained as cell-addressed JSON, including formulas, headings, totals and notes.',
            'Variety crop context follows section headings; repeated rice Basmati entries retain separate source records.',
            'NWFP/KP/KPK location names normalized to Khyber Pakhtunkhwa; original spelling retained.',
            'Sweet corn is not equated with grain maize; rapeseed/mustard group is not equated with mustard.',
            'Exact crop-scoped alphanumeric variety matches join sources; no fuzzy matches are accepted.',
            'Dates use leap-year 2000 ordinal values for recurring seasonal windows, including cross-year windows.',
            'Text mentions are lexical candidates only, never crop-disease, resistance, or chemical-treatment assertions.',
            'PDF pages are fully text-extracted, with original PDFs retained. Tables/images are not all converted to semantic facts.',
        ]
        write_json(ROOT / 'Results/data_audit.json', self.audit)
        write_json(ROOT / 'Dataset/source_manifest.json', self.audit['sources'])
        print(json.dumps(self.audit['counts'], indent=2), flush=True)


if __name__ == '__main__':
    Builder().run()
