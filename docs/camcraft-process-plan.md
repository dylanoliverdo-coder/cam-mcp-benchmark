# MillBill demo bracket · CamCraft process plan for Mastercam 2027

CamCraft generated and posted the 16-operation reference pictured below. The shop received that job and this 18-step route for execution in Mastercam 2027. The route calls for countersinking all six hole mouths before opening the slot and splitting the fourth-side edge break at the slot mouth. The December 3 handback records what the shop verified on the corrected G20 repost. [Shop handback](../results/demo_bracket/mastercam_shop_2026-12-03/README.md)

![CamCraft stock and all toolpaths rendered from the saved threaded finishing project](../results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/guided-toolpaths.png)

[CamCraft run gallery and checks](../results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/README.md) · [16 native operations, tools and 18-step shop route](../results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/process-plan.json) · [Original STEP](../parts/demo_bracket/demo_bracket.step)

## Datum and stock

| Item | Setup |
|---|---|
| Part and material | Public 120 × 80 × 20 mm MillBill bracket, 6061-T6 |
| G54 | XY zero at the minimum-X/minimum-Y corner of the finished outline. Z0 at part bottom. Top view along +Z, axes aligned to STEP. |
| Blank | From (−2, −2, 0) to (122, 82, 21) mm. Finished top Z20 mm. |
| Units | Use G20 in the post and standard inch tools. All route coordinates, stock allowances and depths below are in mm unless individually marked in. Original STEP stays unchanged. |
| Linking | CamCraft's principal clear and retract planes are Z50 and Z22 mm. The open slot starts on the +X side. Use shop fixture clearance and read back each posted R plane against the current stock height. |
| Workholding | The reference contains a blank and one part. Fixture/support geometry and final-profile retention are shop inputs. The CamCraft through drill reaches Z−.17564 in. Document available clearance underneath all four exits or revise breakthrough against actual support and record the change. |

## Tool crib

The last two columns are CamCraft library RPM and feed in inches/minute. Each operation's actual feed, plunge feed, depth and engagement live in the native parameters in the [process plan JSON](../results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/process-plan.json). Record any shop cutting-data change against its operation.

| Tool | CamCraft definition | RPM | Feed (in/min) |
|---|---|---:|---:|
| T1 | 2 IN FACE MILL | 2800 | 82.68 |
| T2 | 3/8 IN FLAT ENDMILL | 10000 | 94.49 |
| T3 | 1/4 IN FLAT ENDMILL | 12000 | 70.87 |
| T4 | LETTER F THROUGH DRILL | 9650 | 75.20 |
| T5 | NUMBER 9 TAP DRILL | 12000 | 70.87 |
| T6 | MICRO 100 TM-180-12 THREAD MILL | 8000 | 13.78 |
| T7 | 3/8 IN 90 DEG CHAMFER MILL | 10000 | 47.24 |
| T8 | 1/8 IN FLAT REST MILL | 12000 | 72.00 |

T4 and T5 have 118° points. The letter F drills .2570 in against a modeled 6.6 mm hole. The No. 9 drills .1960 in against a modeled 5 mm pilot. These are deliberate standard-tool differences. If the finished through-hole diameter must meet a drawing tolerance, establish that tolerance and a sizing operation with the operator.

T6 is a single-form 60° Micro 100 TM-180-12, .180 in cutting diameter, .090 in neck, .750 in reach and .250 in shank. Set 1 mm pitch (25.4 TPI) in both the tool and the operation. Capture flute, shoulder and overall lengths from the actual shop tool and reopen the saved tool to confirm them. Retain the neck and shank geometry in simulation. T7 is pointed in CamCraft. The previous shop definition had a .100 in flat. Set the actual flat and included angle before setting countersink depths or side chamfer offsets. Read back the face mill's effective and secondary diameters as well.

## Inch entries at the control

