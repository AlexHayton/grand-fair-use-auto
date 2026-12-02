# Payphone City / Windy City Voice Prompts (`VOCALCOM`)

This guide explains what every voice slot in `campaigns/windy_city/src/audio/vocalcom/` is used for and provides ready-to-use voice profiles and lines for a TTS / AI voice generator (such as ElevenLabs Voice/Speech, OpenAI TTS, PlayHT, or voice acting).

> **Note:** Dedicated speech/voice generators work much better here than sound-effect generators. Keep lines short and punchy (**0.5–2.2 seconds**)—`VOCALCOM` plays on a single voice channel (`audio.is_speaking()`), so overlapping street yells and cop shouts are skipped until the current line finishes (except announcer cues with `cut = true`, which interrupt immediately).

---

## How `vocalcom/` Overrides Work

- **Folder:** `campaigns/windy_city/src/audio/vocalcom/`
- **Total slots:** 71 (`00_voice.wav` .. `70_voice.wav`) — **54 active slots** and **17 unused slots**.
- **Supported formats:** Any standard `.wav` (8/16/24/32-bit PCM or 32-bit float) or `.flac`, mono or stereo, any sample rate.
  - `gfa-tool pack` automatically resamples/downmixes to **8-bit unsigned mono** and trims leading/trailing silence (below `-40 dBFS`) with click-free fades.
  - Naming can be `07_voice.wav` / `07_voice.flac` or simply `07.wav` / `07.flac` (`.wav` takes precedence over `.flac` if both exist).
- **Partial replacement:** Any slot without a custom file keeps its existing placeholder from `campaigns/windy_city/build/audio/vocalcom/`.
- **Existing overrides:** `01_voice.flac`..`06_voice.flac`, `11_voice.flac`, `12_voice.flac`, and `17_voice.flac` are already present in `campaigns/windy_city/src/audio/vocalcom/` (you can replace them anytime if you want cleaner spoken announcer reads).
- **Git tip (matches `SOUND_PROMPTS.md`):** `*.wav` is gitignored, so once you like a `.wav`, convert it to `.flac` and move the `.wav` out:
  ```bash
  f=campaigns/windy_city/src/audio/vocalcom/18_voice
  tools/ffmpeg.sh -y -i $f.wav -c:a flac -compression_level 8 $f.flac
  ```
- **Pack into the game:**
  ```bash
  cargo run -p gfa-tool -- pack campaigns/windy_city
  ```

### Recommended Generation Order

1. **Priority 1 — Active Cop-on-Foot Shouts (`18`, `22`, `26`)**: Triggered every time a CPD officer exits a cruiser (`CopShout { kind: 0x12 }`), one per officer voice.
2. **Priority 2 — Panicked Crowd (`62`..`69`) & Frenzy Cheers (`07`..`10`)**: Heard constantly during shootouts and Kill Frenzies.
3. **Priority 3 — Street Driver Yells (`30`..`50`)**: Heard every time you sideswipe, ram, or steal a car in traffic.
4. **Priority 4 — Remaining Cop Situations (`19`..`21`, `23`..`25`, `27`..`29`) & Announcer Redos (`01`..`06`, `11`, `12`, `17`)**: Complete the 4-line sets for all three cops and optionally upgrade the 9 announcer slots to full spoken TTS.

---

## Voice Personas (Style Prompts to Paste into Your Voice Generator)

### Persona A — 1993 Arcade / Dispatch Announcer (`01`..`06`, `11`, `12`, `17`)
> *Prompt:* Deep, gravelly American male voice, late 30s, dry Chicago grit. Clipped 1990s arcade announcer / underground radio DJ cadence—punchy, cynical, minimal theatrical reverb, dry close-mic studio delivery.

### Persona B — Frenzy Crowd / Street Hype (`07`..`10`)
> *Prompt:* Energetic street bystanders cheering in a rough urban alley. Short, rowdy, spontaneous one-liners, raw and dry without crowd bed background noise.

