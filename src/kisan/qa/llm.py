"""LLM backends: Ollama, any OpenAI-compatible API, or an offline template (tests only)."""
from __future__ import annotations

import os
import re
import json
from pathlib import Path

import requests
import yaml

from kisan.common import ROOT


def load_config(path: str | None = None) -> dict:
    for p in ([Path(path)] if path else []) + [ROOT / "config" / "config.yaml", ROOT / "config" / "config.example.yaml"]:
        if p.exists():
            cfg = yaml.safe_load(p.read_text())
            if os.environ.get("KZ_LLM_BACKEND"):
                cfg["llm"]["backend"] = os.environ["KZ_LLM_BACKEND"]
            if os.environ.get("KZ_LLM_MODEL"):
                cfg["llm"]["model"] = os.environ["KZ_LLM_MODEL"]
            return cfg
    raise FileNotFoundError("config/config.example.yaml missing")


class LLM:
    def __init__(self, cfg: dict):
        self.c = cfg["llm"]
        self.backend = self.c["backend"]
        self.name = f"{self.backend}:{self.c['model']}" if self.backend != "offline" else "offline-template"

    def status(self) -> dict:
        if self.backend == "offline":
            return {"ready": True, "detail": "Deterministic evidence template; no language model is used."}
        if self.backend != "ollama":
            return {"ready": None, "detail": "API availability is checked when answering."}
        try:
            r = requests.get(self.c["base_url"].rstrip("/") + "/api/tags", timeout=3)
            r.raise_for_status()
            models = {m["name"] for m in r.json().get("models", [])}
            ready = self.c["model"] in models or self.c["model"] + ":latest" in models
            return {"ready": ready, "detail": "Model available." if ready else f"Configured model {self.c['model']} is not installed in Ollama."}
        except requests.RequestException:
            return {"ready": False, "detail": "Ollama is unreachable; start it to generate answers."}

    def chat(self, system: str, user: str, schema: dict | None = None) -> str:
        if self.backend == "ollama":
            r = requests.post(self.c["base_url"].rstrip("/") + "/api/chat", timeout=self.c["timeout_seconds"], json={
                "model": self.c["model"], "stream": False,
                **({"format": schema} if schema else {}),
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": self.c["temperature"], "num_predict": self.c["max_tokens"],
                            "num_ctx": self.c.get("context_length", 8192),
                            "seed": self.c.get("seed", 42)}})
            r.raise_for_status()
            return r.json()["message"]["content"].strip()
        if self.backend == "openai":
            key = os.environ.get(self.c.get("api_key_env", "LLM_API_KEY"), "")
            r = requests.post(self.c["base_url"].rstrip("/") + "/chat/completions", timeout=self.c["timeout_seconds"],
                              headers={"Authorization": f"Bearer {key}"} if key else {}, json={
                "model": self.c["model"], "temperature": self.c["temperature"], "max_tokens": self.c["max_tokens"],
                "seed": self.c.get("seed", 42),
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        if self.backend == "offline":
            return self._offline(user)
        raise ValueError(f"unknown backend {self.backend}")

    def grounded(self, system: str, user: str, evidence_ids: list[str]) -> tuple[str, str]:
        """Ask local models to attach evidence IDs to each claim as structured data.

        This validates citation syntax and known IDs, not the truth of a claim.
        OpenAI-compatible providers retain the plain-text contract.
        """
        if self.backend != "ollama":
            text = self.chat(system, user)
            return text, text
        schema = {"type": "object", "properties": {
            "claims": {"type": "array", "minItems": 1, "maxItems": 8, "items": {
                "type": "object", "properties": {
                    "text": {"type": "string"},
                    "evidence_ids": {"type": "array", "minItems": 1,
                                     "items": {"type": "string", "enum": evidence_ids}}},
                "required": ["text", "evidence_ids"], "additionalProperties": False}},
            "limitations": {"type": "array", "items": {"type": "string"}}},
            "required": ["claims", "limitations"], "additionalProperties": False}
        raw = self.chat(system, user + "\nReturn JSON matching this schema. Each claim must cite the IDs supporting that claim; "
                        "include the counts when asked. Do not invent support.\n" + json.dumps(schema), schema)
        try:
            result = json.loads(raw)
            lines = []
            for claim in result["claims"]:
                ids = claim["evidence_ids"]
                if not claim["text"].strip() or not ids or any(i not in evidence_ids for i in ids):
                    return "", raw
                lines.append(claim["text"].strip() + " " + "".join(f"[{i}]" for i in dict.fromkeys(ids)))
            lines += result.get("limitations", [])
            return "\n".join(lines), raw
        except (ValueError, KeyError, TypeError, AttributeError):
            return "", raw

    @staticmethod
    def _offline(user: str) -> str:
        """Deterministic stand-in used by tests and CI: lists the evidence, no language model involved."""
        if "EVIDENCE (from the Kisan Zindabad knowledge graph)" not in user:
            return "[offline backend: no language model configured, so no LLM-only answer can be produced]"
        ev = re.findall(r"^\[(E\d+)\] \((\w[\w ]*)\) (.*?)(?: \| source:.*)?$", user, flags=re.M)
        gaps = user.split("GAPS (asked for, but not in the graph):", 1)[1].split("Write the answer", 1)[0].strip()
        lines = [f"{text} [{eid}]" + (" (inferred)" if tag == "INFERRED" else "") for eid, tag, text in ev
                 if tag != "PREDICTED"][:8]
        lines += [f"Predicted, not verified: {text} [{eid}]" for eid, tag, text in ev if tag == "PREDICTED"][:2]
        if gaps and gaps != "(none)":
            lines += [f"The knowledge graph does not contain enough evidence for: {g.lstrip('- ')}." for g in gaps.splitlines()]
        return "[offline template answer]\n" + "\n".join(lines)
