# Payphone City / Windy City Sound Replacement & Prompt Guide

Replace any of the generated placeholder sounds with your own `.wav` or `.flac` files (recorded, Foley, or AI-generated using tools like ElevenLabs SFX, AudioCraft/AudioGen, Stable Audio, or Suno).

---

## How to Use Your Own Sound Files

1. **Drop your `.wav` or `.flac` files** into the corresponding folder under `campaigns/windy_city/src/audio/`:
   - **In-game SFX**: `campaigns/windy_city/src/audio/level001/`
   - **Menu SFX**: `campaigns/windy_city/src/audio/level000/`
   - **Voice & announcer cues**: `campaigns/windy_city/src/audio/vocalcom/`
2. **Any FLAC or standard `.wav` format works**: 8-bit, 16-bit, 24-bit, or 32-bit PCM, or 32-bit float (`.wav` only); mono or stereo; any sample rate (e.g. `44100 Hz`, `48000 Hz`, `22050 Hz`, `11025 Hz`).
   - `ppc-tool pack` automatically converts your files into the engine's `.SDT`/`.RAW` binary banks (16-bit stereo/mono for `LEVEL000`, 8-bit unsigned mono for `LEVEL001` and `VOCALCOM`).
   - **Automatic silence trimming**: `ppc-tool pack` automatically trims leading/trailing silence (below `-40 dBFS`) on custom one-shot SFX and `VOCALCOM` voice lines with short click-free fades, while leaving looping slots (`engine_*`, `horn_*`, `tire_screech`, `cpd_siren_*`, `el_train_rumble`, `wreck_fire`) untouched—so raw 1-second generator outputs can be dropped in directly.
3. **Partial replacement works**: you do **not** need to replace every sound. Any slot without a matching file in `src/audio/` keeps its existing generated placeholder.
4. **Naming rules**: name files either by the exact table filename (e.g. `033_pistol.wav`) **or** by the numeric index alone (e.g. `033.wav` or `33.wav`). The extension can be `.flac` instead; if both exist under the same name, the `.wav` wins, so you can try one out over the committed sound.
5. **Pack into the game**:
   ```bash
   cargo run -p ppc-tool -- pack campaigns/windy_city
   ```
   The packer prints how many custom overrides it picked up per bank and writes `campaigns/windy_city/dist/GTADATA/AUDIO/{LEVEL000,LEVEL001,VOCALCOM}.{SDT,RAW}`.

> **Note on Git**: sounds are stored as FLAC. `*.wav` stays ignored, so once you are happy with a `.wav`, convert it and move the original out of `src/audio/` (or it keeps overriding the FLAC). From the repository root, with Docker running:
>
> ```bash
> f=campaigns/windy_city/src/audio/level001/033_pistol
> tools/ffmpeg.sh -y -i $f.wav -c:a flac -compression_level 8 $f.flac
> ```
>
> 32-bit float `.wav` files are stored as 24-bit.

> **Important for looping sounds**: Sounds marked **Loop** (`engine_*`, `tire_screech`, `cpd_siren_*`, `horn_*`, `el_train_rumble`, `wreck_fire`) play back continuously in a loop—trim zero-crossings cleanly and avoid loud reverb tails or start/end clicks.

---

## Tier 1: High-Impact In-Game SFX (`campaigns/windy_city/src/audio/level001/`)

### Vehicles, Engines & Horns

| Index | Filename | Mode | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `001_door.wav` | One-shot | ~0.25s | Heavy 1990s American sedan car door latch click and solid metal clunk shutting outdoors on a city street, dry close mic, no echo |
| 5 | `005_car_start.wav` | One-shot | ~0.8s | 1990s V8 car ignition starter cranking twice then catching into a throaty low rumble idle, dry street recording |
| 45 | `045_engine_00.wav` | **Loop** | 0.5–1.0s | Steady constant-RPM muscular 1990s American V8 engine purr for seamless looping (Muscle car), mid-low rumble, zero pitch bend or fade |
| 46 | `046_engine_01.wav` | **Loop** | 0.5–1.0s | Steady constant-RPM 1990s sedan / police cruiser 4.6L V8 engine hum at steady throttle for seamless looping, clean dry mic |
| 47 | `047_engine_02.wav` | **Loop** | 0.5–1.0s | Steady constant-RPM smooth Lincoln Town Car / box-van engine hum for seamless looping, warm low-mid rumble, no gear shifts |
| 48 | `048_engine_03.wav` | **Loop** | 0.5–1.0s | Steady constant-RPM heavy diesel box-truck / city bus / fire-engine clatter and low diesel rumble for seamless looping |
| 58 | `058_horn_00.wav` | **Loop** | 0.4–0.6s | Steady dual-tone 1990s American sedan car horn blast held continuously for seamless looping, dry exterior street mic |
| 65 | `065_tire_screech.wav` | **Loop** | 0.5–0.8s | Continuous sharp rubber tire squeal skidding on hot city asphalt, steady texture for seamless looping |
| 41 | `041_air_brake.wav` | One-shot | ~0.5s | Heavy city bus / delivery truck pneumatic air brake release hiss and metallic valve pssshh |
| 42 | `042_respray.wav` | One-shot | ~0.8s | Automotive spray-paint gun pressurised aerosol hiss painting a car body inside a garage bay |

