"""Extract only the four packed poster sources used by 33. Run inside Blender."""
from pathlib import Path
import bpy

base = Path(__file__).resolve().parents[1]
out = base/'.work'/'33'/'sources'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(base/'blender'/'2.blend'), load_ui=False)
for img, file in [('冬日奇迹_四周年.png','Winter'),('贝拉_签名.png','Bella'),
                  ('乃琳_签名.png','Eileen'),('嘉然_签名.png','Diana')]:
    bitmap = bpy.data.images[img]
    assert bitmap.packed_file and all(bitmap.size)
    (out/(file+'.png')).write_bytes(bitmap.packed_file.data)
    print(file, tuple(bitmap.size))
