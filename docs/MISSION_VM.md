# How GTA8.EXE runs a mission script

This is what GTA8.EXE's own interpreter does, read from its code with
`tools/dosprobe/gta8.py`. It is the specification for gfa-sim's mission
script interpreter (the VM, M7). AmiGTA1's `gta_script_run.c` (MIT) is a
good map of what each command is for, but it was written without the
original's code. Where the two differ, this file follows GTA8.EXE. How the
script is read in, and the command and declaration tables, are in
`MISSION_OPCODES.md`.

Addresses are GTA8.EXE's load addresses. "Read" means the code was read.
"Reads as" means the code was read but the purpose of a value was inferred.

## Where the interpreter is

GTA8.EXE holds three copies of the command switch:

| Function | Jump table | Called from                    | Status |
| -------- | ---------- | ------------------------------ | ------ |
| 0x896c0  | 0x89464    | nothing                        | dead   |
| 0x95a50  | 0x957ec    | nothing                        | dead   |
| 0xa1490  | 0xa1234    | the main loop: 0x57165, 0x57340, 0x5746d | live   |

All three share the per-command helpers (0x7axxx to 0x7fxxx). A command is
read from the live table at 0xa1234. The dead copies differ in places, so
they can mislead.

The trigger scan at 0xf3800 is live: 0xa1490 calls it first. The trigger
code at 0xe8a40, 0xe8e20 and 0xebf70 has no callers.

## The frame

The main loop calls 0xa1490 once a frame, beside the other subsystems. So
the script runs at the game frame, 23.333 Hz (the rate the weapons were
measured at, `M6B_PROBES.md`), not AmiGTA1's 25 Hz. Each call does this:

1. **The trigger and shop scan** (0xf3800). This covers the spray, bomb and
   garage zones and the script triggers, and it starts processes.
2. **The processes.** Slots 0 to 31 run in order, one command each for
   every slot in use. A process started earlier in the same frame runs
   its first command in that frame if its slot comes later in the loop.
3. **After every command** (0xea550, at 0xa151f), each player's score is
   checked against the level's target, which comes from the career data
   (0x49460). Once any player reaches it, every process is ended at once:
   the jobs stop the moment the level's points target is met.

## Processes

There are 32 slots, kept in parallel arrays indexed by slot:

| Array    | Holds                                                          |
| -------- | -------------------------------------------------------------- |
| 0x2924ae | in use                                                         |
| 0x292328 | the command it is on (an index, not a label)                   |
| 0x292368 | its state. 1 means it has just arrived at the command. Commands count it up (`SURVIVE`: 1, then 2) |
| 0x2923e8 | the trigger that started it, or -1                             |
| 0x292468 | its parent slot, or -1                                         |
| 0x2d2580 | its keep class. `RESET` spares 1 and 2 (reads as `KEEP_THIS_PROC` and the frenzy's) |
| 0x26cf70 | a value every child copies from its parent                     |
| 0x2923a8 | a second counter (a word), used only by `ANSWER` and `GOTO_DROPOFF` |

**The second counter.** The scheduler copies it to 0x32a508 before a
command and back after it (0xa1568), even into a slot the command has just
freed. Moving on does not clear it, and nor does `PROC_START`; only ending
another process does (0x7a7c0). So it carries over from command to
command, and from one process to the next in the slot.

Slots 0 to 3 belong to the players, which reads as up to four in a network
game. At the end of the loader (0x7a695), each player's slot is in use at
command 0, with state 1, trigger 0 and parent -1, and slots 4 to 31 are
freed. In GTA's sections command 0 is `0 DONOWT`, so the player's slot
idles there. A test arena whose commands 0 and 1 are `POWERUP_ON`s gets
its crates from the player's slot. A new process takes the first free
slot from 4 (`PROC_START`, 0x75e90). The process's parent is the player who set off its trigger. A
`KICKSTART` child's parent is that same player, the root of its parent's
chain.

The root player is who gets paid. If no slot is free, the start fails
silently. Its trigger has already been marked as started (0xeaa60 runs
before the search), so the trigger is used up.

## How a command moves on

Two helpers move a process on: 0x7a820 takes p2 (success) and 0x7a8d0 takes
p3 (failure). They set the state back to 1, then:

| Value                | What happens                                                                 |
| -------------------- | ---------------------------------------------------------------------------- |
| 0                    | The next command in file order. There is no end-of-file check.               |
| -1                   | The process ends and re-arms its trigger (state 1) unless that is -1.        |
| any other negative   | The slot is freed. Nothing is re-armed.                                      |
| positive             | The command at that label, straight from the label table.                    |

The label table (0x2924ee) is only written by the loader and never cleared.
A jump to a label the section lacks therefore lands on whatever the table
holds for it. In a fresh game that is index 0, and every section's command
0 is `0 DONOWT`, so the process idles there for good and keeps its slot.

AmiGTA1 ends such a process instead. GTA's single-player sections have 42
such jumps, for example `[1] 779 WAIT_FOR_PED … 780`. In a run that loaded
another section first, a stale index from that section is used.

**Pay.** On the success path, most commands pay p5 to the root player
(0x7a980, then 0xca190 with `100, 100, 0`). Read so far:
- **Pays:** `SURVIVE`, `DISABLE`, `ENABLE`, `COMPARE`, `INCCOUNT`,
  `DECCOUNT`, `ADD_A_LIFE`, `POWERUP_OFF`, `IS_POWERUP_DONE`, `PARKED_ON`, `ARROWCAR`, `ARROWPED`,
  `STEAL`, `IS_PED_IN_CAR`, `CHECK_CAR`, `IS_GOAL_DEAD`, `DESTROY`, `PARK`, `FREEZE_TIMED`, `INC_HEADS`.
- **Does not pay:** `MOBILE_BRIEF`, `BRIEF`, `STARTUP`, `KICKSTART`,
  `POWERUP_ON`, `PED_ON`, `ANSWER`. In the brief commands, p5 is the text key.
- **From AmiGTA1, not read:** `CANCEL_BRIEFING` pays; `P_BRIEF`,
  `P_BRIEF_TIMED` and `MESSAGE_BRIEF` do not.

AmiGTA1 pays on 17 named commands only. GTA's scripts carry a non-zero p5 on
`SURVIVE` 94 times and on `DISABLE` 27 times, so the difference is in the
data. Which commands pay is to be read case by case as each is ported.

## Commands read so far

- **`ADD_A_LIFE`** increments the player's lives byte unless it is 99 or 255
  (endless lives). In every case it pays p5 and advances by p2.
  DOSBox-X probes starting at four lives reached 98, 99 and 99 after 94,
  95 and 96 calls. With the `itstantrum` cheat the byte stayed at 255.
  A jump over a `DONOWT` paid 37 points and reached a 100-point reward
  with both ordinary and endless lives.
- **`DONOWT`** (and `DRIVEON` and the two `XXXX` entries): the empty case.
  The process stays on the command.
- **`INC_HEADS`** pays p5 and advances by p2 at every wanted level.
  From zero, one or two heads, p1 values 1–3 request that many additional
  heads, capped at four. Other values request four. The command sets heat
  to one above the target city's threshold and reports one firearm crime,
  which adds another point of heat. From three heads it sets heat to zero
  before reporting the crime, leaving one heat and zero heads. At four it
  skips both writes. In the DOSBox-X Liberty City probe, consecutive
  increments of 2, 1, 1 produced heat values 253, 353 and 1. After
  `BANK_ROBBERY`, an increment paid 37 and preserved all 1,000 heat.
- **`FREEZE_TIMED`** replaces the player's signed countdown at 0x3ba5f1
  with p1, pays p5 and advances by p2. Positive values decrease once per DOS
  frame, including the frame that runs the command. A DOSBox-X probe that
  set 25 every frame consistently read back 24. A second probe replaced a
  running timer with 3, and another held −7 until a later command overwrote it.
  On the get-in test map the player walked the same distance as the zero-duration
  control and boarded the Bulldog with 37 frames still on the timer. In a
  separate run he was back on foot with 61 frames remaining after exiting.
- **`SURVIVE`**:
  - The counter lives in the command's own p3, not in the process, so two
    processes on the same line would share it.
  - The first frame loads p3 from p4. Each later frame counts it down, and
    it moves on when the count reaches 0.
  - That makes p4 + 1 frames, where AmiGTA1 takes p4. It pays p5.
- **`STARTUP`**:
  - It runs once a game, behind a global flag (0x26cf6c). A process that
    reaches it again stays on it for good.
  - It marks p1's trigger as started, puts sound 0 on the timed queue for
    ten frames on (0x10b50(10, 0, 20), see _Timed events_), and moves on
    by p2.
  - Unlike AmiGTA1, it does not clear its process's trigger.
- **`KICKSTART`**:
  - It starts a child at p1's command, or at the next command when p1 is
    0. The child's parent is the root player, and it copies the keep
    class.
  - The current process moves on by p2 without pay.
  - It records its children in a declaration record, and it rewrites its
    own p4 and p5 as it runs:
    1. It searches the records from 1399 downward for a free one, where
       x, y, z and kind are all -1.
    2. It writes that record's index into its own p4 and marks the
       record's kind 100.
    3. It stores the child's slot in the record and writes its own slot
       into its p5.
  - Whatever the script writes in p4 is therefore overwritten: -1 (1,011
    times), 0 (162) or 10452 (once).
- **`KILL_SIDE_PROC`**:
  - It reads the `KICKSTART` named by p1, then that command's p4 record.
  - It ends each of the up to five processes recorded there; ending one
    re-arms its trigger.
  - Then it marks the record 100. AmiGTA1 searches by parent instead.
- **`DISABLE`**:
  - It sets the trigger in p1's handle to state 4. There is no check on
    the declaration's kind: a handle outside 0 to 209 stops the game.
  - It clears this process's trigger, then pays and moves on by p2.
- **`ENABLE`**:
  - Following AmiGTA1, it switches on automatic operation for `DOOR`,
    `BARRIER`, `SPECIFIC_BARR` and `SPECIFIC_DOOR`. Other gate kinds
    are skipped. Door handles and trigger handles belong to separate tables.
  - For other declarations it re-arms the trigger in p1's handle.
    Firing a watch trigger still depends on support for its declaration kind.
  - It pays and moves on by p2.
- **`COMPARE`**: if p1's value equals p4, it pays and takes p2; otherwise
  it takes p3.
- **`INCCOUNT`**: it adds one to p1's value. If p4 is -1 or below, or the
  value is less than p4, it takes p3; otherwise it pays and takes p2.
- **`DECCOUNT`**: it subtracts one. Above 0 it takes p3; otherwise it pays
  and takes p2.
- **`RESET`**:
  - It ends every process in slots 3 to 31 except itself, those waiting
    on `MPHONE` and keep classes 1 and 2.
  - Ending one re-arms its trigger. AmiGTA1 ends them without re-arming,
    so after its `RESET` a permanent trigger stays used up where the
    original's is live again.
  - Then it runs eight clean-up routines:
    - 0x765b0, 0x76490 and 0x766e0 take away the mission's own peds, cars
      and objects (lists at 0x26cfb8, 0x26d468 and 0x26d210), except those
      the routines keep. Every `TELEPHONE` in GTA's scripts has flag 1, so
      no phone is in the objects list.
    - 0xe8460 disables every trigger whose declaration has no flag.
    - 0xe84a0 shuts and turns off every door whose declaration has no flag.
    - 0xfef50 puts the arrow out.
    - 0xe7670 and 0xf20f0 stop sounds (five channels, and four at
      0x3dcca0).
  - Then it pays p5 and moves on by p2.
- **`RESET_WITH_BRIEFS`**: it is not `RESET`. It runs the same loop and two
  more clean-ups (0x102260 and 0x1029a0, which read as clearing the
  briefs), and it skips 0xf20f0. AmiGTA1 treats the two as one.
- **`KEEP_THIS_PROC`**: it sets the keep class to 1, then pays and moves
  on by p2.
- **`KILL_PROCESS`** pays p5 and ends the processes in the named
  `KICKSTART` record, including a sibling added by `NEXT_KICK`. In a
  DOSBox-X control both children stayed live. With opcode 96 the launcher
  survived and the independent caller took p2. A child issuing the command
  itself paid before it ended. If a child had already ended and another
  process occupied its slot, that occupant ended too. A second call on the
  emptied record spared the new occupant and still paid. With a never-run
  target (input p4 = -1) the original exited before the final observation;
  the VM logs and waits. In Mandarin Mayhem, eight calls serve the four
  restaurant collections and one cancels the first-death checks on No Chin’s
  gang. Running the missions end to end also requires `NEXT_KICK`.
- **`KILL_SPEC_PROC`** selects a child from the `KICKSTART` at p1.
  Selector 1 targets its direct child. Selectors 2–4 address additional
  entries, which a plain `KICKSTART` leaves empty. All 36 Liberty City
  calls use selector 0. For example, child 1361 continues to the job-failure
  message after referencing its own `1333 KICKSTART`.
  In a headless original-game run, independent parent/child pairs stayed
  live for selectors 0 and 2–4. Selector 1 ended only the child, even
  when it issued the command itself. Further score and branch checks showed
  that selector -1 and a never-run target both pay p5 and take p2. A child
  selecting itself with 1 also pays before it stops.
- **`ARROW`**:
  - p1 of -1 puts the arrow out (0xfef50).
  - Otherwise it points the arrow at p1's position (0x7acf0, in the
    original's pixels). A position exactly on a block corner is nudged to
    the block's centre. For a `TELEPHONE` that is its block's centre, the
    same as the phone itself. The VM records the current position of the
    player, a live script-created pedestrian or a live script-created car.
    Other targets use their mission declaration coordinates, as in AmiGTA1.
    The marker stays at that point.
  - 0xfee50 sets the target and starts the easing again from 0 (see _The
    arrow_).
  - It pays and moves on by p2.
- **`BANK_ALARM_ON`** allocates the first free one of five sound sources at
  p4's position plus 32 original pixels in x and y. A DOSBox-X probe at
  0x143f44 showed two consecutive 13-byte records for two calls on the
  same declaration. For Liberty City's dummy at (128,141,3), both held
  (8224,9056,192) in 16.16 and an active byte of 1. With a full table,
  the sixth call left the sources in place. The process took p2 in both
  cases, and only the following command's reward appeared in the score. A subsequent `RESET`
  cleared every active byte.
  The audio layer loops level sample 0x46 at the nearest audible bell.
- **`BANK_ALARM_OFF`** silences the slot recorded at +8 of p1's
  declaration. `BANK_ALARM_ON` writes the allocated index there on p4,
  or -1 when full. In DOSBox-X, starting alarms at A, B and A allocated
  slots 0, 1 and 2. Liberty City's `365 BANK_ALARM_OFF 241 0 0 0 0`
  cleared only slot 2. A separate declaration at A's coordinates left
  all three active. The slot number survives OFF: after B reused slot 2,
  another OFF on A silenced it again. OFF pays p5 and takes p2 even
  with no active alarm.
- **`ARROWPED`** reads the pedestrian slot named by p1 and resets the
  arrow's easing. With a handle of -1 it leaves the previous marker in
  place. Both cases pay p5 and take p2. In DOSBox-X, an unspawned
  `FUTUREPED 0 512` selected slot 0. With -1 in place of 0 the fixed
  marker survived. Both runs jumped over a failure label and scored 137
  (37 from the arrow, 100 from the success branch).
- **`PED_ON`** on a `FUTUREPED` makes a mission pedestrian at its original
  pixel coordinates with the declaration's heading and p4's clothing remap.
  Repeating it makes a second pedestrian and replaces the declaration's
  handle. A DOSBox-X run with p5 values 13 and 17 for the two spawns scored
  only the subsequent arrow and success-branch rewards. The VM keeps the
  serial of each temporary spawn for cleanup. Mission NPC boarding and
  changing their AI with `CHANGE_PED_TYPE` are still separate opcode work.
- **`ARROW_OFF`**: it puts the arrow out, pays and moves on by p2.
- **`DOOR_ON`** (0xa293f) and **`DOOR_OFF`** (0xa298f):
  - They read p1's handle as a door record, with no check on the kind, and
    call 0xe8800 or 0xe87a0.
  - While the door is opening or closing (state 2 or 3) these refuse, and
    the process stays on the command.
  - Otherwise the door is turned on or off (see _Doors_), and the command
    pays and moves on by p2.
  - Both commands also operate on specific doors and barriers. The VM uses
    AmiGTA1's opening ranges and vehicle checks. A basic barrier admits any
    car within one block, a barrier requires an emergency model, and a model
    barrier requires the declared model. A specific door (three blocks) or
    barrier (two blocks) checks the named car once it exists and requires
    the declared paint colour when supplied.
  - Following AmiGTA1, `DOOR_ON` advances past the two `DUMMY` declarations
    used in Liberty City section [2], leaving nearby barriers alone.
- **`OPEN_DOOR`** (DOSBox-X probe): p1's declaration holds a door index.
  Opening starts from the first frame even if the door is already opening,
  open, or closing. The command pays p5 and takes p2 in the same frame.
  It works with automatic operation on or off and leaves that setting alone.
  - A probe with one door and a `COUNTER` of 0 opened that door. A counter
    of 18 selected an unused slot and still took p2 and paid. A handle of
    -1 took p3 without pay.
  - An absent declaration label ended the DOS run with a DOS/4GW error.
    The VM logs the command and waits there. It also waits on handles outside
    the 64-slot table other than -1.
- **`CLOSE_DOOR`** (0xa2aa4): p1's door starts to shut, whatever it was
  doing (0xe8580); then it pays and takes p2. With a handle of -1 it takes
  p3. The VM loads the gate animation fields as in AmiGTA1. Specific
  doors use eight frames, while barriers specify their own frame count.
- **`GENERAL_ONSCREEN`** (0xa583b):
  - It tests p1's position (0x7acf0, in whole pixels) against the root
    player's view rectangle (0xcd760, see _The view rectangle_), edges
    included.
  - Following AmiGTA1’s `live_pos`, the VM reads a bound car or player’s
    current position each time and uses declaration coordinates otherwise.
    Mission pedestrians currently use their declaration coordinates.
  - Inside, it pays and takes p2; outside, it takes p3. Liberty City's
    opening gives p3 its own label, so it waits there.
- **`MPHONE`** (0x7d400, see _Phones_): it rings p3 phones, labelled p1,
  p1 + 1 and on, until the player answers one or goes out of reach. It
  never pays. In one section the labels name no `TELEPHONE`.
- **`ANSWER`** (0xa161e, then 0x7b810, see _Phones_): p1's phone rings p4
  times, a ring every 51 frames. He picks it up to take p2; once it has
  rung out it takes p3. It never pays.
- **`MOBILE_BRIEF`**: it shows text p5 to the root player (0xf1cd0) and
  moves on by p2. A p2 of -1 ends the process through the routine that
  re-arms its trigger.
- **`BRIEF`** (0xa1628): it shows text p5, read as a word, by the phone
  (0xf1b70, see _Briefs_) and moves on by p2 without pay. It first reads
  p1's position (0x7acf0) and p3 into the interpreter's scratch
  (0x32a4e8 to 0x32a4fc), and 0xf1b70 rounds p4 / 30 to the nearest 10,
  but the brief box reads none of them. A key below 1000 stops the game
  (error -246).
- **`PARKED_ON`** (0xa34d4, see _Cars_): it makes p1's `FUTURECAR`'s car.
  With a car made, it pays and takes p2; with none, p3. GTA's scripts give
  it a `FUTURECAR` every time, and p4 is always 0.
- **`SPEECH_BRIEF`** (0xa5d86): it shows text p5, read as a word, by the
  talk icon (0xf1d10, kind 4, see _Briefs_) and moves on by p2 without pay.
- **`PARK`** (0x7f1e0, see _Cars_): it waits for a car parked in p1's
  garage, then pays p5 and takes p2. The VM uses the door record for p1,
  including specific doors and barriers. Of the 51 stock calls, 19 name a
  specific door and 32 name an ordinary door.
- **`IS_PED_IN_CAR`** (0xa4c40): if p1's ped is in a car (its +0x66 is 6
  or 7) and, with p4 above -1, the car's model (+0x22) is p4, it pays and
  takes p2. Otherwise, or with a handle of -1, it takes p3. GTA's scripts
  name the `PLAYER` in all but 24 uses (`FUTUREPED`s, once a `DUMMY`).
  These declarations have no bound ped in the current VM, so they take p3.