### Personas C1, C2, C3 — Three Chicago Police Officers (`18`..`29`)
The engine selects `line = kind + (ped % 3) * 4`, giving **3 distinct officer voices** across **4 tactical situations** (`kind` `0x12..=0x15`):
- **Offset `+0` (`18`, `22`, `26`) — Cop exiting cruiser / spotting suspect** *(actively emitted when a cop spawns on foot)*.
- **Offset `+1` (`19`, `23`, `27`) — Pursuit / pulling driver over**.
- **Offset `+2` (`20`, `24`, `28`) — Opening fire / weapons warning**.
- **Offset `+3` (`21`, `25`, `29`) — Arrest / suspect cornered** *(plays without cooldown in `sound.rs`)*.

- **Officer C1 (`18`..`21`) — South Side Veteran Cop:** *Prompt:* Gruff 45-year-old Chicago beat cop, thick Midwest accent, smoker's rasp, shouting sharply over street noise into a cruiser door or shoulder mic.
- **Officer C2 (`22`..`25`) — Tactical Sergeant:** *Prompt:* Sharp, authoritative 35-year-old police sergeant, clipped military-style bark, urgent and loud, zero hesitation.
- **Officer C3 (`26`..`29`) — Young Patrol Officer:** *Prompt:* Adrenaline-spiked rookie Chicago patrol officer (female or high-energy mid-20s male for contrast), fast and urgent, yelling on the run.

### Persona D — 1993 Chicago Street Drivers & Pedestrians (`30`..`50`)
> *Prompt:* Diverse 1990s Chicago commuters, cabbies, delivery truckers, and South Side locals (rotate male/female voices, ages 22–60). Angry, startled, loud yelling out of a car window or from the curb. Dry street voice, no background traffic SFX.

### Persona E — Panicked Street Crowd (`62`..`69`)
> *Prompt:* Genuine sudden panic from everyday city pedestrians hearing gunshots or explosions nearby (rotate male/female voices). Short frantic gasps and shouted warnings—urgent, breathless, raw.

---

## Slot-by-Slot Prompts

### 1. Announcer & Game-State Cues (`01`..`06`, `11`, `12`, `17`)
*Full volume, mono, interrupts any playing street voice (`cut = true`). All 9 currently have `.flac` overrides from the initial SFX pass; regenerate with speech TTS if desired.*

| File | Slot | Engine Trigger / Constant | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- |
| `01_voice.wav` | `1` | `voice::MISSION_COMPLETE` | Persona A — cold satisfaction, punchy | **"Job's done!"** *(or "Respect earned!")* |
| `02_voice.wav` | `2` | `voice::MISSION_FAILED` | Persona A — flat, blunt dismissal | **"Deal's blown!"** *(or "Mission failed!")* |
| `03_voice.wav` | `3` | `voice::FRENZY` | Persona A — hyped, sharp bark | **"Kill frenzy!"** *(or "Street frenzy!")* |
| `04_voice.wav` | `4` | `voice::FRENZY_PASSED` | Persona A — triumphant gravel | **"Frenzy cleared!"** |
| `05_voice.wav` | `5` | `voice::FRENZY_FAILED` | Persona A — dry scoff | **"Too slow!"** |
| `06_voice.wav` | `6` | `voice::LOST` | Persona A — grim finality | **"Outta lives!"** *(or "Game over!")* |
| `11_voice.wav` | `11` | `voice::EXTRA_LIFE` | Persona A — bright arcade punch | **"Extra life!"** |
| `12_voice.wav` | `12` | `voice::BUSTED_WASTED` | Persona A — heavy deadpan slam | **"Pinched!"** *(or "Busted!" / "Wasted!")* |
| `17_voice.wav` | `17` | `voice::POWERUP_DONE` | Persona A — quick reward sting | **"Stash cleared!"** *(or "Bonus!")* |

---

### 2. Kill Frenzy Cheers (`07`..`10`)
*Triggered by `AudioEvent::FrenzyCheer` (`7 + (r & 3)`) on kills during a Kill Frenzy, center-panned at randomized gain.*

| File | Slot | Engine Trigger | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- |
| `07_voice.wav` | `7` | `FrenzyCheer` (1/4) | Persona B — gritty male hype shout | **"Yeah! Keep it movin'!"** |
| `08_voice.wav` | `8` | `FrenzyCheer` (2/4) | Persona B — punchy female street cheer | **"Alright! Tear it up!"** |
| `09_voice.wav` | `9` | `FrenzyCheer` (3/4) | Persona B — rough gravelly bark | **"Clean shot!"** |
| `10_voice.wav` | `10` | `FrenzyCheer` (4/4) | Persona B — ecstatic loud shout | **"Payback, baby!"** |

