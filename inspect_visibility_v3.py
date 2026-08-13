# -*- coding: utf-8 -*-
from pathlib import Path
import FreeCAD as App

root = Path(__file__).resolve().parent
doc = App.openDocument(str(root / "output" / "KPK_v3_MASTER_единая_модель.FCStd"))
for name in ["P00_INSTRUCTIONS", "P01_EXISTING", "P02_TECHNOLOGY", "P03_GROUND_FULL", "P06_PIT_SECTION", "P07_CABLES", "P09_GROUNDING", "P10_PIT_WORKS"]:
    obj = doc.getObject(name)
    print(name, getattr(obj.ViewObject, "Visibility", None), len(getattr(obj, "Group", [])))
for name in ["SitePad", "PipelineShell", "ExcavatedGroundSection", "N06Cable", "GroundStrip", "PitShoringBoards"]:
    obj = doc.getObject(name)
    print("CHILD", name, getattr(obj.ViewObject, "Visibility", None), obj.Shape.isNull(), obj.Shape.isValid())
