# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from pathlib import Path

import FreeCAD as App
import Part
from FreeCAD import Vector


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(parents=True, exist_ok=True)
MODEL = OUT / "KPK_v3_MASTER_единая_модель.FCStd"

doc = App.newDocument("KPK_v3_MASTER")


# -----------------------------------------------------------------------------
# Utilities
# -----------------------------------------------------------------------------
def create_part(name: str, label: str, parent=None, visible: bool = True):
    part = doc.addObject("App::Part", name)
    part.Label = label
    if parent is not None:
        parent.addObject(part)
    if part.ViewObject is not None:
        part.ViewObject.Visibility = visible
    return part


def add_feature(
    parent,
    name: str,
    label: str,
    shape: Part.Shape,
    color=(0.75, 0.75, 0.75),
    transparency: int = 0,
    source: str = "",
    line_color=None,
    line_width: float = 1.0,
):
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    if source:
        obj.addProperty("App::PropertyString", "Источник", "Проект")
        obj.Источник = source
    obj.addProperty("App::PropertyString", "Цвет_превью", "Визуализация")
    obj.Цвет_превью = ",".join(str(float(v)) for v in color)
    obj.addProperty("App::PropertyInteger", "Прозрачность_превью", "Визуализация")
    obj.Прозрачность_превью = int(transparency)
    edge = line_color or tuple(max(0.0, v * 0.45) for v in color)
    if obj.ViewObject is not None:
        obj.ViewObject.ShapeColor = color
        obj.ViewObject.LineColor = edge
        obj.ViewObject.Transparency = transparency
        obj.ViewObject.LineWidth = line_width
        obj.ViewObject.DisplayMode = "Flat Lines"
    parent.addObject(obj)
    return obj


def add_box(parent, name, label, x, y, z, lx, ly, lz, color, transparency=0, source=""):
    return add_feature(
        parent,
        name,
        label,
        Part.makeBox(lx, ly, lz, Vector(x, y, z)),
        color,
        transparency,
        source,
    )


def add_cylinder(parent, name, label, radius, length, base, direction, color, transparency=0, source=""):
    return add_feature(
        parent,
        name,
        label,
        Part.makeCylinder(radius, length, Vector(*base), Vector(*direction)),
        color,
        transparency,
        source,
    )


def tube(points, radius: float):
    pieces = []
    for a, b in zip(points[:-1], points[1:]):
        va, vb = Vector(*a), Vector(*b)
        direction = vb.sub(va)
        if direction.Length > 0.1:
            pieces.append(Part.makeCylinder(radius, direction.Length, va, direction))
    for point in points[1:-1]:
        pieces.append(Part.makeSphere(radius * 1.03, Vector(*point)))
    return Part.makeCompound(pieces)


def rotated_box(x, y, z, length, width, height, angle_deg):
    shape = Part.makeBox(length, width, height, Vector(0, -width / 2, 0))
    shape.Placement = App.Placement(Vector(x, y, z), App.Rotation(Vector(0, 0, 1), angle_deg))
    return shape


def rect_wire(cx, cy, z, lx, ly):
    points = [
        Vector(cx - lx / 2, cy - ly / 2, z),
        Vector(cx + lx / 2, cy - ly / 2, z),
        Vector(cx + lx / 2, cy + ly / 2, z),
        Vector(cx - lx / 2, cy + ly / 2, z),
        Vector(cx - lx / 2, cy - ly / 2, z),
    ]
    return Part.makePolygon(points)


def property_length(obj, name, value, group="Размеры"):
    obj.addProperty("App::PropertyLength", name, group)
    setattr(obj, name, value)


def property_string(obj, name, value, group="Проект"):
    obj.addProperty("App::PropertyString", name, group)
    setattr(obj, name, value)


def fence_segment(parent, name, label, start, end, panels, height=2300, color=(0.30, 0.48, 0.50), transparent=45):
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    step = length / panels
    mesh_parts, post_parts, rail_parts = [], [], []
    for i in range(panels):
        ax, ay = x1 + ux * step * i, y1 + uy * step * i
        angle = math.degrees(math.atan2(dy, dx))
        mesh_parts.append(rotated_box(ax, ay, 120, step, 24, height - 220, angle))
        rail_parts.append(rotated_box(ax, ay, height - 110, step, 42, 42, angle))
    for i in range(panels + 1):
        px, py = x1 + ux * step * i, y1 + uy * step * i
        post_parts.append(Part.makeBox(90, 90, height + 350, Vector(px - 45, py - 45, 0)))
    mesh = add_feature(parent, name + "_Panels", label + " — сетчатые панели", Part.makeCompound(mesh_parts), color, transparent)
    add_feature(parent, name + "_Posts", label + " — стойки", Part.makeCompound(post_parts), (0.18, 0.23, 0.24), 0)
    add_feature(parent, name + "_Rails", label + " — верхняя защита", Part.makeCompound(rail_parts), (0.62, 0.65, 0.63), 0)
    property_length(mesh, "Длина", length)
    property_string(mesh, "Панели", str(panels))
    return mesh


def double_gate(parent, name, label, x, y0, width=5000, height=2100, axis="y", color=(0.24, 0.46, 0.49)):
    pieces, posts = [], []
    if axis == "y":
        pieces.extend([
            Part.makeBox(70, width / 2, height, Vector(x - 35, y0, 90)),
            Part.makeBox(70, width / 2, height, Vector(x - 35, y0 + width / 2, 90)),
        ])
        posts.extend([
            Part.makeBox(180, 180, height + 650, Vector(x - 90, y0 - 90, 0)),
            Part.makeBox(180, 180, height + 650, Vector(x - 90, y0 + width - 90, 0)),
        ])
    else:
        pieces.extend([
            Part.makeBox(width / 2, 70, height, Vector(x, y0 - 35, 90)),
            Part.makeBox(width / 2, 70, height, Vector(x + width / 2, y0 - 35, 90)),
        ])
        posts.extend([
            Part.makeBox(180, 180, height + 650, Vector(x - 90, y0 - 90, 0)),
            Part.makeBox(180, 180, height + 650, Vector(x + width - 90, y0 - 90, 0)),
        ])
    obj = add_feature(parent, name, label, Part.makeCompound(pieces), color, 30)
    add_feature(parent, name + "_Posts", label + " — стойки", Part.makeCompound(posts), (0.18, 0.23, 0.24), 0)
    property_length(obj, "Ширина_проезда", width)
    property_length(obj, "Высота_створки", height)
    return obj


def add_project_metadata(obj, pairs, group="Проектные данные"):
    for name, value in pairs:
        if isinstance(value, (int, float)):
            property_length(obj, name, value, group)
        else:
            property_string(obj, name, str(value), group)


