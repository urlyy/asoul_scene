"""Scene selection for Blender and the offline lighting fitter."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_catalog():
    scenes = json.loads((ROOT / 'models/scenes.json').read_text(encoding='utf-8'))
    if not isinstance(scenes, list) or not scenes:
        raise ValueError('Expected at least one scene in models/scenes.json')
    codes, ids = set(), set()
    for scene in scenes:
        code, name, speed = scene['code'], scene['id'], scene.get('speed')
        if not isinstance(code, str) or not re.fullmatch('[1-9][0-9]*', code) or code in codes:
            raise ValueError(f'Invalid or duplicate scene number: {code}')
        if not isinstance(name, str) or not re.fullmatch('[a-z0-9-]+', name) or name in ids:
            raise ValueError(f'Invalid or duplicate scene ID: {name}')
        if type(speed) not in (int, float) or not 0 < speed <= sys.float_info.max:
            raise ValueError(f'Expected a finite positive speed for scene {code}')
        codes.add(code)
        ids.add(name)
    return scenes


def select_scenes(scenes, keys=None, *, surface_only=False):
    """Match catalog.mjs. Blender passes script arguments after --."""
    if keys is None:
        keys = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not keys:
        if surface_only:
            return [s for s in scenes if s['code'] != '1' and s.get('lighting') == 'surface']
        return [s for s in scenes if s.get('lighting') in ('surface', 'piano')]
    lookup = {s['id']: s for s in scenes}
    lookup.update({s['code']: s for s in scenes})
    selected = set()
    for key in keys:
        if key not in lookup:
            raise ValueError('Unknown scene: ' + key)
        code = lookup[key]['code']
        if surface_only and code == '1':
            raise ValueError('Use tools/export_piano.py for scene 1')
        if code in selected:
            raise ValueError('Duplicate scene: ' + code)
        selected.add(code)
    return [scene for scene in scenes if scene['code'] in selected]
