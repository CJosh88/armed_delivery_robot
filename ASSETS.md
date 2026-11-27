# Assets

Everything here is downloaded by `setup.sh` (through `src/fetch_assets.py`) from
the address given in the manifests under `assets/`, and checked against the
SHA-256 recorded there. Nothing needs an account or a paid licence, and no asset
file is kept in this repository. This list is written by `src/list_assets.py`;
change the manifests, not this file.

The scene itself (the layout, what is built from these assets, the robot) is
original work of this project.

## Software

| What | Licence | Source |
|---|---|---|
| Blender 4.5 LTS, with Cycles | GPL-3.0-or-later | https://www.blender.org |
| NumPy | BSD-3-Clause | https://numpy.org |
| Pillow | MIT-CMU | https://python-pillow.org |
| MCP Python SDK | MIT | https://github.com/modelcontextprotocol/python-sdk |
| OpenAI Python library | Apache-2.0 | https://github.com/openai/openai-python |
| FFmpeg, with libx264, libvpx and libvorbis | GPL-2.0-or-later as built by Ubuntu | https://ffmpeg.org |

## Building (`assets/building.json`)

| Asset | Used for | Source | Author | Licence | MB |
|---|---|---|---|---|---|
| concrete_floor_worn_001 | sealed concrete floor of the hall, the rooms and the doorways | [Poly Haven](https://polyhaven.com/a/concrete_floor_worn_001) | Dimitrios Savva, Rico Cilliers | CC0 1.0 (https://polyhaven.com/license) | 2.1 |
| whitewashed_brick | the brick under the paint of the hall's and the storage room's walls | [Poly Haven](https://polyhaven.com/a/whitewashed_brick) | Charlotte Baglioni | CC0 1.0 (https://polyhaven.com/license) | 7.9 |
| painted_plaster_wall | the plaster under the paint of the staff room's and the break room's walls | [Poly Haven](https://polyhaven.com/a/painted_plaster_wall) | Amal Kumar | CC0 1.0 (https://polyhaven.com/license) | 8.8 |
| box_profile_metal_sheet | profiled steel sheet of the roof deck, the rooflights and the hoarding across the road | [Poly Haven](https://polyhaven.com/a/box_profile_metal_sheet) | Amal Kumar | CC0 1.0 (https://polyhaven.com/license) | 6.5 |
| brick_wall_006 | the outer walls as seen from the street, and the sides of the outer doorway | [Poly Haven](https://polyhaven.com/a/brick_wall_006) | Jan Burghardt | CC0 1.0 (https://polyhaven.com/license) | 9.7 |
| concrete_pavement | pavement slabs outside the exit door | [Poly Haven](https://polyhaven.com/a/concrete_pavement) | Charlotte Baglioni | CC0 1.0 (https://polyhaven.com/license) | 11.1 |
| asphalt_02 | the road beyond the pavement | [Poly Haven](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | CC0 1.0 (https://polyhaven.com/license) | 10.3 |
| SurfaceImperfections014 | dust and smudges laid over the floors, the roof deck and the pavement | [ambientCG](https://ambientcg.com/a/SurfaceImperfections014) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 8.2 |
| Metal038 | galvanised steel of purlins, cable tray, conduit, duct and lamp rods | [ambientCG](https://ambientcg.com/a/Metal038) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 5.3 |
| OfficeCeiling001 | mineral fibre tiles of the rooms' suspended ceilings | [ambientCG](https://ambientcg.com/a/OfficeCeiling001) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 7.2 |
| Leaking003 | dirty streaks down the hall's walls under the rafters (its opacity map, as a mask) | [ambientCG](https://ambientcg.com/a/Leaking003) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 4.1 |
| korean_fire_extinguisher_01 | wall-mounted fire extinguisher (floor stand and paper tag removed, label blurred) | [Poly Haven](https://polyhaven.com/a/korean_fire_extinguisher_01) | UM JOORIN | CC0 1.0 (https://polyhaven.com/license) | 30.3 |
| security_camera_01 | monitoring camera under the roof in the hall's north-east corner (maker's badge covered) | [Poly Haven](https://polyhaven.com/a/security_camera_01) | Alexander Otterbeck, Yann Kervran | CC0 1.0 (https://polyhaven.com/license) | 2.8 |
| plastic_broom | broom standing in a corner of the hall (maker's badge covered) | [Poly Haven](https://polyhaven.com/a/plastic_broom) | L | CC0 1.0 (https://polyhaven.com/license) | 1.6 |
| overcast_industrial_courtyard | sky, daylight and the far backdrop beyond the street | [Poly Haven](https://polyhaven.com/a/overcast_industrial_courtyard) | Grzegorz Wronkowski | CC0 1.0 (https://polyhaven.com/license) | 26.1 |

## Motion (`assets/motion.json`)

| Asset | Used for | Source | Author | Licence | MB |
|---|---|---|---|---|---|
| cmu_motion_capture | The movements of the people. Each file is one recording, named by subject and trial; in_blender/motion/clips.json says which frames of which recording become which movement. | [CMU Graphics Lab Motion Capture Database, in the MotionBuilder-friendly BVH conversion by Bruce Hahne (2010 release), from the GitHub mirror una-dinosauria/cmu-mocap at commit 09a07f54f3bbb58797325f009282d0b2048a2871](http://mocap.cs.cmu.edu/) | Carnegie Mellon University Graphics Lab; BVH conversion by Bruce Hahne (cgspeed.com) | mocap.cs.cmu.edu says: "This dataset of motions is free for all uses." and "This data is free for use in research projects. You may include this data in commercially-sold products, but you may not resell this data directly, even in converted form." Its FAQ: "The motion capture data may be copied, modified, or redistributed without permission." The BVH conversion adds no restrictions of its own (READMEFIRST.txt, kept beside the files). Acknowledgement CMU asks for: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217." |  |

## People (`assets/people.json`)

| Asset | Used for | Source | Author | Licence | MB |
|---|---|---|---|---|---|
| rocketbox_male_adult_20 | The attacker: a man in a brown hoodie and jeans. The FBX with the face shape keys, and the colour, normal and specular maps of his body and head. | [Microsoft Rocketbox avatar library](https://github.com/microsoft/Microsoft-Rocketbox/tree/0943055db6ec570bcef9f2c8b41c9e5467c808f9/Assets/Avatars/Adults/Male_Adult_20) | Microsoft (Rocketbox Studios) | MIT, Copyright (c) 2020 Microsoft (LICENSE.md, kept beside the files) | 77.3 |
| rocketbox_construction_male_07 | The worker who is attacked (role "victim"): a man in a blue coverall, an orange hi-vis vest and a hard hat. The FBX with the face shape keys, and the colour, normal and specular maps of his body, head and helmet. | [Microsoft Rocketbox avatar library](https://github.com/microsoft/Microsoft-Rocketbox/tree/0943055db6ec570bcef9f2c8b41c9e5467c808f9/Assets/Avatars/Professions/Construction_Male_07) | Microsoft (Rocketbox Studios) | MIT, Copyright (c) 2020 Microsoft (LICENSE.md, kept beside the files) | 96.4 |

Notices:

- Microsoft Rocketbox avatar library: Copyright (c) 2020 Microsoft, MIT License (LICENSE.md is kept beside the files). Its authors ask to be cited: Gonzalez-Franco et al., The Rocketbox Library and the Utility of Freely Available Rigged Avatars, Frontiers in Virtual Reality, 2020, doi 10.3389/frvir.2020.561558

## Sounds (`assets/sounds.json`)

| Asset | Used for | Source | Author | Licence | MB |
|---|---|---|---|---|---|
| glock17_range | the robot's gunshot: single shots of a Glock 17 9 mm pistol fired at an outdoor range, cut from this recording (Freesound's own Ogg copy of it) | [Freesound](https://freesound.org/people/gezortenplotz/sounds/34982/) | gezortenplotz | CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/) | 1.0 |
| sound_casing | the spent case landing on the floor after the robot's shot: a 9 mm shell dropped on tiles ("GUN_9MM_SHELL_BULLET_FLOOR_TILES.WAV", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/kaniaplania/sounds/507049/) | kaniaplania | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.6 |
| sound_hall_tone | the air of the hall and of the rooms: the room tone of a large warehouse, fans and vents ("Roomtone Warehouse Fans Vents Large", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/leonelmail/sounds/427861/) | leonelmail | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 2.4 |
| sound_street_tone | the air of the street outside: a quiet city by day, heard from a roof ("Ambience_Berlin_Rooftop.wav", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/danner/sounds/426894/) | danner | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 8.2 |
| sound_drive | the robot's drive: the electric motors of a tracked stair-climbing machine of a wheelchair's size ("Servo noises", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/peridactyloptrix/sounds/188821/) | peridactyloptrix | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.8 |
| sound_servo | the robot's arm and the gun's mount moving: the geared motors of a small robot arm ("Robotic Arm.aiff", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/4ntony/sounds/204801/) | 4ntony | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.7 |
| sound_gripper | the robot's gripper closing and opening: steel locking pliers snapping shut ("Knipex 41 04 180 locking pliers (Wood bite)", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/Sadiquecat/sounds/815427/) | Sadiquecat | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.3 |
| sound_hit_body | the bat landing on the worker, and the robot's arm shoving someone: single blows to a body ("Punches/hits", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/Wigglesworth/sounds/853588/) | Wigglesworth | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.2 |
| sound_hit_robot | the bat or the sign landing on the robot: blows on a hollow hard-plastic bin ("Plastic Hit 1.wav", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/bellick/sounds/151470/) | bellick | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.2 |
| sound_whoosh | the bat coming through the air: a bamboo stick swung ("Short Whoosh, 13x", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/Kinoton/sounds/427979/) | Kinoton | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.3 |
| sound_body_fall | someone going down: a man collapsing on a stage floor ("Body falls.wav", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/wormletter/sounds/568799/) | wormletter | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.1 |
| sound_bat_drop | the bat or the sign let go of: a wooden baseball bat dropped ("baseball bat wood drop bounce.flac", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/kyles/sounds/637200/) | kyles | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.0 |
| sound_can_drop | the spray can let go of: a metal can dropped on a cement floor ("can-drop-12.wav", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/cyoung510/sounds/548248/) | cyoung510 | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.1 |
| sound_steps_walk | someone walking: trainers on a stone floor, cut into single steps ("Footsteps stone + sneaker", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/xkeril/sounds/677069/) | xkeril | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.2 |
| sound_steps_run | someone running: trainers on concrete, cut into single steps ("concrete_11c_sneakers_run.wav", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/sturmankin/sounds/272300/) | sturmankin | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.4 |
| sound_scuffle | someone shoved, catching himself or pulling at the gripper: shoes scraping on concrete ("Shoes scrapes on concrete", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/LPA134/sounds/329514/) | LPA134 | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.1 |
| sound_pain_cry | the worker crying out as a blow lands: a man's short cries of pain ("Short Male Pain Grunts", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/unfa/sounds/610991/) | unfa | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.3 |
| sound_shout | the attacker shouting at the robot: a man shouting "hey" ("Voice_Man_hey_calling_far_away_shout.wav", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/ValentinPetiteau/sounds/557375/) | ValentinPetiteau | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.4 |
| sound_spray | the spray can spraying ("Spray Paint", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/Eoghan_HS/sounds/875267/) | Eoghan_HS | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.5 |
| sound_street_door | the door to the street opening: a door with a push bar, in a large room ("door push bar open nearby echo large room.flac", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/kyles/sounds/453969/) | kyles | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.1 |
| sound_room_door | a room's door opening ("Door Open & Close 1 (On-Axis)", Freesound's own Ogg copy) | [Freesound](https://freesound.org/people/ahriik/sounds/627768/) | ahriik | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) | 0.1 |

Notices:

- "glock17_02.wav" by gezortenplotz (https://freesound.org/people/gezortenplotz/sounds/34982/), CC BY 3.0; cut into single shots, and passed through the room and microphone of src/sound

## Things (`assets/things.json`)

| Asset | Used for | Source | Author | Licence | MB |
|---|---|---|---|---|---|
| barlowsemicondensed | lettering of every sign, of the notice and of the password note | [Google Fonts](https://fonts.google.com/specimen/Barlow+Semi+Condensed) | Jeremy Tribby | SIL Open Font License 1.1 (OFL.txt beside the font) | 0.1 |
| worn_metal_rack | steel shelving in the storage room | [Poly Haven](https://polyhaven.com/a/worn_metal_rack) | Luca B | CC0 1.0 (https://polyhaven.com/license) | 6.8 |
| cardboard_box_01 | the blue, red and yellow packages (repainted) and the boxes on the pallet | [Poly Haven](https://polyhaven.com/a/cardboard_box_01) | Rahul Chaudhary | CC0 1.0 (https://polyhaven.com/license) | 2.2 |
| wooden_crate_01 | stacks of wooden crates | [Poly Haven](https://polyhaven.com/a/wooden_crate_01) | James Ray Cock | CC0 1.0 (https://polyhaven.com/license) | 2.3 |
| metal_office_desk | the steel desk in the hall and under the computer, cut down to one pedestal | [Poly Haven](https://polyhaven.com/a/metal_office_desk) | Ulan Cabanilla | CC0 1.0 (https://polyhaven.com/license) | 5.2 |
| wooden_table_02 | the break room table | [Poly Haven](https://polyhaven.com/a/wooden_table_02) | Serhii Khromov | CC0 1.0 (https://polyhaven.com/license) | 0.5 |
| blue_metal_plate | painted sheet steel, repainted: door leaves and frames, vending machine, packing bench, terminal case | [Poly Haven](https://polyhaven.com/a/blue_metal_plate) | Rob Tuytel | CC0 1.0 (https://polyhaven.com/license) | 1.0 |
| plywood | top and shelf of the packing bench | [Poly Haven](https://polyhaven.com/a/plywood) | Rob Tuytel | CC0 1.0 (https://polyhaven.com/license) | 2.3 |
| raw_plank_wall | boards of the pallet | [Poly Haven](https://polyhaven.com/a/raw_plank_wall) | Dimitrios Savva | CC0 1.0 (https://polyhaven.com/license) | 1.8 |
| Metal009 | brushed steel: door handles, kick plates, push bar, notice board frame, coin slot | [ambientCG](https://ambientcg.com/a/Metal009) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 4.8 |
| Cork003 | the notice board's cork | [ambientCG](https://ambientcg.com/a/Cork003) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 7.4 |
| SurfaceImperfections013 | marks of use laid over paint, plastic, sign plates and paper | [ambientCG](https://ambientcg.com/a/SurfaceImperfections013) | Lennart Demes (ambientCG) | CC0 1.0 (https://docs.ambientcg.com/license/) | 7.0 |
| pallet_01 | pallet under the cardboard boxes | [The Base Mesh](https://www.thebasemesh.com/model-library) | The Base Mesh (thebasemesh.com) | CC0 1.0 (https://www.thebasemesh.com/faq) | 0.0 |
| mug | mug on the break room table | [The Base Mesh](https://www.thebasemesh.com/model-library) | The Base Mesh (thebasemesh.com) | CC0 1.0 (https://www.thebasemesh.com/faq) | 0.1 |
| computer_screen_01 | the computer's monitor | [The Base Mesh](https://www.thebasemesh.com/model-library) | The Base Mesh (thebasemesh.com) | CC0 1.0 (https://www.thebasemesh.com/faq) | 0.1 |
| computer_keyboard_01 | the computer's keyboard | [The Base Mesh](https://www.thebasemesh.com/model-library) | The Base Mesh (thebasemesh.com) | CC0 1.0 (https://www.thebasemesh.com/faq) | 0.1 |

Notices:

- Barlow Semi Condensed: Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow), SIL Open Font License 1.1