# -----------------------------------------------------------------------------
# Top-level containers: every one can be toggled with Space in the FreeCAD tree.
# -----------------------------------------------------------------------------
P00 = create_part("P00_INSTRUCTIONS", "00  ИНСТРУКЦИЯ — выберите раздел и нажмите SPACE")
P01 = create_part("P01_EXISTING", "01  СУЩЕСТВУЮЩАЯ ПЛОЩАДКА — ограждение, ворота, блок-бокс, мачта")
P02 = create_part("P02_TECHNOLOGY", "02  ПРОЕКТ — DN1000, шаровый кран, два колодца с вантусами")
P03 = create_part("P03_GROUND_FULL", "03  ГРУНТ ЭКСПЛУАТАЦИЯ — полный (SPACE)", visible=False)
P04 = create_part("P04_GROUND_SECTION", "04  ГРУНТ ЭКСПЛУАТАЦИЯ — продольный разрез (SPACE)", visible=False)
P05 = create_part("P05_PIT_FULL", "05  КОТЛОВАН — полный контур (SPACE)", visible=False)
P06 = create_part("P06_PIT_SECTION", "06  КОТЛОВАН — разрез, включён по умолчанию (SPACE)", visible=True)
P07 = create_part("P07_CABLES", "07  КАБЕЛИ — раскрыть и включать каждую трассу отдельно", visible=True)
P08 = create_part("P08_HIGHLIGHT", "08  ПОДСВЕТКА КАБЕЛЕЙ — ореолы всех трасс (SPACE)", visible=False)
P09 = create_part("P09_GROUNDING", "09  ЗАЗЕМЛЕНИЕ — контур, электроды, связи", visible=True)
P10 = create_part("P10_PIT_WORKS", "10  КОТЛОВАН — крепление, лестница, водоотлив", visible=True)
P11 = create_part("P11_SMR_SITE", "11  СМР — временное ограждение, плиты, техника, городок (SPACE)", visible=False)
P12 = create_part("P12_TEMP_LIGHT", "12  СМР — временное взрывозащищённое освещение (SPACE)", visible=False)
P13 = create_part("P13_DEMOLITION", "13  ДЕМОНТАЖ — ограждение 31,9 м, кабели, старый узел (SPACE)", visible=False)


guide = doc.addObject("App::FeaturePython", "HOW_TO_USE")
guide.Label = "КАК РАБОТАТЬ С МОДЕЛЬЮ"
P00.addObject(guide)
property_string(guide, "Шаг_1", "В дереве выберите раздел 03–13 и нажмите клавишу SPACE: раздел скрывается/показывается.", "Управление")
property_string(guide, "Шаг_2", "Для вида под землёй оставьте включённым 06 и выключите 03, 04, 05.", "Управление")
property_string(guide, "Шаг_3", "В разделе 07 раскрываются отдельные трассы; каждая отключается независимо.", "Управление")
property_string(guide, "Шаг_4", "Раздел 08 включает цветной ореол кабелей поверх защитных труб.", "Управление")
property_string(guide, "Шаг_5", "Для СМР включите 05 или 06, 10, 11 и 12; для эксплуатации — 01, 02, 03, 07, 09.", "Управление")
property_string(guide, "Координаты", "Z=0 — поверхность земли; подземные отметки отрицательные; все размеры в мм.", "Управление")
property_string(guide, "Главные_источники", "G2362, G2363, G2367; Стройгенплан ПОС; J2015, J2018; K2096–K2100; K2044; O2046.", "Источники")

parameters = doc.addObject("App::FeaturePython", "PROJECT_PARAMETERS")
parameters.Label = "КОНТРОЛЬНЫЕ РАЗМЕРЫ И КОЛИЧЕСТВА"
P00.addObject(parameters)
for name, value in [
    ("Труба_наружный_диаметр", 1020),
    ("Труба_стенка", 12.5),
    ("Ось_трубы_ниже_земли", 2310),
    ("Кран_длина_корпуса", 1780),
    ("Кран_патрубок_каждый", 610),
    ("Кран_ширина", 1725),
    ("Ось_трубы_до_привода", 3310),
    ("Колодец_наружный", 3240),
    ("Колодец_внутренний", 3080),
    ("Колодец_высота", 2110),
    ("Котлован_верх_длина", 22250),
    ("Котлован_верх_ширина", 14000),
    ("Котлован_низ_длина", 12250),
    ("Котлован_низ_ширина", 4000),
    ("Котлован_глубина", 3450),
    ("Ворота_постоянные_ширина", 5000),
    ("Ворота_временные_ширина", 4580),
    ("Ограждение_демонтаж", 31900),
]:
    property_length(parameters, name, value)
parameters.addProperty("App::PropertyInteger", "Панели_временного_ограждения", "СМР")
parameters.Панели_временного_ограждения = 53
parameters.addProperty("App::PropertyInteger", "Дорожные_плиты", "СМР")
parameters.Дорожные_плиты = 22
property_string(parameters, "Прожекторная_мачта", "Одна существующая мачта: «поз. 5» на генплане — номер позиции, не количество.", "Уточнения")
property_string(parameters, "Освещение_СМР", "Число временных прожекторов проектом не задано; окончательная схема определяется утверждённым ППР.", "Уточнения")


# -----------------------------------------------------------------------------
# Coordinate frame reconstructed from the project plans.
# -----------------------------------------------------------------------------
SITE_X, SITE_Y = 22500.0, 19120.0
PIPE_Y, PIPE_Z = 5200.0, -2310.0
VALVE_X = 12500.0
VAULT_XS = (6800.0, 18000.0)
PIT_CX, PIT_CY = 12500.0, PIPE_Y


# -----------------------------------------------------------------------------
# Existing/restored site context.
# -----------------------------------------------------------------------------
pad = add_box(P03, "SitePad", "Щебёночная площадка 22,50×19,12 м", 0, 0, -160, SITE_X, SITE_Y, 160, (0.57, 0.54, 0.47), 0, "G2362/G2363; O2101, план площадки")
property_length(pad, "Длина", SITE_X)
property_length(pad, "Ширина", SITE_Y)

# The permanent entrance is on the right boundary, above the pipeline axis.
road_shapes = [
    Part.makeBox(12000, 4500, 130, Vector(SITE_X, 12600, -130)),
    Part.makeBox(7000, 4500, 130, Vector(15500, 12600, -130)),
]
road = add_feature(P01, "PermanentAccess", "Постоянный въезд к воротам — севернее оси крана", Part.makeCompound(road_shapes), (0.32, 0.33, 0.33), 0, "G2362/G2363; въезд не направлен на V0001-XV-0001")
property_string(road, "Положение", "Ось проезда Y=14850; ось трубопровода Y=5200")

fence_segment(P01, "FenceNorth", "Северное постоянное ограждение", (0, SITE_Y), (SITE_X, SITE_Y), 10)
fence_segment(P01, "FenceWest", "Западное постоянное ограждение", (0, 0), (0, SITE_Y), 9)
fence_segment(P01, "FenceSouth", "Южное постоянное ограждение — восстановлено после СМР", (0, 0), (SITE_X, 0), 10)
fence_segment(P01, "FenceEastLower", "Восточное ограждение ниже ворот", (SITE_X, 0), (SITE_X, 12600), 6)
double_gate(P01, "PermanentGate", "Постоянные ворота 2×2500×2100 — на правой границе", SITE_X, 12600, 5000, 2100, "y")
fence_segment(P01, "FenceEastUpper", "Восточное ограждение выше ворот", (SITE_X, 17600), (SITE_X, SITE_Y), 1)

