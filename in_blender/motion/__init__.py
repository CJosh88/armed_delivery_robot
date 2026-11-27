"""
The movements of the people: motion capture put on the characters' skeletons
once, and what a scene plays them with.

The recordings are those of the CMU Graphics Lab Motion Capture Database
(assets/motion.json). in_blender/build_people_motions.py bakes the clips of the
clip list onto each character and saves them as HOME/built/motions.blend; a
scene loads a character's library from there and builds its movement out of
the clips, pose by pose.

Made once, by the build:
    clips.json, clip_list.py    the clip list: which frames of which recording become which movement, and its marks
    bvh.py, floor.py            a recording read, and where its floor is
    source_clip.py, prepare.py  a stretch of it made ready: turned, placed, looped, its steps lengthened
    biped.py                    the characters' skeleton, and which bone follows which recorded joint
    skeleton.py, pose.py        a skeleton at rest; a pose, and the way from a pose to where the bones are
    retarget.py                 one recorded frame put on the skeleton
    limb_fit.py, two_hands.py   arms and legs bent to reach a point; both fists on one bat
    mirror.py, bat_hold.py      a recording as its mirror image; both fists on a bat that points the way it is told to
    pin_feet.py                 planted feet held still
    bake.py                     a whole clip on a character, standing on its floor
    measure.py                  what the build checks of every clip
    files.py                    where the files are, and the stamp of what a library was built from

Used by a scene:
    library.py                  a character's clips, loaded from the built file
    keying.py                   poses put on an armature, now or as keyframes
    sequence.py, crossfade.py   one movement after another, going over from one into the next without the feet gliding
    path_walk.py, stride.py     a walk or run taken along a path; a movement made to cover an exact distance
    breathing.py, grip.py       breath laid over poses; a fist round the bat's handle

For looking at what there is:
    stick_figures.py                recordings as stick figures (the one file that runs outside Blender)
    show_clips.py, contact_sheet.py baked clips on the real body, frame by frame
"""
