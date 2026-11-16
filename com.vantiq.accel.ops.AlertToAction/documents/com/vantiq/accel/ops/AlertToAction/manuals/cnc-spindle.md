# MC-300 vertical machining centre spindle: operation and troubleshooting

Synthetic demo manual written for the Alert-to-Action field kit. It describes a generic belt-driven spindle on a vertical machining centre, with angular contact bearings, oil-air lubrication, a chiller and coolant through the spindle. It is not a machine builder's document: replace it with your own manuals before using the kit with real equipment.

## Safety and lockout before any work

Stop the spindle and the program, press the emergency stop, then lock out the main disconnect and the air supply before opening the spindle area. Wait until the spindle has stopped turning. Remove the tool from the spindle before touching the nose. Wear cut-resistant gloves when handling tools. Never reach into the machine while the spindle is turning or the door is bypassed.

## Normal operating limits

- Spindle bearing temperature, at the front bearing housing: up to 60 °C. The alarm limit is 60 °C and the stop limit 70 °C.
- Spindle vibration, at the spindle housing: up to 2.5 mm/s RMS. Between 2.5 and 4.5 mm/s RMS the spindle may run for a limited time while the cause is found. Above 4.5 mm/s RMS stop the spindle.
- Chiller outlet: 20 to 24 °C.
- Oil-air pressure: 4 to 6 bar.

## High spindle temperature

A spindle above 60 °C almost always points to lubrication, cooling or load.

Likely causes, most frequent first:
1. Oil-air lubrication short of oil: an empty reservoir, a blocked line or low air pressure.
2. A chiller fault: high outlet temperature or no coolant flow to the spindle jacket.
3. Long runs at the top of the speed range, or heavy cuts above the spindle's rating.
4. Bearing preload set too high after a rebuild.
5. Worn or damaged bearings, usually together with rising vibration.

Checks and actions:
1. Check the oil-air reservoir level and the air pressure. Refill with the oil grade on the plate and clear any lubrication alarm.
2. Check the chiller outlet temperature and the coolant flow to the spindle.
3. Reduce the speed and the depth of cut, and let the spindle cool at idle speed.
4. If the temperature keeps rising at idle, stop the spindle and check the bearings.
5. If the temperature passes 70 °C, or rises more than 8 °C in 10 minutes, stop the spindle at once (see When to stop the spindle at once).

## High vibration

Vibration above 2.5 mm/s RMS has a tooling or mechanical cause.

Likely causes:
1. An unbalanced or damaged toolholder, or a long tool running near its critical speed; highest at running speed.
2. Chatter from worn inserts or unsuitable cutting data; the noise changes with the feed.
3. Worn spindle bearings; the spindle also runs hot and sounds rough or whines.
4. Low drawbar clamping force, so the toolholder moves in the taper.
5. Loose spindle head mounting or a worn drive belt.

Checks and actions:
1. Run the spindle at the same speed with no tool. If the vibration drops, the cause is the toolholder or the tool: rebalance or replace it.
2. Check the inserts and the cutting data.
3. Measure the drawbar clamping force with a force gauge.
4. If the spindle is also hot, treat it as a bearing problem and plan a spindle rebuild.
5. Above 4.5 mm/s RMS, stop the spindle.

## Toolholders and drawbar

1. Clean the taper and the toolholder flange at every tool change.
2. Replace toolholders with fretting marks on the taper.
3. Check the drawbar clamping force every 500 operating hours.

## Coolant through the spindle

A slight weep at the rotary union is common and can wait for planned maintenance. Coolant that sprays from the rotary union or the spindle nose is a failure.

1. Check the coolant pressure and the filter.
2. Replace the rotary union seal if the leak is steady.
3. Never run coolant through the spindle with a tool that has no coolant holes.

## Lubrication and cooling schedule

- Check the oil-air reservoir every shift.
- Clean the chiller filter every month.
- Change the chiller coolant every 12 months.

## When to stop the spindle at once

Stop the spindle and lock out the machine when any of these happens:
- spindle bearing temperature above 70 °C, or rising more than 8 °C in 10 minutes;
- spindle vibration above 4.5 mm/s RMS;
- a crash: the tool or the spindle hit the part, the vise, the fixture or the table;
- smoke or a burning smell from the spindle area;
- a grinding, squealing or screeching noise from the spindle;
- coolant sprays from the rotary union or the spindle nose.

After a crash, don't restart until the spindle runout is measured.

## Restart after repair

1. Check that the lockout is removed by the person who placed it.
2. Run the spindle warm-up program before cutting.
3. Watch the spindle temperature and vibration for the first 30 minutes.