### Collisions, Crashes & Destruction

| Index | Filename | Mode | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 6 | `006_impact_light.wav` | One-shot | ~0.25s | Light car fender-bender thud, muffled steel bumper tap on asphalt street, dry punchy impact |
| 7 | `007_impact_med.wav` | One-shot | ~0.4s | Medium car collision crunch, crumpled sheet metal dent and suspension rattle |
| 8 | `008_impact_hard.wav` | One-shot | ~0.6s | Heavy high-speed two-car T-bone crash, loud metal crunch, scraping steel and shattering glass |
| 9 | `009_wall.wav` | One-shot | ~0.45s | Car slamming front bumper into a concrete viaduct pillar or brick wall, heavy dull thud plus metal crunch |
| 10 | `010_crash.wav` | One-shot | ~0.8s | Dramatic multi-car wreck impact with crunching steel, glass smash, and brief metal scrape |
| 39 | `039_explosion.wav` | One-shot | ~1.2s | 1990s action movie car explosion, deep punchy sub-bass boom followed by fiery debris burst, gritty lo-fi crunch |
| 75 | `075_wreck_fire.wav` | **Loop** | 0.8–1.2s | Steady roaring gasoline and burning car wreck fire crackle for seamless looping, dry close mic |

### Police, Payphones & Pager

| Index | Filename | Mode | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 28 | `028_payphone_ring.wav` | One-shot | ~0.7s | Classic 1990s Chicago street payphone booth mechanical double-bell metallic brrring-ring, crisp clang outdoors |
| 11 | `011_pager_beep.wav` | One-shot | ~0.4s | Iconic 1993 Motorola pocket pager alert: quick electronic chirpy triple-beep (`beep-beep-beeep`) from a belt clip |
| 66 | `066_cpd_siren_yelp.wav` | **Loop** | 0.8–1.2s | 1990s Chicago Police Federal Signal electronic fast **yelp** siren cycling cleanly for seamless looping, urgent street recording |
| 67 | `067_cpd_siren_wail.wav` | **Loop** | 1.4–2.0s | 1990s Chicago Police Federal Signal electronic slow **wail** siren rising and falling smoothly for seamless looping |
| 38 | `038_garage_door.wav` | One-shot | ~0.8s | Heavy industrial steel roll-up warehouse garage door rattling open on metal tracks |

### Weapons & Combat

| Index | Filename | Mode | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 33 | `033_pistol.wav` | One-shot | ~0.3s | Punchy 9mm handgun gunshot in a concrete city alley, sharp crack and tight slapback |
| 34 | `034_machinegun.wav` | One-shot | ~0.2s | Single punchy 9mm submachine-gun (MAC-10 / Uzi) rapid-fire shot, tight dry mechanical crack |
| 35 | `035_flame.wav` | One-shot | ~0.5s | Heavy pressurized flamethrower whoosh and roaring fuel ignition burst |
| 36 | `036_rocket.wav` | One-shot | ~0.6s | RPG rocket launcher backblast thump followed by pressurized propellant whoosh |
| 43 | `043_bullet_hit.wav` | One-shot | ~0.18s | Sharp bullet ricochet ping off car bodywork / city pavement |
| 16 | `016_punch.wav` | One-shot | ~0.2s | Gritty street fistfight meaty punch thud and leather jacket snap |
| 24 | `024_ignite.wav` | One-shot | ~0.4s | Sudden whoosh of gasoline catching fire |

### Player, Pickups, CTA El & Pedestrians

