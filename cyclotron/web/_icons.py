"""Sport and interface icons as inline SVG for the templates, copied unchanged from v1's app/icons.py (1.1.1): the
page style is v1's final version (JP 11 Dec).

Material Symbols Rounded, filled (Google, Apache-2.0), from npm @material-symbols/svg-400 0.40.2: the same solid
pictogram style as Connect's own icons, which are Garmin's artwork and aren't copied (D0119)."""

# (path, viewBox). Other is the outline stopwatch: the filled disc blurred under its glow (JP 1 Dec). Running is "sprint" with its speed lines taken off and the box fitted to the runner (JP 1 Dec: lean forward).
P = {
    # Cycling: JP's own light-cycle design (1 Dec), traced from his drawing; the inner lines filled, the solid
    # body left open, then 60% as wide and 150% as tall so it fills the box like the other icons (JP's choices).
    "ride": (
        [
            (
                "M659.0 -230.8C658.6 -231.0 656.6 -231.6 654.8 -232.2C646.1 -234.8 636.8 -240.8 630.1 -248.0C623.8 -254.5 620.1 -260.5 613.3 -275.5C611.7 -279.0 608.9 -284.1 607.1 -287.0C605.3 -289.8 598.8 -300.3 592.7 -310.2C584.3 -324.0 579.5 -331.2 572.5 -340.2C550.1 -369.5 523.3 -400.0 506.3 -415.7C476.2 -443.4 426.6 -479.0 386.5 -501.6C367.8 -512.1 363.2 -515.0 362.6 -516.5C361.0 -520.0 362.2 -526.0 366.3 -534.8C371.6 -546.0 381.5 -561.4 392.3 -574.9C414.3 -602.4 436.1 -619.3 465.3 -631.5C473.5 -634.9 480.4 -636.0 494.9 -636.0L506.2 -636.2L507.3 -633.8C509.2 -629.7 509.7 -618.2 508.1 -614.7C506.8 -611.6 497.5 -606.0 487.3 -602.1C478.9 -598.9 475.1 -596.4 459.8 -583.7C451.7 -576.9 444.1 -569.4 437.6 -562.2C431.2 -555.2 423.8 -545.4 422.5 -542.4C420.7 -538.2 421.4 -537.3 427.5 -535.1C430.3 -534.2 436.3 -532.1 440.7 -530.6C469.8 -520.3 509.4 -503.2 528.7 -492.3C551.8 -479.2 584.0 -456.5 602.3 -440.4C609.0 -434.4 615.7 -426.8 618.1 -422.2L619.6 -419.4L619.9 -400.8C620.0 -383.8 620.2 -381.3 621.1 -371.7C623.7 -347.5 625.1 -340.8 630.4 -328.2C638.3 -309.0 646.0 -298.8 656.3 -294.0C658.9 -292.8 661.7 -292.3 668.9 -292.3L678.3 -292.2L683.1 -295.8C688.3 -299.5 689.6 -301.0 693.4 -307.3C696.2 -312.0 702.4 -326.4 705.9 -336.6C708.4 -343.8 711.2 -356.8 712.6 -367.0C714.4 -379.8 714.6 -404.0 713.0 -417.5C709.6 -448.0 699.1 -475.5 685.9 -488.4C679.4 -494.7 676.5 -495.9 667.9 -496.0L660.3 -496.0L654.2 -492.5C649.7 -489.8 647.4 -488.8 644.9 -488.7L641.7 -488.7L640.6 -492.0C637.7 -500.7 633.0 -524.1 633.0 -530.2C632.9 -536.6 635.5 -540.6 643.3 -546.4C652.4 -553.3 654.0 -553.8 665.8 -553.9C677.2 -553.9 678.5 -553.7 686.2 -548.8C699.4 -540.8 710.5 -525.6 720.2 -502.7C729.8 -480.2 735.6 -456.8 739.3 -426.2C740.3 -418.5 740.3 -416.7 740.5 -396.9C740.7 -372.6 740.4 -366.9 738.4 -351.5C736.1 -333.8 732.6 -317.0 728.5 -303.3C724.1 -288.9 709.6 -257.4 703.1 -248.4C698.0 -241.3 690.4 -235.5 682.4 -232.5C678.9 -231.2 661.2 -229.8 659.0 -230.8ZM290.9 -252.0C277.0 -254.4 261.2 -266.4 251.8 -281.7C247.3 -288.9 240.9 -301.5 237.5 -309.8C230.2 -327.3 224.8 -348.8 221.7 -372.6C219.6 -388.8 219.3 -395.4 219.5 -419.4C219.7 -439.0 219.8 -441.8 220.7 -449.5C223.0 -470.5 226.7 -488.5 232.1 -505.2C244.6 -544.2 261.0 -567.3 282.4 -576.2C288.4 -578.6 301.1 -578.4 306.8 -575.7C313.9 -572.4 325.4 -562.9 328.6 -557.7C330.5 -554.4 331.1 -549.6 330.2 -544.1C328.7 -535.1 324.3 -519.3 320.9 -510.9L318.7 -505.5L316.1 -508.5C313.6 -511.3 310.1 -514.8 307.3 -517.2C302.3 -521.5 286.0 -521.4 277.8 -517.0C270.1 -513.0 259.1 -494.0 253.9 -475.3C251.8 -468.2 248.8 -453.3 247.6 -444.6C246.8 -438.6 246.8 -436.8 246.8 -415.8L246.8 -393.3L248.2 -384.9C251.0 -367.7 254.9 -354.8 261.3 -340.5C266.6 -328.8 269.5 -324.9 276.5 -319.8C282.0 -315.9 284.2 -315.3 294.2 -316.0C303.8 -316.7 306.2 -317.4 311.0 -321.6C322.3 -331.8 330.7 -350.1 335.9 -375.3C338.7 -389.4 339.3 -397.8 339.7 -429.0C339.8 -438.6 340.0 -447.3 340.1 -448.2C340.3 -450.0 340.9 -450.0 350.3 -447.8C355.7 -446.5 382.7 -437.0 395.3 -431.7C410.7 -425.5 434.3 -413.2 443.1 -407.1C444.8 -405.9 449.1 -403.3 452.6 -401.5C467.4 -393.9 481.6 -383.8 495.2 -371.7C498.0 -369.3 502.5 -365.7 505.2 -363.9C510.5 -360.2 515.8 -354.9 518.1 -350.8C521.1 -345.8 523.1 -335.4 523.3 -325.0C523.4 -316.5 523.2 -316.2 516.4 -317.0C510.7 -317.4 507.7 -318.6 496.3 -324.8C486.3 -330.2 473.0 -334.5 455.6 -338.1C446.0 -340.2 424.7 -341.0 416.1 -339.6C395.2 -336.5 376.4 -324.6 352.7 -299.8C345.0 -291.8 344.9 -291.8 341.9 -284.5C338.6 -276.5 336.8 -273.2 333.1 -268.5C328.3 -262.5 323.5 -258.6 316.2 -255.0C310.7 -252.5 297.7 -250.8 290.9 -252.0ZM592.0 -560.4C586.0 -562.3 583.7 -563.6 576.8 -569.1C572.5 -572.6 572.7 -571.8 572.0 -586.9C570.9 -611.1 567.5 -625.7 559.7 -639.6C553.9 -649.9 545.9 -658.8 539.5 -662.2C530.3 -667.1 500.0 -670.5 486.6 -668.4C479.9 -667.3 478.0 -667.8 476.8 -670.8C476.0 -672.9 475.1 -680.6 475.3 -683.2C475.8 -687.4 482.3 -693.8 491.0 -698.6C501.7 -704.4 512.2 -706.3 529.2 -705.6C547.6 -704.8 553.3 -701.7 565.3 -686.1C580.1 -666.8 590.6 -642.0 594.4 -617.4C595.5 -610.5 595.6 -608.7 595.9 -593.4C596.2 -584.1 596.2 -573.2 596.0 -568.7L595.7 -560.4L594.4 -560.2C593.7 -560.1 592.6 -560.2 592.0 -560.4Z",
                False,
            )
        ],
        "195 -753 570 570",
    ),
    "run": (
        "M482-425 237-181q-8.8 9-20.9 9-12.1 0-21.1-9.05-9-9.06-9-21.5 0-12.45 9-21.45l387-386H440v50q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63-8.5-8.62-8.5-21.37v-80q0-12.75 8.63-21.38Q397.25-670 410-670h198q12.09 0 23.04 5Q642-660 650-652l123 121q23 23 52.5 37t61.5 20q12.95 2.25 22.48 11.62Q919-453 917-440q-2 14-12.5 21t-24.5 5q-41-6-77.5-22.5T736-484l-46-46-114 114 58 58q11 11 9 25t-15 22L444-204q-11 6-23.12 2.89-12.12-3.11-18-14Q397-226 400-238t14-18l150-87-82-82ZM790-650q-28.52 0-49.26-20.59T720-720.09q0-28.91 20.74-49.41Q761.48-790 790-790t49.26 20.59Q860-748.82 860-719.91t-20.74 49.41Q818.52-650 790-650Z",
        "160 -830 780 780",
    ),
    "walk": (
        "M419-378 345-63q-2 11-10.33 17t-19.19 6Q301-40 291.5-51T285-76l109-550-101 43v103q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.82-8.91-9-8.92-9-22.09v-122q0-9.33 4.88-16.72 4.87-7.39 13.12-11.28l174.29-73.22Q438-710 453.5-711.5T484-710q17 3 29.5 10.87Q526-691.25 534-679l42 66q16 24 35.5 43t42.5 33q17 10 34.5 16t36.5 9q12.11 2.25 20.05 10.87 7.95 8.63 7.95 21.38 0 12.75-8.78 21.25T723-452q-59-7-105.5-35.5T533-568l-38 152 82 74q5 4.55 7.5 10.24T587-320v250q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63Q527-57.25 527-70v-210l-108-98Zm121.08-376q-30.08 0-51.58-21.42t-21.5-51.5q0-30.08 21.42-51.58t51.5-21.5q30.08 0 51.58 21.42t21.5 51.5q0 30.08-21.42 51.58t-51.5 21.5Z",
        "0 -960 960 960",
    ),
    "strength": (
        "M268-650 147-529q-9 9-21 9t-21-9q-8-8-8.5-20.5T104-571l36-37-35-35q-9-9-9-21t9-21l64-64-21-21q-9-9-9-21t9-21q8-8 20.5-8.5T190-813l22 21 63-63q9-9 21-9t21 9l35 35 37-36q9-8 21-8t21 9q9 9 9 21t-9 21L310-692l382 382 121-121q9-9 21-9t21 9q8 8 8.5 20.5T856-389l-36 37 35 35q9 9 9 21t-9 21l-65 65 21 21q9 9 9 21t-9 21q-9 9-21 9t-21-9l-21-21-63 63q-9 9-21 9t-21-9l-35-35-37 36q-9 8-21 8t-21-9q-9-9-9-21t9-21l121-121-382-382Z",
        "0 -960 960 960",
    ),
    "other": (
        "M390-860q-12.75 0-21.37-8.68-8.63-8.67-8.63-21.5 0-12.82 8.63-21.32 8.62-8.5 21.37-8.5h180q12.75 0 21.38 8.68 8.62 8.67 8.62 21.5 0 12.82-8.62 21.32-8.63 8.5-21.38 8.5H390Zm90.18 447q12.82 0 21.32-8.63 8.5-8.62 8.5-21.37v-170q0-12.75-8.68-21.38-8.67-8.62-21.5-8.62-12.82 0-21.32 8.62-8.5 8.63-8.5 21.38v170q0 12.75 8.68 21.37 8.67 8.63 21.5 8.63ZM480-81q-74 0-139.5-28.5T226-187q-49-49-77.5-114.5T120-441q0-74 28.5-139.5T226-695q49-49 114.5-77.5T480-801q67 0 126 22.5T711-716l30-30q9-9 21-9t21 9q9 9 9 21t-9 21l-30 30q36 40 61.5 97T840-441q0 74-28.5 139.5T734-187q-49 49-114.5 77.5T480-81Zm0-60q125 0 212.5-87.5T780-441q0-125-87.5-212.5T480-741q-125 0-212.5 87.5T180-441q0 125 87.5 212.5T480-141Zm0-299Z",
        "0 -960 960 960",
    ),
    "hike": (
        "M420-379 351-65q-2 11-11 18t-20 7q-15 0-24.5-11.5T289-77l114-583q5-24 23-37t38-13q20 0 37.5 9t28.5 26l39 64q19 32 52.5 57t78.5 39v-55q0-8 6-14t14-6q8 0 14 6t6 14v510q0 8-6 14t-14 6q-8 0-14-6t-6-14v-394q-51-11-96-39t-80-69l-29 145 76 72q5 5 7 10.5t2 11.5v253q0 13-8.5 21.5T550-40q-13 0-21.5-8.5T520-70v-214l-100-95Zm-150-69-46-9q-12-2-18.5-12.5T201-492l30-157q5-29 31-44.5t57-9.5q12 2 19 13t5 23l-38 195q-2 12-12.5 19t-22.5 5Zm260-306q-30 0-51.5-21.5T457-827q0-30 21.5-51.5T530-900q30 0 51.5 21.5T603-827q0 30-21.5 51.5T530-754Z",
        "0 -960 960 960",
    ),
}
CLS = {
    "ride": "ic-ride",
    "run": "ic-run",
    "walk": "ic-walk",
    "strength": "ic-strength",
    "hike": "ic-hike",
    "other": "ic-other",
}


