from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo


CORE_VERSION = 15

INVENTORY_TAB = "Inventory"
LOG_TAB = "Change log"
LOCATIONS_TAB = "Locations"
CAPACITY_TAB = "Freezer capacity"
EQUIPMENT_TAB = "Equipment maintenance"
SAMPLES_PER_RUN = 96
TIMEZONE = ZoneInfo("America/Chicago")

HEADERS = [
    "Item ID", "Item", "Category", "Cat. No.", "Unit",
    "Per sample", "Per run", "Target", "On hand", "Reorder at",
    "Status", "Location", "Last checked", "Checked by", "Notes",
]
LOG_HEADERS = ["Timestamp", "User", "Item ID", "Item", "Field", "Old value", "New value"]
LOCATION_HEADERS = ["Location", "Added by", "Added on", "Map X", "Map Y", "Note"]
CAPACITY_HEADERS = ["Location", "Capacity (samples)", "Samples on hand", "Last updated", "Updated by"]
EQUIPMENT_HEADERS = ["Equipment", "Last repair date", "Repair notes", "Last calibration date",
                     "Next calibration due", "Last updated", "Updated by"]
# How many days before "Next calibration due" an item counts as due soon rather than ok.
CALIBRATION_DUE_SOON_DAYS = 30
# Storage places from the lab floor plan: (name, % across the map, % down the map).
# None means the place is not drawn on the map yet. Staff can move pins, add notes and add
# places in the app; those changes are saved in the Locations tab and override these defaults.
PRESET_PLACES = [
    # Map revision 2026-12-14. Positions are percentages of lab_map.png.
    # Map: Room 5149 at left, Room 5147 cold storage at right.
    # Each location pin sits in a free corner of its depicted equipment.
    ("Liquid nitrogen tank", 88.5, 14.3),
    ("Fire extinguisher", 58.5, 14.8),
    ("Dry ice storage container", 58.5, 24.2),
    ("-80 °C freezer C (T4C plasma/serum)", 88.5, 24.5),
    ("4 °C fridge (chemicals)", 88.5, 33.3),
    ("-80 °C freezer D (DNA/RNA)", 88.5, 42.2),
    ("-80 °C freezer B (DNA/RNA)", 88.5, 50.8),
    ("-20 °C freezer 1", 88.5, 59.8),
    ("-20 °C freezer 2", 88.5, 68.3),
    ("Lab supply storage shelf", 88.5, 82.0),
    ("Lab supply storage cabinet", 49.0, 31.4),
    ("-80 °C freezer E (T4C plasma/serum)", 60.5, 36.0),
    ("-80 °C freezer A (T4C plasma/serum)", 60.5, 47.2),
    ("Ice machine", 60.5, 58.7),
    ("Sink #3", 60.5, 70.0),
    ("Freezer supplies table", 73.0, 85.2),
    ("Freezer box cabinet 1", None, None),  # not shown, historical storage spot
    ("Freezer box cabinet 2", None, None),  # not shown, historical storage spot
    # Room 5149: positions correspond to the new left-hand lab geometry.
    ("Desk #1, delivery drop-off", 48.3, 18.1),
    ("PPE station", 48.3, 47.2),
    ("Lab bench #1", 48.3, 69.5),
    ("Lab bench #7, specimen prep", 32.3, 49.5),
    ("Lab bench #6, extraction", 26.5, 49.5),
    ("Sink #1", 29.5, 24.5),
    ("Sink #2", 29.5, 70.0),
    ("Desk #4", 33.0, 85.4),
    ("Desk #3", 26.7, 85.4),
    ("Lab bench #2, centrifuge", 32.3, 12.0),
    ("Lab bench #3, KingFisher", 8.2, 15.1),
    ("Cart A", 8.1, 25.0),
    ("Desk #2", 8.1, 33.5),
    ("Bench #4", 8.1, 45.0),
    ("Cart B", 8.1, 55.4),
    ("BSC #1", 8.1, 64.0),
    ("Chemical hood", 8.1, 75.0),
    ("Flammables cabinet", None, None),  # not identified on the new map
    ("Bench #5", 8.1, 86.0),
    # Existing detailed storage locations; shown beneath their parent location, without pins.
    ("Sink #3, supply cabinet 17", None, None),
    ("Sink #3, supply cabinet 18", None, None),
    ("Sink #3, supply cabinet 19", None, None),
    ("Sink #3, supply cabinet 20", None, None),
    ("Sink #3, drawer 1", None, None),
    ("Sink #3, drawer 2", None, None),
    ("Sink #3, drawer 3", None, None),
    ("Sink #3, drawer 4", None, None),
    ("Freezer box cabinet 1, top", None, None),
    ("Freezer box cabinet 1, lower", None, None),
    ("Freezer box cabinet 1, drawer 1", None, None),
    ("Freezer box cabinet 1, drawer 2", None, None),
    ("Freezer box cabinet 1, empty space", None, None),
    ("Freezer box cabinet 2, top", None, None),
    ("Freezer box cabinet 2, lower", None, None),
    ("Freezer box cabinet 2, drawer 1", None, None),
    ("Freezer box cabinet 2, drawer 2", None, None),
    ("Freezer box cabinet 2, empty space", None, None),
    ("Desk #1, top shelf", None, None),
    ("Desk #1, bottom shelf", None, None),
    ("Desk #1, drawer 1 (shipping supplies)", None, None),
    ("Desk #1, drawer 2 (tool box)", None, None),
    ("Lab bench #1, supply cabinet 1", None, None),
    ("Lab bench #1, supply cabinet 2", None, None),
    ("Lab bench #1, supply cabinet 3", None, None),
    ("Lab bench #1, supply cabinet 4", None, None),
    ("Lab bench #1, supply cabinet 5", None, None),
    ("Lab bench #1, drawer 1", None, None),
    ("Lab bench #1, drawer 2", None, None),
    ("Lab bench #1, drawer 3", None, None),
    ("Lab bench #1, drawer 4", None, None),
    ("Lab bench #2, centrifuge, drawer 1", None, None),
    ("Lab bench #2, centrifuge, drawer 2", None, None),
    ("Lab bench #2, centrifuge, drawer 3", None, None),
    ("Lab bench #2, centrifuge, supply cabinet 6", None, None),
    ("Lab bench #2, centrifuge, lower storage part", None, None),
    ("Lab bench #3, KingFisher, supply cabinet 7", None, None),
    ("Lab bench #3, KingFisher, supply cabinet 8", None, None),
    ("Lab bench #3, KingFisher, drawer 1", None, None),
    ("Lab bench #3, KingFisher, drawer 2", None, None),
    ("Lab bench #3, KingFisher, drawer 3", None, None),
    ("Desk #2, upper shelf", None, None),
    ("Desk #2, lower shelf", None, None),
    ("Bench #4, supply cabinet 9", None, None),
    ("Bench #4, supply cabinet 10", None, None),
    ("Bench #4, supply cabinet 11", None, None),
    ("Bench #4, supply cabinet 12", None, None),
    ("Bench #4, drawer 1", None, None),
    ("Bench #4, drawer 2", None, None),
    ("Bench #4, drawer 3", None, None),
    ("Bench #5, supply cabinet 13", None, None),
    ("Bench #5, supply cabinet 14", None, None),
    ("Bench #5, drawer 1", None, None),
    ("Bench #5, drawer 2", None, None),
    ("Lab bench #6, extraction, top shelf", None, None),
    ("Lab bench #6, extraction, lower shelf", None, None),
    ("Lab bench #6, extraction, supply cabinet 15", None, None),
    ("Lab bench #6, extraction, lower storage 1", None, None),
    ("Lab bench #6, extraction, lower storage 2", None, None),
    ("Lab bench #6, extraction, drawer 1", None, None),
    ("Lab bench #6, extraction, drawer 2", None, None),
    ("Lab bench #6, extraction, drawer 3", None, None),
    ("Lab bench #6, extraction, drawer 4", None, None),
    ("Lab bench #6, extraction, drawer 5", None, None),
    ("Lab bench #7, specimen prep, top shelf", None, None),
    ("Lab bench #7, specimen prep, lower shelf", None, None),
    ("Lab bench #7, specimen prep, supply cabinet 16", None, None),
    ("Lab bench #7, specimen prep, lower storage 1", None, None),
    ("Lab bench #7, specimen prep, lower storage 2", None, None),
    ("Lab bench #7, specimen prep, drawer 1", None, None),
    ("Lab bench #7, specimen prep, drawer 2", None, None),
    ("Lab bench #7, specimen prep, drawer 3", None, None),
    ("Lab bench #7, specimen prep, drawer 4", None, None),
    ("Lab bench #7, specimen prep, drawer 5", None, None),
    ("Sink #1, storage cabinet", None, None),
    ("Sink #2, storage cabinet", None, None),
]
# Historical map positions of equipment no longer on the floor plan. Keep the
# database records intact, but never draw their old pins on this new image.
RETIRED_PLACES = {"cart #1", "cart #2"}