| Index | Filename | Mode | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 2 | `002_pickup_gun.wav` | One-shot | ~0.3s | Crisp metallic handgun slide rack / magazine click loading weapon pickup |
| 3 | `003_pickup_odd.wav` | One-shot | ~0.35s | Retro 1990s arcade chime ascending two-note synth ping for powerup pickup |
| 4 | `004_pickup_even.wav` | One-shot | ~0.35s | Warm 1990s arcade cash-register / coin bonus chime for money or briefcase pickup |
| 14 | `014_landing.wav` | One-shot | ~0.25s | Sneakers thudding onto concrete pavement after jumping |
| 15 | `015_body_down.wav` | One-shot | ~0.25s | Heavy body falling onto asphalt street, dull coat and sneaker thud |
| 17 | `017_death.wav` | One-shot | ~0.5s | Tough male street grunt of pain "ughhh!" |
| 18 | `018_splash.wav` | One-shot | ~0.6s | Car or person plunging into deep river water with a big turbulent splash |
| 21 | `021_scream_low.wav` | One-shot | ~0.5s | Deep-voiced startled man shouting "Whoa, watch it!" or short panic yell |
| 22 | `022_scream_mid.wav` | One-shot | ~0.5s | Panicked male pedestrian yelling in alarm on a busy street |
| 23 | `023_scream_high.wav` | One-shot | ~0.5s | Startled female pedestrian short shriek / scream of surprise |
| 25 | `025_burn_death.wav` | One-shot | ~0.7s | Dramatic agonizing shout blended with brief fire whoosh |
| 68 | `068_el_train_rumble.wav` | **Loop** | 0.8–1.5s | Heavy steel Chicago "L" elevated commuter train rumbling rhythmically over iron trestle girders (`clack-clack... clack-clack`) for seamless looping |
| 69 | `069_el_station_bell.wav` | One-shot | ~0.5s | Classic 1990s CTA commuter train station two-tone chime (`ding-dong`) |
| 70 | `070_el_door_hiss.wav` | One-shot | ~0.4s | Pneumatic subway / El train door air hiss sliding open |
| 76 | `076_foot_shout_0.wav` | One-shot | ~0.5s | Cocky 1990s Chicago street guy shouting "Hey, move it!" (close vocal, gritty radio compression) |
| 77 | `077_foot_shout_1.wav` | One-shot | ~0.5s | Impatient Chicago pedestrian burping or shouting "Hey, jagoff!" (close vocal, punchy) |

### Optional Car Radio Tune-In Snippets (11025 Hz snippets on door open)

| Index | Filename | Mode | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 126 | `126_radio_snippet_00.wav` | One-shot | ~0.35s | Analog car radio dial static burst snapping onto a 1993 Chicago House bassline hit |
| 127 | `127_radio_snippet_01.wav` | One-shot | ~0.35s | Analog car radio static crackle snapping onto an electric blues guitar lick |
| 128 | `128_radio_snippet_02.wav` | One-shot | ~0.35s | Analog car radio static burst snapping onto an alt-rock distorted guitar power chord |
| 129 | `129_radio_snippet_03.wav` | One-shot | ~0.35s | Analog AM car radio static burst snapping onto a police dispatch squelch beep |
| 130 | `130_radio_snippet_04.wav` | One-shot | ~0.35s | Analog car radio AM knob click and warm speaker pop |

---

## Tier 2: Front-End / Menu SFX (`campaigns/windy_city/src/audio/level000/`)

*(Entries `00`–`02` are packed as 16-bit stereo; `03`–`14` are packed as 16-bit mono.)*

| Index | Filename | Channels | Duration | Sound Generation Prompt |
| :--- | :--- | :--- | :--- | :--- |
| 0 | `00_city_left.wav` | Stereo | ~0.25s | Crisp 1990s pager LCD swipe swoosh panning left, warm analog synth pluck + mechanical click |
| 1 | `01_city_right.wav` | Stereo | ~0.25s | Crisp 1990s pager LCD swipe swoosh panning right, warm analog synth pluck + mechanical click |
| 2 | `02_confirm.wav` | Stereo | ~0.35s | Satisfying 1990s arcade / pager menu confirm chord with punchy coin/button clack |
| 3 | `03_player_switch.wav` | Mono | ~0.18s | Crisp cassette / pager button click toggling character card |
| 4 | `04_cancel.wav` | Mono | ~0.22s | Low two-note "back/cancel" analog UI tone |
| 5 | `05_music_constant.wav` | Mono | ~0.2s | Clean warm synthesizer confirm ping for music toggle |
| 6 | `06_music_radio.wav` | Mono | ~0.25s | Quick FM radio static click + warm beep |
| 7 | `07_nav_up.wav` | Mono | ~0.08s | Short crisp high-pitched tactile plastic menu button tick |
| 8 | `08_nav_down.wav` | Mono | ~0.08s | Short crisp slightly lower-pitched tactile plastic menu button tick |
| 9 | `09_text_slow.wav` | Mono | ~0.15s | Slow low-pitched LCD cursor chirp |
| 10 | `10_text_normal.wav` | Mono | ~0.12s | Medium-pitched LCD cursor chirp |
| 11 | `11_text_fast.wav` | Mono | ~0.08s | Fast crisp high-pitched LCD cursor chirp |
| 12 | `12_type_char.wav` | Mono | ~0.06s | Crisp mechanical typewriter / Motorola pager key press click |
| 13 | `13_backspace.wav` | Mono | ~0.08s | Duller mechanical key delete clack |
| 14 | `14_sound_test.wav` | Mono | ~0.35s | Classic Chicago pager test chirp ("beep-boop") for checking SFX volume slider |