# Strength's dumbbell is mirrored so it leans forward, like the runner (JP 1 Dec).
FLIP = {"strength"}


def icon(k):
    """An inline SVG icon by key."""
    path, box = P[k]
    flip = ' transform="matrix(-1 0 0 1 960 0)"' if k in FLIP else ""
    parts = path if isinstance(path, list) else [(path, False)]
    evenodd = ' fill-rule="evenodd"'
    body = "".join(f'<path{evenodd if eo else ""} d="{d}"{flip}/>' for d, eo in parts)
    return f'<svg class="card-icon {CLS[k]}" viewBox="{box}" fill="currentColor" aria-hidden="true">{body}</svg>'


# Calendar (P6): weigh-in (outline scale), goal, previous and next, the filter's caret.
UI = {
    "weigh": "M480.5-489q50.5 0 84-33.5t33.5-84q0-50.5-33.5-84.5t-84-34q-50.5 0-84.5 34t-34 84.5q0 50.5 34 84t84.5 33.5ZM417-587q-8 0-14-6t-6-14q0-8 6-14t14-6q8 0 14 6t6 14q0 8-6 14t-14 6Zm63 0q-8 0-14-6t-6-14q0-8 6-14t14-6q8 0 14 6t6 14q0 8-6 14t-14 6Zm63 0q-8 0-14-6t-6-14q0-8 6-14t14-6q8 0 14 6t6 14q0 8-6 14t-14 6ZM180-120q-24 0-42-18t-18-42v-600q0-24 18-42t42-18h600q24 0 42 18t18 42v600q0 24-18 42t-42 18H180Zm0-60h600v-600H180v600Zm0-600v600-600Z",
    "goal": "M260-429v279q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63-8.5-8.62-8.5-21.37v-620q0-12.75 8.63-21.38Q217.25-800 230-800h289q10.5 0 18.75 6.5T548-776l14 62h208q12.75 0 21.38 8.62Q800-696.75 800-684v310q0 12.75-8.62 21.37Q782.75-344 770-344H568q-10.5 0-18.75-6T539-367l-14-62H260Z",
    "prev": "m406-481 177 177q9 9 8.5 21t-9.5 21q-9 9-21.5 9t-21.5-9L341-460q-5-5-7-10t-2-11q0-6 2-11t7-10l199-199q9-9 21.5-9t21.5 9q9 9 9 21.5t-9 21.5L406-481Z",
    "next": "M530-481 353-658q-9-9-8.5-21t9.5-21q9-9 21.5-9t21.5 9l198 198q5 5 7 10t2 11q0 6-2 11t-7 10L396-261q-9 9-21 8.5t-21-9.5q-9-9-9-21.5t9-21.5l176-176Z",
    "add": "M450-450H230q-12.75 0-21.37-8.68-8.63-8.67-8.63-21.5 0-12.82 8.63-21.32 8.62-8.5 21.37-8.5h220v-220q0-12.75 8.68-21.38 8.67-8.62 21.5-8.62 12.82 0 21.32 8.62 8.5 8.63 8.5 21.38v220h220q12.75 0 21.38 8.68 8.62 8.67 8.62 21.5 0 12.82-8.62 21.32-8.63 8.5-21.38 8.5H510v220q0 12.75-8.68 21.37-8.67 8.63-21.5 8.63-12.82 0-21.32-8.63-8.5-8.62-8.5-21.37v-220Z",
    "caret": "M464-376 306-533q-2-2-3.5-4.76-1.5-2.77-1.5-5.92 0-6.32 4.13-10.82 4.12-4.5 10.87-4.5h328q6.75 0 10.88 4.64 4.12 4.63 4.12 10.81 0 1.55-5 10.55L496-376q-3 3-7.06 5t-8.94 2q-4.87 0-8.94-2-4.06-2-7.06-5Z",
}  # fmt: skip


