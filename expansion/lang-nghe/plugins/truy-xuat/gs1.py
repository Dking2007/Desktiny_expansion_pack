# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""GS1 numbers and the EPCIS 2.0 document of a lot.

A GTIN is only ever one the organisation was issued: the plugin checks it and never makes one up. Without it a lot is
named by its page's address, which EPCIS allows (any URI) and a scanner opens just the same.
"""

from __future__ import annotations

import re
import uuid
from urllib.parse import quote

# Kind of stage -> GS1 Core Business Vocabulary step and disposition.
STEPS = {"nguyen_lieu": ("receiving", "in_progress"), "san_xuat": ("transforming", "in_progress"),
         "kiem_tra": ("inspecting", "conformant"), "dong_goi": ("packing", "in_progress"),
         "giao_hang": ("shipping", "in_transit")}  # fmt: skip
# Sensor metric -> measurement type and UN/CEFACT unit.
MEASURES = {"nhiet_do": ("Temperature", "CEL"), "do_am": ("RelativeHumidity", "P1")}


def check_digit(body: str) -> str:
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return str(-total % 10)


def valid(number: str, lengths=(8, 12, 13, 14)) -> bool:
    return bool(re.fullmatch(r"[0-9]+", number)) and len(number) in lengths and check_digit(number[:-1]) == number[-1]


def lot_path(gtin: str, lot: str) -> str:
    """The lot's GS1 Digital Link path, or its page when the product has no GTIN."""
    return f"/01/{gtin.zfill(14)}/10/{lot}" if gtin else f"/cong/lo.html?ma={lot}"


def place(code: str, base: str) -> str:
    return f"https://id.gs1.org/414/{code}" if valid(code, (13,)) else f"{base}/dia-diem/{quote(code, safe='')}"


def epcis(lot: str, product: dict, entries: list[dict], base: str, created: str) -> dict:
    name = f"https://id.gs1.org/01/{product['gtin'].zfill(14)}/10/{lot}" if product["gtin"] else base + lot_path("", lot)
    events = []
    for number, entry in enumerate(entries):
        step, state = STEPS[entry["kind"]]
        event = {
            "type": "ObjectEvent",
            "eventID": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, name + '#' + entry['hash'])}",
            "eventTime": entry["at"], "recordTime": entry["created_at"], "eventTimeZoneOffset": entry["at"][-6:],
            "action": "OBSERVE" if number else "ADD", "bizStep": step, "disposition": state,
            "quantityList": [{"epcClass": name}],
            "readPoint": {"id": place(entry["place_code"], base)},
            "desktiny:stage": entry["stage"], "desktiny:hash": entry["hash"],
        }  # fmt: skip
        sensor = entry["sensor"]
        if sensor and sensor["chi_so"] in MEASURES:
            kind, unit = MEASURES[sensor["chi_so"]]
            event["sensorElementList"] = [{
                "sensorMetadata": {"startTime": sensor["tu"], "endTime": sensor["den"], "deviceID": f"{base}/thiet-bi/{quote(sensor['thiet_bi'], safe='')}"},
                "sensorReport": [{"type": kind, "uom": unit, "minValue": sensor["thap"], "maxValue": sensor["cao"], "meanValue": sensor["trung_binh"]}],
            }]  # fmt: skip
        events.append(event)
    return {"@context": ["https://ref.gs1.org/standards/epcis/2.0.0/epcis-context.jsonld", {"desktiny": f"{base}/tu-vung/"}],
            "type": "EPCISDocument", "schemaVersion": "2.0", "creationDate": created, "epcisBody": {"eventList": events}}  # fmt: skip