- **`CHECK_CAR`** (0xa309a): if the root player is in a car (his state 0)
  and it is p1's, and with p4 above -1 the car's colour (+0x23b) is p4, it
  pays and takes p2; otherwise p3. Liberty City command 4084 asks for
  colour 3 after directing the player to a `SPRAY 3` shop. Colour 0
  selects the base paint. The VM compares the fleet serial and reads the
  current paint on each visit. A declaration without a bound car takes p3,
  including the single `HELLS` target while its bike is unspawned.
- **`IS_GOAL_DEAD`** (0xa5658): if p1 has no health left (0x7af40), it pays
  and takes p2, otherwise p3. 0x7af40 gives, by p1's kind:
  - a car's (`CAR`, `PARKED`, `MODEL`, `ESCORT`, `ESCORTED`, `STOPPED`,
    `HELLS`): 0 once its record is gone (+8 is -1), otherwise 100 less its
    damage (+0xf7), down to 0;
  - a person's (`PED`, `PLAYER`, and kind 99, which reads as a person a
    command made): 0 once his +0x52 is set or his +0x66 is 5, 23 or 24,
    otherwise his health (+0x44);
  - every other kind's: 100. So a `FUTURECAR` or `FUTUREPED` not yet made
    is alive.

  The VM takes p3 for a declaration without a bound entity, as in AmiGTA1.
  A bound car whose fleet record has disappeared takes p2 and pays. It shares the following death rules
  with `DESTROY`:
  - a pedestrian spawned by `PED_ON` (or rebound by `PED_OUT_OF_CAR`) is dead
    once shot, run down, burnt or gone;
  - a seated driver bound by `GET_DRIVER_INFO` is dead once his car is.

  In GTA's 925 calls, `p1` names a `FUTUREPED` that `PED_ON` spawns 569
  times, so most of the scripts' "is he dead yet" checks are on people. The
  144 `PED` declarations are never spawned by gfa-sim, so they still take
  `p3`.

  **The killer.** With `p4` above 0, a spawned mission ped must also have
  been killed by `p4`'s declaration: the `PLAYER`, or another spawned ped.
  Player, car and seated-driver targets ignore `p4`.
  - gfa-sim records the killer of each named ped (`Peds::killers`, by
    serial; the original keeps it on the ped). The latest fatal cause wins:
    - the player: his bullets, flames and blasts, and running a ped down;
    - a ped: that ped's bullets and flames.
  - Trains, burning wreckage and drowning record nobody. Neither does a blast
    set off by a ped's rocket, because the blast does not know its shooter.
  - A killer nobody has bound, and a seated driver as the target, never
    match.
  - Only four stock calls use a killer, all in Vice City [102]:
    - `23560`, `23672` and `23680` wait for the `PLAYER`, 85, to kill made
      peds 11810 and 11800;
    - `23620` waits for 11800 to kill 11810.

    All four name their own label in `p3`, so they keep waiting. Twelve
    calls have `p4` = -1, which asks nobody.
  - `World::checkpoint` saves the killers in their own `KIL1` tail. Older
    checkpoints load with no killers recorded. State hashes include the
    killers only once a named ped has died, so earlier runs hash as before.
- **`DESTROY`** (from AmiGTA1: `IS_GOAL_DEAD` without the killer test, with
  `p4` as a timeout):
  - On arrival the state becomes `p4 + 5` if `p4 > 0`, otherwise 0 (as for
    `STEAL`).
  - Once `p1` is destroyed, it pays `p5` and takes `p2`, even on the expiry
    frame. A target is destroyed when:
    - it is the player and he has no health left;
    - it is a bound car that is written off or gone;
    - it is a pedestrian spawned by `PED_ON` (or rebound by
      `PED_OUT_OF_CAR`) who is dead or gone.
  - The VM has no pool slot for a driver bound by `GET_DRIVER_INFO`, so he
    counts as dead once his car is written off or gone. A probe has not yet
    checked this.
  - Until then, with `p4 > 0` it takes `p3` after `p4` frames (arrival frame
    included). With `p4 ≤ 0` it waits indefinitely. An unbound target (an
    unspawned `FUTURECAR` or `FUTUREPED`, or a `TARGET`, `TRIGGER` or `DUMMY`
    nothing has bound) keeps it waiting.
  - GTA's 452 calls name 266 `FUTUREPED`s, 159 `FUTURECAR`s, 19 `DUMMY`s
    (drivers and `GET_CAR_INFO` cars), 5 `TARGET`s (`PIXEL_CAR_ON` cars), 2
    `PARKED_PIXELS` and 1 `TRIGGER`.
  - `p4` is 0 in every call but `[203] 2200 DESTROY 741 0 2200 750 0`, which
    restarts its own 750-frame wait.
  - 386 calls set both `p2` and `p3` to 0, so the command must wait rather
    than fall through. The 60 calls with `p3 = -1` therefore never end their
    process while the target lives.