# Historical names -> current location on the 2026-12-14 floor plan.
# Moves are opt-in through the app, logged, and do not change sample counts.
RENAMED_PLACES = {
    # cold room freezers/fridge relabeled (2026-11-04) with letters and contents tags
    "-80 °C freezer #3": "-80 °C freezer C (T4C plasma/serum)",
    "-80 °C freezer C (Extracted DNA)": "-80 °C freezer C (T4C plasma/serum)",
    "-80 °C freezer C (Plasma/Serum)": "-80 °C freezer C (T4C plasma/serum)",
    "4 °C fridge": "4 °C fridge (chemicals)",
    "-80 °C freezer #4 (DNA)": "-80 °C freezer B (DNA/RNA)",
    "-80 °C freezer A (DNA/RNA)": "-80 °C freezer B (DNA/RNA)",
    "-80 °C freezer #5": "-80 °C freezer D (DNA/RNA)",
    "-20 °C freezer #1": "-20 °C freezer 1",
    "-20 °C freezer E (chemicals)": "-20 °C freezer 1",
    "-20 °C freezer F": "-20 °C freezer 2",
    "-20 °C freezer #2": "-20 °C freezer 2",
    "Cold storage supply cabinet": "Lab supply storage cabinet",
    "Storage supply cabinet": "Lab supply storage cabinet",
    "storage supply shelf": "Lab supply storage shelf",
    "Cold storage supply shelf": "Lab supply storage shelf",
    "-80 °C freezer #1": "-20 °C freezer 2",
    "-80 °C freezer #2": "-80 °C freezer A (T4C plasma/serum)",
    "-80 °C freezer B (plasma/serum)": "-80 °C freezer A (T4C plasma/serum)",
    "Lab desk #1": "Desk #4",
    "Lab desk #2": "Desk #3",
    "Lab bench #4": "Bench #4",
    "Lab bench #5, QC": "Bench #5",
    "Delivery desk": "Desk #1, delivery drop-off",
    "Lab bench #3": "Lab bench #3, KingFisher",
    "Delivery desk, drawer 1": "Desk #1, drawer 1 (shipping supplies)",
    "Delivery desk, drawer 2": "Desk #1, drawer 2 (tool box)",
    "Delivery desk, top shelf": "Desk #1, top shelf",
    "Lab bench #2, centrifuge, supply cabinet 9": "Lab bench #2, centrifuge, supply cabinet 6",
    "Lab bench #2, centrifuge, lower storage": "Lab bench #2, centrifuge, lower storage part",
    "Lab bench #2, centrifuge, drawer 5": "Lab bench #2, centrifuge",
    "Lab bench #2, centrifuge, drawer 6": "Lab bench #2, centrifuge",
    "Lab bench #2, centrifuge, drawer 7": "Lab bench #2, centrifuge",
    # "thermal" was the bench's name before it became "centrifuge"
    "Lab bench #2, thermal": "Lab bench #2, centrifuge",
    "Lab bench #2, thermal, drawer 1": "Lab bench #2, centrifuge, drawer 1",
    "Lab bench #2, thermal, drawer 2": "Lab bench #2, centrifuge, drawer 2",
    "Lab bench #2, thermal, lower storage": "Lab bench #2, centrifuge, lower storage part",
    "Lab bench #2, thermal, drawer 5": "Lab bench #2, centrifuge",
    "Lab bench #2, thermal, drawer 6": "Lab bench #2, centrifuge",
    "Lab bench #2, thermal, drawer 7": "Lab bench #2, centrifuge",
    "Lab bench #2, thermal, supply cabinet 9": "Lab bench #2, centrifuge, supply cabinet 6",
    "Lab bench #2, thermal, lower storage part": "Lab bench #2, centrifuge, lower storage part",
    "Lab bench #3, Kingfisher supply cabinet 1": "Lab bench #3, KingFisher, supply cabinet 7",
    "Lab bench #3, Kingfisher supply cabinet 2": "Lab bench #3, KingFisher, supply cabinet 8",
    "Lab bench #3, Kingfisher drawer 1": "Lab bench #3, KingFisher, drawer 1",
    "Lab bench #3, Kingfisher drawer 2": "Lab bench #3, KingFisher, drawer 2",
    "Lab bench #4, supply cabinet 7": "Desk #2",
    "Desk #2, supply cabinet 7": "Desk #2",
    "Lab bench #4, drawer 5": "Desk #2",
    "Desk #2, drawer 5": "Desk #2",
    "Lab bench #4, drawer 6": "Desk #2",
    "Desk #2, drawer 6": "Desk #2",
    "Lab bench #4, supply cabinet 6": "Bench #4",
    "Bench #4, supply cabinet 6": "Bench #4",
    "Lab bench #4, supply cabinet 8": "Bench #4",
    "Bench #4, supply cabinet 8": "Bench #4",
    "Lab bench #4, supply cabinet 9": "Bench #4, supply cabinet 9",
    "Lab bench #4, drawer 7": "Bench #4",
    "Bench #4, drawer 7": "Bench #4",
    "Lab bench #4, drawer 8": "Bench #4",
    "Bench #4, drawer 8": "Bench #4",
    "Lab bench #5, QC, supply cabinet 10": "Bench #5, supply cabinet 13",
    "Lab bench #5, QC, supply cabinet 11": "Bench #5, supply cabinet 14",
    "Bench #5, supply cabinet 10": "Bench #5, supply cabinet 13",
    "Bench #5, supply cabinet 11": "Bench #5, supply cabinet 14",
    "Lab bench #6, extraction, top shelf 1": "Lab bench #6, extraction, top shelf",
    "Lab bench #6, extraction, top shelf 2": "Lab bench #6, extraction, top shelf",
    "Lab bench #6, extraction, lower storage": "Lab bench #6, extraction, lower storage 1",
    "Lab bench #7, specimen prep, top shelf 1": "Lab bench #7, specimen prep, top shelf",
    "Lab bench #7, specimen prep, top shelf 2": "Lab bench #7, specimen prep, top shelf",
    "Lab bench #7, specimen prep, lower storage": "Lab bench #7, specimen prep, lower storage 1",
    # sink numbers on the 2026-10-28 drawing: the cold-room sink is Sink #3 (its cabinets are 17-20)
    "Sink #1, supply cabinet 17": "Sink #3, supply cabinet 17",
    "Sink #1, supply cabinet 18": "Sink #3, supply cabinet 18",
    "Sink #1, supply cabinet 19": "Sink #3, supply cabinet 19",
    "Sink #1, supply cabinet 20": "Sink #3, supply cabinet 20",
    "Sink #1, drawer 1": "Sink #3, drawer 1",
    "Sink #1, drawer 2": "Sink #3, drawer 2",
    "Sink #1, drawer 3": "Sink #3, drawer 3",
    "Sink #1, drawer 4": "Sink #3, drawer 4",
    "Sink #3, storage cabinet": "Sink #2, storage cabinet",
}
_RENAMED_LOWER = {old.lower(): new for old, new in RENAMED_PLACES.items()}

# This is a label correction for the same physical unit, not a location move.
# Recognize the historical name without resetting coordinates or rewriting sheets on load.
_FREEZER_E_OLD = '-80 °C freezer E (DNA/RNA)'
_FREEZER_E_NEW = '-80 °C freezer E (T4C plasma/serum)'

def corrected_location(name: str) -> str:
    name = str(name or "")
    clean = name.strip()
    if clean.lower() == _FREEZER_E_OLD.lower():
        return _FREEZER_E_NEW
    if clean.lower().startswith(_FREEZER_E_OLD.lower() + ", "):
        return _FREEZER_E_NEW + clean[len(_FREEZER_E_OLD):]
    return name

def _location_key(name: str) -> str:
    return corrected_location(name).strip().lower()

def _display_item(record: dict) -> dict:
    return {**record, "Location": corrected_location(record.get("Location", ""))}