---

### 3. Chicago Police Shouts (`18`..`29`)
*Triggered by `AudioEvent::CopShout { kind, ped, .. }` -> `line = kind + (ped % 3) * 4`. Positional stereo + cooldown.*

#### Officer C1 — Veteran South Side Beat Cop (`ped % 3 == 0`)
| File | Slot | `kind` | Situation | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `18_voice.wav` | `18` | `0x12` | **Cop out on foot (active)** | Officer C1 — gruff bark stepping out of squad car | **"CPD! Freeze right there!"** |
| `19_voice.wav` | `19` | `0x13` | Pull over / pursuit | Officer C1 — loud command over siren | **"Pull that heap over, pal!"** |
| `20_voice.wav` | `20` | `0x14` | Opening fire / threat | Officer C1 — furious warning | **"Drop the iron! Do it now!"** |
| `21_voice.wav` | `21` | `0x15` | Arrest / cornered | Officer C1 — winded, triumphant | **"Hands behind your head, wise guy!"** |

#### Officer C2 — Clipped Tactical Sergeant (`ped % 3 == 1`)
| File | Slot | `kind` | Situation | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `22_voice.wav` | `22` | `0x12` | **Cop out on foot (active)** | Officer C2 — sharp radio/street command | **"Chicago Police! Don't move a muscle!"** |
| `23_voice.wav` | `23` | `0x13` | Pull over / pursuit | Officer C2 — clipped tactical shout | **"Shut the engine off! Now!"** |
| `24_voice.wav` | `24` | `0x14` | Opening fire / threat | Officer C2 — hard, urgent bark | **"Weapon! Take him down!"** |
| `25_voice.wav` | `25` | `0x15` | Arrest / cornered | Officer C2 — tight, commanding | **"You're pinched! Stay down!"** |

#### Officer C3 — Urgent Patrol Officer (`ped % 3 == 2`)
| File | Slot | `kind` | Situation | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `26_voice.wav` | `26` | `0x12` | **Cop out on foot (active)** | Officer C3 — fast, breathless pursuit yell | **"Hold it! Get outta the car!"** |
| `27_voice.wav` | `27` | `0x13` | Pull over / pursuit | Officer C3 — urgent, strained shout | **"Hey! Stop the vehicle!"** |
| `28_voice.wav` | `28` | `0x14` | Opening fire / threat | Officer C3 — panicked, sharp yell | **"He's armed! Watch the crossfire!"** |
| `29_voice.wav` | `29` | `0x15` | Arrest / cornered | Officer C3 — adrenaline rush | **"On the ground! Move, move!"** |

---

### 4. Chicago Street Driver & Pedestrian Yells (`30`..`50`)
*Triggered by `AudioEvent::StreetYell` (`30 + (r % 21)`) when you steal a car, ram traffic, or cause a street pile-up. Positional stereo + cooldown.*