---

## Tier 3: Voice & Announcer (`campaigns/windy_city/src/audio/vocalcom/`)

### Core Announcer Lines

| Index | Filename | Spoken Line / Prompt |
| :--- | :--- | :--- |
| 1 | `01_voice.wav` | Deep gravelly 1990s gritty arcade announcer: **"Job's done!"** or **"Respect earned!"** (lo-fi radio filter, confident Chicago grit) |
| 2 | `02_voice.wav` | Cold gravelly 1990s announcer: **"Deal's blown!"** or **"Mission failed!"** |
| 3 | `03_voice.wav` | Hype gritty 1990s announcer: **"Rampage!"** or **"Street frenzy!"** |
| 4 | `04_voice.wav` | Announcer cheering: **"Frenzy cleared!"** |
| 5 | `05_voice.wav` | Announcer scoffing: **"Too slow!"** |
| 6 | `06_voice.wav` | Announcer: **"Outta time!"** |
| 11 | `11_voice.wav` | Crisp arcade voice: **"Extra life!"** |
| 12 | `12_voice.wav` | Deep gritty announcer: **"Pinched!"** / **"Wasted!"** |
| 17 | `17_voice.wav` | Quick positive voice / chime cue: **"Bonus!"** |

### Optional Street Voices & Police Dispatch (`vocalcom/`)

| Indices | Filenames | Character / Pool Prompt |
| :--- | :--- | :--- |
| `07`..`10` | `07_voice.wav` .. `10_voice.wav` | Crowd hype yells / celebratory shouts ("Yeah!", "Alright!", "Woo!") for Frenzy streaks |
| `18`..`29` | `18_voice.wav` .. `29_voice.wav` | 1990s Chicago Police radio & cop megaphone shouts with static squelch: *"CPD—pull over!"*, *"Hold it right there, pal!"*, *"Car 18, we got a runner on Wabash!"*, *"Watch the hands!"* |
| `30`..`50` | `30_voice.wav` .. `50_voice.wav` | Angry 1993 Chicago drivers yelling out car windows: *"Watch the bumper, jagoff!"*, *"You crazy?!"*, *"Hey, I'm drivin' here!"*, *"Learn ta drive!"* |
| `62`..`69` | `62_voice.wav` .. `69_voice.wav` | Panicked street crowd gasps & short shouts (*"Watch out!"*, *"He's got a piece!"*, *"Look out!"*) |

---

## Optional: Replacement Car Radio Tracks (`campaigns/windy_city/src/music/`)

Stations 02–04 and 06 are CC0 / CC BY-SA recordings and 05 is public domain (sources and required attribution in `src/music/CREDITS.md`; update it if you swap one). To replace any of them, convert a `.wav` or `.mp3` to Ogg Vorbis with `tools/ffmpeg.sh` (a Dockerized `ffmpeg` with `libvorbis`; the source must be inside the current directory). `tools/windy_gen/gen_audio.py` keeps tracks that exist and synthesizes missing ones, so delete 02–05 to get the synthesized version back (06 has none):

```bash
tools/ffmpeg.sh -y -i my_track.wav -c:a libvorbis -q:a 4 campaigns/windy_city/src/music/Track02.ogg
```

- `Track02.ogg` — **93.5 The El** (acid house, 128 BPM; also the Title Menu theme)
- `Track03.ogg` — **101.9 Bronzeville Blues** (Electric Maxwell Street shuffle blues groove)
- `Track04.ogg` — **89.3 WCKR** (1993 Midwest alt-rock / industrial guitar & drums)
- `Track05.ogg` — **AM 780 Loop Traffic & Scanner** (Chicago and Lake Michigan forecasts between 1923 Chicago jazz sides, AM band-limited)
- `Track06.ogg` — **106.7 Lakefront** (Chicago house, 120 BPM)

`CDAUDIO.DAT` sets the station order. Each vehicle starts on the station its `radio` value in `crates/ppc-tool/src/pack.rs` picks (0 The El, 1 Blues, 2 Lakefront, 3 WCKR, 4 AM 780), and `F5` cycles.
