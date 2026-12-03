# Demo bracket shop-finish follow-up

The original STEP has vertical closed-pocket walls and a square wall-to-floor junction. Its four plan-view pocket corners are R5 mm. The open slot has sharp inside corners at its blind end, and the bore at the slot root has two interrupted rim segments at different heights.

The four programs below drill both hole groups before slotting. Each uses separate pocket floor and wall finishing, an adjustable open-slot wall finish, an outside-profile finish, and a 1/8-inch rest mill at the slot root. The rest roughing steps down 2 mm at a time and leaves 0.25 mm radially for a separate G41 D8 finish. The rest mill reduces the inside corner radii. A round cutter still leaves a radius. The front-side finishing includes the three modeled 1 mm chamfers and a separate 0.010-inch break on the two intact top edges of the fourth side.

| Arm | Variant | Posted NC | Surface area within ±0.1 mm | Raw measured gouge | Estimated cycle |
|---|---|---|---:|---:|---:|
| Mastercam 2027 | Baseline | [Inch](mastercam-baseline.nc) | 99.46% | 0.014 cm³ | 4.00 min |
| Mastercam 2027 | Threaded | [Inch](mastercam-threaded.nc) | 99.38% | 0.024 cm³ | 4.51 min |
| CamCraft 0.29 fork | Baseline | [Metric Haas](camcraft-baseline.nc) | 99.47% | 0.013 cm³ | 8.59 min |
| CamCraft 0.29 fork | Threaded | [Metric Haas](camcraft-threaded.nc) | 99.47% | 0.013 cm³ | 14.77 min |

The original comparison uses 600,000 area-weighted B-rep samples on the unchanged STEP. Added edge breaks contribute to the raw gouge measurement. The standard score excludes the thread-mill sweep. Both threaded variants retain both M6×1 bores. Physical thread fit needs a gauge.

## Cutter compensation

The first Mastercam finish trial accepted reversed open chains and kept the requested left compensation. The resulting slot pass ran toward solid on both sides, and the modeled chamfers were offset into the part. The initial entry replay missed this because the cutter entered from air before it traveled into those walls. The full B-rep sweep measured 7.058 cm³ of gouge. The revised Mastercam chains put the cutter on the clear side by the same orientation rule used in Multiplane AutoContour. The fourth side uses two independently oriented passes.

All four corrected programs post G41 D3 for the slot walls. Nominal cutter geometry is already included in the coordinates, with D3 starting at zero wear. Both straight wall cuts travel with the chip space on their left. The posted check confirmed cutter-center lines at Y39 and Y41 mm at the floor on all four programs. Compensation enters and cancels outside the blank, including the nominal tool radius. The wrong-side trial failed this check at Y33 mm. CamCraft closes the slot-sizing profile in air because this fork rejects wear comp on open sketch chains. Its separate rest profile closes across the cleared slot. The posted D8 leads are 2 mm straight moves within the cleared cavity. The Mastercam leads move across the slot toward and away from the selected wall. The CamCraft leads run along the slot centerline. The posted-path check rejected a control that moved the Mastercam D8 lead across the wall.

## Hole edge breaks and entry scope

Mastercam uses a dedicated G81 countersink operation for each hole group before the slot is cut. CamCraft's verifier held the canned countersink against the untouched STEP. The posted CamCraft alternative uses native interpolated 2D chamfer operations on the modeled top rims, including the upper interrupted rim. The four through-hole exits are outside this one-sided finishing setup.

The separate lower rim at the slot floor remains uncut. On the original STEP, CamCraft's 2D Chamfer generator rejected the 0.010-inch break with the relieved 4.6 mm tool during the cut at the rim endpoint. Its first reported overlap was near X94.876 Y42.616 Z14.004 mm. Reversing the cut reported the opposite end at Y37.383 mm. Setting the minimum cone radius to zero also failed. This fork's 2D Chamfer has no adjustable lead field. The D8 leads described above belong to the slot rest finish. A follow-up with a 1/8-inch chamfer mill confirmed access to the bore and clearance across the middle 90° of its lower rim. CamCraft held the full-span edge break. [Cutter-fit trial](../standard_inch/camcraft-eighth-inch-rim-fit.json)

Ordered stock replay at 0.10 and 0.05 mm found zero endmill plunges and zero rapids into stock in all four programs. The CamCraft hole-chamfer operation has five intentional axial contacts with the 90° chamfer mill, up to 0.219 mm of stock bite in the finer replay. Its CamCraft verification gate passed with zero findings. MillBill linearized one G18 outer-finish entry arc in each CamCraft program. This evaluation covers posted 3-axis cutter motion and model geometry. It does not simulate the machine's controller wear-offset implementation, fixtures, holders, or thread fit.

[Hashes, scores and replay results](summary.json)