| File | Slot | Engine Trigger | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- |
| `30_voice.wav` | `30` | `StreetYell` (1/21) | Thick Chicago male cabbie, outraged | **"Watch the bumper, jagoff!"** |
| `31_voice.wav` | `31` | `StreetYell` (2/21) | Angry commuter woman, sharp shriek | **"Hey! That's my car!"** |
| `32_voice.wav` | `32` | `StreetYell` (3/21) | Gruff delivery truck driver | **"Learn how ta drive, ya bum!"** |
| `33_voice.wav` | `33` | `StreetYell` (4/21) | Loud Loop businessman, flustered | **"Are you outta your mind?!"** |
| `34_voice.wav` | `34` | `StreetYell` (5/21) | South Side male, incredulous | **"My fender! Oh, come on!"** |
| `35_voice.wav` | `35` | `StreetYell` (6/21) | Young woman yelling from curb | **"Get off the sidewalk, maniac!"** |
| `36_voice.wav` | `36` | `StreetYell` (7/21) | Raspy old-timer male | **"Where'd ya get your license—a cereal box?!"** |
| `37_voice.wav` | `37` | `StreetYell` (8/21) | Startled driver pulled from seat | **"Hey, get your hands off me!"** |
| `38_voice.wav` | `38` | `StreetYell` (9/21) | Impatient Chicago male | **"Move it or lose it, pal!"** |
| `39_voice.wav` | `39` | `StreetYell` (10/21) | Furious female driver | **"You just dented my door!"** |
| `40_voice.wav` | `40` | `StreetYell` (11/21) | Blue-collar guy, loud groan-yell | **"Aw, gimme a break!"** |
| `41_voice.wav` | `41` | `StreetYell` (12/21) | Mid-30s male, quick punchy yell | **"Hey! Watch where you're goin'!"** |
| `42_voice.wav` | `42` | `StreetYell` (13/21) | Panicked cabbie | **"Get outta there! That's my hack!"** |
| `43_voice.wav` | `43` | `StreetYell` (14/21) | Annoyed West Side local, female | **"Who taught you ta steer?!"** |
| `44_voice.wav` | `44` | `StreetYell` (15/21) | Fast, sharp male shout | **"Use your blinker, genius!"** |
| `45_voice.wav` | `45` | `StreetYell` (16/21) | Surprised driver on impact | **"Whoa—watch the paint!"** |
| `46_voice.wav` | `46` | `StreetYell` (17/21) | Tough older woman, brassy | **"This ain't the Dan Ryan, buddy!"** |
| `47_voice.wav` | `47` | `StreetYell` (18/21) | Loud, indignant male | **"Somebody call the cops on this guy!"** |
| `48_voice.wav` | `48` | `StreetYell` (19/21) | Short angry bark, male | **"Get lost, creep!"** |
| `49_voice.wav` | `49` | `StreetYell` (20/21) | High-pitched startled yelp, female | **"Watch it! You almost hit me!"** |
| `50_voice.wav` | `50` | `StreetYell` (21/21) | Gruff Chicago construction worker | **"Hey! I'm walkin' here, pal!"** |

---

### 5. Panicked Street Crowd (`62`..`69`)
*Triggered by `AudioEvent::Panic` (`62 + (r % 8)`) when pedestrians hear gunfire, RPG launches, or explosions nearby. Plays alongside `LEVEL001` scream SFX `021..023`.*

| File | Slot | Engine Trigger | Voice / Delivery Direction | Suggested Spoken Line |
| :--- | :--- | :--- | :--- | :--- |
| `62_voice.wav` | `62` | `Panic` (1/8) | Young woman, breathless panic | **"He's got a gun! Run!"** |
| `63_voice.wav` | `63` | `Panic` (2/8) | Adult male, urgent shout | **"Get down! Take cover!"** |
| `64_voice.wav` | `64` | `Panic` (3/8) | Startled woman, short sharp warning | **"Look out!"** |
| `65_voice.wav` | `65` | `Panic` (4/8) | Street bystander male, terrified | **"Shots fired! Move!"** |
| `66_voice.wav` | `66` | `Panic` (5/8) | Older male, panicked warning | **"Whoa—everybody clear out!"** |
| `67_voice.wav` | `67` | `Panic` (6/8) | Young man, frantic sprint | **"Oh man, he's crazy!"** |
| `68_voice.wav` | `68` | `Panic` (7/8) | Woman, short urgent cry | **"Watch out, get inside!"** |
| `69_voice.wav` | `69` | `Panic` (8/8) | Male bystander, strained yell | **"Somebody stop him!"** |

---

## Unused / Spare Slots (Skip These)

The following **17 indices** exist in the 71-slot `VOCALCOM` bank manifest so slot numbers line up, but are **not emitted** by `gfa-sim` or `gfa-app`:

| Indices | Status | Notes |
| :--- | :--- | :--- |
| `00` | Unused | Reserved zero slot (`00_voice.wav`). |
| `13`..`16` | Unused | Between `BUSTED_WASTED` (`12`) and `POWERUP_DONE` (`17`). |
| `51`..`61` | Unused | Between `StreetYell` (`30`..`50`) and `Panic` (`62`..`69`). |
| `70` | Unused | Trailing slot after `Panic` (`62`..`69`). |