- **`ARROWCAR`** (0xa2306): if p1's handle is not -1, the arrow follows
  that car (0xfedd0, see _The arrow_). It does not check the kind, so a
  `FUTURECAR` not yet made would have its model read as a car. Then it
  pays and moves on by p2. The VM follows AmiGTA1 in changing the marker
  only when the declaration has a bound car.
- **`STEAL`** (0x7bea0):
  - On arrival the state becomes p4 + 5 if p4 > 0, otherwise 0, as for
    `IS_POWERUP_DONE`.
  - Once the process's player is at the wheel of p1's car, it plays sound
    17, pays and takes p2. 0xee930 asks that the car's driver (+2) is his
    ped, the ped is in a car (+0x66 6 or 7) and alive (+0x44), and its
    sprite (+0x17) is 0 or 127 and up. In the probe (see _In a car_) that
    held from when the door shut behind him.
  - Until then, with p4 > 0 it takes p3 p4 frames after arriving (that
    frame included), even while the declaration has no bound car. With p4 ≤ 0 it waits for good, where
    `IS_POWERUP_DONE` takes p3 at once.
  - GTA's scripts give it `FUTURECAR`s, `PARKED` and `HELLS` cars, and
    `DUMMY`s; p4 is 0, 100, 200 or 3000.
- **`POWERUP_ON`** (0xa262f):
  - It reads p1's `POWERUP`: the kind at +4, the amount at +8, and the
    position through 0x7acf0.
  - It calls 0xd7c10(kind, amount, x << 16, y << 16, (z << 16) − 1),
    which makes the crate (see _Crates_ below).
  - It moves on by p2 without pay, whether or not a crate was made.
  - All 1,092 single-player calls name a declared `POWERUP`. In sections
    [102] and [103], 56 of those declarations have the flag touching the
    opening parenthesis, as in `9000 1(122,155,1) POWERUP 13 0`.
    For a missing label in a custom script, the VM uses declaration record 0.
  - AmiGTA1 also refuses a second crate on the same `POWERUP`; the
    original makes one.
- **`POWERUP_OFF`** (0xa26ae): it takes away the first crate record at
  p1's exact x and y (0xd7fd0), whether or not there is one. Then it pays
  and moves on by p2.
- **`IS_POWERUP_DONE`** (0x881a0):
  - On arrival the state becomes p4 + 5 if p4 > 0, otherwise 0.
  - If the crate at p1's place is gone (0xd8060 finds none), it pays and
    takes p2.
  - If it is still there and p4 > 0, the state, a signed word, counts
    down, and p3 is taken when it reaches 5. That is p4 frames, counting
    the arrival frame.
  - If it is still there and p4 ≤ 0, it takes p3 at once. AmiGTA1 waits
    for ever instead.
  - For kind 15 it plays sound 12 (0x16870) when it takes p3. Sound waits
    for M8.

## Triggers

Triggers are 29-byte records at 0x3db2e8, at most 210 of them. A
declaration that makes a trigger holds the record's index in its handle
(record +4).

**Making them** (0xe8340). The records are numbered in load order, and
every one starts armed:

| Offset | Holds                                                                  |
| ------ | ---------------------------------------------------------------------- |
| +0     | state: 0 firing, 1 armed, 2 waiting, 3 started, 4 disabled             |
| +4     | type, 0 to 33                                                          |
| +8     | the line to start (a `TRIGGER`'s first number)                         |
| +0xc   | -1, or the third number for types 0xa, 0xb, 0xe, 0xf, 0x10, 0x13, 0x15, 0x18, 0x19, 0x1b to 0x1e and 0x21 |
| +0x10  | the block, as three bytes                                              |
| +0x13  | the radius (a `TRIGGER`'s second number)                               |
| +0x17  | the delay: an armed trigger with one calls 0x10b50 first and waits in state 2. Types 0x1d and 0x20 skip this. 0 for the types listed at +0xc |
| +0x1b  | the process to end when it fires (`SET_KILLTRIG`), -1 at first        |
| +0x1c  | the declaration's flag                                                 |

**Which kinds make which type.** This was read from each case of the
loader's switch (0x798ea) and the helpers those cases call.

| Type | Declaration kind | Type | Declaration kind |
| ---- | ---------------- | ---- | ---------------- |
| 3    | `SPRAY`          | 19   | `MIDPOINT_MULTI` |
| 4    | `TRIGGER`        | 20   | `FINAL_MULTI`    |
| 8    | `BOMBSHOP`       | 21   | `DUM_PED_BLOCK_TRIG` |
| 9    | `CARTRIGGER`     | 22   | `MOVING_TRIG_HIRED` |
| 10   | `ONETRIGGER`     | 24   | `CARBOMB_TRIG`   |
| 11   | `MOVING_TRIG`    | 25   | `DAMAGE_TRIG`    |
| 12   | `MPHONES`        | 26   | `GUN_TRIG`       |
| 13   | `PHONE_TOGG`     | 27   | `GUN_SCREEN_TRIG` |
| 14   | `DUM_MISSION_TRIG` | 28 | `CARDESTROY_TRIG` |
| 15   | `CORRECT_MOD_TRIG` | 30 | `PEDCAR_TRIG`    |
| 16   | `CORRECT_CAR_TRIG` | 31 | `CANNON_START`   |
| 17   | `CLOCK_START`    | 32   | `CARSTUCK_TRIG`  |
| 18   | `CLOCK_STOP`     | 33   | `ALT_DAMAGE_TRIG` |

`CARWAIT_TRIG` takes its type from the declaration it watches (0x79030),
which has not been read. The doors make no trigger.

**Other loader cases:**
- `COUNTER`, `TARGET` and `FUTURE` (0x79b5d) keep their first number at
  +4 and their second at +8.
- `POWERUP` (0x79db3) does the same: the kind at +4, the amount at +8. It
  makes no crate. A crate exists only once a `POWERUP_ON` names it.
- `FUTURECAR` shares `POWERUP`'s case: the model at +4, the turn at +8. Its
  car exists only once a `PARKED_ON` names it.
- `PARKED` (0x76bf0) makes its car at once, as `PARKED_ON` does (see
  _Cars_).
- `MISSION_COUNTER`, `SECRET_MISSION_COUNTER` and `MISSION_TOTAL` keep
  their first number in both, and also in globals (0x2d2600 to 0x2d2610).

**The scan** (inside 0xf3800) takes the triggers in record order and skips
disabled ones. For each trigger it checks every player:
- **His state.** It reads the player's state (his record +0xb9, 0x31 into
  the player part). In state 0 he is in a car, whose position is used; in
  state 2 he is on foot (the position switch at 0xcdb40 reads the car for
  0 and the ped for 2). A player in state 1 is skipped for every trigger.
  A probe found state 2 while he got in and out of a car, so that is not
  state 1 (see _In a car_); what is has not been read.
- **The range test** compares blocks, inclusively. The player's block (his
  position >> 22) must lie within the trigger's x−r to x+r and y−r to
  y+r, so a radius of 0 is the trigger's own block. AmiGTA1 rounds 0 up to
  1 and measures from the block's centre.
- **Per type.** Some types first pass a check of their own (the switch at
  0xf41cc). Type 4 has none, so a `TRIGGER` fires on foot or in a car.
- **Firing.** An armed trigger in range goes to state 0. Any trigger in
  state 0 then runs its type's case (the switch at 0xf594a), in range or
  not, so a trigger whose case leaves it in state 0 runs every frame.
  Type 4 starts its line with the player as parent, which marks it
  started, and records the new process (0x76970).
- **The kill link.** After the case, if the trigger's kill link is set
  (and its type is not 0x21), that process ends too.

**`MPHONES` (type 12):**
- Its line is its first number and its radius its second.
- Its check (0xf4075) skips a player driving a car of model 47. A trigger
  still in state 0 from the frame before is put back to armed and skipped.
- Its case (0xf4fec) does nothing while a phone rings (0x3dcbb8) or the
  root player's phone lock is on (0x76ad0 reads 0x2d24f0). The trigger
  stays in state 0, so the check re-arms it on the next frame and it can
  fire again on the frame after. Otherwise it starts its line, as type 4
  does, and goes to state 3.

**`PHONE_TOGG` (type 13):**
- In place of a line it holds the trigger of the `MPHONES` its first
  number names; its radius is its second number.
