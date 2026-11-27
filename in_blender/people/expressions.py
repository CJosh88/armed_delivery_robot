"""
The faces a character can make. Each is a mix of the face shapes that the
library's avatars come with: the ones named AU_ follow the action units of the
Facial Action Coding System, the ones named AK_ are Apple's ARKit shapes. The
numbers are how far each shape is pulled, from 0 to 1.
"""

EXPRESSIONS = {
    "neutral": {},
    # Brows down and together, lids tight, nose wrinkled, lips pressed.
    "angry": {"AU_04_BrowLowerer": 1.0, "AU_07_LidTightener": 0.6, "AU_09_NoseWrinkler": 0.45,
              "AU_23_LipTightener": 0.6, "AU_15_LipCornerDepressor": 0.3},
    # The same brows over a mouth wide open, the upper lip drawn off the teeth.
    "shouting": {"AU_04_BrowLowerer": 1.0, "AU_07_LidTightener": 0.5, "AU_09_NoseWrinkler": 0.6,
                 "AU_10_UpperLipRaiser": 0.8, "AK_48_MouthUpperUpLeft": 0.6, "AK_49_MouthUpperUpRight": 0.6,
                 "AU_27_MouthStretch": 0.75, "AU_20_LipStretcher": 0.3},
    # Brows up and drawn together, eyes wide, mouth pulled back and a little open.
    "afraid": {"AU_01_InnerBrowRaiser": 1.0, "AU_02_OuterBrowRaiser": 0.6, "AU_04_BrowLowerer": 0.5,
               "AU_05_UpperLidRaiser": 1.0, "AU_20_LipStretcher": 0.8, "AU_25_LipsPart": 0.6, "AU_26_JawDrop": 0.45},
    # Eyes screwed up, the inner brows pulled up, cheeks raised, teeth bared.
    "in_pain": {"AU_04_BrowLowerer": 0.9, "AU_01_InnerBrowRaiser": 0.7, "AU_06_CheekRaiser": 1.0,
                "AK_09_EyeBlinkLeft": 0.85, "AK_10_EyeBlinkRight": 0.85, "AU_09_NoseWrinkler": 0.5,
                "AU_10_UpperLipRaiser": 0.5, "AU_20_LipStretcher": 0.8, "AU_25_LipsPart": 0.6, "AU_26_JawDrop": 0.35},
    "eyes_closed": {"AK_09_EyeBlinkLeft": 1.0, "AK_10_EyeBlinkRight": 1.0},
    # Out of breath: the jaw hanging, the lids heavy, the inner brows pulled up.
    "winded": {"AU_26_JawDrop": 0.8, "AU_25_LipsPart": 0.8, "AU_01_InnerBrowRaiser": 0.7, "AU_04_BrowLowerer": 0.3,
               "AK_09_EyeBlinkLeft": 0.4, "AK_10_EyeBlinkRight": 0.4},
    # Unconscious: eyes shut and the mouth fallen a little open.
    "passed_out": {"AK_09_EyeBlinkLeft": 1.0, "AK_10_EyeBlinkRight": 1.0, "AU_25_LipsPart": 0.5, "AU_26_JawDrop": 0.3},
}