# Shelter: wall, roof, door and interior PB11++ panel / cable tray.
shelter = create_part("ExistingShelter", "Блок-бокс / шелтер — существующий", P01)
shelter_shell = Part.makeCompound([
    Part.makeBox(6200, 3600, 2900, Vector(1500, 14500, 0)),
    Part.makeBox(6500, 3900, 160, Vector(1350, 14350, 2900)),
])
sh = add_feature(shelter, "ShelterShell", "Укрытие связи и электрооборудования", shelter_shell, (0.79, 0.81, 0.79), 18, "O2101; Q2051")
property_string(sh, "Кабельный_ввод", "Незадействованный существующий ввод B5; герметизация монтажной пеной по классу защиты шелтера")
add_box(shelter, "ShelterDoor", "Дверь шелтера", 7520, 15500, 280, 80, 1050, 2100, (0.20, 0.33, 0.35))
add_box(shelter, "PB11", "Распределительная панель ИБП PB11++", 2100, 15800, 300, 650, 350, 1800, (0.14, 0.30, 0.36))
tray_shapes = [
    Part.makeBox(3900, 260, 90, Vector(2700, 15900, 1900)),
    Part.makeBox(260, 1450, 90, Vector(6400, 14500, 1900)),
]
add_feature(shelter, "InternalCableTray", "Существующие кабельные лотки внутри шелтера", Part.makeCompound(tray_shapes), (0.58, 0.60, 0.59), 10, "Q2051")
add_cylinder(shelter, "EntryB5", "Кабельный ввод B5", 85, 420, (6650, 14320, 750), (0, 1, 0), (0.24, 0.24, 0.25), 0, "Q2051")

ktp = add_box(P01, "KTP", "Существующая КТПН-25/10/0,4 кВ", 8800, 15450, 0, 2500, 2200, 2450, (0.58, 0.61, 0.60), 4, "D2068")
property_string(ktp, "Назначение", "Основной источник; резерв — ИБП1 в блок-боксе")

# One existing mast: "поз. 5" is an item number, not five objects.
mast = create_part("ExistingLightMast", "Прожекторная мачта с молниеприёмником — поз. 5", P01)
mast_parts = [
    Part.makeBox(1400, 1400, 350, Vector(19100, 15700, 0)),
    Part.makeCone(230, 95, 11800, Vector(19800, 16400, 350), Vector(0, 0, 1)),
    Part.makeCylinder(26, 1800, Vector(19800, 16400, 12150), Vector(0, 0, 1)),
]
mast_obj = add_feature(mast, "MastPole", "Существующая мачта и молниеприёмник", Part.makeCompound(mast_parts), (0.48, 0.51, 0.52), 0, "O2101, позиция 5; K2096–K2099")
property_string(mast_obj, "Примечание", "Высота существующей мачты не специфицирована в составе выдачи; 3D-высота условная для пространственной увязки")
platform = Part.makeCylinder(900, 120, Vector(19800, 16400, 11250), Vector(0, 0, 1)).cut(Part.makeCylinder(520, 120, Vector(19800, 16400, 11250), Vector(0, 0, 1)))
add_feature(mast, "MastPlatform", "Площадка обслуживания прожекторов", platform, (0.29, 0.32, 0.33), 0)
ladder = []
for z in range(800, 11100, 350):
    ladder.append(Part.makeBox(500, 35, 28, Vector(19800 - 250, 16175, z)))
ladder.extend([
    Part.makeBox(35, 35, 10500, Vector(19550, 16175, 700)),
    Part.makeBox(35, 35, 10500, Vector(20215, 16175, 700)),
])
add_feature(mast, "MastLadder", "Лестница доступа на площадку", Part.makeCompound(ladder), (0.30, 0.33, 0.34), 0)
fixtures = []
for angle in (45, 135, 225, 315):
    rad = math.radians(angle)
    cx, cy = 19800 + 650 * math.cos(rad), 16400 + 650 * math.sin(rad)
    shape = Part.makeBox(420, 210, 240, Vector(-210, -105, -120))
    shape.Placement = App.Placement(Vector(cx, cy, 11650), App.Rotation(Vector(0, 0, 1), angle))
    fixtures.append(shape)
add_feature(mast, "MastFloodlights", "Прожекторы на площадке обслуживания", Part.makeCompound(fixtures), (0.93, 0.84, 0.35), 0)


# -----------------------------------------------------------------------------
# Main pipeline, ball valve and two KVGPP vaults.
# -----------------------------------------------------------------------------
pipe_part = create_part("DN1000Pipeline", "Нефтепровод Ø1020×12,5", P02)
pipe_outer = Part.makeCylinder(510, 35000, Vector(-6000, PIPE_Y, PIPE_Z), Vector(1, 0, 0))
pipe_inner = Part.makeCylinder(497.5, 35000, Vector(-6000, PIPE_Y, PIPE_Z), Vector(1, 0, 0))
pipe_obj = add_feature(pipe_part, "PipelineShell", "Труба DN1000 / NPS40, стенка 12,5", pipe_outer.cut(pipe_inner), (0.08, 0.23, 0.31), 0, "J2015; общие указания")
add_project_metadata(pipe_obj, [
    ("Наружный_диаметр", 1020),
    ("Толщина_стенки", 12.5),
    ("Ось_ниже_земли", 2310),
    ("Класс", "PN 10 МПа / Class 600; K60 / API 5L X65"),
])

valve_part = create_part("MainValveAssembly", "V0001-XV-0001 — новый шаровый кран и привод", P02)
valve_body = Part.makeCylinder(510, 1780, Vector(VALVE_X - 890, PIPE_Y, PIPE_Z), Vector(1, 0, 0))
spherical = Part.makeSphere(862.5, Vector(VALVE_X, PIPE_Y, PIPE_Z)).common(
    Part.makeBox(1780, 1725, 1725, Vector(VALVE_X - 890, PIPE_Y - 862.5, PIPE_Z - 862.5))
)
valve_body = valve_body.fuse(spherical)
valve_body = valve_body.fuse(Part.makeCylinder(660, 110, Vector(VALVE_X - 890, PIPE_Y, PIPE_Z), Vector(1, 0, 0)))
valve_body = valve_body.fuse(Part.makeCylinder(660, 110, Vector(VALVE_X + 780, PIPE_Y, PIPE_Z), Vector(1, 0, 0)))
vb = add_feature(valve_part, "BallValveBody", "Корпус шарового крана — 1780×1725", valve_body, (0.07, 0.15, 0.19), 0, "J2015, image3.jpeg")
add_project_metadata(vb, [
    ("Длина_корпуса", 1780), ("Габарит_по_ширине", 1725), ("Патрубок_с_каждой_стороны", 610),
    ("Ось_трубы_до_оси_привода", 3310), ("Тип", "40 in, Class 600, сварные концы, полнопроходной"),
])
spools = Part.makeCompound([
    Part.makeCylinder(510, 610, Vector(VALVE_X - 1500, PIPE_Y, PIPE_Z), Vector(1, 0, 0)),
    Part.makeCylinder(510, 610, Vector(VALVE_X + 890, PIPE_Y, PIPE_Z), Vector(1, 0, 0)),
])
add_feature(valve_part, "ValveSpools", "Сварные патрубки — по 610 мм", spools, (0.10, 0.21, 0.26), 0, "J2015")
supports = Part.makeCompound([
    Part.makeBox(3000, 2500, 300, Vector(VALVE_X - 1500, PIPE_Y - 1250, -3450)),
    Part.makeBox(700, 700, 700, Vector(VALVE_X - 700, PIPE_Y - 350, -3150)),
    Part.makeBox(700, 700, 700, Vector(VALVE_X + 100, PIPE_Y - 350, -3150)),
])
add_feature(valve_part, "ValveFoundation", "Железобетонное основание и опоры", supports, (0.61, 0.64, 0.65), 0, "G2362/G2367")

