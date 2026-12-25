"""Extend scene 12 from the preserved, unmodified Blender project."""
from pathlib import Path
from shutil import copy2
import sys
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import lounge_room, lounge_pictures, lounge_sky, lounge_chair, lounge_garden, lounge_shore


def build():
    dest=ROOT/'blender/12.blend'
    source=ROOT/'.work/12-review/before/blender_12.blend'
    if not source.exists():
        bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
        if '12 · 扩建' in bpy.data.collections:
            raise ValueError('请保留场景 12 扩建前的原工程')
        source.parent.mkdir(exist_ok=True,parents=True)
        copy2(dest,source)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene.name=='12'
    for module in (lounge_room,lounge_pictures,lounge_chair,lounge_garden,lounge_sky,lounge_shore):
        print(module.__name__,flush=True)
        module.build()
    scene['范围']='左墙三幅挂画、地面、天井和右侧露台按三段录播核对。室内延伸至普通后墙，全景取景点后另留 3.25 米。楼上栏杆外侧、海岸和遮挡处依相邻构件补全。'
    scene['参考']='保留原始正面机位与室内布光，扩建对照见本机工程记录。'
    scene['材质']='屏幕、地毯、三幅挂画、墙面、地面和室外纹理已内嵌。'
    scene['使用']='F12 渲染场景 12。'
    for obj in list(scene.objects):
        if obj.type=='CAMERA' and obj!=scene.camera:
            bpy.data.objects.remove(obj,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    assert len([o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SPOT'])==3
    assert all(img.packed_file for img in bpy.data.images if img.source=='FILE')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':
    build()
