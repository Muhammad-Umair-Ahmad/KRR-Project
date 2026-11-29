"""User assertions kept separate from verified agronomic knowledge."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from datetime import date


@dataclass
class FarmContext:
    province: str = ""
    zone: str = ""
    district: str = ""
    date: str = ""
    crop: str = ""
    variety: str = ""
    irrigation: str = "unknown"
    stage: str = ""
    plant_part: str = ""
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
            if f.name not in {"soil_test", "symptoms"} and (not isinstance(v, str) or len(v) > 160):
                raise ValueError(f"Invalid {f.name}")
        if obj.date:
            date.fromisoformat(obj.date)
        if obj.irrigation not in {"unknown", "irrigated", "rainfed"}:
            raise ValueError("irrigation must be unknown, irrigated or rainfed")
        if obj.units not in {"source", "acre"}:
            raise ValueError("units must be source or acre")
        if not isinstance(obj.soil_test, bool):
            raise ValueError("soil_test must be true or false")
        if not isinstance(obj.symptoms, list) or len(obj.symptoms) > 12 or any(not isinstance(s, str) or not s.strip() or len(s) > 120 for s in obj.symptoms):
            raise ValueError("Provide at most 12 short symptom descriptions")
        obj.symptoms = list(dict.fromkeys(s.strip().lower() for s in obj.symptoms))
        return obj

    def update(self, patch):
        value = self.to_dict()
        if 'crop' in patch and not isinstance(patch['crop'],str):
            raise ValueError('crop must be a string')
        # Symptoms and problems from a previous crop must never silently carry over.
        if "crop" in patch and patch["crop"].casefold() != self.crop.casefold():
            for name, default in {"variety": "", "stage": "", "plant_part": "", "symptoms": [], "problem": "", "resistance_target": ""}.items():
                value[name] = default
        value.update(patch)
        return self.from_dict(value)
