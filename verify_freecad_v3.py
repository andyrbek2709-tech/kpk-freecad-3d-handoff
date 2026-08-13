# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from pathlib import Path

import FreeCAD as App


ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "output" / "KPK_v3_MASTER_единая_модель.FCStd"
doc = App.openDocument(str(MODEL))

checks = []


def check(name, condition, details=""):
    ok = bool(condition)
    checks.append((name, ok, details))
    line = ("PASS" if ok else "FAIL") + " | " + name + (" | " + details if details else "")
    print(line.encode("ascii", "backslashreplace").decode("ascii"))


def obj(name):
    value = doc.getObject(name)
    check("объект существует: " + name, value is not None)
    return value


def approx(value, expected, tol=0.5):
    return abs(float(value) - expected) <= tol


check("файл модели существует", MODEL.exists(), str(MODEL))
check("единая модель содержит не менее 449 объектов", len(doc.Objects) >= 449, str(len(doc.Objects)))

top_names = [
    "P00_INSTRUCTIONS", "P01_EXISTING", "P02_TECHNOLOGY", "P03_GROUND_FULL",
    "P04_GROUND_SECTION", "P05_PIT_FULL", "P06_PIT_SECTION", "P07_CABLES",
    "P08_HIGHLIGHT", "P09_GROUNDING", "P10_PIT_WORKS", "P11_SMR_SITE",
    "P12_TEMP_LIGHT", "P13_DEMOLITION",
]
for name in top_names:
    item = obj(name)
    if item:
        check(name + " — переключаемый App::Part", item.TypeId == "App::Part", item.TypeId)

params = obj("PROJECT_PARAMETERS")
check("труба Ø1020", approx(params.Труба_наружный_диаметр.Value, 1020))
check("стенка трубы 12,5", approx(params.Труба_стенка.Value, 12.5))
check("ось трубы −2310", approx(params.Ось_трубы_ниже_земли.Value, 2310))
check("корпус крана 1780", approx(params.Кран_длина_корпуса.Value, 1780))
check("патрубки по 610", approx(params.Кран_патрубок_каждый.Value, 610))
check("ширина крана 1725", approx(params.Кран_ширина.Value, 1725))
check("ось до привода 3310", approx(params.Ось_трубы_до_привода.Value, 3310))
check("котлован 22250×14000", approx(params.Котлован_верх_длина.Value, 22250) and approx(params.Котлован_верх_ширина.Value, 14000))
check("дно 12250×4000", approx(params.Котлован_низ_длина.Value, 12250) and approx(params.Котлован_низ_ширина.Value, 4000))
check("глубина котлована 3450", approx(params.Котлован_глубина.Value, 3450))
check("временное ограждение 53 панели", params.Панели_временного_ограждения == 53)
check("дорожные плиты 22", params.Дорожные_плиты == 22)
check("мачта трактуется как позиция №5", "позици" in params.Прожекторная_мачта.lower() and "одна" in params.Прожекторная_мачта.lower())

site_pad = obj("SitePad")
check("покрытие входит в полный грунт", site_pad.getParentGeoFeatureGroup().Name == "P03_GROUND_FULL", site_pad.getParentGeoFeatureGroup().Name)

gate = obj("PermanentGate")
check("ворота шириной 5000", approx(gate.Ширина_проезда.Value, 5000))
check("ворота на восточной границе", gate.Shape.BoundBox.XMin >= 22460, f"Xmin={gate.Shape.BoundBox.XMin}")
check("ворота севернее оси крана", gate.Shape.BoundBox.YMin >= 12600, f"Ymin={gate.Shape.BoundBox.YMin}")
access = obj("PermanentAccess")
check("проезд не идёт на ось крана", access.Shape.BoundBox.YMin >= 12600, f"Ymin={access.Shape.BoundBox.YMin}")

pipe = obj("PipelineShell")
check("труба валидна", not pipe.Shape.isNull() and pipe.Shape.isValid())
check("ось трубы Y=5200", approx((pipe.Shape.BoundBox.YMin + pipe.Shape.BoundBox.YMax) / 2, 5200, 1.0))
check("ось трубы Z=−2310", approx((pipe.Shape.BoundBox.ZMin + pipe.Shape.BoundBox.ZMax) / 2, -2310, 1.0))

valve = obj("BallValveBody")
check("корпус крана валиден", not valve.Shape.isNull() and valve.Shape.isValid())
check("центр крана X=12500", approx((valve.Shape.BoundBox.XMin + valve.Shape.BoundBox.XMax) / 2, 12500, 1.0))
check("ширина корпуса соответствует 1725", approx(valve.Габарит_по_ширине.Value, 1725))
actuator = obj("ElectricActuator")
check("ось привода +1000", approx(actuator.Отметка_оси_привода.Value, 1000))

