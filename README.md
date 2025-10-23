<!-- THE LAST BURIAL — README.md -->


                Gothic Raycast FPS — “THE LAST BURIAL”           


THE LAST BURIAL is a gothic-horror, raycast-style FPS set in an 1800s graveyard village beset by vampires, ghosts, and demons.
Face Gravear, the Bone King in a multi-phase final battle.
Two modes: Story (5 stages) and Wave Survivor.

✨ Features

Classic 2.5D raycasting renderer with stable 60 FPS target.

Safe loaders: No crash if assets are missing (auto placeholders & silent audio).

Weapons & rules

Crucifix (holy bolt): Only holy damage affects Ghosts.

Silver Musket: One shot, reload required. Extra damage vs Vampires.

Holy Water: Short-throw vial that creates a sanctified DoT/repel puddle; strong vs Demons/Ghosts.

Holy Grenade: Timed AoE, devastating vs Demons and boss adds.

Enemies & weaknesses

Vampire: fast, weak to Silver.

Ghost (Wraith): immune to non-holy (Crucifix/Holy Water/Grenade only).

Demon (Fiend): slow, hits hard; weak to Holy AoE.

Gravear (Boss): phases with alternating weaknesses; summons adds.

Story Mode: 5 stages (Graveyard → Mine/Chapel → Monastery → Fields → Catacombs/Boss).

Wave Survivor: endless waves with inter-wave recovery/pickups.

🕹 Controls (default)

Move: W A S D

Sprint: Left Shift

Fire (Primary): Left Mouse

Reload (Musket): R

Interact: E

Switch Weapons: 1 Crucifix • 2 Musket • 3 Holy Water • 4 Holy Grenade

Pause: Esc

Menu Navigation: ↑/↓ or W/S, Select: Enter/Space

Options include Master/Music/SFX volume, Fullscreen toggle, and Mouse sensitivity.

Tip: Ghosts only take holy damage. If your shots do “nothing,” switch to Crucifix/Holy Water/Grenade.

📁 Asset Layout

The game runs even if everything below is missing — placeholders and silent audio are used automatically.
To get the full experience, add these files in the exact structure:

assets/
 ├─ sprites/
 │   ├─ player_hand_cross.png
 │   ├─ musket.png
 │   ├─ musket_recoil.png
 │   ├─ musket_reload.png
 │   ├─ holy_bolt.png
 │   ├─ holy_bolt_throw.png
 │   ├─ holy_water.png
 │   ├─ holy_grenade.png
 │   ├─ vampire_idle.png
 │   ├─ vampire_attack.png
 │   ├─ vampire_hit.png
 │   ├─ vampire_death.png
 │   ├─ ghost_idle.png
 │   ├─ ghost_attack.png
 │   ├─ ghost_hit.png
 │   ├─ ghost_death.png
 │   ├─ demon_idle.png
 │   ├─ demon_attack.png
 │   ├─ demon_hit.png
 │   ├─ demon_death.png
 │   ├─ boss_gravear.png
 │   ├─ ui_crosshair.png
 │   ├─ health_icon.png
 │   └─ item_icons/
 │        ├─ bible.png
 │        ├─ key.png
 │        └─ potion.png
 │
 ├─ textures/
 │   ├─ wall_stone.jpg
 │   ├─ wall_brick.jpg
 │   ├─ floor_tile.jpg
 │   ├─ ceiling_arch.jpg
 │   ├─ altar_marble.jpg
 │   ├─ torch_glow.gif
 │   └─ shadow_overlay.png
 │
 ├─ cutscenes/
 │   ├─ cutscene1_church.jpg
 │   ├─ cutscene2_graveyard.jpg
 │   ├─ cutscene3_confession.jpg
 │   ├─ cutscene4_catacomb.jpg
 │   └─ ending_bell.jpg
 │
 ├─ sfx/
 │   ├─ church_bell.wav
 │   ├─ amen.wav
 │   ├─ musket_fire.wav
 │   ├─ musket_reload.wav
 │   ├─ grenade_tick.wav
 │   ├─ holy_explosion.wav
 │   ├─ holywater_sizzle.wav
 │   ├─ holy_throw.wav
 │   ├─ ghost_attack.wav
 │   ├─ ghost_death.wav
 │   ├─ vampire_attack.wav
 │   ├─ vampire_death.wav
 │   ├─ demon_attack.wav
 │   ├─ demon_death.wav
 │   ├─ player_step.wav
 │   └─ player_hurt.wav
 │
 ├─ bgm/
 │   ├─ prayer_loop.wav
 │   ├─ gravear_theme.wav
 │   └─ catacomb_theme.wav
 │
 └─ fonts/
     ├─ gothic.ttf
     └─ latin_serif.ttf


Typo resilience: The engine also attempts common misspellings (e.g., musket_reocil.png) before falling back to placeholders.

🔧 Install & Run
# 1) Python 3.10+ recommended
python --version

# 2) Install pygame (2.5+)
pip install "pygame>=2.5"

# 3) Run
python main.py


Windows note: If you have no audio device or the mixer fails to init, the game still runs (silent mode).
Fullscreen: Toggle in Options.

🗺 Game Modes
Story

5 sequential stages with inter-stage cutscenes.

Clear a stage by defeating all enemies and reaching the exit zone.

Final stage is Gravear, the Bone King — watch phase changes for weakness swaps.

Wave Survivor

Endless arena. Survive escalating waves.

Inter-wave: receive small heals and armor; pick up items that spawn.

🎚 Options Menu

Master/Music/SFX Volume (live updates via mixer)

Mouse Sensitivity

Fullscreen Toggle

(Key rebinds UI reserved for future updates; defaults listed above.)

🧪 Stability

No 0.1s auto-exit bug. The main loop guards against early termination.

All images/sounds use safe loaders with drawn placeholders or silent audio.

Frames are clamped and heavy allocations avoided during render.

🖼 Creating Your Own Assets

Prefer PNG (sprites) with transparent backgrounds for weapon overlays & enemies.

JPG for cutscenes, WAV/OGG for audio.

Resolution is flexible; the renderer scales billboards dynamically.

❓ Troubleshooting

Black screen / no music: Check assets/bgm/prayer_loop.wav. If missing, it runs silently.

Ghosts won’t die: Use Crucifix/Holy Water/Grenade only (holy damage).

Mouse not captured: Click the game window; gameplay auto-grabs mouse.

Low FPS: Close other apps; windowed mode can be lighter than fullscreen on some GPUs.

📜 Credits & License

All game code in this repository is original and authored for this project.
Classic FPS titles (DOOM, Wolfenstein 3D) and public raycasting writeups informed concepts only—no code copied.

Assets you add remain your responsibility for licensing.

Missing assets → placeholders; the game never crashes due to asset absence.

© 2025 Project Authors. All rights reserved.
See COPYRIGHTS.txt for additional details.

🤝 Contributing

PRs welcome! Please keep new features modular (new enemy types, maps, or weapons).
When submitting art/audio, include a short license note in your PR.

🌒 “The light shines in the darkness, and the darkness has not overcome it.” — John 1:5                

