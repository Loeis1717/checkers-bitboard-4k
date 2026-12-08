# Superseded — DO NOT USE

`checkers_golf_v3_pre_fix.py` (3,130 bytes) is the pre-fix version of the
golfed v3 engine. It is kept here for the record only.

It contains a real bug: it uses `sum(P)` for the occupied-board OR in two
places. That is only correct when `P` has exactly 4 elements. The env
driver legitimately passes a 5-element `P` (element 4 is an empty-squares
trash slot), so with the driver this version returns **no moves** and the
driver resigns every game. The bug was reproduced during integration and
fixed in `../checkers_golf_v3.py` (`sum(P)` → `sum(P[:4])`, +8 bytes),
after which the full driver suite passed.

Do not use this file with the driver or as the competition artifact.
The artifact is `../main.py` (engine v3 fixed + driver, 3,734 bytes).
