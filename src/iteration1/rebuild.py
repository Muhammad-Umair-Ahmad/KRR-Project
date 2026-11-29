"""Rebuild the v1.0 graph from raw files with the recovered original ingestion."""
from __future__ import annotations

import gzip
import json
import shutil
import tempfile
from pathlib import Path

from kisan.common import DATA_RAW, INSTANCES_V10, RESULTS


def rebuild() -> dict:
    from iteration1.legacy import common

    with tempfile.TemporaryDirectory(prefix="kisan-iteration1-") as temp:
        stage = Path(temp)
        (stage / "Data").symlink_to(DATA_RAW, target_is_directory=True)
        original_root = common.ROOT
        common.ROOT = stage
        from iteration1.legacy import build
        build_root = build.ROOT
        build.ROOT = stage
        try:
            build.Builder().run()
            graph = stage / "RDF_Knowledge_Graph" / "instances.ttl"
            INSTANCES_V10.parent.mkdir(parents=True, exist_ok=True)
            with graph.open("rb") as source, gzip.open(INSTANCES_V10, "wb") as target:
                shutil.copyfileobj(source, target)
            audit = json.loads((stage / "Results" / "data_audit.json").read_text())
            out = RESULTS / "build"
            out.mkdir(parents=True, exist_ok=True)
            (out / "iteration1_raw_build.json").write_text(json.dumps(audit, indent=2))
            return audit
        finally:
            common.ROOT, build.ROOT = original_root, build_root
