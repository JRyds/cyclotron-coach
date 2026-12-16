"""Made-up FIT files for the FIT reader and store tests, written with Garmin's own encoder (garmin-fit-sdk).
No real person's data: every value here is invented. Each function returns the file's bytes.

Covers design section 6: a ride with power, pedal dynamics and a developer field; an indoor workout ride; a
run with running dynamics (and an outdoor run as a watch and chest strap record it); a smart-recorded walk with a pause; a strength session with sets; a pool swim with
lengths; a multisport file; a cut-short file with no session; a sport code the profile doesn't name; a file
that isn't an activity.
"""

from tests.fit_samples._base import *  # noqa: F403
from tests.fit_samples._dated import *  # noqa: F403
from tests.fit_samples._foot import *  # noqa: F403
from tests.fit_samples._other import *  # noqa: F403
from tests.fit_samples._rides import *  # noqa: F403