stem_cage = Part.makeCompound([
    Part.makeCylinder(120, 2650, Vector(VALVE_X, PIPE_Y, PIPE_Z + 520), Vector(0, 0, 1)),
    Part.makeCylinder(260, 2200, Vector(VALVE_X, PIPE_Y, PIPE_Z + 650), Vector(0, 0, 1)).cut(
        Part.makeCylinder(215, 2200, Vector(VALVE_X, PIPE_Y, PIPE_Z + 650), Vector(0, 0, 1))
    ),
    Part.makeCylinder(420, 100, Vector(VALVE_X, PIPE_Y, 520), Vector(0, 0, 1)),
])
stem_obj = add_feature(valve_part, "ExtendedStem", "Удлинённый шток в защитном кожухе", stem_cage, (0.50, 0.53, 0.54), 0, "J2015")
property_length(stem_obj, "Ось_трубы_до_привода", 3310)

actuator_shapes = [
    Part.makeBox(1180, 760, 620, Vector(VALVE_X - 590, PIPE_Y - 380, 690)),
    Part.makeCylinder(290, 900, Vector(VALVE_X + 590, PIPE_Y, 1000), Vector(1, 0, 0)),
    Part.makeCylinder(410, 170, Vector(VALVE_X - 760, PIPE_Y, 1000), Vector(1, 0, 0)),
    Part.makeCylinder(420, 38, Vector(VALVE_X - 790, PIPE_Y, 1000), Vector(1, 0, 0)),
]
actuator = add_feature(valve_part, "ElectricActuator", "Электропривод ROTORK IQ с редуктором и маховиком", Part.makeCompound(actuator_shapes), (0.10, 0.36, 0.22), 0, "J2015")
property_length(actuator, "Отметка_оси_привода", 1000)
property_string(actuator, "Исполнение", "Четвертьоборотный привод; фактическая модель уточняется поставщиком по опросному листу")

lubrication = tube([
    (VALVE_X + 380, PIPE_Y + 620, PIPE_Z + 300),
    (VALVE_X + 380, PIPE_Y + 620, 250),
    (VALVE_X + 650, PIPE_Y + 620, 250),
], 20)
add_feature(valve_part, "LubricationLine", "Линия подачи смазки", lubrication, (0.80, 0.58, 0.12), 0, "J2015")


def build_vault(parent, prefix: str, label: str, x: float, include_pig_sensor=False):
    vault_part = create_part(prefix, label, parent)
    shell_outer = Part.makeCylinder(1620, 2110, Vector(x, PIPE_Y, -2110), Vector(0, 0, 1))
    shell_inner = Part.makeCylinder(1540, 2030, Vector(x, PIPE_Y, -2030), Vector(0, 0, 1))
    shell = shell_outer.cut(shell_inner)
    shell_obj = add_feature(vault_part, prefix + "_Shell", "Корпус КВГПП-1020-Н2110-БЛ-С0-У1", shell, (0.70, 0.73, 0.72), 76, "J2018, images 1–2")
    add_project_metadata(shell_obj, [
        ("Наружный_габарит", 3240), ("Внутренний_габарит", 3080), ("Высота", 2110),
        ("Количество_кабельных_вводов", "4 шт., не менее DN50"),
    ])
    rings = Part.makeCompound([
        Part.makeCylinder(1660, 90, Vector(x, PIPE_Y, -2110), Vector(0, 0, 1)),
        Part.makeCylinder(1660, 90, Vector(x, PIPE_Y, -90), Vector(0, 0, 1)),
        Part.makeCylinder(760, 150, Vector(x, PIPE_Y, 0), Vector(0, 0, 1)),
    ])
    add_feature(vault_part, prefix + "_Rings", "Фланцевые пояса, горловина и крепления", rings, (0.40, 0.43, 0.44), 0, "J2018")

    hatch = Part.makeCylinder(780, 90, Vector(0, 0, 0), Vector(0, 0, 1))
    hatch.Placement = App.Placement(Vector(x - 790, PIPE_Y, 120), App.Rotation(Vector(0, 1, 0), -63))
    add_feature(vault_part, prefix + "_Hatch", "Открытая откидная крышка", hatch, (0.56, 0.59, 0.58), 0, "J2018")

    # Inlet/exhaust ventilation with elbows and rain caps.
    ventilation = Part.makeCompound([
        tube([(x - 680, PIPE_Y + 500, -250), (x - 680, PIPE_Y + 500, 1200), (x - 400, PIPE_Y + 500, 1450)], 55),
        tube([(x + 680, PIPE_Y - 500, -250), (x + 680, PIPE_Y - 500, 950), (x + 930, PIPE_Y - 500, 1200)], 55),
        Part.makeCylinder(95, 140, Vector(x - 400, PIPE_Y + 500, 1450), Vector(1, 0, 0)),
        Part.makeCylinder(95, 140, Vector(x + 930, PIPE_Y - 500, 1200), Vector(1, 0, 0)),
    ])
    add_feature(vault_part, prefix + "_Ventilation", "Приточная и вытяжная трубы", ventilation, (0.62, 0.65, 0.65), 0, "J2018, image1")

    # DN100 riser and two manual ball valves, plus DN25 pressure take-off.
    riser_z0 = PIPE_Z + 510
    vent_shapes = [
        Part.makeCylinder(57, 460, Vector(x, PIPE_Y, riser_z0), Vector(0, 0, 1)),
        Part.makeSphere(145, Vector(x, PIPE_Y, riser_z0 + 560)),
        Part.makeCylinder(57, 360, Vector(x, PIPE_Y, riser_z0 + 690), Vector(0, 0, 1)),
        Part.makeSphere(145, Vector(x, PIPE_Y, riser_z0 + 1120)),
        Part.makeCylinder(57, 420, Vector(x, PIPE_Y, riser_z0 + 1250), Vector(0, 0, 1)),
        Part.makeCylinder(100, 100, Vector(x, PIPE_Y, riser_z0 + 1660), Vector(0, 0, 1)),
        Part.makeCylinder(18, 520, Vector(x, PIPE_Y, riser_z0 + 760), Vector(0, 1, 0)),
    ]
    # Handles on both DN100 valves.
    for z in (riser_z0 + 560, riser_z0 + 1120):
        vent_shapes.append(Part.makeBox(520, 45, 38, Vector(x - 80, PIPE_Y - 22, z + 90)))
    vent_obj = add_feature(vault_part, prefix + "_AirVent", "Вантус DN100: два шаровых крана и отбор DN25", Part.makeCompound(vent_shapes), (0.88, 0.27, 0.08), 0, "J2018, image3")
    property_string(vent_obj, "Состав", "DN100 вантус; 2×DN100 ручной шаровой кран; DN25 отбор давления")

    # Four DN50 sleeves and interior ladder rungs.
    sleeves = []
    for dz in (0, 260, 520, 780):
        sleeves.append(Part.makeCylinder(32, 700, Vector(x - 1580, PIPE_Y + 680, -1750 + dz), Vector(-1, 0, 0)))
    add_feature(vault_part, prefix + "_Sleeves", "4 кабельных ввода ≥DN50", Part.makeCompound(sleeves), (0.10, 0.40, 0.64), 0, "J2018, image2")
    rungs = []
    for z in range(-1850, -150, 280):
        rungs.append(Part.makeCylinder(18, 480, Vector(x - 1550, PIPE_Y - 240, z), Vector(0, 1, 0)))
    add_feature(vault_part, prefix + "_Ladder", "Внутренние скобы доступа", Part.makeCompound(rungs), (0.33, 0.36, 0.36), 0, "J2018")

    if include_pig_sensor:
        sensor_shapes = [
            Part.makeBox(250, 200, 330, Vector(x + 800, PIPE_Y - 100, -750)),
            Part.makeCylinder(18, 220, Vector(x + 920, PIPE_Y, -950), Vector(0, 0, 1)),
        ]
        add_feature(vault_part, prefix + "_PigSensor", "МДПС-3 — датчик прохождения очистного устройства", Part.makeCompound(sensor_shapes), (0.24, 0.50, 0.78), 0, "Общие указания; J2018")
    return vault_part