These are the route dimensions expressed in inches for an inch Mastercam file. The STEP dimensions in mm remain authoritative when rounding affects a chain or endpoint.

| Feature | Inch setting |
|---|---|
| Finished top / pocket floor / slot floor | Z.78740 / .47244 / .55118 |
| Pocket rough | .15748 axial step, .09843 radial step, .04724 helix center radius, .00787 side stock, .00591 floor stock |
| Slot rough | .11811 axial step, .00787 side stock, .00591 floor stock |
| D3 wall finish | .15748 straight extension and .15748 arc radius, 60° sweep. Nominal centers Y1.60728 and Y1.54232. |
| T8 rest | Z.70866, .62992, .55118. Full-depth D8 sizing pass at Z.55118. |
| Outside | Z.59055, .39370, .19685, 0. Finish at Z0. Lead line .39370, 90° arc R.19685. |
| Top chamfers and breaks | Three .03937-wide modeled bevels. Separate .010-wide fourth-side and hole-mouth breaks. |
| Thread | RH, .0393701 in per turn. Through-hole mouth target Ø.2770 in with letter F. For M6 the mouth target is nominal major plus .020 in diameter. |

## Mastercam routing

Retain the posted labels for the supplied NC checks. The labels carry historical OP numbers. The **shop order** column sets execution order.

| Shop order | T | Posted operation label | Execution |
|---:|---:|---|---|
| 1 | 1 | OP1 FACE TOP | Face the blank to Z20. Establish the finished top before either drill cycle. |
| 2 | 4 | OP5 DRILL 4X LETTER F THRU | Peck four through holes at X10/110, Y10/70. Specify clearance under each exit. CamCraft uses 5 mm pecks and 2.5 mm full-diameter breakthrough plus the drill point. |
| 3 | 5 | OP6 DRILL 2X NUMBER 9 BLIND | Peck at (25,40) and (95,40) before the slot exists. The modeled bore floor is Z8. Check the posted drill-point depth and the resulting full-diameter depth separately. |
| 4 | 7 | THROUGH HOLE COUNTERSINK 0.010 IN | Countersink all four top mouths with the actual 90-degree T7. Apply .010 in radial edge break to the drilled through diameter. |
| 5 | 7 | BLIND HOLE COUNTERSINK 0.010 IN | Countersink both M6 entrances while both mouths are intact. Size the .010 in radial break from the finished M6 major. Use a separate depth from the through holes. |
| 6 | 3 | OP2 CLOSED POCKET OFFSET HELIX | Offset rough the vertical-wall pocket, X35..85, Y25..55, R5 corners. Helical entry. CamCraft uses T3, 1.2 mm helix radius, 4 mm stepdowns and 2.5 mm stepovers. Leave .2 mm radially and .15 mm on the floor. |
| 7 | 3 | OP2 CLOSED POCKET FLOOR AND WALL FINISH | Skim Z12 and size the pocket walls to the model with a tangent or helical entry in cleared stock. Retain an identifiable finishing pass. |
| 8 | 3 | OPEN SLOT ROUGH IN FROM AIR | Rough from the +X side outside the raw blank. Slot X95..120, Y36..44. Start with the entire cutter clear. Stage at 3 mm axial depth, leave .2 mm radially and floor Z14.15. |
| 9 | 3 | OPEN SLOT FLOOR FINISH | Enter from air and skim to Z14. Leave the walls for D3. |
| 10 | 3 | OPEN SLOT WALL FINISH WEAR D3 | Finish both walls at Z14 with T3 and zero-initialized D3 wear. North wall westbound, south wall eastbound. Use an open chain and a straight 4 mm extension tangent to a 60-degree R4 mm G3 arc in and out. Engage and cancel outside X122 plus cutter radius. |
| 11 | 8 | OPEN SLOT ROOT CORNER REST ROUGH | Rest rough both square slot roots with T8 from the cleared slot at Z18, 16 and 14. Limit radial engagement to the residual from T3. Preserve a sizing pass at the roots. |
| 12 | 8 | OPEN SLOT ROOT CORNER REST FINISH WEAR D8 | Finish the two reachable roots at Z14 with D8 wear. Engage and cancel on linear moves entirely within the cleared slot. Verify backside clearance including the tool radius and record the residual corner radius. |
| 13 | 2 | OP4 OUTER PROFILE | Rough clockwise at Z15, 10, 5 and 0, leaving .2 mm radially. Use T2 computer compensation. At north-wall midpoint X60 use a 10 mm straight extension tangent to a 90-degree G3 R5 mm arc in and out. The cutter must reach cutting Z in air. |
| 14 | 2 | OP4 OUTER PROFILE WALL FINISH | Separate full-depth clockwise wall finish at Z0, radial stock zero. Use the same north-wall tangent and leads. Record the workholding/retention assumption at final depth. |
| 15 | 7 | THREE MODELED CHAMFERS OPEN CHAIN | Cut the modeled 1 mm x 45-degree top chamfers at X0, Y0 and Y80 on one open three-sided chain. Set supplemental width to zero when driving the modeled bevel. Keep the fourth side clear of any connecting cut. |
| 16 | 7 | FOURTH SIDE EDGE BREAK LOWER 0.010 IN | On X120, break the upper part edge from Y0 to the slot mouth at Y36 by .010 in. Use tangent leads that clear the mouth and backside. |
| 17 | 7 | FOURTH SIDE EDGE BREAK UPPER 0.010 IN | On X120, break the upper part edge from the slot mouth at Y44 to Y80 by .010 in. Keep the traverse across the open slot retracted. |
| 18 | 6 | OP8 THREAD MILL TWO M6X1.0 RH | Thread mill both pilots on the smooth-bore STEP. Use ascending G3 at 1 mm pitch, ten full-radius turns per bore. Retain D6 thread wear if supported by the shop post. Verify the interrupted bore and record gauge inspection as pending until a part is cut. |