- It has no check. Once the player first comes within its radius it stays
  in state 0, so its case (0xf5053) runs every frame until a `DISABLE`.
- The case re-arms its `MPHONES` (state 3 to 1) while the player is within
  its radius but more than 3 blocks from it on either axis.

The other 31 types have not been read one by one yet.

**`ENABLE`'s per-kind routine** (0x7aa60) does nothing for most kinds,
including `TRIGGER`, `MPHONES`, `PHONE_TOGG`, `CARTRIGGER`, `SPRAY` and
`COUNTER`; for those, `ENABLE` only re-arms. It has work of its own for
these kinds, which are not read yet:
- the doors and gates;
- `ONETRIGGER`, `MOVING_TRIG` and `DUM_MISSION_TRIG`;
- `CORRECT_CAR_TRIG`, kinds 45 to 58, and the watch triggers from 59 to
  69.

## Crates

The crate records are at 0x3baafc: 256 of them, 28 bytes each. Each holds
x, y, z, the object (-1 when the record is free), the state (1 a crate,
2 the item), the kind and the amount.

**Making one** (0xd7c10):
- It takes the first free record. It does not look for a crate already on
  that place.
- A kill frenzy (kind 14) is made as its item, object 0x5f, in state 2,
  with no crate under it. Every other kind is made as a crate (0x54).
- The object routine (0xae040) makes nothing for a block outside 1 to 255
  or a height outside 1 to 5.

**Where it stands.** `POWERUP_ON` passes the block's corner (block × 64 in
the original's pixels). In a DOSBox-X probe (the `weapons_ammo` arena),
the crates stand in line with the player, who starts at the block's
centre. gfa-sim puts them at the centre.

**What a crate holds when it opens** (the table at 0xd7ce8):

| Kind     | Object | Kind | Object |
| -------- | ------ | ---- | ------ |
| 1 to 4   | 0x4e to 0x51 (the guns) | 11 | 0x64 |
| 6        | 0x61   | 12   | 0x62   |
| 9        | 0x65   | 13, 15 | 0x63 |
| 10       | 0x60   |      |        |

Kinds 0, 5, 7, 8 and 14 hold nothing. gfa-sim gives speed for 7 and 8,
which GTA's data never uses.

**Liberty City's start.** The level declares 151 `POWERUP`s, 32 of them
kill frenzies. The opening's block at 30000 puts out 89: 73 crates and
frenzies 1 to 16, standing loose. The others wait for the jobs that name
them, and frenzies 19, 22, 25 and 31 are never put out in section [1].

## Dock cranes

Each `CRANE` declaration places a gantry. A `GTA_DEMAND` refers to a gantry
by its zero-based position among the crane declarations. The `CRANE` command
uses declaration labels for both the gantry (p1) and its delivery bay (p4).

The VM follows AmiGTA1's dock handlers in `gta_script_run.c` and
`gta_main.c`. The crane waits for the driver to leave the offered vehicle,
then lifts that same vehicle and pays when it reaches the hold. The export
price uses the style's value for that dock, damage, and the number of cars
of that model already aboard. A full six-car hold clears when the player
moves away. A refused or lost car takes p3.

`DO_GTA` registers the dock, model, paint and quantity from p1's demand
declaration. A matching delivery reduces the outstanding quantity. When it
reaches zero, the waiting process pays p5 and follows p2. In Liberty City
section 1, label 1509 orders two taxis of any paint at New Guernsey.
The second delivery pays the 20,000-point job reward in addition to its
export price. The simulation's chapter-data regression starts at briefing
label 1500 and exercises both deliveries.

## Doors

The door records are at 0x3da9e5: at most 64, 36 bytes each, counted at
0x3dcab4. A 65th door stops the game. The loader's `DOOR` case (0x79bb9)
makes one (0xe7e10, then 0xe8600 with radius 2, then 0xe87a0) and keeps its
index in the declaration's +4:
- **+4, the state:** 0 open, 1 shut, 2 opening, 3 closing. It starts
  shut.
- **+8:** 1 when the door is off, 0 when on. Every door loads off;
  `DOOR_ON` turns it on (0xe8800) and `DOOR_OFF` off (0xe87a0). Both refuse
  while it opens or shuts.
- **+0xc:** its range, in blocks (2 for a `DOOR`).
- **+0x10 to +0x16:** its facing and its declared block.
- **+0x17, +0x1b:** the first frame of its animation and how many frames
  (8 for a `DOOR`).
- **+0x1f:** its check type (0 for a `DOOR`). 0xe8650, 0xe86c0 and 0xe8730
  make types 2, 5 and 3 for the other door kinds, whose loaders are not
  read.
- **+0x26:** the declaration's flag, which `RESET` reads. `RESET`'s
  clean-up (0xe84a0) marks a door without one shut and off, and leaves its
  animation and the map as they are.

**What a `DOOR` is** (0xe74d0, then 0xe7e10). Its numbers are its facing,
the first frame of its animation and a floor tile:
- **The facing** (the first number; 0xe74d0 passes 0 to 3, stops on 4 and
  reads any other as 0) puts the door on the declared block's west (0),
  east (1), north (2) or south (3) edge.
- **The face.** The door gets a block animation (0x120d0) showing its first
  frame (0x12410), and 0x69ac0 writes that animation's slot into one face
  as its tile. The block is flagged 0x80 (0x69670), so it is drawn flat:
  - facing 0: the declared block's east face, which a flat block draws on
    its west edge;
  - facing 1: the declared block's east face is cleared and the next
    block east gets the door on its west face, both flagged;
  - facing 2: the declared block's south face, drawn on its north edge;
  - facing 3: as 1, southwards.
- **The floor.** When the third number is not 0 (0xa8430 gives it to
  0xe7e10), it becomes the lid of the three blocks under the door's row,
  one layer down (the tables at 0xe7dec).

**The block animation** (0x53-byte records at 0x142888, stepped by 0x124f0
once a game frame, just before the script). 0x122a0 lays out the frames
forwards and 0x12350 backwards; each shows for 15 game frames. On reaching
the last frame the animation stops and calls the event dispatcher (0x10e60)
with the kind 0x12450 gave it: 2 for a door that has opened (0xe8860:
state 0) and 3 for one that has shut (0xe88a0: state 1). Both play sound
0x26 at the door (0x15e20). An opening or shutting takes 105 game frames,
4.5 seconds.

