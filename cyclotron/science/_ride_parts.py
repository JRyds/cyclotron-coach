"""A ride described by its parts, CycloTron's own way (agreed with JP 25 Nov).

Worked out from the ride's timer-time power and heart rate (app/timeline.py; None where there is no
data, never counted as zero), against the athlete's CycloTron
FTP and max HR for the ride's date (never Garmin's settings):

- time in zones: app/zones.py (Garmin's % of max HR and % of FTP models, edges as Garmin's files have them)
- efforts, each with its kind:
    tempo / sweet spot blocks: 3 minutes or more with 60-second power at 76-94% of FTP
    threshold / VO2 max / anaerobic: 60 seconds or more at 95% of FTP or above (30-second
      power), split by average: 95-105%, 106-120%, over 120%
    sprints: 5-second power at 200% of FTP or above, 30 seconds at most (JP 25 Nov)
- the rest of the ride (outside efforts, not coasting): Easy, Steady Z2, Tempo or Mixed
- a breakdown line built from the parts, e.g. "Steady Z2 2 h 05 with 5 × 4 min VO2 max", shown
  under More and given to the coach. Ride titles are simple (views.activity_title).
- a suggested tag, only from what the data can show (never tests, group, commute...), and only
  when the ride has structure: repeats of a similar length, or one long block. Unstructured
  rides get Easy or Endurance if that's what the rest of the ride was, otherwise nothing.
- aerobic / anaerobic split: time and work below FTP and at or above it, and W' used
  (Skiba's W' balance, from critical power and W' when the athlete has both tests)
- the manual lap closest to a test length, so a lapped test can be read from its lap (laps are Garmin's fit_lap)
"""

from statistics import median

from cyclotron.science import _cp as w_prime_balance
from cyclotron.science import _zones as zones
from cyclotron.science._timeline import MIN_COVERAGE

BLOCK_MIN_S = 180
EFFORT_MIN_S = 60
SPRINT_MIN_S = 5
SPRINT_MAX_S = 30
SPRINT_GAP_S = 5
SPRINT_PCT_FTP = 2.0
LONG_BLOCK_S = 600  # one effort this long counts as structure

# Effort kinds, easiest first. Each matches a training tag of the same name.
KINDS = ("tempo", "sweet_spot", "threshold", "vo2max", "anaerobic")
KIND_NAMES = {
    "tempo": "tempo",
    "sweet_spot": "sweet spot",
    "threshold": "threshold",
    "vo2max": "VO2 max",
    "anaerobic": "anaerobic",
    "sprint": "sprint",
}
# What the rest of the ride was (ride_parts.base), as stored (ride_bases lookup table).
BASE_KEYS = {"Easy": "easy", "Steady Z2": "steady_z2", "Tempo": "tempo", "Mixed": "mixed"}
BASE_NAMES = {key: name for name, key in BASE_KEYS.items()}

# Minimum total time of a kind before it decides the suggested tag.
SUGGEST_MIN_S = {"anaerobic": 60, "vo2max": 180, "threshold": 300, "sweet_spot": 600, "tempo": 600}


# ---------- efforts ----------


def _rolling(power: list, window: int) -> list[float]:
    """Forward rolling mean: value i is the mean of power[i:i+window] (shorter at the end), over the seconds
    with a value; 0 where too few have one (timeline.MIN_COVERAGE), so it never meets a threshold."""
    total, count = [0.0], [0]
    for v in power:
        total.append(total[-1] + (v or 0))
        count.append(count[-1] + (v is not None))
    n = len(power)
    out = []
    for i in range(n):
        end = min(i + window, n)
        have = count[end] - count[i]
        out.append((total[end] - total[i]) / have if have and have >= (end - i) * MIN_COVERAGE else 0.0)
    return out


def _runs(flags: list[bool]) -> list[list[int]]:
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append([start, i])
            start = None
    if start is not None:
        out.append([start, len(flags)])
    return out


def _merge(runs: list[list[int]], gap: int) -> list[list[int]]:
    merged: list[list[int]] = []
    for run in runs:
        if merged and run[0] - merged[-1][1] < gap:
            merged[-1][1] = run[1]
        else:
            merged.append(list(run))
    return merged


def _avg(values: list) -> float:
    found = [v for v in values if v is not None]
    return sum(found) / len(found) if found else 0.0


