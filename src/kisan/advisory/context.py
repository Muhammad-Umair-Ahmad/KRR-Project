"""User assertions kept separate from verified agronomic knowledge."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from datetime import date
from uuid import uuid4


@dataclass
class FarmContext:
    province: str = ""
    zone: str = ""
    district: str = ""
    date: str = ""
    planning_month: str = ""
    crop: str = ""
    variety: str = ""
    irrigation: str = "unknown"
    stage: str = ""
    plant_part: str = ""
    case_id: str = field(default_factory=lambda: uuid4().hex)
    field_name: str = ""
    language: str = "en"
    onset: str = ""
    crop_age: str = ""
    spread: str = "unknown"
    severity: str = "unknown"
    absent_symptoms: list[str] = field(default_factory=list)
    uncertain_symptoms: list[str] = field(default_factory=list)
    symptoms: list[str] = field(default_factory=list)
    problem: str = ""
    resistance_target: str = ""
    soil_test: bool = False
    units: str = "source"

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, value=None):
        value = value or {}
        unknown = set(value) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"Unknown farm fields: {', '.join(sorted(unknown))}")
        obj = cls(**value)
        for f in fields(cls):
            v = getattr(obj, f.name)
            if f.name not in {"soil_test", "symptoms", "absent_symptoms", "uncertain_symptoms"} and (not isinstance(v, str) or len(v) > 160):
                raise ValueError(f"Invalid {f.name}")
        if obj.date:
            date.fromisoformat(obj.date)
        if obj.planning_month:
            date.fromisoformat(obj.planning_month + '-01')
            if len(obj.planning_month) != 7:raise ValueError('Use YYYY-MM for planning_month')
        if obj.irrigation not in {"unknown", "irrigated", "rainfed"}:
            raise ValueError("irrigation must be unknown, irrigated or rainfed")
        if obj.units not in {"source", "acre"}:
            raise ValueError("units must be source or acre")
        if not isinstance(obj.soil_test, bool):
            raise ValueError("soil_test must be true or false")
        from kisan.advisory.vocabulary import canonical
        if obj.language not in {'en','ur-Latn','ur'}:raise ValueError('Unsupported language')
        if obj.spread not in {'unknown','one_plant','scattered','widespread','rapid'}:raise ValueError('Invalid spread')
        if obj.severity not in {'unknown','mild','moderate','severe'}:raise ValueError('Invalid severity')
        if not obj.case_id.isalnum() or len(obj.case_id)>80:raise ValueError('Invalid case ID')
        for key in ['symptoms','absent_symptoms','uncertain_symptoms']:
            value=getattr(obj,key)
            if not isinstance(value,list) or len(value)>24 or any(not isinstance(s,str) or not s.strip() or len(s)>120 for s in value):raise ValueError('Provide short symptom lists')
            setattr(obj,key,list(dict.fromkeys(canonical(s) for s in value)))
        if set(obj.symptoms)&set(obj.absent_symptoms) or set(obj.symptoms)&set(obj.uncertain_symptoms) or set(obj.absent_symptoms)&set(obj.uncertain_symptoms):raise ValueError('An observation cannot be present, absent and unknown at the same time')
        return obj

    def update(self, patch):
        value = self.to_dict()
        if 'crop' in patch and not isinstance(patch['crop'],str):
            raise ValueError('crop must be a string')
        # Symptoms and problems from a previous crop must never silently carry over.
        if ("crop" in patch and patch["crop"].casefold() != self.crop.casefold()) or ("field_name" in patch and patch["field_name"] != self.field_name):
            for name, default in {"variety": "", "stage": "", "plant_part": "", "symptoms": [], "problem": "", "resistance_target": "", "absent_symptoms": [], "uncertain_symptoms": [], "onset":"", "crop_age":"", "spread":"unknown", "severity":"unknown", "case_id":uuid4().hex}.items():
                value[name] = default
        patch=dict(patch)
        if patch.get('date') and patch['date'] != self.date:
            value['planning_month']=''
        # Case identity is server-owned; explicit restoration uses SessionStore.select_case.
        patch.pop('case_id',None)
        value.update(patch)
        return self.from_dict(value)