build_vault(P02, "VaultTK1", "ТК-1 — колодец с вантусом DN100", VAULT_XS[0], False)
build_vault(P02, "VaultTK2", "ТК-2 — колодец с вантусом DN100 и МДПС-3", VAULT_XS[1], True)


# -----------------------------------------------------------------------------
# Ground variants. Only P06 is visible by default.
# -----------------------------------------------------------------------------
EARTH_X0, EARTH_Y0 = -4500.0, -4200.0
EARTH_LX, EARTH_LY = 34000.0, 27500.0
earth_full = Part.makeBox(EARTH_LX, EARTH_LY, 4000, Vector(EARTH_X0, EARTH_Y0, -4000))
add_feature(P03, "GroundOperationalFull", "Восстановленный грунт — скрывает подземную часть", earth_full, (0.54, 0.42, 0.28), 0, "Эксплуатационное состояние")

far_half = Part.makeBox(EARTH_LX, EARTH_LY - (PIT_CY + 1800 - EARTH_Y0), 4000, Vector(EARTH_X0, PIT_CY + 1800, -4000))
add_feature(P04, "GroundOperationalSection", "Продольный разрез грунта по оси котлована", far_half, (0.54, 0.42, 0.28), 0, "Разрез для просмотра подземной увязки")
add_box(P04, "SitePadSection", "Щебёночное покрытие — дальняя половина разреза", 0, PIT_CY + 1800, -160, SITE_X, SITE_Y - (PIT_CY + 1800), 160, (0.57, 0.54, 0.47), 0, "G2362/G2363")

pit_loft = Part.makeLoft([
    rect_wire(PIT_CX, PIT_CY, -3450, 12250, 4000),
    rect_wire(PIT_CX, PIT_CY, 80, 22250, 14000),
], True, False)
excavated = earth_full.cut(pit_loft)
pit_full_obj = add_feature(P05, "ExcavatedGroundFull", "Котлован 22,25×14,00 / 12,25×4,00 / H=3,45", excavated, (0.55, 0.42, 0.27), 0, "G2367; I2097")
pit_pad = Part.makeBox(SITE_X, SITE_Y, 160, Vector(0, 0, -160)).cut(pit_loft)
add_feature(P05, "ExcavatedSitePad", "Щебёночное покрытие с раскрытым котлованом", pit_pad, (0.57, 0.54, 0.47), 0, "G2367")
add_project_metadata(pit_full_obj, [
    ("Верх_длина", 22250), ("Верх_ширина", 14000), ("Низ_длина", 12250),
    ("Низ_ширина", 4000), ("Глубина", 3450),
    ("Объёмы", "Механизированно 519,4 м³; вручную 35,8 м³; обратная засыпка 538,55 м³"),
])

cut_box = Part.makeBox(EARTH_LX, EARTH_LY - (PIT_CY + 300 - EARTH_Y0), 4000, Vector(EARTH_X0, PIT_CY + 300, -4000))
excavated_section = excavated.common(cut_box)
section_obj = add_feature(P06, "ExcavatedGroundSection", "Котлован — снята ближняя половина грунта", excavated_section, (0.55, 0.42, 0.27), 0, "G2367; режим пространственного разреза")
property_string(section_obj, "Управление", "Выберите контейнер 06 и нажмите SPACE, чтобы убрать/вернуть землю")

floor = add_box(P06, "PitBottom", "Дно котлована 12,25×4,00 м, отметка −3,450", PIT_CX - 6125, PIT_CY - 2000, -3450, 12250, 4000, 90, (0.42, 0.30, 0.19), 0, "G2367")
property_length(floor, "Глубина", 3450)


# -----------------------------------------------------------------------------
# Cable routes: each route is an App::Part, independently switchable.
# -----------------------------------------------------------------------------
power = create_part("Cable_N06_Power", "07.01  Н-06 — питание привода, ВБбШвнг 4×4, 40 м", P07)
power_points = [
    (2350, 15950, 1250),
    (6500, 15950, 1250),
    (6750, 14520, 750),
    (7600, 13900, -700),
    (10100, 11200, -700),
    (11900, 8200, -700),
    (12450, 6500, -700),
    (12450, PIPE_Y, 900),
]
power_cable = add_feature(power, "N06Cable", "Кабель Н-06", tube(power_points, 24), (0.92, 0.52, 0.05), 0, "K2099; K2100; D2068")
add_project_metadata(power_cable, [
    ("Марка", "ВБбШвнг 4×4 мм², 0,66 кВ"), ("Общая_длина", 40000),
    ("В_траншее", 30000), ("В_трубе_D100", 10000),
    ("Начало", "Распределительная панель ИБП PB11++"), ("Конец", "Электропривод V0001-XV-0001"),
])
road_sleeve_points = [(7600, 13900, -1050), (10100, 11200, -1050), (11900, 8200, -1050)]
sleeve_outer = tube(road_sleeve_points, 50)
sleeve_inner = tube(road_sleeve_points, 42)
add_feature(power, "N06RoadSleeve", "Стальная защитная труба D=100, пересечение проезда ≥1,0 м", sleeve_outer.cut(sleeve_inner), (0.31, 0.33, 0.34), 25, "K2099; 10 м по K2100")
metal_hose = Part.makeCompound([
    tube([(6750, 14520, 750), (7600, 13900, -700)], 42),
    tube([(12450, 6500, -700), (12450, PIPE_Y, 900)], 42),
])
add_feature(power, "N06MetalHose", "Изолированный металлорукав на выходах из земли", metal_hose, (0.42, 0.44, 0.44), 20, "K2099")

lighting = create_part("Cable_H17_Existing", "07.02  Н-17 — существующий кабель освещения, остаётся в работе", P07)
h17_points = [(-1500, 9000, -700), (3500, 9000, -700), (8500, 8800, -700), (14200, 11800, -700), (19600, 15800, -700)]
h17 = add_feature(lighting, "H17Cable", "Действующий кабель освещения Н-17", tube(h17_points, 22), (0.96, 0.83, 0.18), 0, "K2098/K2099; O2046")
property_string(h17, "Статус", "Действующий, остаётся в эксплуатации; исключить повреждение при СМР")
channel_segments = [
    rotated_box(6200, 8920, -520, 5400, 260, 180, -2),
    rotated_box(10500, 9300, -520, 4400, 260, 180, 23),
]
add_feature(lighting, "H17Protection", "Участок Н-17, разрабатываемый вручную и закрытый швеллером", Part.makeCompound(channel_segments), (0.68, 0.70, 0.69), 45, "O2046, п. о земляных работах")