def _effort(power: list, hr: list, a: int, b: int, ftp: int, kind: str) -> dict:
    chunk = [w for w in power[a:b] if w is not None] or [0]
    beats = [h for h in hr[a:b] if h]
    avg = sum(chunk) / len(chunk)
    return {
        "kind": kind,
        "start_s": a,
        "duration_s": b - a,
        "avg_power": round(avg),
        "pct_ftp": round(avg / ftp * 100),
        "max_power": round(max(chunk)),
        "avg_hr": round(sum(beats) / len(beats)) if beats else None,
    }


def _hard_kind(pct: float) -> str:
    if pct > 120:
        return "anaerobic"
    if pct > 105:
        return "vo2max"
    return "threshold"


def efforts(power: list[float], hr: list, ftp: int) -> list[dict]:
    """Hard efforts, tempo/sweet-spot blocks and sprints, in time order."""
    if not ftp or len(power) < SPRINT_MIN_S:
        return []
    taken = [False] * len(power)
    out: list[dict] = []

    # Hard efforts: 30-second power at 95% of FTP or more, for a minute or more.
    smooth30 = _rolling(power, 30)
    for a, b in _merge(_runs([v >= 0.95 * ftp for v in smooth30]), 20):
        if b - a >= EFFORT_MIN_S:
            avg = _avg(power[a:b])
            out.append(_effort(power, hr, a, b, ftp, _hard_kind(avg / ftp * 100)))
            for i in range(a, b):
                taken[i] = True

    # Tempo and sweet spot blocks: 60-second power at 76-94% of FTP for 3 minutes or more.
    smooth60 = _rolling(power, 60)
    flags = [0.76 * ftp <= v < 0.95 * ftp and not taken[i] for i, v in enumerate(smooth60)]
    for a, b in _merge(_runs(flags), 30):
        b = min(b, next((i for i in range(a, b) if taken[i]), b))
        if b - a >= BLOCK_MIN_S:
            pct = _avg(power[a:b]) / ftp * 100
            if pct >= 76:
                out.append(_effort(power, hr, a, b, ftp, "sweet_spot" if pct >= 88 else "tempo"))
                for i in range(a, b):
                    taken[i] = True

    # Sprints: 5-second power at 200% of FTP or more. A run of qualifying 5-second windows
    # starting at a..b-1 covers a..b+4; anything longer than 30 seconds isn't a sprint.
    smooth5 = _rolling(power, 5)
    runs = [[a, min(b + SPRINT_MIN_S - 1, len(power))] for a, b in _runs([v >= SPRINT_PCT_FTP * ftp for v in smooth5])]
    for a, b in _merge(runs, SPRINT_GAP_S):
        if SPRINT_MIN_S <= b - a <= SPRINT_MAX_S and not any(taken[a:b]):
            out.append(_effort(power, hr, a, b, ftp, "sprint"))
    return sorted(out, key=lambda e: e["start_s"])


# ---------- the rest of the ride, title and tag ----------


def base(power: list[float], hr: list, ftp: int | None, max_hr: int | None, found: list[dict]) -> str | None:
    """What the ride was outside its efforts: easy, steady Z2, tempo or mixed."""
    inside = [False] * len(power)
    for e in found:
        for i in range(e["start_s"], min(e["start_s"] + e["duration_s"], len(power))):
            inside[i] = True
    if ftp and any(power):
        found_zones = [
            zones.power_zone(w, ftp) for i, w in enumerate(_rolling(power, 30)) if not inside[i] and (power[i] or 0) > 0
        ]
        names = {1: "Easy", 2: "Steady Z2", 3: "Tempo"}
    elif max_hr and any(h for h in hr if h):
        found_zones = [min(zones.hr_zone(h, max_hr), zones.HR_ZONES) for h in hr if h]
        names = {1: "Easy", 2: "Steady Z2", 3: "Tempo"}
    else:
        return None
    if not found_zones:
        return None
    counts = {z: found_zones.count(z) for z in set(found_zones)}
    zone, count = max(counts.items(), key=lambda kv: kv[1])
    if zone == 0:
        zone = 1
    if count / len(found_zones) >= 0.5 and zone in names:
        return names[zone]
    return "Mixed"


def duration_words(seconds: float) -> str:
    """A duration as minutes, or hours and minutes."""
    minutes = int(round(seconds / 60))
    if minutes >= 60:
        return f"{minutes // 60} h {minutes % 60:02d}"
    return f"{minutes} min"


