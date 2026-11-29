"""Run the complete OWL API OWL2-DL profile checker shipped with installed Protégé.

macOS: python scripts/check_owl_profile.py
Optional --protege points at the application's Contents directory. No downloads are performed.
Reports are separate from SHACL/HermiT, which check different properties of the model.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--protege', type=Path)
    parser.add_argument('--ontology', type=Path, default=ROOT / 'ontology/kisan_zindabad_with_data.owl')
    args = parser.parse_args()
    contents = args.protege or next(Path('/Applications').glob('Prot*g*.app/Contents'), None)
    if contents is None or not (contents / 'bundles/owlapi-osgidistribution.jar').is_file():
        raise SystemExit('Install Protégé Desktop or pass --protege /path/to/Protege.app/Contents.')
    javac = shutil.which('javac')
    if not javac:
        raise SystemExit('A JDK with javac is required for the OWL API profile check.')
    java = contents / 'jre/bin/java'
    if not java.is_file():
        raise SystemExit('This helper expects a Protégé application bundle containing jre/bin/java.')
    with tempfile.TemporaryDirectory(prefix='kisan-owl-profile-') as temporary:
        work = Path(temporary)
        dependencies = work / 'dependencies'
        dependencies.mkdir()
        # Protégé's OSGi distribution nests its dependencies; expose these to a plain Java process.
        with zipfile.ZipFile(contents / 'bundles/owlapi-osgidistribution.jar') as archive:
            for name in archive.namelist():
                if name.startswith('lib/') and name.endswith('.jar'):
                    (dependencies / Path(name).name).write_bytes(archive.read(name))
        bundles = str(contents / 'bundles/*')
        subprocess.run([javac, '--release', '11', '-cp', bundles, '-d', temporary,
                        str(ROOT / 'scripts/CheckOwlProfile.java')], check=True)
        result = subprocess.run([str(java), '-cp', ':'.join([temporary, bundles, str(dependencies / '*')]),
                                 'CheckOwlProfile', str(args.ontology.resolve())], capture_output=True, text=True, check=True)
    lines = result.stdout.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('file='))
    report = '\n'.join(lines[start:]) + '\n'
    out = ROOT / 'results/validation'
    out.mkdir(parents=True, exist_ok=True)
    stem = 'owlapi_profile' if args.ontology.resolve() == (ROOT / 'ontology/kisan_zindabad_with_data.owl') else args.ontology.stem + '_owlapi_profile'
    (out / (stem + '.txt')).write_text(report)
    ontology_path = args.ontology.resolve()
    profile = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
               'ontology': str(ontology_path.relative_to(ROOT)) if ontology_path.is_relative_to(ROOT) else str(ontology_path),
               'ontology_sha256': hashlib.sha256(args.ontology.read_bytes()).hexdigest(),
               'checker': 'Protégé bundled OWL API OWL2DLProfile',
               'in_profile': 'owl2_dl_profile=true' in lines,
               'violations': int(next(line.split('=', 1)[1] for line in lines if line.startswith('violations=')))}
    (out / (stem + '.json')).write_text(json.dumps(profile, indent=2) + '\n')
    print(report, end='')
    if not profile['in_profile']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