# Starting notes for places whose position on the plan is a guess, or that aren't on the current floor plan.
PRESET_NOTES = {
    "Flammables cabinet": "Placed at the cabinet with the hazard sign next to the chemical hood. Move it "
                          "under Edit a location if that is not the flammables cabinet.",
    "Freezer box cabinet 1": "Historical storage location; not shown on the latest floor plan. Verify its physical location.",
    "Freezer box cabinet 2": "Historical storage location; not shown on the latest floor plan. Verify its physical location.",
    "Sink #1": "Eyewash station.",
    "Fire extinguisher": "Fire safety equipment; keep access unobstructed.",
    "Dry ice storage container": "Dry-ice holding area; use in a ventilated space and do not seal airtight.",
    "Flammables cabinet": "Historical location not visible on the new map; verify before assigning a pin.",
    "Supply cabinet 1, upper": "Replaced on the redrawn floor plan by \"Lab bench #1, supply cabinet 1\".",
    "Supply cabinet 1, lower": "Replaced on the redrawn floor plan by \"Lab bench #1, supply cabinet 3\".",
    "Supply cabinet 2, upper": "Replaced on the redrawn floor plan by \"Lab bench #1, supply cabinet 2\".",
    "Supply cabinet 2, lower": "Replaced on the redrawn floor plan by \"Lab bench #1, supply cabinet 4\".",
    "Supply cabinet 3, upper": "Replaced on the redrawn floor plan by \"Lab bench #3, KingFisher, supply cabinet 7\".",
    "Supply cabinet 3, lower": "Replaced on the redrawn floor plan by \"Lab bench #3, KingFisher, supply cabinet 8\".",
    "Supply cabinet 4, upper": "Replaced on the redrawn floor plan by the Bench #4 supply cabinets (9-12).",
    "Supply cabinet 4, lower": "Replaced on the redrawn floor plan by the Bench #4 supply cabinets (9-12).",
    "Freezer box cabinet 1, empty space": "Open space in the cabinet, not yet assigned to an item.",
    "Freezer box cabinet 2, empty space": "Open space in the cabinet, not yet assigned to an item.",
}
# Instrument manuals: main place name -> list of (label, PDF file name) in the app's
# static/manuals/ folder next to app.py. A place can have several; each shows as its own
# "View instructions" link on that place's card on the Map page.
PRESET_MANUALS = {
    "Lab bench #3, KingFisher": [
        ("KingFisher Apex manual", "kingfisher_apex_manual.pdf"),
    ],
    "Lab bench #6, extraction": [
        ("INTEGRA ASSIST PLUS", "integra_assist_plus_en.pdf"),
        ("MultiCombi cassette, Smart Tips", "multicombi_cass0117_smarttips.pdf"),
        ("Multidrop Combi+ manual", "multidrop_combi_user_manual.pdf"),
        ("Eppendorf Pipette", "eppendorf_pipette_manual.pdf"),
        ("INTEGRA Electronic Pipette manual", "integra_viaflo_epipettes_manual.pdf"),
        ("Zymo DNA magbead protocol", "zymo_dna_rna_magbead.pdf"),
        ("Vault 100 manual", "vault_100_manual.pdf"),
    ],
    "BSC #1": [
        ("MagMax DNA Multi-Sample Kit", "magmax_dna_multi_sample_kit.pdf"),
        ("MagMax Saliva DNA extraction protocol", "maxmag_saliva_protocol.pdf"),
        ("MagMax Buccal swab DNA extraction protocol", "thermo_buccal_swab.pdf"),
    ],
    "Lab bench #7, specimen prep": [
        ("BioMicroLab Scan quick guide", "biomicrolab_scan_quick_guide.pdf"),
        ("NanoDrop Eight manual", "nanodrop_eight.pdf"),
    ],
    "Freezer supplies table": [
    ("NCI Biospecimen resources", "nci_biospecimen_resources_jan_2026.pdf"),
    ("T15e tag manual", "t15e_tag_deployment_and_user_guide.pdf"),
    ],
    "Ice machine": [
    ("Scotsman ice machine manual", "scotsman_ice_system_un0815AX.pdf")
    ],
    "Lab bench #1": [
        ("Capit-All Flex manual", "capit_all_decapper.pdf"),
        ("8-Channel Decapper manual", "8_channel_decapper.pdf"),
    ],
    "Bench #4": [
            ("Thermo Drybath manual", "touchscreen_drybath_manual.pdf"),
            ("Boekel Incubator manual", "incubator_135000_manual.pdf"),
            ("Boekel Incubator cleaning instruction", "incubator_cleaning_procedure.pdf"),
            ("InTemp CX405 manual", "intemp_cx405_manual.pdf"),
            ("Integra VIAFLO 96/384 Pipette System demonstration", "https://www.youtube.com/watch?v=PC9eAISGE1o"),
    ],
}
_PRESET_MANUALS_LOWER = {name.lower(): files for name, files in PRESET_MANUALS.items()}
# Sample-storage capacity for cold storage spots that hold specimens (not chemicals or supplies).
# Staff update the actual count under "Update sample count" on the Map page; that count and any
# capacity change are saved in the Freezer capacity tab and overlay these defaults.
PRESET_CAPACITY = {
    "-80 °C freezer B (DNA/RNA)": 10240,
    "-80 °C freezer D (DNA/RNA)": 10240,
    "-80 °C freezer E (T4C plasma/serum)": None,  # new equipment: confirm capacity before entering samples
    "-80 °C freezer A (T4C plasma/serum)": 48600,
    "-80 °C freezer C (T4C plasma/serum)": 48600,
    "Liquid nitrogen tank": 7000,
}
_PRESET_CAPACITY_LOWER = {name.lower(): cap for name, cap in PRESET_CAPACITY.items()}
# Instruments and cold-storage units staff log repair and calibration dates for, each tied to the
# main place it lives at (so its status badge shows on that place's Map card). Staff pick from this
# list under "Update repair / calibration" on the Map page; nothing here is editable by name.
PRESET_EQUIPMENT = [
    ("KingFisher Apex", "Lab bench #3, KingFisher"),
    ("Centrifuge", "Lab bench #2, centrifuge"),
    ("NanoDrop Eight", "Lab bench #7, specimen prep"),
    ("BioMicroLab Scan", "Lab bench #7, specimen prep"),
    ("INTEGRA ASSIST PLUS", "Lab bench #6, extraction"),
    ("Multidrop Combi+", "Lab bench #6, extraction"),
    ("INTEGRA VIAFLO 96/384", "Lab bench #6, extraction"),
    ("Eppendorf electronic pipette", "Lab bench #1"),
    ("Capit-All Flex decapper", "Lab bench #1"),
    ("8-Channel decapper", "Lab bench #1"),
    ("BSC #1 (biosafety cabinet)", "BSC #1"),
    ("Thermo Drybath", "Bench #4"),
    ("Boekel incubator", "Bench #4"),
    ("InTemp CX405 logger", "Bench #4"),
    ("Liquid nitrogen tank", "Liquid nitrogen tank"),
    ("-80 °C freezer A (T4C plasma/serum)", "-80 °C freezer A (T4C plasma/serum)"),
    ("-80 °C freezer B (DNA/RNA)", "-80 °C freezer B (DNA/RNA)"),
    ("-80 °C freezer C (T4C plasma/serum)", "-80 °C freezer C (T4C plasma/serum)"),
    ("-80 °C freezer D (DNA/RNA)", "-80 °C freezer D (DNA/RNA)"),
    ("-80 °C freezer E (T4C plasma/serum)", "-80 °C freezer E (T4C plasma/serum)"),
    ("-20 °C freezer 1", "-20 °C freezer 1"),
    ("-20 °C freezer 2", "-20 °C freezer 2"),
    ("4 °C fridge (chemicals)", "4 °C fridge (chemicals)"),
    ("Chemical hood", "Chemical hood"),
]
_PRESET_EQUIPMENT_PLACE = {name.lower(): place for name, place in PRESET_EQUIPMENT}
PRESET_LOCATIONS = [name for name, _, _ in PRESET_PLACES]
_PRESET_XY = {name.lower(): (x, y) for name, x, y in PRESET_PLACES}

