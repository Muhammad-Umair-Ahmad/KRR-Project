"""Meaningful regression tests for reasoning, window boundaries and evidence handling."""
import json
import unittest
from rdflib import Literal
from rdflib.namespace import OWL, RDF, RDFS
from kisan.common import KZ, ROOT, fixed, graph
from kisan.build import within_window, ordinal, crop_name
from kisan.reason import closure


class CalendarTests(unittest.TestCase):
    def test_inclusive_dates_and_cross_year(self):
        start, end = ordinal(11, 1), ordinal(12, 15)
        self.assertTrue(within_window(11, 1, start, end))
        self.assertTrue(within_window(12, 15, start, end))
        self.assertFalse(within_window(12, 16, start, end))
        start, end = ordinal(11, 1), ordinal(2, 15)
        self.assertTrue(within_window(1, 10, start, end))
        self.assertTrue(within_window(12, 1, start, end))
        self.assertFalse(within_window(7, 1, start, end))

    def test_leap_day_all_year_and_invalid_dates(self):
        self.assertTrue(within_window(2, 29, 1, 366, True))
        with self.assertRaises(ValueError):
            ordinal(2, 30)

    def test_do_not_overmerge_distinct_crop_types(self):
        self.assertNotEqual(crop_name('Corn, sweet'), crop_name('MAIZE (GRAIN)'))
        self.assertEqual(crop_name('Wheat, bread'), crop_name('WHEAT'))


class ReasoningTests(unittest.TestCase):
    def test_inferred_fact_absence_and_rule_chaining(self):
        g = graph()
        wheat, variety = fixed('test', 'wheat'), fixed('test', 'variety')
        g.add((KZ.CerealCrop, RDFS.subClassOf, KZ.Crop))
        g.add((KZ.Crop, RDFS.subClassOf, KZ.AgriculturalEntity))
        g.add((wheat, RDF.type, KZ.CerealCrop))
        g.add((variety, KZ.varietyOf, wheat))
        g.add((KZ.varietyOf, OWL.inverseOf, KZ.hasVariety))
        result, proofs = closure(g)
        for fact in [(wheat, RDF.type, KZ.Crop), (wheat, RDF.type, KZ.AgriculturalEntity), (wheat, KZ.hasVariety, variety)]:
            self.assertNotIn(fact, g)
            self.assertIn(fact, result)
            self.assertIn(fact, proofs)

    def test_subproperty_and_domain_range(self):
        g = graph()
        q, crop = fixed('test', 'q'), fixed('test', 'crop')
        g.add((KZ.mentionsCrop, RDFS.subPropertyOf, KZ.mentionsEntity))
        g.add((KZ.mentionsCrop, RDFS.domain, KZ.SourceRecord))
        g.add((KZ.mentionsCrop, RDFS.range, KZ.Crop))
        g.add((q, KZ.mentionsCrop, crop))
        inferred, _ = closure(g)
        self.assertIn((q, KZ.mentionsEntity, crop), inferred)
        self.assertIn((q, RDF.type, KZ.SourceRecord), inferred)
        self.assertIn((crop, RDF.type, KZ.Crop), inferred)
        self.assertNotIn((crop, KZ.mentionsEntity, q), inferred)

    def test_transitive_location(self):
        g = graph()
        a,b,c = [fixed('test', n) for n in ['zone','province','country']]
        g.add((KZ.locatedIn, RDF.type, OWL.TransitiveProperty))
        g.add((a,KZ.locatedIn,b)); g.add((b,KZ.locatedIn,c))
        inferred,_ = closure(g)
        self.assertIn((a,KZ.locatedIn,c),inferred)
        self.assertNotIn((c,KZ.locatedIn,a),inferred)

    def test_datatype_ranges_do_not_create_literal_subjects(self):
        from rdflib.namespace import XSD
        from rdflib import URIRef, BNode
        g = graph()
        g.add((KZ.question,RDFS.range,XSD.string))
        g.add((fixed('test','q'),KZ.question,Literal('wheat')))
        inferred,_ = closure(g)
        self.assertTrue(all(isinstance(s,(URIRef,BNode)) for s,_,_ in inferred))


class AdvisorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from kisan.advisor import Advisor
        cls.advisor = Advisor()

    def test_planting_parameter_binding_and_missing_zone(self):
        result = self.advisor.plant('Central Punjab','2026-11-14')
        self.assertGreater(len(result['records']),0)
        self.assertTrue(all(r['zoneName']=='Central Punjab' for r in result['records']))
        injection = self.advisor.plant('" } UNION { ?s ?p ?o } #', '2026-11-14')
        self.assertEqual(injection['records'],[])

    def test_no_unsupported_chemical_advice(self):
        result = self.advisor.ask('Which fungicide can I safely spray on wheat?')
        self.assertEqual(result['mode'],'insufficient-evidence')
        self.assertEqual(result['records'],[])

    def test_natural_language_planting_route(self):
        result=self.advisor.ask('What can I sow in Central Punjab on 2026-11-14?')
        self.assertEqual(result['mode'],'structured-graph')
        self.assertGreater(len(result['records']),0)

    def test_archive_is_opt_in_and_evidence_is_rdf_backed(self):
        result=self.advisor.search('wheat yellow rust')
        self.assertTrue(all(r['status']!='unvalidated-qa' for r in result['records']))
        self.assertTrue(all(r['supporting_triples'] for r in result['records']))


if __name__ == '__main__':
    unittest.main()