**The scan's door pass** (the start of 0xf3800, before the triggers). For
each door that is on and open or shut, and each player (his position by
0xcdb40, his car's in a car):
- in range (his block within the range of the door's block on both axes)
  and shut: if he passes its check type (the table at 0xf36b0), the door
  opens (0xe84e0). A `DOOR`'s check (type 0) is that he is in a car, his
  state 0. Others want an emergency vehicle (models 4, 5, 15, 16, 32 and
  44, or a car whose +0x34 is 14), a given car in a given colour (+0x21,
  +0x23), a given model, or the mission's car.
- out of range and open: unless a player is in the doorway (0xe8900: on
  the declared block, or up to 3 blocks behind it on its axis), it starts
  to shut (state 3): the animation runs backwards (0x12350, 0x12450) and
  0xe7d30 runs (not read).

**Opening** (0xe84e0): state 2; the declared block becomes field (0x69450
with 0x40), and the animation starts forwards (0x122a0 with 15). **Shutting**
from a command (0xe8580, for `PARK` and `CLOSE_DOOR`): state 3 and the
animation backwards from its last frame, whatever the door was doing.

AmiGTA1 (`gta_main.c`, `doors_build`) models the same door from research
notes, and agrees with all of the above that was checked: a thin wall on
the door's edge, solid while shut, the declared block field once it opens.

**In gfa-sim** (`gfa_sim::mission::Door`, `ScriptWorld::door_build`):
- The world makes each door in its map when the mission starts
  (`SimMap::set_block`, which gives the edited cell a column and record of
  its own): the flags, the cleared face and the floor, as above.
- The door's face is left empty in the map, and the renderer draws it on
  its edge with a tile of its own past the style's, which the tile
  animation table points at the door's frame now (`CityMesh::
  build_with_doors`, `TileAnimator::set_door`).
- Its wall is a thin wall in `SimMap` (stopping people, cars and shots),
  cleared when the door starts to open and put back when it starts to shut,
  as AmiGTA1 does. The original's collision with the door's face has not
  been read, so a car can roll through a door still opening.
- The record, the door pass, the animation and its timing are the
  original's.

Liberty City's opening turns on the seven bomb shop doors (31500 to
31560). Before that, no bomb shop opens.

## Phones

**The phone** (the loader's `TELEPHONE` case, 0x76da0):
- It moves the declaration's position to its block's centre, in pixels
  (block × 64 + 32; height × 64). The position reader (0x7acf0) returns
  that for the kind.
- It makes object 0x28 there (0xf1990), turned by the second number
  (1024 steps a turn). Its handle (+4) holds the object, and +8 the first
  number when above 0 (otherwise -1).
- A phone without a flag also goes in the mission's objects list. Every
  `TELEPHONE` in GTA's scripts has flag 1.
- Its frames: 0xf1b10 sets 1 (still) or 3 (ringing), and 0xf1dd0 swaps 2
  and 3 at each ring.

**`MPHONE`** (0x7d400), for the root player:
1. While his phone lock (0x2d24f0) is on, it does nothing.
2. **Arriving** (state 1), the state becomes 0. If no phone is ringing
   (0x3dcbb8), the phones ring: the flag is set, p4 becomes 25, and each
   phone with a handle goes to frame 3.
3. **Each frame** p4 counts down by one.
4. **Out of reach:** if the player is more than 15 blocks from the first
   phone on either axis (0xf1900: his car's block when in one), the
   phones go still and the flag clears. The process frees its slot
   without re-arming its trigger.
5. **Each phone in turn:**
   - At p4 0 and at -10 each phone with a handle rings (0xf1dd0).
   - The phone is answered if four things hold:
     - he stands within 16 pixels of it on both axes (0xf17a0, the ped's
       own position);
     - it has a handle;
     - his lock is off;
     - his ped's +0x66 is not 6 or 7, which reads as not in or at a car.
6. **The rings:** a ring at 0 sets p4 to -1, and one at -10 sets it to
   25. So two rings, ten frames apart, every 36 frames.
7. **Answering** (0x7d700):
   - The phones go still, and every other process ends as for `RESET`.
   - The clean-ups run: `RESET`'s, without 0xf20f0, and with the two
     brief routines.
   - The process moves on by p2, then forward by the phone's place in the
     list, so each phone leads to its own line.
   - The answered phone's handle becomes -1, so it never rings again.
   - The ringing flag clears.
   - The lock goes on, and an event clears it 250 frames later.

**`ANSWER`** (0x7b810): one phone, p1, rings for him alone, and the job
waits for him to pick it up. Liberty City's second job is called this way
(`210 ANSWER 72 0 420 10 2500`).
1. **Arriving** (state 1): the state becomes p4 + 10, the count of rings to
   go. The phone shows frame 2 (0xf1b10), 0xf1f80 runs on it (not read),
   and the command writes 1 into its own p5, which it uses as a flag from
   then on. So p5 is never pay.
2. **The rings:** the process's second counter (see _Processes_) waits out
   the frames between them. At 0 the phone rings (0xf1dd0: its frame rocks
   between 2 and 3, and the ring sounds), the counter is set to 50, and the
   state goes down by one, so there is a ring every 51 frames. The ring that
   brings the state to 10 is the last: the phone goes still (0xf1b10 with
   1, then 0xf20a0, not read), and the process takes p3. So p4 is the
   number of rings: 10 of them last 460 frames, about 20 seconds.
3. **The answer**, each frame, ring or not: he stands within 16 pixels of
   the phone on both axes (0xf17a0), and his ped's +0x66 is not 6 or 7.
   The phone goes still as above, and the process takes p2.
4. Unlike `MPHONE`, it keeps the phone's handle, and it neither reads nor
   sets the phone lock or the ringing flag.

For a phone with a number (its +8 above 0), while the flag in p5 is still
1, 0xeedd0 is asked each frame about him and that number less one (not
read). If it gives anything but 1, the flag clears for good, and he cannot
pick up on that frame. From then on, an answer on a ring's frame takes p3
instead of p2; one between rings still takes p2. All 47 `ANSWER`s in GTA's
scripts name a `TELEPHONE` whose first number is 0, so none of this runs.

In gfa-sim (`Vm::answer_call`), all of this but 0xf1f80 and 0xf20a0. For a
phone with a number, the process waits, logged. The arrival counts in the
second counter, which `Proc::x2` keeps as the original's does.

## Timed events

0x10b50(frames, kind, value) puts an event on a queue at 0x142880, kept
in order of when it is due. Once a frame, just before the script, 0x10ed0
runs the events due at the clock (0x1427a0), then moves the clock on by
one. A new event goes before others due at the same time. The handlers
are a switch on the kind (0x10eac):
- **Kind 0** (0x9f7d0) by value: 20 plays sound 0 (from `STARTUP`), and
  50 to 53 clear that player's phone lock (from `MPHONE`).
- **Kind 4** (0xf6010) is a trigger's delay. It has not been read.

## In a car

A DOSBox-X probe (`tools/dosprobe/scripts/mission_incar.probe`, on the
`getin` overlay) dumped RAM while the player got into the Bulldog and out
again. What the commands read:

| When                               | Ped +0x66 | Ped +0x72 | Ped +0x17 | Car +2 (driver) | State (+0xb9) |
| ---------------------------------- | --------- | --------- | --------- | --------------- | ------------- |
| on foot, walking to the door       | 2         | 2, then 18 | his sprite | -1            | 2             |
| sat down, the door swinging shut   | 7         | 17        | 0x1a, 0x1f | his ped         | 2             |
| the door shut                      | 7         | 17        | 0         | his ped         | 0, +0xbd the car |
| getting out                        | 7         | 19        | his sprite | -1              | 2             |
| out                                | 2         | 2         | 0x88      | -1              | 2             |

His state (record +0xb9, read by 0xcdd80) is 0 only at the wheel with the
door shut; getting in and out it is 2, on foot, and his ped's position
counts. So the trigger scan places him by his ped then, not skipping him.
gfa-sim's door shuts when `door_tick` runs out. State 1 was not seen; its
writers are not read.

## Briefs

0x1023d0(kind, key, time, player) shows text `key` to `player` if he plays
on this machine (0xc9580). It writes the key's decimal digits (0x10fd8d),
looks them up in the text file (0xf8e50) and copies the text out. Then it
switches on the kind (the table at 0x1023ac). The routines that call it,
and the live command that calls each (the dead copies call them too):

| Routine | Kind | Live command    | What 0x1023d0 does                               |
| ------- | ---- | --------------- | ------------------------------------------------ |
| 0xf1c00 | 0    | `P_BRIEF`       | 0x102ec0, not read                               |
| 0xf1b70 | 1    | `BRIEF`         | the brief box, icon 0 (the phone)                |
| 0xf1c90 | 2    | `P_BRIEF_TIMED` | 0x1031d0 with the time, which reads as the pager |
| 0xf1cd0 | 3    | `MOBILE_BRIEF`  | the brief box, icon 2 (the mobile)               |
| 0xf1d10 | 4    | `SPEECH_BRIEF`  | the brief box, icon 1 (talk)                     |
| 0xf1d50 | 5    | `FRENZY_BRIEF`  | the brief box, icon 5 (the skull)                |

Each routine stops the game for a key below 1000 (error -246). For kinds
1, 3 and 4, 0x15960 also runs (0xe4d20, behind two flags, not read).

The brief box is 0x101f00(icon, text). Its icons are Arrow sprites 11, 10,
12, 14, 13 and 15 for icons 0 to 5 (the table at 0x101ee8), plus the HUD
art's base. Icons 0 to 2 outrank 3 to 5. gfa-app's brief box
(`gfa_app::hud`) came from AmiGTA1 and already uses these sprites in this
order. The VM's briefs go to it through the world's HUD events.

**The pager and the big card: from AmiGTA1.** What kinds 0 and 2 show
(0x102ec0, 0x1031d0) is not read, and nor is `MESSAGE_BRIEF`'s routine or
`CANCEL_BRIEFING`'s. gfa-sim does what AmiGTA1 does (`gta_script_run.c`),
each moving on by p2:
- `P_BRIEF` puts text p5 on the pager at the top left, and `P_BRIEF_TIMED`
  adds p4 seconds counting down beside it. Neither pays. Its keys are
  1500 ("Time left..."), or 2502 and 3502, rows of dots for a bare
  countdown.
- `MESSAGE_BRIEF` puts text p5 on the big card in the middle of the
  screen: 2500 "MISSION COMPLETE!", 2501 "MISSION FAILED!". It does not
  pay.
- `CANCEL_BRIEFING` takes the pager down and pays. Its p1 names the
  `P_BRIEF_TIMED` whose text it ends; AmiGTA1 takes down whatever is on the
  pager, and so does gfa-sim.

Ours, in gfa-app: AmiGTA1's pager goes once its text has scrolled past,
which would take a countdown with it in a few seconds. gfa-app keeps the
pager up while a countdown has seconds left, its text going round again,
until it runs out or `CANCEL_BRIEFING` takes it down. A DOS run of the
second job's call would show what the original does.

## Cars

**Making one** (`PARKED_ON`, 0xa34d4):
1. It reads p1's position (0x7acf0): a `FUTURECAR`'s block, in pixels.
2. 0xedfd0(block, model, turn, p4) makes the car: 0x19ab0 at the block's
   centre, at height z × 64 − 2. If 0x19ab0 makes none, the game stops
   (error -78), so the command's own path for no car is never taken.
3. 0xefd10 then clears the place for it, ignoring the new car:
   - 0xefbf0 and 0xefb60 take away what stands on its block: objects of
     class 3, and of class 1 with +0x62 at 25. These read as people;
   - 0xef8b0 takes away the other cars its box touches, with exceptions
     not read in full (among them models 4, 5, 15, 16, 32 and 42). For a
     long car it does more with the blocks round it, also not read.
4. The car is marked the mission's: +0x12b holds p1, and +0x130 is
   cleared.
5. The declaration becomes a `CAR` (kind 0) whose handle is the car.
6. One without a flag goes on the mission's list of cars (0x26d468,
   counted at 0x26d6c0).

**Its turn.** The map loader makes a parked car from a map object by
handing the object's rotation word (+8) to 0x19ab0 in the same place, so a
script's turn reads as the map's own cars' do. gfa-sim turns both by
`turn / 4` to its 256 steps, as AmiGTA1 does.

**The section's own cars.** The loader makes a `PARKED` car the same way
(0x76bf0). It clears the place first, then makes the car, then the kind
becomes `CAR`. Liberty City declares nine, among them `293` beside the
player's start (`294 PLAYER 293 256`).

**Parking one** (`PARK`, 0x7f1e0). Each player has a car being parked
(0x26d6cc, -1 for none). The first time the root player is in a car (his
state 0), that car becomes it. While the process is below state 3, he must
stay in it, or the command waits. Then, by the process's state:
1. **Arriving.** The car's +0x1c is 5 and +0xbb 1. For a `PARK` without
   p3, if the car is within the process's trigger's area, 0xcd7f0 runs
   for the player (not read). The state moves on.
2. **Driving in.** p4 (0 to 3) names the side the car comes in from (the
   table at 0x7f1b4). The car must be inside the door's block by half its
   length (32 pixels, or 64 for a long one), no more than 3 blocks past it,
   and within 64 pixels of its line. Then:
   - the game takes the car over: its +0x1c is 5, or -5 when it faces the
     way in (0xef020 reads its heading in quarters: 2 north, 1 south, 4
     east, 8 west), and +0xa, +0xb1 and +0xbb are set as for the car's own
     control code, which is not read;
   - if he is at the wheel, he is made to get out (0xcf850) and walk to a
     point just outside the door, facing it: from the door block's corner,
     (32, 74), (-10, 32), (32, -10) or (74, 32) pixels for p4 0 to 3, the
     turns at 0x132ba8 (0, 768, 512, 256).
3. **In.** While the car is still short of the door's block, it is pushed
   in at 10 (-10 facing out). Once he is out of the car (his ped's +0x66
   is no longer 7), the door shuts (0xe8580), the car stops and is no
   longer the mission's (+0x12b -1), an event of kind 0 for the car goes
   on the timed queue for 10 frames (0x10b50 with 200 + the car), the
   command pays p5 and takes p2, and 0xcdea0 and 0x759a0 run for the player
   (not read). The event (0x9f863) takes the car away (0x1eb60) if it is
   still there.

In gfa-sim (`Vm::park`), all of this but three things:
- the car's control fields are not set: gfa-sim leaves the car where it
  stopped, which the test above has put inside the door's line;
- he stands at the point at once, on foot, facing away from the door.
  The camera looks back towards it (`ScriptWorld::park_walk_out`).
  The car is put back in the fleet where it stood;
- 0xcd7f0, 0xcdea0 and 0x759a0 are not run.

**`RESET`'s clean-up** (0x76490) takes away each car on the mission's list,
together with its driver, unless a test keeps it (0x1e0f0, not read). One
it cannot take away yet stays on the list.

## The view rectangle

The root player's record (0x3ba478, 0x1a0 bytes a player) keeps his view
in the original's pixels. 0x736d0, and copies of it inlined in the camera
routines, write it each frame:
- +0x30 is the camera's depth. The camera works it out as the mode's
  height (300 for mode 0, from the table at 0x1327a8) less the player's
  height and the zoom, plus 32, and keeps it between 16 and 716. On foot on
  the ground it is 78. The M6B probes found the same field and called it
  the lens (`docs/M6B_PROBES.md`): 80 in a car at rest, rising with speed
  to 240.
- +0x3c and +0x40 are the plane, 284 at rest.
- +0x34 and +0x38 are the view's centre, in whole pixels.
- The rectangle (+4: left, right, top, bottom) reaches
  `(depth + 384) × 160 / plane` pixels either side of the centre and three
  quarters of that above and below, with no edge below 0. At rest that is
  260 and 195, a rectangle of 520 by 390.
- The projection at 0x733a0 shows why it is only roughly the screen: a
  point's depth is its height plus the camera's depth, so the ground is
  nearer than the rectangle assumes. The screen's y is also squeezed to 5/6
  of x (320 by 200 pixels).

gfa-sim builds the rectangle with this formula from its own model of the
camera's two settings (`SimCamera`). That model rests at 80 where the
original has 78 on foot, because it leaves out the player's height. Its
rectangle is therefore a pixel wider either side: 261.

## The arrow

Read in GTA8.EXE and checked against RAM dumps of it in play
(`tools/dosprobe/scripts/mission_arrow.probe`, Liberty City's opening):
- **The state:** two arrows (0x3e73e0 and 0x3e7410, 0x30 bytes apart):
  - `ARROW` sets the first (0xfee50): the target in 16.16 pixels at
    0x3e73e6, what it follows at +0 (1, a fixed point), the margin's kind
    0 at +0x12, the easing (0x3e74f0) back to 0, and on (0x3e74d8).
  - `ARROWCAR` sets it to follow a car (0xfedd0): +0 is 0 and +4 the car,
    with the margin's kind 0, the easing 0, and on. `ARROWPED` sets kind 3 (0xfee10).
    In a DOSBox-X probe a walking pedestrian kept the same arrow slot
    through boarding a car. Once seated (ped state 7), his position was
    (6818, 7641) with the player at (6816, 7840). The VM regression test
    reproduces the captured arrow object's 16.16 coordinates. Other setters
    set the second arrow or the margin's kind; the commands that use them
    are not read.
  - 0xfef50 clears it.
- **What it points at** is read each frame (0xfefe0), by +0: 0 a car's
  position (0x1aa50), 1 the fixed target, 3 a ped's (0xc5c50), 4 a
  player's (0xcdb40). 2 stops the game.
- **Each frame** (0x105f9b) the arrow is placed and drawn (0x3e74e0)
  unless its target's position equals the player's, z included. In a car
  his position is the car's, so an arrow on the car he drives is not
  drawn, and gfa-sim tests that. Standing on the ground he is at 254 and a
  declaration's z is 256, so a fixed point never passes the test, and
  gfa-sim leaves it out there.
- **Where it stands** (0xff0e0):
  - The arrow is an object (0x3e7428) on the line from the player to the
    target, at the player's z.
  - Its angle is 0x1040e's: 1024 steps a turn, 0 north, 256 west, 512
    south, 768 east, so it grows counter-clockwise on screen. 0x1040e
    divides the y difference by the whole pixels of the x difference and
    searches a 256-entry tangent table (0x1039c). The sine table at
    0x1934a4 has 1280 entries, so the cosine is the sine read a quarter
    turn on. Both are built at run time. The dumps match
    `trunc(sin(2πi/1024) × 65536)` and `trunc(tan(πi/512) × 65536)`, with
    tan exactly 1.0 at 45° (`gfa_fixed::dos_trig`).
  - It stands `ease + margin + depth / 4` pixels out:
    `x − sin(a) × r`, `y − cos(a) × r`. The margin is 32 for kind 0, 38 for
    1 and 32 + 6 × (n + 1) for 2.
  - While the target is in the view rectangle, the easing value grows by 8
    a frame until the arrow would pass a point the margin short of the
    target, measured on the longer axis. Then it is set to stop the arrow
    there. Close to the target it goes below 0, and the arrow comes in to
    the player. Outside the view it shrinks by 8 a frame, down to 0.
  - In the dumps the target was `137 TARGET` at (7935, 8736), out of view.
    The player stood at (6752, 7648) on foot (depth 78), and the arrow
    stood at angle 646, 51 pixels out, to the 1/65536 pixel. gfa-sim gives
    the same, as its tests check.
- **Its sprite:** `[0x3dddc0] + [0x3e6e90]`. The first is the Arrow
  category's base, 0, because it is the style's first category (0xf7c60).
  The second is set when the fonts are loaded (0xfda00): 24 with font set
  2, otherwise 0. GTA8.EXE loads only set 1 (0xf84b2), so it draws Arrow 0,
  12 by 10 pixels. The G24 styles have a second set of HUD art from 24 on,
  whose arrow is 20 by 28. gfa-app uses that set and the `*2.FON` fonts
  with a G24 style, so it draws Arrow 24 by the same rule.
- **Drawing:** 0xf6cc0 draws it over everything, its art (pointing north)
  turned counter-clockwise by its angle, centred on it. In a game for
  several players it is also recoloured (0xf7250). 0x186ebc must be set; it
  was 1 in play, and gfa-sim takes it as always on.

## The port so far

`gfa_sim::mission::Vm` follows this file. The game runs it from the start
of every level (`gfa_app::game::Game::new`), and test scripts turn it on
with `# mission: on`. When it starts, the crates the world put out from
the level's `POWERUP`s go, and the script's `POWERUP_ON`s make them again
(`World::start_mission`).

- **Ported:**
  - the frame;
  - the slots, parents, states and keep classes, with each player's slot
    starting at command 0;
  - the crate records, with kill frenzies standing loose;
  - the two advance helpers;
  - pay;
  - the check on the points target after every command (the target itself
    waits for the career data, M8);
  - the trigger records in load order;
  - the scan for types 4, 12 and 13;
  - the `DOOR`s: made in the map, opened by the scan's door pass and shut
    behind him or by a command, animated and drawn (see _Doors_);
  - the phones, drawn from the style as object 0x28 in the frame
    `MPHONE` sets, and the phone lock;
  - the timed queue, for the three events the ported commands use;
  - the view rectangle, from gfa-sim's model of the camera;
  - the arrow: placed each frame as 0xff0e0 does, on a fixed point or on
    a car, and drawn from the style;
  - the briefs, shown in gfa-app's brief box, and the pager and big card,
    as AmiGTA1 shows them (see _Briefs_);
  - `ANSWER`'s call, with the second counter it rings by;
  - `PARKED` and `PARKED_ON` cars, which stand in gfa-sim's fleet as the mission's.
    As in AmiGTA1, cleanup releases unflagged cars to traffic, including
    a car the player is entering or driving. A later job can spawn a fresh car
    at the declaration. Clearing the spawn location is still unimplemented;
  - `PARK`, but for the walk out of the garage (see _Cars_);
  - the commands marked done or in part in `MISSION_OPCODES.md`.
- **What the coverage report counts:** a command is done when every use of
  it in GTA's scripts runs as above, and in part when some uses wait.
- **What waits:** a command not ported, and any use of one that gfa-sim
  cannot serve yet. The process waits on it, logged once with the
  section and line. It never takes the success path.
- **Ours:** where GTA8.EXE writes outside its arrays, gfa-sim does nothing
  and logs the line. That covers a start with no free slot (the
  `KICKSTART` child), a trigger index out of range, and a `KICKSTART` with
  no record free.
- **How far Liberty City runs:**
  - **The opening.** Trigger 303 fires on the first frame. Then come
    `SURVIVE`, `ARROW`, `MOBILE_BRIEF` and `STARTUP`, the crate block at
    30000, the `DISABLE`s and the bomb shop doors.
  - **What it starts.** 32000 starts the 8000 block. Line `8011 SCORE_CHECK`
    loops through 8010 until the player has a million points. With the job
    counters clear, it then shows mobile brief 1136 and reaches `8115 PED_ON`.
    Meanwhile 32001 starts the phone arrow at 13 and ends the opening.
    The side processes it started earlier wait on `IS_GOAL_DEAD`.
  - **The phones.** Within 3 blocks of them, line 27's `MPHONE` rings
    them. Answering phone 68 ends the arrow loop and runs `29 RESET`, then
    60 to 65 and the first job at 100.
  - **The first job.** `101 BRIEF` shows 1002 by the phone. `104
    PARKED_ON` makes car 189, model 18, at (167,97), and `106 ARROWCAR`
    points the arrow at it. `108 STEAL` pays 5000 once he is at its wheel.
    Then come `112 MOBILE_BRIEF` 1003 and `120 ARROW` at the garage door
    (191). Its side processes watch the car (`150 IS_GOAL_DEAD`) and him
    (`430 IS_PED_IN_CAR`). On the garage's trigger, 225, `125
    IS_PED_IN_CAR` and `126 CHECK_CAR` pass, and `130 DOOR_ON` turns the
    door on.
  - **The garage.** On the trigger the door opens for him, the car rolls
    in, and `135 PARK` stands him outside, pays 20000 and shuts the door;
    the car is taken away. `170 CLOSE_DOOR` shuts it again, `175
    SPEECH_BRIEF` shows 1004, `178 DOOR_OFF` turns it off and `190 ARROW`
    points at phone 72 for the next job.
  - **The second job's call.** `205 P_BRIEF_TIMED` puts 1500 on the pager
    with 18 seconds, and `210 ANSWER` rings phone 72 for him. If he picks
    it up, `211 CANCEL_BRIEFING` takes the pager down, `212 POWERUP_ON`
    puts out a kill frenzy crate, and `230 SPEECH_BRIEF` shows 1005. The
    run then spawns pedestrian 252, parks car 253 and starts the bank bell at declaration 241. It then points the arrow at car 253 and waits for the player to steal it.
    If it rings out, `422 MESSAGE_BRIEF` shows 2501 and `475 RESET` puts the phones back for another go.
  - **The train.** At the station, 6120 waits for the player to board and
    saves the train in declaration 506. After mobile brief 1126 and the
    delay, 6160 wrecks that train and pays 50000. The section 2 job uses
    the same commands with declaration 223.
  - **The checks.** `tools/scripts/mission_opening.txt`,
    `mission_crates.txt`, `mission_phones.txt`, `mission_job1.txt`,
    `mission_job2.txt`, `mission_job2_missed.txt` and `mission_train.txt` check this.
- **Next:** the second job's pedestrian boarding (`PED_BACK`) and its bank
  (`BANK_ROBBERY`), and its side processes (`IS_PED_ARRESTED`).
- **Still to read:**
  - the other trigger types;
  - the brief clean-ups (0x102260, 0x1029a0), kinds 0 and 2 of the brief
    routine (0x102ec0, 0x1031d0), and `MESSAGE_BRIEF`'s and
    `CANCEL_BRIEFING`'s cases, which gfa-sim takes from AmiGTA1;
  - for `ANSWER`: 0xf1f80, 0xf20a0 and the check for a phone with a number
    (0xeedd0);
  - `RESET`'s test for keeping a car (0x1e0f0);
  - for the doors: the other door kinds' loaders and which check type each
    gets, the original's collision with a door's face, and 0xe7d30;
  - for `PARK`: the walk out of the garage (0xcf850), the car's control
    fields it sets, and 0xcd7f0, 0xcdea0 and 0x759a0;
  - the timed queue's kind 4;
  - how a `TELEPHONE`'s turn reaches the screen. gfa-app draws it as
    Carnage3D reads the map's objects (clockwise, the art facing south).
    The original turns the arrow's art counter-clockwise. If the phones are
    drawn the same way, a phone turned 0 or 512 is drawn half a turn
    round. It needs a DOS screenshot of such a phone;
  - the score routine's multiplier (0xca190);
  - what taking a kill frenzy does beyond freeing its record. The script
    runs the frenzy once `IS_POWERUP_DONE` sees it gone. Until those
    commands are ported, gfa-sim's stand-in (an endless machine gun for
    1,500 ticks) runs it.