# Rooms, for grouping the place cards on the Map page (main places in floor plan order).
ROOMS = {
    "Room 5147 · Cold storage": [
        "Liquid nitrogen tank", "Fire extinguisher", "Dry ice storage container",
        "-80 °C freezer C (T4C plasma/serum)", "4 °C fridge (chemicals)",
        "-80 °C freezer D (DNA/RNA)", "-80 °C freezer B (DNA/RNA)",
        "-20 °C freezer 1", "-20 °C freezer 2", "Lab supply storage shelf",
        "Lab supply storage cabinet", "-80 °C freezer E (T4C plasma/serum)",
        "-80 °C freezer A (T4C plasma/serum)", "Ice machine", "Sink #3",
        "Freezer supplies table", "Freezer box cabinet 1", "Freezer box cabinet 2",
    ],
    "Room 5149 · Main lab": [
        "Desk #1, delivery drop-off", "PPE station", "Lab bench #1", "Lab bench #7, specimen prep",
        "Lab bench #6, extraction", "Sink #1", "Sink #2", "Desk #4", "Desk #3", "Lab bench #2, centrifuge",
        "Lab bench #3, KingFisher", "Cart A", "Desk #2", "Bench #4", "Cart B", "BSC #1", "Chemical hood",
        "Flammables cabinet", "Bench #5",
    ],
}
ROOM_OF = {name.lower(): room for room, names in ROOMS.items() for name in names}
_PARENT_PREFIXES = sorted(
    {(prefix.lower(), name) for room in ROOMS.values() for name in room
     for prefix in (name, name.split(",")[0])}, key=lambda p: -len(p[0]))


def parent_place(name: str) -> str | None:
    """The main place a storage spot belongs to ("Lab bench #1, drawer 2" -> "Lab bench #1"), or None."""
    low = " ".join(str(name or "").split()).lower()
    for prefix, parent in _PARENT_PREFIXES:
        if low.startswith(prefix + ", ") and low != parent.lower():
            return parent
    return None


def spot_label(name: str, parent: str) -> str:
    """The part of a storage spot's name after its place: ("Lab bench #1, drawer 2", "Lab bench #1") -> "Drawer 2"."""
    for prefix in (parent, parent.split(",")[0]):
        if name.lower().startswith(prefix.lower() + ", "):
            rest = name[len(prefix) + 2:]
            return rest[:1].upper() + rest[1:]
    return name
NUMERIC_FIELDS = {"Per sample", "Per run", "Target", "On hand", "Reorder at"}
EDITABLE_FIELDS = [h for h in HEADERS if h not in ("Item ID", "Last checked", "Checked by")]
STATUS_OPTIONS = ["In stock", "Low", "Ordered", "Out of stock"]

# Starter list for MagMAX DNA Multi-Sample Ultra 2.0 on the KingFisher Apex,
# 200 uL whole blood per sample. Usage per sample/run follows the COE lab supply list.
STARTER_ITEMS = [
    # item, category, cat no, unit, per sample, per run, target
    ("MagMAX DNA Multi-Sample Ultra 2.0 Kit", "Extraction kit", "A36570", "kit", 1 / 200, None, None),
    ("KingFisher Apex 96 deep-well plates, barcoded", "KingFisher consumables", "95040450B", "plate", None, 4, None),
    ("KingFisher Apex 96 KF microplates, barcoded", "KingFisher consumables", "97002540B", "plate", None, 2, None),
    ("KingFisher 96 deep-well tip combs, barcoded", "KingFisher consumables", "97002534B", "tip comb", None, 1, None),
    ("Ethanol, 96-100%, molecular biology grade", "Reagents", "", "L", 0.00088, None, None),
    ("Nuclease-free water", "Reagents", "AM9932", "L", 0.00022, None, None),
    ("MicroAmp Clear Adhesive Film", "KingFisher consumables", "4306311", "film", None, None, None),
    ("Filter tips, 20 uL", "Pipetting", "", "tip", 1, 8, None),
    ("Filter tips, 200 uL", "Pipetting", "", "tip", 2, 8, None),
    ("Filter tips, 300 uL", "Pipetting", "", "tip", 1, None, None),
    ("Filter tips, 1,000 or 1,250 uL", "Pipetting", "", "tip", None, 24, None),
    ("Serological pipettes, 10 and 25 mL", "Pipetting", "", "pipette", None, 3.5, None),
    ("Reagent reservoirs, 25-100 mL", "Pipetting", "", "reservoir", None, 6, None),
    ("Conical tubes, 50 mL", "Tubes and storage", "", "tube", None, 1, None),
    ("2D-barcoded tubes", "Tubes and storage", "", "tube", 1, None, None),
    ("2D tube racks, 96-position", "Tubes and storage", "", "rack", None, 1, None),
    ("Microcentrifuge tubes, 1.5 mL", "Tubes and storage", "", "bag", None, None, 1),
    ("Paraffin film", "Tubes and storage", "", "roll", None, None, 1),
    ("Nitrile gloves", "Safety and waste", "", "box", None, None, None),
    ("Biohazard bags and tip waste bins", "Safety and waste", "", "pack", None, None, None),
    ("Foam coolers with outer cartons", "Dry ice shipping", "", "set", None, None, None),
    ("Leakproof secondary bags and absorbent", "Dry ice shipping", "", "set", None, None, None),
    ("Class 9 labels and UN1845 dry ice markings", "Dry ice shipping", "", "label", None, None, None),
    ("Cryogenic gloves and face shield", "Dry ice shipping", "", "set", None, None, 1),
]


class InventoryError(ValueError):
    """Bad input or an item that cannot be found."""


try:  # a missing tab raises WorksheetNotFound in gspread, KeyError in the in-memory stand-in
    from gspread.exceptions import APIError as _GspreadAPIError
    from gspread.exceptions import WorksheetNotFound as _GspreadNotFound
    _NOT_FOUND: tuple = (_GspreadNotFound, KeyError)
except ImportError:  # pragma: no cover - gspread not installed (demo/tests only)
    _NOT_FOUND = (KeyError,)
    _GspreadAPIError = ()


# --------------------------------------------------------------------------- helpers

def now_text() -> str:
    return datetime.now(TIMEZONE).strftime("%Y-%m-%d %H:%M")