def _effort_minutes(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} s"
    minutes = seconds / 60
    rounded = round(minutes * 2) / 2
    return f"{rounded:g} min"


def _group(found: list[dict], kind: str) -> str:
    items = [e for e in found if e["kind"] == kind]
    name = KIND_NAMES[kind]
    if kind == "sprint":
        return f"{len(items)} sprint{'s' if len(items) > 1 else ''}"
    lengths = [e["duration_s"] for e in items]
    middle = median(lengths)
    if all(abs(x - middle) <= max(30, 0.25 * middle) for x in lengths):
        return f"{len(items)} × {_effort_minutes(round(middle))} {name}"
    return f"{len(items)} {name} efforts ({_effort_minutes(min(lengths))}-{_effort_minutes(max(lengths))})"


def breakdown(duration_s: float | None, base_name: str | None, found: list[dict]) -> str:
    """A ride's breakdown line: name, duration and the parts found."""
    head = " ".join(x for x in (base_name, duration_words(duration_s) if duration_s else None) if x) or "Ride"
    kinds = [k for k in reversed(KINDS) if any(e["kind"] == k for e in found)]
    groups = [_group(found, k) for k in kinds]
    if any(e["kind"] == "sprint" for e in found):
        groups.append(_group(found, "sprint"))
    if not groups:
        return head
    return f"{head} with " + (", ".join(groups[:-1]) + " and " + groups[-1] if len(groups) > 1 else groups[0])


def _structured(items: list[dict]) -> bool:
    """Repeats of a similar length (within 25%), or one long block."""
    if any(e["duration_s"] >= LONG_BLOCK_S for e in items):
        return True
    if len(items) < 2:
        return False
    lengths = [e["duration_s"] for e in items]
    middle = median(lengths)
    return all(abs(x - middle) <= 0.25 * middle for x in lengths)


def suggested_tag(base_name: str | None, found: list[dict]) -> str | None:
    """Only what the data can show: Easy, Endurance, Tempo, Sweet spot, Threshold, VO2 max, Anaerobic.
    Effort tags need structure; otherwise only Easy or Endurance from the rest of the ride."""
    for kind in reversed(KINDS):
        items = [e for e in found if e["kind"] == kind]
        if items and sum(e["duration_s"] for e in items) >= SUGGEST_MIN_S[kind] and _structured(items):
            return kind
    hard = [e for e in found if e["kind"] != "sprint"]
    if hard:
        return None  # efforts without structure: the athlete knows what it was
    return {"Easy": "easy", "Steady Z2": "endurance"}.get(base_name or "")


# ---------- aerobic / anaerobic split ----------


def energy_split(power: list, ftp: int | None, cp: dict | None) -> dict | None:
    """Time and work below FTP and at or above it; W' used if critical power and W' are known.
    Seconds with no data are left out."""
    if not ftp or not any(power):
        return None
    power = [w for w in power if w is not None]
    below = [w for w in power if w < ftp]
    above = [w for w in power if w >= ftp]
    out = {
        "below_ftp_s": len(below),
        "above_ftp_s": len(above),
        "below_ftp_kj": round(sum(below) / 1000, 1),
        "above_ftp_kj": round(sum(above) / 1000, 1),
    }
    total = out["below_ftp_kj"] + out["above_ftp_kj"]
    out["above_ftp_share"] = round(out["above_ftp_kj"] / total * 100) if total else 0
    if cp and cp.get("cp") and cp.get("w_prime_kj"):
        # W' refills by Skiba 2012 (D3 section 6), not v1's differential form.
        critical, w_prime = cp["cp"], cp["w_prime_kj"] * 1000
        low = w_prime_balance.low_point(w_prime_balance.w_prime_balance(power, critical, w_prime), w_prime)
        out["w_prime_used_kj"] = low["used_kj"]
        out["w_prime_used_pct"] = low["used_pct"]
        out["w_prime_low_at_s"] = low["at_s"]
        out["above_cp_kj"] = round(sum(w - critical for w in power if w > critical) / 1000, 1)
        out["cp_used"] = cp
    return out


# ---------- laps ----------


def lap_effort(laps: list[dict], seconds: int) -> dict | None:
    """The manual lap closest to a test length (within 10%) with the highest average power."""
    near = [
        lap
        for lap in laps
        if lap.get("avg_power") and lap.get("duration_s") and abs(lap["duration_s"] - seconds) <= 0.1 * seconds
    ]
    return max(near, key=lambda lap: lap["avg_power"]) if near else None
