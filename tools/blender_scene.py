"""Shared Blender settings for offline renders and texture baking."""
from pathlib import Path

import bpy

from scene_catalog import ROOT


def open_blend(code):
    source = ROOT / 'blender' / (code + '.blend')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    if Path(bpy.data.filepath).resolve() != source:
        raise RuntimeError('Could not load ' + str(source))
    scene = bpy.context.scene
    # Disabling the visible stamp alone leaves the local path in JPEG metadata.
    scene.render.use_stamp_filename = scene.render.use_stamp_hostname = False
    return scene


def configure_cycles(scene, *, allow_cpu=False):
    scene.render.engine = 'CYCLES'
    scene.render.use_persistent_data = False
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        if not any(device.type == 'OPTIX' for device in prefs.devices):
            raise RuntimeError('No OptiX GPU available')
        for device in prefs.devices:
            device.use = device.type == 'OPTIX'
        scene.cycles.device = 'GPU'
    except (TypeError, RuntimeError):
        if not allow_cpu:
            raise
        scene.cycles.device = 'CPU'