def to_number(value) -> float | None:
    """Parse a sheet cell into a number; blank -> None."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError as exc:
        raise InventoryError(f"{value!r} is not a number.") from exc


def clean_number(value) -> str | float:
    """Validate a numeric field for writing; blank stays blank."""
    number = to_number(value)
    if number is None:
        return ""
    if number < 0:
        raise InventoryError("Quantities cannot be negative.")
    return int(number) if number.is_integer() else number


def column_letter(index: int) -> str:
    """1 -> A, 27 -> AA."""
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def auto_status(on_hand: float | None, reorder_at: float | None, current: str = "",
                target: float | None = None) -> str:
    """Status from the count; a manual 'Ordered' sticks until stock is back above the reorder point.

    Low means at or below the reorder level (as in Quartzy's min stock), unless the count
    already meets the item's target.
    """
    if on_hand is None:
        return current or ""
    if on_hand <= 0:
        return "Ordered" if current == "Ordered" else "Out of stock"
    if reorder_at is not None and on_hand <= reorder_at and not (target and on_hand >= target):
        return "Ordered" if current == "Ordered" else "Low"
    return "In stock"


def calibration_status(next_due) -> str:
    """"overdue" / "due_soon" / "ok" / "unset" from a "Next calibration due" date (any parseable date text)."""
    text = str(next_due or "").strip()
    if not text:
        return "unset"
    try:
        due = datetime.strptime(text[:10], "%Y-%m-%d").date()
    except ValueError:
        return "unset"
    delta = (due - datetime.now(TIMEZONE).date()).days
    if delta < 0:
        return "overdue"
    if delta <= CALIBRATION_DUE_SOON_DAYS:
        return "due_soon"
    return "ok"


# --------------------------------------------------------------------------- restock math

def runs_needed(goal_samples: int) -> int:
    return math.ceil(goal_samples / SAMPLES_PER_RUN) if goal_samples > 0 else 0


def needed_for_goal(item: dict, goal_samples: int) -> float | None:
    """Units needed for the goal: per-sample and per-run use, else the fixed Target."""
    per_sample = to_number(item.get("Per sample"))
    per_run = to_number(item.get("Per run"))
    if per_sample is None and per_run is None:
        return to_number(item.get("Target"))
    need = (per_sample or 0) * goal_samples + (per_run or 0) * runs_needed(goal_samples)
    return math.ceil(need - 1e-9) if need else 0


def samples_covered(item: dict) -> int | None:
    """How many samples the current stock of this item supports (None if not usage-based)."""
    per_sample = to_number(item.get("Per sample")) or 0
    per_run = to_number(item.get("Per run")) or 0
    if not per_sample and not per_run:
        return None
    on_hand = to_number(item.get("On hand")) or 0
    rate = per_sample + per_run / SAMPLES_PER_RUN
    n = int(on_hand / rate) + SAMPLES_PER_RUN
    while n > 0 and per_sample * n + per_run * math.ceil(n / SAMPLES_PER_RUN) > on_hand + 1e-9:
        n -= 1
    return max(n, 0)


@dataclass
class MeterRow:
    item_id: str
    item: str
    category: str
    unit: str
    on_hand: float
    needed: float
    shortfall: float
    fraction: float
    covered: int | None


def restock_report(items: list[dict], goal_samples: int) -> tuple[list[MeterRow], dict]:
    """Per-item meter rows (most urgent first) and the overall coverage summary."""
    rows: list[MeterRow] = []
    for item in items:
        needed = needed_for_goal(item, goal_samples)
        if not needed:
            continue
        on_hand = to_number(item.get("On hand")) or 0
        rows.append(MeterRow(
            item_id=item.get("Item ID", ""), item=item.get("Item", ""),
            category=item.get("Category", ""), unit=item.get("Unit", ""),
            on_hand=on_hand, needed=needed,
            shortfall=max(needed - on_hand, 0),
            fraction=min(on_hand / needed, 1.0),
            covered=samples_covered(item),
        ))
    rows.sort(key=lambda r: (r.fraction, r.item))
    usage_rows = [r for r in rows if r.covered is not None]
    if usage_rows:
        limiting = min(usage_rows, key=lambda r: r.covered)
        covered = min(limiting.covered, goal_samples)
    else:
        limiting, covered = None, 0
    summary = {
        "goal": goal_samples,
        "runs": runs_needed(goal_samples),
        "covered": covered,
        "limiting_item": limiting.item if limiting else None,
        "items_short": sum(1 for r in rows if r.shortfall > 0),
        "items_tracked": len(rows),
    }
    return rows, summary


# --------------------------------------------------------------------------- sheet access

class InventorySheet:
    """Reads and writes the Inventory, Change log and Locations tabs of one spreadsheet."""

    def __init__(self, spreadsheet):
        self.spreadsheet = spreadsheet
        self.inventory = self._tab(INVENTORY_TAB, HEADERS)
        self.log = self._tab(LOG_TAB, LOG_HEADERS)
        self.places = self._tab(LOCATIONS_TAB, LOCATION_HEADERS)
        self.capacity = self._tab(CAPACITY_TAB, CAPACITY_HEADERS)
        self.equipment = self._tab(EQUIPMENT_TAB, EQUIPMENT_HEADERS)

    def _tab(self, title: str, headers: list[str]):
        try:
            ws = self.spreadsheet.worksheet(title)
        except _NOT_FOUND:
            try:
                ws = self.spreadsheet.add_worksheet(title=title, rows=1000, cols=len(headers))
            except _GspreadAPIError:
                # another session (or an earlier, interrupted run) already created this tab
                # between our check above and this create; use the one that is actually there.
                ws = self.spreadsheet.worksheet(title)
        if hasattr(ws, "col_count") and ws.col_count < len(headers):
            ws.add_cols(len(headers) - ws.col_count)  # older tab with fewer columns
        first_row = ws.get_all_values()[:1]
        if not first_row or first_row[0][: len(headers)] != headers:
            if first_row and any(cell.strip() for cell in first_row[0]):
                existing = [c for c in first_row[0] if c.strip()]
                if existing != headers[: len(existing)]:
                    raise InventoryError(
                        f"The '{title}' tab already has different column headers. "
                        "Use an empty tab or rename the existing one."
                    )
            ws.update(values=[headers], range_name=f"A1:{column_letter(len(headers))}1")
        return ws

    # ---- reading
    def items(self) -> list[dict]:
        values = self.inventory.get_all_values()
        return [
            _display_item({h: (row[i] if i < len(row) else "") for i, h in enumerate(HEADERS)})
            for row in values[1:]
            if any(cell.strip() for cell in row)
        ]

    def get(self, item_id: str, *, raw: bool = False) -> tuple[int, dict]:
        """Return (sheet row number, item) for an Item ID."""
        values = self.inventory.get_all_values()
        for row_number, row in enumerate(values[1:], start=2):
            if row and row[0].strip().upper() == item_id.strip().upper():
                record = {h: (row[i] if i < len(row) else "") for i, h in enumerate(HEADERS)}
                return row_number, record if raw else _display_item(record)
        raise InventoryError(f"No item with ID {item_id}.")

    # ---- storage locations
    def _saved_places(self) -> list[list[str]]:
        rows = self.places.get_all_values()[1:]
        return [(r + [""] * len(LOCATION_HEADERS))[: len(LOCATION_HEADERS)] for r in rows if r and r[0].strip()]

    @staticmethod
    def _coord(value) -> float | None:
        try:
            number = to_number(value)
        except InventoryError:
            return None
        return None if number is None else max(0.0, min(100.0, number))

    def location_details(self) -> list[dict]:
        """Every location with its map position and note: presets first, then ones staff added."""
        saved = {}
        for name, by, on, x, y, note in self._saved_places():
            saved.setdefault(_location_key(name), {
                "name": corrected_location(name).strip(), "added_by": by, "x": self._coord(x), "y": self._coord(y),
                "note": note, "saved": True,
            })
        result, seen = [], set()
        for name, x, y in PRESET_PLACES:
            row = saved.get(name.lower())
            manuals = _PRESET_MANUALS_LOWER.get(name.lower(), [])
            if row:
                result.append({**row, "name": name, "preset": True, "manuals": manuals})
            else:
                result.append({"name": name, "added_by": "", "x": x, "y": y, "note": PRESET_NOTES.get(name, ""),
                               "saved": False, "preset": True, "manuals": manuals})
            seen.add(name.lower())
        for key, row in saved.items():
            if key not in seen and key not in _RENAMED_LOWER:  # old names are moved by migrate_renamed_places()
                if key in RETIRED_PLACES:
                    row = {**row, "x": None, "y": None,
                           "note": "Removed from the current floor plan. Verify/reassign any supplies previously stored here.",
                           "retired": True}
                result.append({**row, "preset": False, "manuals": _PRESET_MANUALS_LOWER.get(key, [])})
                seen.add(key)
        return result

    def renamed_places_in_use(self, items: list[dict] | None = None) -> dict:
        """Counts of items and Locations-tab rows still saved under a renamed place's old name."""
        items = self.items() if items is None else items
        n_items = sum(1 for i in items if str(i.get("Location", "")).strip().lower() in _RENAMED_LOWER)
        n_rows = sum(1 for r in self._saved_places() if r[0].strip().lower() in _RENAMED_LOWER)
        return {"items": n_items, "places": n_rows}

    def migrate_renamed_places(self, user: str) -> dict:
        """Move items and saved notes from renamed places to their new names (each change is logged).

        Saved map positions under an old name are dropped, so the pin uses the new floor plan position.
        """
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        who = user.strip().upper()
        moved_items = 0
        for item in self.items():
            new = _RENAMED_LOWER.get(str(item.get("Location", "")).strip().lower())
            if new:
                self.update_item(item["Item ID"], {"Location": new}, who, reason="place renamed")
                moved_items += 1
        values = self.places.get_all_values()
        rows = {}  # lower-case name -> [row number, note] for rows that keep their name
        for row_number, row in enumerate(values[1:], start=2):
            row = (row + [""] * len(LOCATION_HEADERS))[: len(LOCATION_HEADERS)]
            if row[0].strip() and row[0].strip().lower() not in _RENAMED_LOWER:
                rows.setdefault(row[0].strip().lower(), [row_number, row[5].strip()])
        moved_places = 0
        for row_number, row in enumerate(values[1:], start=2):
            row = (row + [""] * len(LOCATION_HEADERS))[: len(LOCATION_HEADERS)]
            old = row[0].strip()
            new = _RENAMED_LOWER.get(old.lower())
            if not new:
                continue
            note = row[5].strip()
            kept = rows.get(new.lower())
            if kept:  # the new name already has a row: merge the note into it and blank this one
                if note and note not in kept[1]:
                    kept[1] = f"{kept[1]}; {note}" if kept[1] else note
                    self.places.update(values=[[kept[1]]], range_name=f"F{kept[0]}", value_input_option="USER_ENTERED")
                self.places.update(values=[[""] * len(LOCATION_HEADERS)],
                                   range_name=f"A{row_number}:{column_letter(len(LOCATION_HEADERS))}{row_number}",
                                   value_input_option="USER_ENTERED")
            else:  # rename the row in place; the pin goes to the new name's floor plan position
                x, y = _PRESET_XY.get(new.lower(), (None, None))
                self.places.update(values=[[new]], range_name=f"A{row_number}", value_input_option="USER_ENTERED")
                self.places.update(values=[["" if x is None else x, "" if y is None else y]],
                                   range_name=f"D{row_number}:E{row_number}", value_input_option="USER_ENTERED")
                rows[new.lower()] = [row_number, note]
            self._log(who, "-", old, "Location renamed", old, new)
            moved_places += 1
        return {"items": moved_items, "places": moved_places}

    def saved_pin_positions(self) -> list[str]:
        """Preset places whose saved pin position (Locations tab) differs from the floor plan default."""
        presets = {name.lower(): (name, x, y) for name, x, y in PRESET_PLACES}
        return [presets[_location_key(r[0])][0] for r in self._saved_places()
                if _location_key(r[0]) in presets
                and (self._coord(r[3]), self._coord(r[4])) != presets[_location_key(r[0])][1:]]

    def reset_preset_pins(self, user: str) -> int:
        """Put every preset place's pin back on its floor plan position (also re-shows hidden ones).

        Notes are kept. Returns how many pins were changed.
        """
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        who = user.strip().upper()
        presets = {name.lower(): (name, x, y) for name, x, y in PRESET_PLACES}
        count = 0
        for row_number, row in enumerate(self.places.get_all_values()[1:], start=2):
            row = (row + [""] * len(LOCATION_HEADERS))[: len(LOCATION_HEADERS)]
            key = _location_key(row[0])
            if key not in presets:
                continue
            name, x, y = presets[key]
            want = ["" if x is None else x, "" if y is None else y]
            if (self._coord(row[3]), self._coord(row[4])) == (x, y):
                continue
            self.places.update(values=[want], range_name=f"D{row_number}:E{row_number}",
                               value_input_option="USER_ENTERED")
            where = "not on map" if x is None else f"{x}, {y}"
            old = "not on map" if not (row[3].strip() or row[4].strip()) else f"{row[3]}, {row[4]}"
            self._log(who, "-", name, "Map position", old, f"{where} (floor plan default)")
            count += 1
        return count

    def locations(self) -> list[str]:
        """Location names: presets first, then the ones staff added."""
        return [d["name"] for d in self.location_details()]

    def add_location(self, name: str, user: str, x: float | None = None, y: float | None = None,
                     note: str = "") -> str:
        """Save a new location to the Locations tab and the change log; returns the cleaned name."""
        name = corrected_location(" ".join(str(name).split()))
        if not name:
            raise InventoryError("Enter a location name.")
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        known = {n.lower(): n for n in self.locations()}
        if name.lower() in known:
            return known[name.lower()]
        self.places.append_row([name, user.strip().upper(), now_text(), clean_number(x) if x is not None else "",
                                clean_number(y) if y is not None else "", note.strip()],
                               value_input_option="USER_ENTERED")
        self._log(user.strip().upper(), "-", "(location list)", "New location", "", name)
        return name

    def update_pin_position(self, name: str, user: str, x: float | None, y: float | None) -> bool:
        """Move one pin and log it atomically on Google Sheets; leave notes and supplies alone."""
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        if (x is None) != (y is None):
            raise InventoryError("Both map coordinates must be provided, or both hidden.")
        if x is not None:
            try:
                x, y = float(x), float(y)
            except (TypeError, ValueError) as exc:
                raise InventoryError("Invalid map coordinates.") from exc
            if not all(math.isfinite(v) and 0 <= v <= 100 for v in (x, y)):
                raise InventoryError("Map coordinates must be between 0 and 100.")
            x, y = round(x, 1), round(y, 1)
        key = _location_key(name)
        presets = {n.lower(): (n, px, py) for n, px, py in PRESET_PLACES}
        saved = next(((i, (r + [""] * len(LOCATION_HEADERS))[:len(LOCATION_HEADERS)])
                      for i, r in enumerate(self.places.get_all_values()[1:], start=2)
                      if r and _location_key(r[0]) == key), None)
        if saved:
            row_number, row = saved
            actual_name, old_x, old_y = corrected_location(row[0]).strip(), self._coord(row[3]), self._coord(row[4])
        elif key in presets:
            row_number = None
            actual_name, old_x, old_y = presets[key]
        else:
            raise InventoryError("Location not found. Add it before positioning its pin.")
        if (old_x, old_y) == (x, y):
            return False
        who, stamp = user.strip().upper(), now_text()
        coords = ["" if v is None else v for v in (x, y)]
        where = lambda a, b: "not on map" if a is None or b is None else f"{a}, {b}"
        log_row = [stamp, who, "-", actual_name, "Map position", where(old_x, old_y), where(x, y)]
        new_row = [actual_name, who, stamp, *coords, PRESET_NOTES.get(actual_name, "")]
        if hasattr(self.spreadsheet, "batch_update") and hasattr(self.places, "id") and hasattr(self.log, "id"):
            # Google Sheets spreadsheets.batchUpdate applies all requests atomically.
            # An existing location updates only D:E, never its note or other cells.
            def cells(values):
                return {"values": [{"userEnteredValue": {"numberValue": v}} if isinstance(v, (int, float))
                                   else {"userEnteredValue": {"stringValue": str(v)}} for v in values]}
            def append(ws, values):
                return {"appendCells": {"sheetId": ws.id, "rows": [cells(values)], "fields": "userEnteredValue"}}
            if row_number is not None:
                change = {"updateCells": {"start": {"sheetId": self.places.id, "rowIndex": row_number - 1,
                                                        "columnIndex": 3},
                                          "rows": [cells(coords)], "fields": "userEnteredValue"}}
            else:
                change = append(self.places, new_row)
            self.spreadsheet.batch_update({"requests": [change, append(self.log, log_row)]})
        else:  # in-memory demo/testing backend
            if row_number is not None:
                self.places.update(values=[coords], range_name=f"D{row_number}:E{row_number}")
            else:
                self.places.append_row(new_row)
            self.log.append_row(log_row)
        return True

    def update_location(self, name: str, user: str, x: float | None, y: float | None, note: str) -> None:
        """Save a location's map position (None, None = not on the map) and note."""
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        who = user.strip().upper()
        current = next((d for d in self.location_details() if d["name"].lower() == name.lower()), None)
        if current is None:
            raise InventoryError(f"No location called {name}.")
        x = None if x is None else round(max(0.0, min(100.0, float(x))), 1)
        y = None if y is None else round(max(0.0, min(100.0, float(y))), 1)
        note = str(note or "").strip()
        values = ["" if x is None else x, "" if y is None else y, note]
        row_number = next((i for i, r in enumerate(self.places.get_all_values()[1:], start=2)
                           if r and _location_key(r[0]) == _location_key(name)), None)
        if row_number:
            self.places.update(values=[values], range_name=f"D{row_number}:F{row_number}",
                               value_input_option="USER_ENTERED")
        else:
            self.places.append_row([current["name"], who, now_text(), *values], value_input_option="USER_ENTERED")
        where = lambda a, b: "not on map" if a is None else f"{a}, {b}"  # noqa: E731
        if (current["x"], current["y"]) != (x, y):
            self._log(who, "-", current["name"], "Map position", where(current["x"], current["y"]), where(x, y))
        if (current["note"] or "").strip() != note:
            self._log(who, "-", current["name"], "Location note", current["note"], note)

    # ---- freezer / cold storage sample capacity
    def _saved_capacity(self) -> list[list[str]]:
        rows = self.capacity.get_all_values()[1:]
        return [(r + [""] * len(CAPACITY_HEADERS))[: len(CAPACITY_HEADERS)] for r in rows if r and r[0].strip()]

    def capacity_details(self) -> list[dict]:
        """Cold storage spots with a sample capacity: preset capacity first, then any saved on-hand
        count or capacity override. A spot with no capacity set (chemicals, supplies) is left out.
        """
        saved = {}
        for name, cap, on_hand, when, by in self._saved_capacity():
            # a row saved under an old freezer name (before a rename) still counts for its new name
            current_name = corrected_location(_RENAMED_LOWER.get(name.strip().lower(), name.strip()))
            saved[current_name.lower()] = {
                "name": current_name, "capacity": to_number(cap), "on_hand": to_number(on_hand),
                "last_updated": when, "updated_by": by,
            }
        result, seen = [], set()
        for name, cap in PRESET_CAPACITY.items():
            row = saved.get(name.lower())
            if row:
                result.append({**row, "name": name, "capacity": cap if row["capacity"] is None else row["capacity"]})
            else:
                result.append({"name": name, "capacity": cap, "on_hand": None, "last_updated": "", "updated_by": ""})
            seen.add(name.lower())
        for key, row in saved.items():
            if key not in seen:
                result.append(row)
                seen.add(key)
        return result

    def update_capacity(self, name: str, user: str, on_hand: float | None, capacity: float | None = None) -> dict:
        """Save a cold storage spot's current sample count (and optionally override its capacity)."""
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        who = user.strip().upper()
        current = next((d for d in self.capacity_details() if d["name"].lower() == name.lower()), None)
        cap = capacity if capacity is not None else (current["capacity"] if current else
                                                      _PRESET_CAPACITY_LOWER.get(name.lower()))
        if cap is None:
            raise InventoryError(f"No capacity set for {name}; give a capacity first.")
        cap = clean_number(cap)
        on_hand = None if on_hand is None else max(0.0, float(on_hand))
        values = [cap, "" if on_hand is None else clean_number(on_hand), now_text(), who]
        rows = self.capacity.get_all_values()[1:]
        # match either the current name, or an old name that now renames to it (so a count saved
        # before a freezer rename is updated in place instead of leaving a stale, orphaned row)
        row_number = next((i for i, r in enumerate(rows, start=2) if r and (
            _location_key(r[0]) == _location_key(name)
            or (_RENAMED_LOWER.get(r[0].strip().lower()) or "").lower() == name.lower())), None)
        if row_number:
            self.capacity.update(values=[[name, *values]], range_name=f"A{row_number}:E{row_number}",
                                 value_input_option="USER_ENTERED")
        else:
            self.capacity.append_row([name, *values], value_input_option="USER_ENTERED")
        old_on_hand = current["on_hand"] if current else None
        old_cap = current["capacity"] if current else _PRESET_CAPACITY_LOWER.get(name.lower())
        if old_on_hand != on_hand:
            self._log(who, "-", name, "Samples on hand", "" if old_on_hand is None else old_on_hand,
                      "" if on_hand is None else on_hand)
        if old_cap != cap:
            self._log(who, "-", name, "Sample capacity", "" if old_cap is None else old_cap, cap)
        return {"name": name, "capacity": cap, "on_hand": on_hand}

    # ---- equipment repair / calibration
    def _saved_equipment(self) -> list[list[str]]:
        rows = self.equipment.get_all_values()[1:]
        return [(r + [""] * len(EQUIPMENT_HEADERS))[: len(EQUIPMENT_HEADERS)] for r in rows if r and r[0].strip()]

    def equipment_details(self) -> list[dict]:
        """Every tracked instrument with its repair/calibration dates and due status.

        Preset instruments first (place name attached so the Map page can badge the right card),
        then any staff added that are not in the preset list.
        """
        saved = {}
        for name, repair_date, repair_notes, cal_date, cal_due, when, by in self._saved_equipment():
            current_name = corrected_location(_RENAMED_LOWER.get(name.strip().lower(), name.strip()))
            saved[current_name.lower()] = {
                "name": current_name, "last_repair": repair_date, "repair_notes": repair_notes,
                "last_calibration": cal_date, "next_due": cal_due, "last_updated": when, "updated_by": by,
            }
        result, seen = [], set()
        for name, place in PRESET_EQUIPMENT:
            row = saved.get(name.lower())
            base = {"name": name, "place": place, "last_repair": "", "repair_notes": "",
                    "last_calibration": "", "next_due": "", "last_updated": "", "updated_by": ""}
            result.append({**base, **row, "place": place} if row else base)
            seen.add(name.lower())
        for key, row in saved.items():
            if key not in seen:
                result.append({**row, "place": _PRESET_EQUIPMENT_PLACE.get(key)})
                seen.add(key)
        for d in result:
            d["status"] = calibration_status(d.get("next_due"))
        return result

    def update_equipment(self, name: str, user: str, last_repair: str | None = None, repair_notes: str = "",
                         last_calibration: str | None = None, next_due: str | None = None) -> dict:
        """Save an instrument's latest repair date/notes and calibration date/next-due date."""
        if not user.strip():
            raise InventoryError("Enter your initials first.")
        who = user.strip().upper()
        current = next((d for d in self.equipment_details() if d["name"].lower() == name.lower()), None)
        last_repair = (last_repair or "").strip()
        repair_notes = (repair_notes or "").strip()
        last_calibration = (last_calibration or "").strip()
        next_due = (next_due or "").strip()
        values = [last_repair, repair_notes, last_calibration, next_due, now_text(), who]
        rows = self.equipment.get_all_values()[1:]
        row_number = next((i for i, r in enumerate(rows, start=2) if r and (
            _location_key(r[0]) == _location_key(name)
            or (_RENAMED_LOWER.get(r[0].strip().lower()) or "").lower() == name.lower())), None)
        if row_number:
            self.equipment.update(values=[[name, *values]], range_name=f"A{row_number}:G{row_number}",
                                  value_input_option="USER_ENTERED")
        else:
            self.equipment.append_row([name, *values], value_input_option="USER_ENTERED")
        fields = [("Last repair date", "last_repair", last_repair), ("Repair notes", "repair_notes", repair_notes),
                  ("Last calibration date", "last_calibration", last_calibration),
                  ("Next calibration due", "next_due", next_due)]
        for label, key, new_val in fields:
            old_val = (current or {}).get(key) or ""
            if old_val != new_val:
                self._log(who, "-", name, label, old_val, new_val)
        return {"name": name, "last_repair": last_repair, "repair_notes": repair_notes,
                "last_calibration": last_calibration, "next_due": next_due}

    def changes(self, limit: int = 200) -> list[dict]:
        values = self.log.get_all_values()
        rows = [dict(zip(LOG_HEADERS, r)) for r in values[1:] if any(c.strip() for c in r)]
        return rows[-limit:][::-1]

    # ---- writing
    def _next_id(self) -> str:
        numbers = []
        for item in self.items():
            tail = item["Item ID"].rsplit("-", 1)[-1]
            if tail.isdigit():
                numbers.append(int(tail))
        return f"INV-{(max(numbers) + 1) if numbers else 1:04d}"

    def _log(self, user: str, item_id: str, item: str, field: str, old, new) -> None:
        self.log.append_row(
            [now_text(), user, item_id, item, field, str(old), str(new)],
            value_input_option="USER_ENTERED",
        )

    def add_item(self, data: dict, user: str) -> str:
        name = str(data.get("Item", "")).strip()
        if not name:
            raise InventoryError("Item name is required.")
        if not user.strip():
            raise InventoryError("Enter your initials so the change is logged.")
        if any(i["Item"].strip().lower() == name.lower() for i in self.items()):
            raise InventoryError(f"'{name}' is already in the inventory. Update it instead.")
        record = {h: "" for h in HEADERS}
        for field, value in data.items():
            if field not in HEADERS or field == "Item ID":
                continue
            record[field] = clean_number(value) if field in NUMERIC_FIELDS else str(value).strip()
        record["Location"] = corrected_location(record["Location"])
        record["Item"] = name
        if record["Status"] and record["Status"] not in STATUS_OPTIONS:
            raise InventoryError(f"Status must be one of: {', '.join(STATUS_OPTIONS)}.")
        record["Status"] = auto_status(to_number(record["On hand"]), to_number(record["Reorder at"]),
                                       record["Status"], to_number(record["Target"]))
        record["Item ID"] = self._next_id()
        record["Last checked"] = now_text()
        record["Checked by"] = user.strip()
        self.inventory.append_row([record[h] for h in HEADERS], value_input_option="USER_ENTERED")
        self._log(user, record["Item ID"], name, "(new item)", "", f"On hand {record['On hand'] or 0}")
        return record["Item ID"]

    def update_item(self, item_id: str, changes: dict, user: str, reason: str = "") -> dict:
        """Write changed fields; `reason` (e.g. "received +10") is added to the On hand log entry."""
        if not user.strip():
            raise InventoryError("Enter your initials so the change is logged.")
        row_number, item = self.get(item_id, raw=True)
        updated = dict(item)
        changed_fields = []
        for field, value in changes.items():
            if field not in EDITABLE_FIELDS:
                raise InventoryError(f"'{field}' cannot be edited.")
            new = clean_number(value) if field in NUMERIC_FIELDS else str(value).strip()
            if field == "Location":
                new = corrected_location(new)
            if field == "Item" and not new:
                raise InventoryError("Item name cannot be blank.")
            if field == "Status" and new and new not in STATUS_OPTIONS:
                raise InventoryError(f"Status must be one of: {', '.join(STATUS_OPTIONS)}.")
            if str(new) != str(item[field]):
                updated[field] = new
                changed_fields.append(field)
        if "Status" not in changes or "On hand" in changes:
            status = auto_status(to_number(updated["On hand"]), to_number(updated["Reorder at"]),
                                 str(updated["Status"]), to_number(updated["Target"]))
            if status != updated["Status"]:
                updated["Status"] = status
                changed_fields.append("Status")
        updated["Last checked"] = now_text()
        updated["Checked by"] = user.strip()
        last_col = column_letter(len(HEADERS))
        self.inventory.update(
            values=[[updated[h] for h in HEADERS]],
            range_name=f"A{row_number}:{last_col}{row_number}",
            value_input_option="USER_ENTERED",
        )
        for field in dict.fromkeys(changed_fields):
            label = f"{field} ({reason})" if reason and field == "On hand" else field
            self._log(user, item["Item ID"], updated["Item"], label, item[field], updated[field])
        if not changed_fields:
            self._log(user, item["Item ID"], updated["Item"], "(checked)", "", "no change")
        return _display_item(updated)

    def adjust_on_hand(self, item_id: str, received: float, used: float, user: str) -> dict:
        """Add what arrived and subtract what was used, reading the latest count from the sheet first."""
        received, used = to_number(received) or 0, to_number(used) or 0
        if received < 0 or used < 0:
            raise InventoryError("Received and used must be zero or more.")
        if not received and not used:
            raise InventoryError("Enter an amount received or used.")
        _, item = self.get(item_id)
        current = to_number(item["On hand"]) or 0
        new_total = current + received - used
        if new_total < 0:
            raise InventoryError(f"Only {current:g} {item['Unit'] or 'units'} on hand; cannot use {used:g}.")
        parts = ([f"received +{received:g}"] if received else []) + ([f"used -{used:g}"] if used else [])
        return self.update_item(item_id, {"On hand": new_total}, user, reason=", ".join(parts))

    def seed_starter_items(self, user: str, goal_samples: int = 4000) -> int:
        """Add the COE lab starter list (skips names already present)."""
        existing = {i["Item"].strip().lower() for i in self.items()}
        added = 0
        for name, category, cat_no, unit, per_sample, per_run, target in STARTER_ITEMS:
            if name.lower() in existing:
                continue
            probe = {"Per sample": per_sample, "Per run": per_run, "Target": target}
            needed = needed_for_goal(probe, goal_samples)
            self.add_item({
                "Item": name, "Category": category, "Cat. No.": cat_no, "Unit": unit,
                "Per sample": "" if per_sample is None else round(per_sample, 6),
                "Per run": "" if per_run is None else per_run,
                "Target": "" if needed is None else needed,
                "On hand": "",  # blank = not counted yet
                "Reorder at": "" if needed is None else math.ceil(needed * 0.25),
            }, user)
            added += 1
        return added


# --------------------------------------------------------------------------- connections

def connect_service_account(sheet_url_or_key: str, *, info: dict | None = None,
                            filename: str | None = None) -> InventorySheet:
    """Open the spreadsheet with a Google service account (dict from secrets, or a JSON key file)."""
    import gspread

    client = gspread.service_account_from_dict(info) if info else gspread.service_account(filename=filename)
    if sheet_url_or_key.startswith("http"):
        spreadsheet = client.open_by_url(sheet_url_or_key)
    else:
        spreadsheet = client.open_by_key(sheet_url_or_key)
    return InventorySheet(spreadsheet)


class MemoryWorksheet:
    """Minimal in-memory stand-in for a gspread Worksheet (demo mode and tests)."""

    def __init__(self, title: str):
        self.title = title
        self.rows: list[list[str]] = []

    def get_all_values(self) -> list[list[str]]:
        return [list(r) for r in self.rows]

    def append_row(self, values, value_input_option=None):
        self.rows.append(["" if v is None else str(v) for v in values])

    def update(self, values, range_name, value_input_option=None):
        start = range_name.split(":")[0]
        row_number = int("".join(ch for ch in start if ch.isdigit()))
        col = 0
        for ch in "".join(ch for ch in start if ch.isalpha()).upper():
            col = col * 26 + (ord(ch) - 64)
        while len(self.rows) < row_number:
            self.rows.append([])
        row = self.rows[row_number - 1]
        new = ["" if v is None else str(v) for v in values[0]]
        row.extend([""] * max(0, col - 1 + len(new) - len(row)))
        row[col - 1: col - 1 + len(new)] = new


class MemorySpreadsheet:
    def __init__(self):
        self.tabs: dict[str, MemoryWorksheet] = {}

    def worksheet(self, title: str) -> MemoryWorksheet:
        if title not in self.tabs:
            raise KeyError(title)
        return self.tabs[title]

    def add_worksheet(self, title: str, rows: int, cols: int) -> MemoryWorksheet:
        self.tabs[title] = MemoryWorksheet(title)
        return self.tabs[title]


# --------------------------------------------------------------------------- command line

def _cli_sheet() -> InventorySheet:
    key_file = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE")
    sheet = os.environ.get("INVENTORY_SHEET_URL")
    if not key_file or not sheet:
        sys.exit("Set GOOGLE_SERVICE_ACCOUNT_FILE and INVENTORY_SHEET_URL first (see README.md).")
    return connect_service_account(sheet, filename=key_file)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Lab inventory tracker (Google Sheets).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create the tabs and headers.")
    p_init.add_argument("--seed", action="store_true", help="Add the COE lab starter item list.")
    p_init.add_argument("--user", default="setup")

    sub.add_parser("list", help="Show all items.")

    p_add = sub.add_parser("add", help="Add a new item.")
    p_add.add_argument("--item", required=True)
    for flag in ("category", "cat-no", "unit", "location", "notes", "status"):
        p_add.add_argument(f"--{flag}", default="")
    for flag in ("per-sample", "per-run", "target", "on-hand", "reorder-at"):
        p_add.add_argument(f"--{flag}", default="")
    p_add.add_argument("--user", required=True)

    p_upd = sub.add_parser("update", help="Update fields of an item.")
    p_upd.add_argument("item_id")
    p_upd.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE")
    p_upd.add_argument("--user", required=True)

    p_cov = sub.add_parser("coverage", help="Restock report for a sample goal.")
    p_cov.add_argument("--goal", type=int, default=4000)

    args = parser.parse_args(argv)
    sheet = _cli_sheet()

    if args.command == "init":
        if args.seed:
            print(f"Added {sheet.seed_starter_items(args.user)} starter items.")
        print("Inventory and Change log tabs are ready.")
    elif args.command == "list":
        for item in sheet.items():
            print(f"{item['Item ID']:9} {item['On hand']:>8} {item['Unit']:10} {item['Status']:12} {item['Item']}")
    elif args.command == "add":
        data = {
            "Item": args.item, "Category": args.category, "Cat. No.": args.cat_no,
            "Unit": args.unit, "Location": args.location, "Notes": args.notes, "Status": args.status,
            "Per sample": args.per_sample, "Per run": args.per_run, "Target": args.target,
            "On hand": args.on_hand, "Reorder at": args.reorder_at,
        }
        print(f"Added {sheet.add_item(data, args.user)}.")
    elif args.command == "update":
        changes = {}
        for pair in args.set:
            if "=" not in pair:
                sys.exit(f"Use FIELD=VALUE, got {pair!r}.")
            field, value = pair.split("=", 1)
            changes[field.strip()] = value
        updated = sheet.update_item(args.item_id, changes, args.user)
        print(f"Updated {updated['Item ID']}: on hand {updated['On hand']}, status {updated['Status']}.")
    elif args.command == "coverage":
        rows, summary = restock_report(sheet.items(), args.goal)
        print(f"Stock covers {summary['covered']:,} of {summary['goal']:,} samples "
              f"({summary['runs']} runs). Limiting item: {summary['limiting_item']}.")
        for r in rows:
            print(f"{r.fraction:6.0%}  {r.on_hand:>8g} / {r.needed:<8g} {r.unit:10} short {r.shortfall:<8g} {r.item}")


if __name__ == "__main__":
    try:
        main()
    except InventoryError as exc:
        sys.exit(f"Error: {exc}")