## Source and shop differences

- CamCraft posts 16 operations with 8 tools. Its late interpolated hole-chamfer operation has five intentional axial entries. Shop steps 4 and 5 instead countersink all six mouths immediately after drilling. Use separate depths for the letter F holes and for the M6 major. The later slot removes part of one top mouth.
- The source slot wall operation closes its guide in air to enable D3 wear. The shop uses the open-chain tangent lead at step 10. At zero wear the expected centers are Y40.825 mm on the north wall and Y39.175 mm on the south wall. The nominal cutter radius is already in the programmed coordinates. Start D3 and D8 at zero wear. Confirm whether the target control stores diameter or radial wear before trying a nonzero correction in simulation.
- The square-walled pocket has vertical walls and R5 plan-view corners. The two **slot** roots are modeled square. T8 leaves at least its .0625 in radius there. Inspect the residual after the D8 finish and record it as a design-to-tool limit.
- The .010 in breaks on X120 are independent of the three modeled bevels. Keep the lower semicircular bore rim at the slot floor, X95 Y40 Z14, on hold. A 1/8 in chamfer tool cleared the central 90° in the trial. The full-edge operation met the adjacent walls at its ends. The four underside through-hole exits also remain outside this setup.
- The verified CamCraft thread has ten ascending final-radius turns per bore, mean pitch 0.999998 mm and nominal swept major 5.99948 mm. Its full-radius tool-tip travel is Z10.24890 to Z20.24888 mm. Use actual cutting-form offsets in Mastercam, check against the Z8 pilot floor, and report both tool-tip travel and usable thread span. The slot interrupts the upper thread at (95,40).
- The CamCraft job report is the native path estimate. The recorded MillBill time is derived from posted NC. Neither is a measured shop cycle. Both stock-entry receipts retain the five intentional T7 entries. The [shop result](../results/demo_bracket/mastercam_shop_2026-12-03/README.md) records the handback and pending checks.