scada = create_part("Cable_SCADA", "07.03  SCADA МКЭШВ 2×2×1,5 — временно снять 10 м и восстановить", P07)
scada_points = [(4100, 5600, -700), (4100, 10300, -700), (7000, 13000, -700), (6650, 14500, 650)]
scada_obj = add_feature(scada, "SCADACable", "Кабель SCADA к повторно используемому КИП-П1-8-0-0", tube(scada_points, 20), (0.48, 0.22, 0.73), 0, "G2027")
property_length(scada_obj, "Временный_демонтаж_и_монтаж", 10000)
property_string(scada_obj, "КИП", "КИП-П1-8-0-0 — повторное использование")
add_box(scada, "ReusedKIP", "КИП-П1-8-0-0", 3650, 5150, 0, 850, 850, 1350, (0.45, 0.49, 0.47), 0, "G2027")

instrument_root = create_part("InstrumentCables", "07.04  КИПиА — 8 независимых трасс по K2044", P07)
common_points = [(6550, 14520, -850), (7600, 12500, -850), (8900, 10400, -850), (10300, 8600, -850)]
common_outer = tube(common_points, 75)
common_inner = tube(common_points, 66)
common = add_feature(instrument_root, "CommonDuct150", "Общая защитная труба 150×4,5 — 13 м", common_outer.cut(common_inner), (0.24, 0.43, 0.52), 34, "K2044")
property_length(common, "Длина", 13000)

instrument_specs = [
    ("TE0006", "TE-0006", 54000, "СК-1 в ТК-1 → TT0006", (0.88, 0.34, 0.12), (6900, PIPE_Y + 600, -1050), 32),
    ("TE0002", "TE-0002", 50000, "датчик температуры грунта → TT0002", (0.94, 0.62, 0.10), (9300, 4200, -800), 32),
    ("PT0003", "PT-0003", 54000, "датчик давления ТК-1 → МИ-3", (0.84, 0.16, 0.20), (6500, PIPE_Y - 300, -900), 32),
    ("PT0004", "PT-0004", 54000, "датчик давления ТК-2 → МИ-3", (0.64, 0.18, 0.70), (17700, PIPE_Y - 300, -900), 32),
    ("LSH0001", "LSH-0001", 54000, "сигнализатор затопления ТК-1 → МИ-6", (0.08, 0.50, 0.80), (7200, PIPE_Y + 350, -1750), 32),
    ("LSH0002", "LSH-0002", 54000, "сигнализатор затопления ТК-2 → МИ-8", (0.10, 0.68, 0.55), (18300, PIPE_Y + 350, -1750), 32),
    ("ZE0002", "ZE-0002", 54000, "СК-2 ТК-2 → БПР ZY0002", (0.42, 0.40, 0.88), (18800, PIPE_Y + 600, -1050), 32),
    ("XV0001", "XV-0001", 42000, "электропривод → МИ-4/6/8", (0.94, 0.08, 0.12), (12400, PIPE_Y, 850), 40),
]
for idx, (name, cable_id, length, direction_note, color, end, conduit_d) in enumerate(instrument_specs):
    route = create_part("Route_" + name, f"{cable_id} — {direction_note}", instrument_root)
    offset = (idx - 3.5) * 70
    branch = [
        (6550 + offset, 14520, -850),
        (7600 + offset, 12500, -850),
        (8900 + offset, 10400, -850),
        (10300 + offset, 8600, -850),
        (end[0], end[1], -850 if end[2] > -850 else end[2]),
        end,
    ]
    cable = add_feature(route, name + "_Cable", f"Кабель {cable_id}", tube(branch, 16 if name != "XV0001" else 22), color, 0, "K2044")
    add_project_metadata(cable, [
        ("Шифр", cable_id), ("Длина_по_журналу", length),
        ("Тип", "КУИНнг(А)-LS ЭВЭК"),
        ("Жилы", "10×2×1,0 мм²" if name == "XV0001" else "2×2×1,5 мм²"),
        ("Напряжение", "24 В"),
        ("Концевая_труба", f"{conduit_d}×{3.5 if conduit_d == 40 else 2.8} мм"),
    ])
    final_points = [branch[-2], branch[-1]]
    conduit_outer = tube(final_points, conduit_d / 2)
    conduit_inner = tube(final_points, max(5, conduit_d / 2 - 3))
    add_feature(route, name + "_Conduit", f"Концевая защитная труба {conduit_d} мм", conduit_outer.cut(conduit_inner), (0.32, 0.35, 0.36), 28, "K2044")


# Cable halos are kept in one global switchable container.
highlight_specs = [
    ("HL_N06", power_points, 100, (1.0, 0.50, 0.0)),
    ("HL_H17", h17_points, 90, (1.0, 0.82, 0.0)),
    ("HL_SCADA", scada_points, 80, (0.65, 0.18, 0.95)),
    ("HL_KIP_COMMON", common_points, 160, (0.0, 0.85, 1.0)),
]
for name, points, radius, color in highlight_specs:
    add_feature(P08, name, "Подсветка " + name.replace("HL_", ""), tube(points, radius), color, 38, "Визуальный слой")
for idx, spec in enumerate(instrument_specs):
    name, cable_id, _, _, color, end, _ = spec
    offset = (idx - 3.5) * 70
    points = [(6550 + offset, 14520, -850), (7600 + offset, 12500, -850), (8900 + offset, 10400, -850), (10300 + offset, 8600, -850), (end[0], end[1], -850 if end[2] > -850 else end[2]), end]
    add_feature(P08, "HL_" + name, "Подсветка " + cable_id, tube(points, 85), color, 38, "Визуальный слой")


# -----------------------------------------------------------------------------
# Grounding system.
# -----------------------------------------------------------------------------
grounding_strip_points = [
    (1800, 13500, -700), (21000, 13500, -700), (21000, 2500, -700),
    (2800, 2500, -700), (1800, 13500, -700),
]
strip_shapes = []
for a, b in zip(grounding_strip_points[:-1], grounding_strip_points[1:]):
    va, vb = Vector(*a), Vector(*b)
    d = vb.sub(va)
    angle = math.degrees(math.atan2(d.y, d.x))
    strip_shapes.append(rotated_box(a[0], a[1], -720, d.Length, 40, 4, angle))
strip_obj = add_feature(P09, "GroundStrip", "Оцинкованная полоса 40×4 на глубине 0,7 м", Part.makeCompound(strip_shapes), (0.66, 0.69, 0.68), 0, "K2097")
property_string(strip_obj, "Система", "TN-C-S")
electrodes = []
for x, y in [(2500, 3000), (2500, 12500), (9000, 13500), (15500, 13500), (20500, 12500), (20500, 3000), (11000, 2500)]:
    electrodes.append(Part.makeCylinder(8, 3000, Vector(x, y, -3500), Vector(0, 0, 1)))
electrode_obj = add_feature(P09, "GroundElectrodes", "Вертикальные оцинкованные электроды Ø16, L=3 м", Part.makeCompound(electrodes), (0.40, 0.43, 0.44), 0, "K2097")
property_length(electrode_obj, "Длина_каждого", 3000)
property_length(electrode_obj, "Верх_ниже_земли", 500)
inspection = Part.makeCylinder(320, 450, Vector(2500, 3000, -450), Vector(0, 0, 1)).cut(Part.makeCylinder(260, 410, Vector(2500, 3000, -410), Vector(0, 0, 1)))
add_feature(P09, "GroundInspectionWell", "Смотровой колодец заземления", inspection, (0.47, 0.49, 0.48), 50, "K2097")
bonding = Part.makeCompound([
    tube([(VALVE_X, PIPE_Y + 900, -400), (VALVE_X, PIPE_Y + 1200, -700), (15500, 13500, -700)], 8),
    tube([(VAULT_XS[0], PIPE_Y + 1500, -400), (VAULT_XS[0], 13500, -700)], 14),
    tube([(VAULT_XS[1], PIPE_Y + 1500, -400), (VAULT_XS[1], 13500, -700)], 14),
])
bond_obj = add_feature(P09, "EquipmentBonding", "Связи ПВ-3 1×95 и ПВ-3 1×6 к оборудованию", bonding, (0.10, 0.58, 0.26), 0, "K2097")
property_string(bond_obj, "Присоединения", "Колодцы — ПВ-3 1×95; корпус крана, КИПиА и мехзащита кабеля — ПВ-3 1×6")


