"""Extract the compositing controls that survive the transfer to a WebGL view.
Run in Blender after changing the light or compositing setup of a scene.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_scene import open_blend
from scene_catalog import ROOT, load_catalog, select_scenes


def profile(scene):
    settings = {}
    group = scene.compositing_node_group
    if not group or not scene.render.use_compositing:
        return settings
    # Exclude disconnected experiments and previews. Only connected nodes
    # can contribute to the final image.
    connected = set()

    def walk(node):
        if node in connected:
            return
        connected.add(node)
        for socket in node.inputs:
            for link in socket.links:
                walk(link.from_node)

    for node in group.nodes:
        if node.type == 'GROUP_OUTPUT' and node.is_active_output:
            walk(node)
    for node in group.nodes:
        if node not in connected or node.mute:
            continue
        inputs = node.inputs
        if node.type == 'GLARE':
            values = {key.lower(): round(inputs[key].default_value, 5)
                      for key in ('Threshold', 'Smoothness', 'Strength', 'Size', 'Saturation')}
            # The surface atlas has exposure applied already. Translate
            # scene-referred thresholds into that same linear space.
            for key in ('threshold', 'smoothness'):
                values[key] = round(values[key] * 2 ** scene.view_settings.exposure, 5)
            settings.setdefault('glare', []).append(values)
        elif node.type == 'HUE_SAT' and inputs['Hue'].default_value == .5:
            settings['saturation'] = round(inputs['Saturation'].default_value, 5)
            settings['value'] = round(inputs['Value'].default_value, 5)
        elif node.type == 'MIX' and node.blend_type == 'ADD' and not inputs['B'].is_linked:
            color = inputs['B'].default_value
            if not inputs['Factor'].is_linked and hasattr(color, '__len__'):
                settings['lift'] = [round(c * inputs['Factor'].default_value, 6) for c in color[:3]]
    return settings


if __name__ == '__main__':
    scenes = load_catalog()
    output = ROOT / 'src/light-settings.json'
    profiles = json.loads(output.read_text(encoding='utf-8')) if output.exists() else {}
    for entry in select_scenes(scenes):
        code = entry['code']
        profiles[code] = profile(open_blend(code))
    codes = [s['code'] for s in scenes]
    lines = [f'  "{code}": {json.dumps(profiles[code])}' for code in codes if code in profiles]
    output.write_text('{\n' + ',\n'.join(lines) + '\n}\n', encoding='utf-8')
