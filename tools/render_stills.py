"""Render the initial camera of each album entry with Blender 5.3.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/render_stills.py
Optionally append -- 1 2 to regenerate only those entries.
"""
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_scene import configure_cycles, open_blend
from scene_catalog import ROOT, load_catalog, select_scenes

OUT = ROOT / 'public' / 'stills'
FULL = (2560, 1440)
THUMB = (480, 270)


def open_scene(code):
    """Use identical source visibility and render settings for all stills."""
    scene = open_blend(code)
    if not scene.camera:
        raise RuntimeError('Missing camera for scene ' + code)
    if code == '1':
        for group in bpy.data.collections:
            if '圆凳' in group.name:
                group.hide_render = True
    configure_cycles(scene)
    render = scene.render
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu = True
    render.resolution_x, render.resolution_y = FULL
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.use_border = render.use_stamp = False
    render.image_settings.file_format = 'JPEG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.quality = 96
    # Keep authored camera, depth of field, grading and glow. Suppress
    # incidental file writes in the source project's compositor.
    render.use_compositing = True
    render.compositor_precision = 'FULL'
    if scene.compositing_node_group:
        for node in scene.compositing_node_group.nodes:
            if node.type == 'OUTPUT_FILE':
                node.mute = True
    return scene


def render_still(code):
    start = time.perf_counter()
    scene = open_scene(code)
    print('Rendering', code, scene.camera.name, flush=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        full = Path(tmp) / (code + '.jpg')
        thumb = Path(tmp) / (code + '-thumb.jpg')
        scene.render.filepath = str(full)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(full))
        try:
            if tuple(image.size) != FULL:
                raise ValueError('Unexpected render dimensions: ' + str(tuple(image.size)))
            image.scale(*THUMB)
            # The loaded JPEG is already display-referred. Save the scaled
            # buffer directly so the scene's view transform is not applied twice.
            image.save(filepath=str(thumb), quality=92, save_copy=True)
        finally:
            bpy.data.images.remove(image)
        for path in (full, thumb):
            if not 0 < path.stat().st_size < 8 * 1024 * 1024:
                raise ValueError('Unexpected JPEG size: ' + str(path))
            path.replace(OUT / path.name)
    print('DONE', code, round(time.perf_counter() - start, 2), 'seconds', flush=True)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for entry in select_scenes(load_catalog()):
        render_still(entry['code'])