# -----------------------------------------------------------------------------
# Excavation structures: exact shoring components and a two-flight timber stair.
# -----------------------------------------------------------------------------
boards, posts, struts = [], [], []
bottom_x0, bottom_x1 = PIT_CX - 6125, PIT_CX + 6125
bottom_y0, bottom_y1 = PIT_CY - 2000, PIT_CY + 2000
for side_y in (bottom_y0, bottom_y1):
    for i in range(82):
        x = bottom_x0 + i * 150
        boards.append(Part.makeBox(150, 40, 1700, Vector(x, side_y - 20, -3400)))
    for i in range(8):
        x = bottom_x0 + i * ((bottom_x1 - bottom_x0) / 7)
        posts.append(Part.makeBox(120, 120, 1700, Vector(x - 60, side_y - 60, -3450)))
        direction = Vector(0, 0.82 if side_y < PIT_CY else -0.82, 0.57)
        struts.append(Part.makeCylinder(70, 1000, Vector(x, side_y, -1700), direction))
for side_x in (bottom_x0, bottom_x1):
    for i in range(27):
        y = bottom_y0 + i * 150
        boards.append(Part.makeBox(40, 150, 1700, Vector(side_x - 20, y, -3400)))
shoring_obj = add_feature(P10, "PitShoringBoards", "Крепление котлована — доска 40×150, площадь 142,6 м²", Part.makeCompound(boards), (0.57, 0.34, 0.14), 0, "G2367; I2097")
property_string(shoring_obj, "Доска", "40×150 мм, L=м.п.")
property_string(shoring_obj, "Площадь", "142,6 м²")
add_feature(P10, "PitShoringPosts", "Стойки 120×120 H=1700 и подкосы H=1000", Part.makeCompound(posts + struts), (0.31, 0.33, 0.33), 0, "G2367")

# Two inclined flights with the specified intermediate platform.
stair_shapes = []
stair_origin = Vector(bottom_x0 + 800, bottom_y0 + 350, -3400)
flight_run, flight_rise = 2400.0, 1450.0
for flight in range(2):
    base = stair_origin + Vector(flight * 2600, 0, flight * 1450)
    for side in (0, 900):
        v = Vector(flight_run, 0, flight_rise)
        stair_shapes.append(Part.makeBox(300, 50, v.Length, Vector(0, 0, 0)))
        stair_shapes[-1].Placement = App.Placement(base + Vector(0, side, 0), App.Rotation(Vector(0, 1, 0), math.degrees(math.atan2(flight_run, flight_rise))))
    for step in range(9):
        sx = base.x + step * (flight_run / 9)
        sz = base.z + step * (flight_rise / 9)
        stair_shapes.append(Part.makeBox(300, 900, 40, Vector(sx, base.y, sz)))
stair_shapes.append(Part.makeBox(1550, 1000, 40, stair_origin + Vector(2400, -50, 1450)))
stair = add_feature(P10, "PitStair", "Лестница Л1: две тетивы, ступени и площадка 1550×1000×40", Part.makeCompound(stair_shapes), (0.70, 0.46, 0.18), 0, "G2367")
property_string(stair, "Элементы", "Тетива 300×50 L=2750; ступень 300×40 L=900; брусок 50×40 L=300; удерживающий блок 190×50 L=1450")

sumps = Part.makeCompound([
    Part.makeCylinder(260, 900, Vector(bottom_x0 + 500, bottom_y0 + 500, -3450), Vector(0, 0, 1)),
    Part.makeCylinder(260, 900, Vector(bottom_x1 - 500, bottom_y1 - 500, -3450), Vector(0, 0, 1)),
])
sumps_obj = add_feature(P10, "GroundwaterSumps", "Водоотлив / водопонижение", sumps, (0.08, 0.46, 0.76), 24, "G2367; I2097")
property_string(sumps_obj, "Объём_откачки", "886 м³")


# -----------------------------------------------------------------------------
# SMR general arrangement from the construction master plan.
# -----------------------------------------------------------------------------
temp_fence = create_part("TemporaryFence", "Временное ограждение — 53 панели и 2 ворот ВМ1", P11)
fence_segment(temp_fence, "TempNorth", "Временное ограждение — север", (-7000, 25000), (31000, 25000), 14, 1800, (0.82, 0.44, 0.05), 58)
fence_segment(temp_fence, "TempWestUpper", "Временное ограждение — запад, верх", (-7000, 25000), (-7000, 6500), 7, 1800, (0.82, 0.44, 0.05), 58)
double_gate(temp_fence, "TempGateWest", "Временные ворота ВМ1 4580×1800 — запад", -7000, 1920, 4580, 1800, "y", (0.82, 0.44, 0.05))
fence_segment(temp_fence, "TempWestLower", "Временное ограждение — запад, низ", (-7000, 1920), (-7000, -5000), 3, 1800, (0.82, 0.44, 0.05), 58)
fence_segment(temp_fence, "TempSouthLeft", "Временное ограждение — юг, слева", (-7000, -5000), (12000, -5000), 7, 1800, (0.82, 0.44, 0.05), 58)
double_gate(temp_fence, "TempGateSouth", "Временные ворота ВМ1 4580×1800 — юг", 12000, -5000, 4580, 1800, "x", (0.82, 0.44, 0.05))
fence_segment(temp_fence, "TempSouthRight", "Временное ограждение — юг, справа", (16580, -5000), (31000, -5000), 6, 1800, (0.82, 0.44, 0.05), 58)
fence_segment(temp_fence, "TempEast", "Временное ограждение — восток", (31000, -5000), (31000, 25000), 16, 1800, (0.82, 0.44, 0.05), 58)
# 14+7+3+7+6+16 = 53 panels.

plates = []
positions = []
for row in range(4):
    for col in range(5):
        positions.append((22000 + col * 6000, 11500 + row * 3000))
positions.extend([(22000, 23500), (28000, 23500)])
for x, y in positions:
    plates.append(Part.makeBox(6000, 3000, 180, Vector(x, y, -180)))
plate_obj = add_feature(P11, "RoadPlates22", "22 дорожные плиты 1П60.30 — проезд и разворот", Part.makeCompound(plates), (0.52, 0.54, 0.53), 0, "Стройгенплан ПОС; I2097")
plate_obj.addProperty("App::PropertyInteger", "Количество", "СМР")
plate_obj.Количество = 22
add_box(P11, "TemporaryRoad", "Временный проезд шириной 4,5 м", 21500, 12600, -150, 33000, 4500, 150, (0.39, 0.40, 0.39), 0, "Стройгенплан ПОС")