for name, expected_x in [("VaultTK1_Shell", 6800), ("VaultTK2_Shell", 18000)]:
    vault = obj(name)
    check(name + " валиден", not vault.Shape.isNull() and vault.Shape.isValid())
    check(name + " Ø3240", approx(vault.Наружный_габарит.Value, 3240))
    check(name + " высота 2110", approx(vault.Высота.Value, 2110))
    check(name + " центр X", approx((vault.Shape.BoundBox.XMin + vault.Shape.BoundBox.XMax) / 2, expected_x, 1.0))
for name in ["VaultTK1_AirVent", "VaultTK2_AirVent"]:
    vent = obj(name)
    check(name + " имеет DN100 и 2 крана", "DN100" in vent.Состав and "2×DN100" in vent.Состав)

for name in ["GroundOperationalFull", "GroundOperationalSection", "ExcavatedGroundFull", "ExcavatedGroundSection"]:
    ground = obj(name)
    check(name + " валиден", not ground.Shape.isNull() and ground.Shape.isValid())
check("разрез грунта меньше полного массива", doc.getObject("ExcavatedGroundSection").Shape.Volume < doc.getObject("ExcavatedGroundFull").Shape.Volume)

n06 = obj("N06Cable")
check("Н-06 — ВБбШвнг 4×4", "ВБбШвнг 4×4" in n06.Марка)
check("Н-06 — 40 м", approx(n06.Общая_длина.Value, 40000))
check("Н-06 — 10 м в D100", approx(n06.В_трубе_D100.Value, 10000))
check("Н-06 начинается от PB11++", "PB11++" in n06.Начало)
obj("EntryB5")
obj("N06RoadSleeve")
obj("N06MetalHose")

h17 = obj("H17Cable")
check("Н-17 остаётся действующим", "остаётся" in h17.Статус)
obj("H17Protection")
scada = obj("SCADACable")
check("SCADA снимается и ставится 10 м", approx(scada.Временный_демонтаж_и_монтаж.Value, 10000))

instrument_names = ["TE0006", "TE0002", "PT0003", "PT0004", "LSH0001", "LSH0002", "ZE0002", "XV0001"]
for name in instrument_names:
    route = obj("Route_" + name)
    check("трасса " + name + " переключается отдельно", route.TypeId == "App::Part")
    cable = obj(name + "_Cable")
    check("кабель " + name + " имеет длину", cable.Длина_по_журналу.Value >= 42000)
check("XV-0001 — 10×2×1,0", "10×2×1,0" in doc.getObject("XV0001_Cable").Жилы)
check("общая труба КИП 150×4,5 — 13 м", approx(doc.getObject("CommonDuct150").Длина.Value, 13000))

highlight = obj("P08_HIGHLIGHT")
highlight_features = [child for child in highlight.Group if child.TypeId == "Part::Feature"]
check("подсветка содержит 12 трасс", len(highlight_features) == 12, str(len(highlight_features)))

strip = obj("GroundStrip")
check("заземление TN-C-S", strip.Система == "TN-C-S")
electrodes = obj("GroundElectrodes")
check("электроды L=3 м", approx(electrodes.Длина_каждого.Value, 3000))
check("электроды Ø16 указаны в названии", "Ø16" in electrodes.Label)

shoring = obj("PitShoringBoards")
check("крепление — доска 40×150", "40×150" in shoring.Доска)
check("крепление — 142,6 м²", "142,6" in shoring.Площадь)
stair = obj("PitStair")
check("лестница с площадкой 1550×1000", "1550×1000" in stair.Label)
check("тетива L=2750 указана", "2750" in stair.Элементы)

plates = obj("RoadPlates22")
check("в сцене 22 плиты", plates.Количество == 22)
obj("TempGateWest")
obj("TempGateSouth")

mast = obj("MastPole")
check("одна существующая мачта — поз.5", "поз. 5" in mast.getParentGeoFeatureGroup().Label.lower())
temp_lights = obj("TemporaryFloodlights")
check("временное освещение ограничено ППР", "ППР" in temp_lights.Ограничение)
temp_light_cable = obj("TemporaryLightCable")
check("кабель временного света вне движения техники", "движения техники" in temp_light_cable.Прокладка)

dem = obj("RemovedFence31900")
check("демонтаж ограждения 31,9 м", approx(dem.Суммарная_длина.Value, 31900))

failed = [name for name, ok, _ in checks if not ok]
print(f"SUMMARY | passed={len(checks)-len(failed)} | failed={len(failed)} | total={len(checks)}")
if failed:
    print(("FAILED_CHECKS=" + "; ".join(failed)).encode("ascii", "backslashreplace").decode("ascii"))
    raise SystemExit(1)
