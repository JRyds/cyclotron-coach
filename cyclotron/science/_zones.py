"""Heart rate and power zones: the one place their edges are worked out (P2 design note 2.1, PRO-004, PRO-005).

Pure maths: no database or web code. Every caller (processing, activity pages, workouts, the execution score,
the athlete profile) uses these functions instead of its own edges.

The rule comes from Garmin's own files: the Edge writes each ride's zone boundaries in `time_in_zone` (FIT message
216), and Garmin's time in zone matches only when a reading equal to a boundary goes in the higher zone.

- Heart rate: Z1 to Z5 start at 55, 72, 82, 87 and 92% of CycloTron's max HR (Olympiatoppen / Seiler 2010
  5-zone % max HR scale), rounded half-up (190 × 55% = 104.5 → 105). A reading at a floor is in that zone; a reading
  above max HR is above max. Shown ranges end one below the next floor; Z5 ends at max HR.
- Power: Z2 to Z7 start at 55, 75, 90, 105, 120 and 150% of CycloTron's FTP, rounded half-up; Z1 starts at 1 W
  (0 W is coasting). Each zone ends one watt below the next start; Z7 has no top.

Readings may be whole (a second's heart rate) or averages (30-second power): a reading is in zone n when it is at
or above zone n's start and below zone n+1's start, so averages between two whole numbers still have one zone.
"""

HR_PERCENTS = (55, 72, 82, 87, 92)  # % of max HR: Z1 to Z5 floors (Olympiatoppen / Seiler 2010 5-zone model)
POWER_PERCENTS = (55, 75, 90, 105, 120, 150)  # % of FTP: Z2 to Z7 starts (Garmin's default model)
HR_ZONES = 5
HR_NAMES = ("Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max")  # heart rate zone names, Z1 to Z5
POWER_NAMES = ("Active Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max", "Anaerobic", "Neuromuscular")
POWER_ZONES = 7
BELOW_Z1, ABOVE_MAX = 0, 6  # heart rate positions outside Z1 to Z5
COASTING = 0  # power position for 0 W


def half_up(figure: int, pct: int) -> int:
    """figure × pct / 100 rounded half-up, in whole numbers so no float rounding gets in (Python's round() sends a
    half to the even neighbour: 136.5 to 136)."""
    if figure < 0 or pct < 0:
        raise ValueError("zone edges need a positive figure and percentage")
    return (figure * pct * 2 + 100) // 200


def pct_of(figure: int, pct: int) -> int:
    """A % target in watts or bpm, rounded the same way as the zone edges."""
    return half_up(figure, pct)


# ---------- heart rate ----------


def hr_floors(max_hr: int) -> list[int]:
    """[Z1, Z2, Z3, Z4, Z5 floor, max HR]."""
    return [half_up(max_hr, p) for p in HR_PERCENTS] + [max_hr]


def hr_zone(bpm: float, max_hr: int) -> int:
    """0 below Z1, 1 to 5 for Z1 to Z5, 6 above max HR."""
    floors = hr_floors(max_hr)
    if bpm > max_hr:
        return ABOVE_MAX
    return sum(1 for f in floors[:HR_ZONES] if bpm >= f)


def hr_range(zone: int, max_hr: int | None) -> tuple[int | None, int | None]:
    """Whole-bpm range of a position, both ends included: below Z1 has no low, above max no high."""
    if not max_hr:
        return None, None
    if not BELOW_Z1 <= zone <= ABOVE_MAX:
        raise ValueError(f"no heart rate zone position {zone}")
    f = hr_floors(max_hr)
    if zone == BELOW_Z1:
        return None, f[0] - 1
    if zone == ABOVE_MAX:
        return max_hr + 1, None
    if zone == HR_ZONES:
        return f[4], max_hr
    return f[zone - 1], f[zone] - 1


def hr_zone_seconds(hr: list, max_hr: int | None) -> list[int] | None:
    """Seconds below Z1, in Z1 to Z5 and above max, from timer-time heart rate (seconds with no reading left out)."""
    if not max_hr:
        return None
    values = [h for h in hr if h]
    if not values:
        return None
    out = [0] * (ABOVE_MAX + 1)
    for h in values:
        out[hr_zone(h, max_hr)] += 1
    return out


# ---------- power ----------


def power_starts(ftp: int) -> list[int]:
    """Starts of Z2 to Z7 in watts."""
    return [half_up(ftp, p) for p in POWER_PERCENTS]


def power_zone(watts: float, ftp: int) -> int:
    """0 for coasting (0 W or less), 1 to 7 for Z1 to Z7. Z1 is anything above 0 W below Z2's start."""
    if watts <= 0:
        return COASTING
    return 1 + sum(1 for s in power_starts(ftp) if watts >= s)


def power_range(zone: int, ftp: int | None) -> tuple[int | None, int | None]:
    """Whole-watt range of a position, both ends included: coasting is 0-0, Z7 has no high."""
    if not ftp:
        return None, None
    if not COASTING <= zone <= POWER_ZONES:
        raise ValueError(f"no power zone position {zone}")
    if zone == COASTING:
        return 0, 0
    starts = [1, *power_starts(ftp)]
    return starts[zone - 1], (starts[zone] - 1 if zone < POWER_ZONES else None)


def power_zone_seconds(power: list, ftp: int | None) -> list[int] | None:
    """Seconds coasting and in Z1 to Z7, from timer-time power (seconds with no reading left out)."""
    if not ftp or not any(power):
        return None
    out = [0] * (POWER_ZONES + 1)
    for w in power:
        if w is not None:
            out[power_zone(w, ftp)] += 1
    return out