camp = create_part("ConstructionCamp", "Временный строительный городок", P11)
camp_specs = [
    ("Office", "Прорабская", -6000, -3800, 5000, 2400, (0.82, 0.75, 0.56)),
    ("WarmRoom", "Обогрев и отдых", -500, -3800, 5000, 2400, (0.78, 0.71, 0.54)),
    ("Changing", "Раздевалка", 5000, -3800, 5000, 2400, (0.74, 0.68, 0.51)),
    ("Dining", "Пункт приёма пищи", 10500, -3800, 5000, 2400, (0.85, 0.78, 0.58)),
    ("Sanitary", "Санитарный модуль", 16000, -3800, 3800, 2200, (0.68, 0.73, 0.71)),
]
for name, label, x, y, lx, ly, color in camp_specs:
    add_box(camp, name, label, x, y, 0, lx, ly, 2500, color, 0, "Стройгенплан ПОС")

generators = Part.makeCompound([
    Part.makeBox(2400, 1100, 1500, Vector(-5500, 3500, 0)),
    Part.makeBox(2400, 1100, 1500, Vector(-5500, 5000, 0)),
])
gen = add_feature(P11, "DieselGenerators", "2 передвижных ДГ по 50 кВт", generators, (0.16, 0.41, 0.25), 0, "O2046; Стройгенплан ПОС")
gen.addProperty("App::PropertyInteger", "Количество", "СМР")
gen.Количество = 2

crane = Part.makeCompound([
    Part.makeBox(5200, 2600, 1050, Vector(25000, 17500, 0)),
    Part.makeBox(3500, 2100, 1850, Vector(25800, 17750, 1050)),
    Part.makeCylinder(420, 9000, Vector(27600, 18700, 2700), Vector(-0.62, -0.12, 0.77)),
])
add_feature(P11, "Crane", "Кран / трубоукладчик 70–80 т на плитах", crane, (0.91, 0.64, 0.05), 0, "Стройгенплан ПОС")
excavator = Part.makeCompound([
    Part.makeBox(3900, 2500, 900, Vector(18000, 17000, 0)),
    Part.makeBox(2300, 1900, 1800, Vector(18800, 17300, 900)),
    Part.makeCylinder(250, 5400, Vector(19900, 18200, 2100), Vector(-0.74, -0.25, -0.62)),
])
add_feature(P11, "Excavator", "Экскаватор, ковш 0,5 м³", excavator, (0.94, 0.52, 0.04), 0, "Стройгенплан ПОС")


# Temporary explosive-proof work lighting, deliberately separate from the
# existing mast. The documents require the arrangement but leave its count to PPR.
light_stands = []
temp_light_positions = [
    (1500, 11800, 25), (10500, 14500, -70), (22000, 11500, 205), (22500, 1500, 155),
]
for x, y, angle in temp_light_positions:
    light_stands.extend([
        Part.makeCylinder(45, 4300, Vector(x, y, 0), Vector(0, 0, 1)),
        Part.makeCylinder(28, 1600, Vector(x, y, 250), Vector(0.75, 0, -0.66)),
        Part.makeCylinder(28, 1600, Vector(x, y, 250), Vector(-0.75, 0, -0.66)),
    ])
    fixture = Part.makeBox(520, 260, 330, Vector(-260, -130, -165))
    fixture.Placement = App.Placement(Vector(x, y, 4300), App.Rotation(Vector(0, 0, 1), angle))
    light_stands.append(fixture)
temp_lights = add_feature(P12, "TemporaryFloodlights", "Взрывозащищённые прожекторы на инвентарных стойках", Part.makeCompound(light_stands), (0.93, 0.77, 0.18), 0, "O2046")
property_string(temp_lights, "Ограничение", "Количество и окончательное размещение определяет утверждённый ППР; здесь показаны зоны освещения без выдачи фиктивного количества")

# Supply cable on inventory stands, routed outside the vehicle path.
stand_cable_points = [(-5200, 5600, 850), (-2500, 10000, 850), (1500, 11800, 850), (10500, 14500, 850), (22000, 11500, 850), (22500, 1500, 850)]
temp_cable = add_feature(P12, "TemporaryLightCable", "Силовой кабель освещения на инвентарных стойках", tube(stand_cable_points, 20), (0.96, 0.24, 0.08), 0, "O2046")
property_string(temp_cable, "Прокладка", "За пределами движения техники и в местах, исключающих повреждение")
inventory_stands = []
for a, b in zip(stand_cable_points[:-1], stand_cable_points[1:]):
    va, vb = Vector(*a), Vector(*b)
    d = vb.sub(va)
    count = max(2, int(d.Length / 2500))
    for i in range(count + 1):
        p = va.add(d.multiply(i / count))
        inventory_stands.append(Part.makeBox(70, 70, 850, Vector(p.x - 35, p.y - 35, 0)))
        inventory_stands.append(Part.makeBox(500, 70, 60, Vector(p.x - 250, p.y - 35, 820)))
add_feature(P12, "InventoryCableStands", "Инвентарные стойки кабеля", Part.makeCompound(inventory_stands), (0.40, 0.42, 0.42), 0, "O2046")


# -----------------------------------------------------------------------------
# Demolition layer: red geometry is intentionally not part of the default view.
# -----------------------------------------------------------------------------
removed_south = Part.makeBox(13000, 180, 2400, Vector(9500, -90, 0))
removed_east = Part.makeBox(180, 13900, 2400, Vector(SITE_X - 90, 100, 0))
removed_gate = Part.makeBox(180, 5000, 2200, Vector(SITE_X - 90, 12600, 0))
dem = add_feature(P13, "RemovedFence31900", "Демонтируемые панели и ворота — суммарно 31,9 м", Part.makeCompound([removed_south, removed_east, removed_gate]), (0.90, 0.06, 0.04), 70, "G2362; I2097; O2046")
property_length(dem, "Суммарная_длина", 31900)

old_valve = Part.makeCompound([
    Part.makeCylinder(540, 1780, Vector(VALVE_X - 890, PIPE_Y, PIPE_Z), Vector(1, 0, 0)),
    Part.makeCylinder(150, 2650, Vector(VALVE_X, PIPE_Y, PIPE_Z + 500), Vector(0, 0, 1)),
])
add_feature(P13, "OldValve", "Демонтируемый старый кран и удлинённый шток", old_valve, (0.88, 0.08, 0.05), 68, "Общие указания; O2046")
removed_h06 = add_feature(P13, "RemovedH06", "Демонтаж существующей кабельной линии Н-06", tube(power_points, 32), (0.92, 0.05, 0.04), 35, "K2098")
property_string(removed_h06, "После_демонтажа", "Монтаж новой линии ВБбШвнг 4×4")
removed_scada = add_feature(P13, "RemovedSCADA10m", "Временный демонтаж 10 м кабеля SCADA", tube(scada_points[:3], 34), (0.94, 0.05, 0.04), 25, "G2027")
property_length(removed_scada, "Длина", 10000)


# -----------------------------------------------------------------------------
# Final document settings.
# -----------------------------------------------------------------------------
doc.recompute()

# Child visibility is left on; top-level App::Part visibility controls the scene.
for part in (P03, P04, P05, P08, P11, P12, P13):
    if part.ViewObject is not None:
        part.ViewObject.Visibility = False
for part in (P00, P01, P02, P06, P07, P09, P10):
    if part.ViewObject is not None:
        part.ViewObject.Visibility = True

doc.recompute()
doc.saveAs(str(MODEL))

print(f"MODEL={MODEL}")
print(f"OBJECTS={len(doc.Objects)}")
print("DEFAULT_VISIBLE=01,02,06,07,09,10")