def ui(k, cls=""):
    """An inline SVG interface icon by key, with an optional class."""
    c = f' class="{cls}"' if cls else ""
    return f'<svg{c} viewBox="0 -960 960 960" fill="currentColor" aria-hidden="true" focusable="false"><path d="{UI[k]}"/></svg>'


# CycloTron's sports (FIT sport names) to their icon (D0119): one icon and colour per sport, other sports share one.
SPORT_ICON = {"cycling": "ride", "running": "run", "walking": "walk", "hiking": "hike", "training": "strength"}


def sport_icon(sport: str | None) -> str:
    """The icon for a FIT sport."""
    return icon(SPORT_ICON.get(sport or "", "other"))


# Home card and card page icons (P6 Home mock-up, D0116; card pages, D0122): simple line pictograms.
CARD_ICON = {
    # Calendar Add menu and pop-ups (feature 1 mock-ups, locked 9 Dec)
    "workout": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 18V12h4v6M10 18V6h4v12M17 18v-8h4v8"/></svg>',
    "note": '<svg class="card-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h5"/></svg>',
    "note-menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h5"/></svg>',
    "close": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    "sleep": '<svg class="card-icon ic-sleep" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 14A8 8 0 1 1 10 4a6 6 0 0 0 10 10z"/></svg>',
    "breath": '<svg class="card-icon ic-aero" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h8a2.5 2.5 0 1 1-2.5 2.5"/></svg>',
    "bb": '<svg class="card-icon ic-bb" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="6" y="4" width="12" height="17" rx="2"/><path d="M10 2h4M9 14h6M9 10h6"/></svg>',
    "hrv": '<svg class="card-icon ic-hrv" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 12h4l2-5 3 10 2-5h7"/></svg>',
    "hr": '<svg class="card-icon ic-hr" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-3 4.5 4.5 0 0 1 8 3c0 6-8 11-8 11z"/></svg>',
    "power": '<svg class="card-icon ic-power" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13 2L4 14h7l-1 8 9-12h-7z"/></svg>',
    "vo2": '<svg class="card-icon ic-vo2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 18a8 8 0 1 1 14 0"/><path d="M12 14l4-5"/></svg>',
    "stress": '<svg class="card-icon ic-stress" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/></svg>',
    "steps": '<svg class="card-icon ic-steps" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><ellipse cx="8" cy="8" rx="3" ry="5"/><ellipse cx="16" cy="14" rx="3" ry="5"/></svg>',
    "load": '<svg class="card-icon ic-load" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 17l5-6 4 3 5-7 4 4"/></svg>',
    "mix": '<svg class="card-icon ic-mix" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="8" cy="9" r="4"/><circle cx="16" cy="9" r="4"/><circle cx="12" cy="16" r="4"/></svg>',
    "aero": '<svg class="card-icon ic-aero" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/></svg>',
    "coach": '<svg class="card-icon ic-coach" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/></svg>',
    "table": '<svg class="card-icon ic-other" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 5h16v14H4zM4 10h16M4 15h16M10 5v14"/></svg>',
    "consistency": '<svg class="card-icon ic-sleep" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M7 4v16M12 6v12M17 4v14"/></svg>',
    "break": '<svg class="card-icon ic-mix" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 5v14M15 5v14"/></svg>',
}  # fmt: skip


def card_icon(key: str) -> str:
    """The icon for a Home card."""
    if key == "weight":
        return ui("weigh", "card-icon ic-weight")
    return CARD_ICON[key]
