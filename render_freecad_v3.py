# -*- coding: utf-8 -*-
from __future__ import annotations

import time
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
MODEL = OUT / "KPK_v3_MASTER_единая_модель.FCStd"

doc = App.openDocument(str(MODEL))
view = Gui.activeDocument().activeView()


TOP = [f"P{i:02d}_" for i in range(14)]


def top_parts():
    return [obj for obj in doc.Objects if obj.TypeId == "App::Part" and any(obj.Name.startswith(prefix) for prefix in TOP)]


def parse_color(value):
    return tuple(float(item) for item in value.split(","))


def style_all():
    for obj in doc.Objects:
        if obj.TypeId != "Part::Feature" or obj.ViewObject is None:
            continue
        try:
            color = obj.getPropertyByName("Цвет_превью")
            if color:
                obj.ViewObject.ShapeColor = parse_color(color)
                obj.ViewObject.LineColor = tuple(max(0.0, v * 0.42) for v in parse_color(color))
            transparency = obj.getPropertyByName("Прозрачность_превью")
            if transparency is not None:
                obj.ViewObject.Transparency = int(transparency)
            obj.ViewObject.DisplayMode = "Flat Lines"
        except Exception:
            pass


def set_tree_visible(obj, state):
    """Set actual leaf visibility, not only the App::Part container flag."""
    if state and obj.ViewObject is not None:
        obj.ViewObject.Visibility = True
    for child in getattr(obj, "Group", []):
        set_tree_visible(child, state)
    if not state and obj.ViewObject is not None:
        obj.ViewObject.Visibility = False


def set_descendants_visible(obj, state=True):
    for child in getattr(obj, "Group", []):
        if child.ViewObject is not None:
            child.ViewObject.Visibility = state
        set_descendants_visible(child, state)


def set_top_visible(names):
    wanted = set(names)
    for part in top_parts():
        set_tree_visible(part, part.Name in wanted)


def set_obj_visible(name, state):
    obj = doc.getObject(name)
    if obj is not None and obj.ViewObject is not None:
        obj.ViewObject.Visibility = state


def save(name, orientation="axon"):
    if orientation == "top":
        view.viewTop()
    elif orientation == "front":
        view.viewFront()
    else:
        view.setCamera("""#Inventor V2.1 ascii
OrthographicCamera {
  orientation 0.77952873 0.32289137 0.53672723 1.31453957
}
""")
    try:
        view.setDrawStyle("Flat Lines")
    except Exception:
        pass
    Gui.updateGui()
    view.fitAll(0.86)
    Gui.updateGui()
    time.sleep(0.8)
    path = OUT / name
    view.saveImage(str(path), 2400, 1500, "White")
    print(f"RENDER={path}")


style_all()

# Default cross-section: a single file with the internal arrangement visible.
set_top_visible({
    "P01_EXISTING", "P02_TECHNOLOGY", "P06_PIT_SECTION",
    "P07_CABLES", "P09_GROUNDING", "P10_PIT_WORKS",
})
save("01_v3_единая_модель_разрез.png")

# The same section with the cable halo switched on.
set_top_visible({
    "P01_EXISTING", "P02_TECHNOLOGY", "P06_PIT_SECTION",
    "P07_CABLES", "P08_HIGHLIGHT", "P09_GROUNDING", "P10_PIT_WORKS",
})
save("02_v3_разрез_подсветка_кабелей.png")

# Close view of the valve, both vaults, shoring, cables and grounding.
set_top_visible({"P02_TECHNOLOGY", "P06_PIT_SECTION", "P07_CABLES", "P08_HIGHLIGHT", "P09_GROUNDING", "P10_PIT_WORKS"})
set_obj_visible("PipelineShell", False)
save("03_v3_узел_кран_два_вантуса.png")
set_obj_visible("PipelineShell", True)

# Operational plan. The restored ground is made transparent only for this render.
set_top_visible({"P01_EXISTING", "P02_TECHNOLOGY", "P03_GROUND_FULL", "P07_CABLES", "P09_GROUNDING"})
ground = doc.getObject("GroundOperationalFull")
old_transparency = ground.ViewObject.Transparency
ground.ViewObject.Transparency = 82
save("04_v3_план_ворота_трассы.png", "top")
ground.ViewObject.Transparency = old_transparency

# SMR overview from the construction master plan.
set_top_visible({
    "P02_TECHNOLOGY", "P05_PIT_FULL", "P07_CABLES", "P09_GROUNDING",
    "P10_PIT_WORKS", "P11_SMR_SITE", "P12_TEMP_LIGHT", "P13_DEMOLITION",
})
save("05_v3_СМР_общий_вид.png")
save("06_v3_СМР_план.png", "top")

# Restore and persist the intended master-file state. Descendants of hidden
# containers stay ON, so pressing Space on the top-level App::Part works once.
final_visible = {
    "P00_INSTRUCTIONS", "P01_EXISTING", "P02_TECHNOLOGY", "P06_PIT_SECTION",
    "P07_CABLES", "P09_GROUNDING", "P10_PIT_WORKS",
}
for part in top_parts():
    set_descendants_visible(part, True)
    part.ViewObject.Visibility = part.Name in final_visible
view.viewAxonometric()
view.fitAll(0.86)
doc.recompute()
doc.save()
print(f"SAVED={MODEL}")

try:
    Gui.getMainWindow().close()
except Exception:
    pass
