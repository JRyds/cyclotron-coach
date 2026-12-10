"""Stored ride fields shown on the activity page and sent to the coach (v1 activity_store.py reading side):
recording devices and sensors by name, gear and position changes, Garmin's time in zone per session, and the
names of timeline sections. Garmin's own measurements, never its estimates."""

from collections import Counter

from cyclotron.fit import api as fit

SESSION_MESG = 18  # Garmin's mesg_num for session (time_in_zone.reference_mesg)
GEAR_EVENTS = ("front_gear_change", "rear_gear_change")
# Garmin's own names for the products the athletes record with (v1 docs/ref/garmin-device-names.md), keyed by the
# FIT profile's garmin_product value. Others are the profile's name with its words capitalised.
GARMIN_PRODUCT_NAMES = {
    "edge_1050": "Edge 1050",
    "epix_gen2_pro_47": "epix Pro (Gen 2) 47 mm",
    "epix_gen2_pro_51": "epix Pro (Gen 2) 51 mm",
    "hrm_pro_plus": "HRM-Pro Plus",
    "hrm_fit": "HRM-Fit",
    "hrm_dual": "HRM-Dual",
    "rally_200": "Rally 200",
}
MAKER_NAMES = {"sram": "SRAM", "shimano": "Shimano", "favero": "Favero", "wahoo_fitness": "Wahoo"}
KIND_NAMES = {
    "climb": "Climb",
    "rise": "Short rise",
    "descent": "Descent",
    "drop": "Short drop",
    "flat": "Flat",
    "stop": "Stop",
    "lap": "Lap",
    "step": "Step",
    "steady": "Steady block",
    "unsteady": "Between steady blocks",
    "whole": "Whole activity",
}
LEVEL_NAMES = {"z2": "Power Z2", "tempo": "tempo", "sweet_spot": "sweet spot", "threshold": "threshold"}  # Part B 17


def _maker(maker: str | None) -> str:
    return MAKER_NAMES.get(maker or "", (maker or "unknown maker").replace("_", " ").title())


def device_entry(d: dict) -> dict | None:
    """A recording device or paired sensor, by name and role. Built-in parts (GPS chip, barometer) are left out."""
    role = fit.type_name("antplus_device_type", d.get("antplus_device_type")) or fit.type_name(
        "ble_device_type", d.get("ble_device_type"))  # fmt: skip
    if d.get("device_index") == 0:
        role = "recording device"
    if not role:
        return None
    maker = fit.type_name("manufacturer", d.get("manufacturer"))
    product = (fit.type_name("garmin_product", d.get("garmin_product") if "garmin_product" in d else
                             d.get("product") if maker == "garmin" else None)
               or fit.type_name("favero_product", d.get("favero_product")))  # fmt: skip
    if product in GARMIN_PRODUCT_NAMES:
        name = GARMIN_PRODUCT_NAMES[product]
    elif product:
        name = " ".join(w if w[:1].isdigit() else w.capitalize() for w in product.split("_"))
        if maker and maker != "garmin":
            name = f"{_maker(maker)} {name}"
    elif d.get("product") is not None:
        name = f"{_maker(maker)} model {d['product']}"
    else:
        name = _maker(maker) if maker else "Unknown"
    return {"name": name, "role": role.replace("_", " ")}


def devices(device_info: list[dict]) -> list[dict]:
    seen, out = set(), []
    for d in device_info:
        entry = device_entry(d)
        if entry and (entry["name"], entry["role"]) not in seen:
            seen.add((entry["name"], entry["role"]))
            out.append(entry)
    return out


def event_counts(events: list[dict]) -> dict:
    """Gear changes and riding position changes in a session."""
    names = Counter(fit.type_name("event", e.get("event")) for e in events)
    return {"gears": sum(names[n] for n in GEAR_EVENTS), "positions": names["rider_position_change"]}


def garmin_zone_times(time_in_zone: list[dict]) -> dict:
    """Garmin's time in zones and zone bounds for the session, from its time_in_zone message (v1)."""
    found = next((z for z in time_in_zone if z.get("reference_mesg") == SESSION_MESG), None)
    if not found:
        return {}
    return {k: v for k, v in found.items() if k.startswith(("time_in_", "hr_zone_", "power_zone_")) and v}
