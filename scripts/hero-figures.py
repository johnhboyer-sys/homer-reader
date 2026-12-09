"""The hero figure groups, cut from Flaxman's line plates.

The poems' heroes (the home page, /start/, the poem indexes, the landing
pages, the poem cards) are fields of flat colour, wine for the Iliad and sea
for the Odyssey, with a group from each poem set on its field as a solid
shape: the duel of Hector and Ajax (Iliad 7), the Sirens
and Odysseus' ship (Odyssey 12). A line drawing has no body, so this writes,
per plate, <poem>-figure.webp: the figures as solid shapes, the engraved
lines inside them cut clean through so the field shows as the line, and every
loose line of the plate (staffs, the shore, flowers, the ship) kept as it is.
Each is also written 480 and 320 px wide for phones and the cards. They are alpha masks; the page
gives them their colour.

Method for the bodies: thicken the ink a little to close hairline gaps, flood
the outside from the border, keep what the flood cannot reach. That also keeps
background the figures shut in between them, so each plate lists HOLES: a
point in such a gap, flooded out to the engraved lines, with an optional
outline the flood may not leave (the lines have breaks). HATCH outlines mark
Flaxman's ruled ground shading under the duel: inside them the ruled strokes
do not stop a flood, and whatever ink a hole swallows comes off the plate too.
ERASE boxes and outlines take off ink outright; FAINT, OPEN, FILL and CLOSE
are the hand tools for a plate the flood cannot read (see cut()). Ink that touches no body is plate dirt and
is dropped, except below LOOSE, where the Sirens' flowers and bones lie apart
on the shore; there a mark goes only if it is smaller than SPECK pixels. FADE lets the Sirens' plate run out softly at its sides, where
the scan's frame cuts the shore and the ship.

Needs Pillow and numpy; neither is a build dependency, and the output is
committed. Run from the repo root:

    python3 scripts/hero-figures.py [--only <name>,<name>] [--preview <dir>] [--out <dir>]
"""
import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

OUT = 'app/public/art/hero'
RADIUS = 3
SPECK = 30
FAINT = 165

# Outlines are in the plate's own pixels (900 wide).
GAP = [(214, 203), (246, 203), (246, 177), (262, 177), (292, 180), (296, 240), (302, 262), (300, 272),
       (284, 278), (257, 303), (256, 326), (266, 331), (237, 398), (240, 407), (201, 409.5), (199, 388),
       (190, 330), (197, 300), (198, 262), (206, 247), (212, 225)]
STEP = [(266, 413), (316, 354), (340, 379), (366, 401), (349, 421), (341, 440), (335, 492), (333, 499),
        (323, 515), (186, 515), (184, 480), (172, 476), (200, 455.5), (232, 433), (240, 429), (261, 423)]
HEM = [(30, 515), (30, 482), (58, 452), (60, 459), (86, 471), (114, 470), (114, 481), (131, 482),
       (146, 489), (151, 494), (152, 515)]
UNDER_AJAX = [(511, 350), (540, 381), (569, 406), (555, 431), (553, 470), (548, 492), (544, 499), (540, 515),
              (375, 515), (369, 500), (371, 489), (397, 460), (410, 450), (420, 424), (427, 420), (450, 397),
              (475, 375), (500, 355)]
CROOK = [(483, 135), (506, 104), (512, 104), (552, 127), (538, 136), (532, 143), (531, 160), (533, 172),
         (521, 165), (507, 159), (499, 151)]

UNDER_SHIELDS = [(346, 284), (400, 316), (440, 298), (460, 326), (445, 344), (437, 355), (425, 372), (416, 392),
                 (413, 403), (403, 403), (397, 382), (389, 372), (377, 348), (362, 330), (360, 320), (338, 308), (338, 296)]
# The Sirens: between the first two; inside the piper's arm, under her flute; between her arm and the third.
BETWEEN = [(221, 152), (246, 146), (240, 250), (222, 250)]
PIPER = [(289, 116), (312, 113), (336, 134), (352, 150), (352, 170), (344, 182), (338, 200), (308, 204),
         (303, 190), (298, 162), (293, 144), (290, 130)]
LAP = [(338, 202), (356, 180), (364, 172), (398, 196), (408, 190), (402, 215), (404, 254), (380, 254),
       (350, 250), (322, 244), (312, 234)]

# The chariot of Achilles (Iliad 22). The dust is ruled shading with a ragged edge.
DUST = [(184, 266), (250, 214), (335, 222), (400, 290), (372, 300), (350, 335), (332, 350), (250, 352),
        (205, 360), (150, 366), (112, 370), (102, 354), (124, 337), (144, 302)]
# The flying figure's torso, thigh and lifted leg: outlined in dashes.
FLYER = [(240, 213), (236, 188), (215, 192), (190, 200), (160, 212), (130, 226), (108, 244), (99, 276), (72, 266), (42, 257),
         (31, 252), (22, 252), (9, 263), (9, 268), (15, 270), (34, 268), (60, 282), (100, 300), (120, 292),
         (150, 272), (185, 249), (205, 237), (231, 220)]
# Her far leg, down to the foot.
FAR_LEG = [(178, 258), (150, 276), (122, 296), (103, 304), (112, 311), (100, 330), (88, 347), (73, 362), (64, 373),
           (70, 392), (79, 390), (98, 349), (117, 331), (137, 298), (178, 262)]
# Between the spokes, below the chariot's floor: the near wheel (three), the far wheel (two).
WHEELS = [[(553, 352), (586, 357), (583, 370), (577.5, 380), (569, 390), (563.5, 394), (561.5, 394.5), (552, 360)],
          [(541.5, 360), (552, 398.5), (546, 400), (540, 400.4), (528, 397.8), (519, 393), (515, 390), (513.7, 388.3),
           (541, 358.5)],
          [(533, 349), (497.5, 345.5), (497.8, 360), (501, 370), (505.5, 379), (506.3, 381.7), (534.5, 351)],
          [(421, 346), (449, 346), (447, 352), (439.5, 379), (438.5, 380), (430, 372), (423, 360), (420, 350)],
          [(459, 347), (446, 385), (455, 387), (465, 387.5), (475, 386), (481, 383.5), (463, 346.5)]]
# The shading under Hector's legs, behind the far wheel.
UNDER_HECTOR = [(356, 340), (396, 318), (399, 336), (398, 345), (401, 360), (408, 375), (418, 387), (424, 391),
                (376, 391), (372, 375), (366, 358)]

# Odysseus slays the suitors (Odyssey 22).
# Inside the bow, above the arrow: right of the string and of Odysseus' face, left of the bow's inner line.
BOW_TOP = [(190, 13), (194, 20), (205, 30), (214, 40), (221, 50), (228, 60), (233, 70), (238, 80), (242, 90),
           (245, 100), (248, 110), (250, 120), (252, 135), (252, 147), (118, 147), (115, 136), (111, 132),
           (109, 128), (109, 118), (113, 114), (116, 110), (114, 106), (114, 98), (120, 90)]
# Below the bow arm: right of the lower string, left of the bow's lower limb.
BOW_LOW = [(138, 185), (170, 183), (200, 181), (210, 179), (220, 175), (230, 171), (240, 169), (249, 169),
           (251, 190), (248, 200), (245, 210), (241, 220), (236, 230), (231, 240), (225, 250), (218, 260),
           (210, 270), (200, 280), (188, 290), (183, 292), (178, 285), (174, 276), (168, 266), (161, 256),
           (155, 246), (148, 236), (141, 228), (138, 215)]
# Between the lower string and Odysseus' kilt, down to the top of his thigh (left open by Flaxman).
BOW_SIDE = [(141, 231), (144, 235), (151, 245), (157, 255), (164, 265), (170, 275), (174, 285), (179, 292),
            (182, 296), (134, 296), (137, 285), (139, 275), (147, 266), (142, 255), (143, 245), (139, 236)]
# The bow is a pair of loose lines: open the hairline between them where it meets the hand.
BOW_SEAM = [[(246, 92), (249, 100), (250, 105), (252, 115), (254, 125), (255, 135), (256, 141), (257, 141),
             (256.5, 135), (256, 125), (254, 115), (252, 105), (250.5, 100), (248, 92)],
            [(255, 172), (254, 180), (252.5, 190), (249.5, 200), (248, 205), (249, 205), (251, 200), (254, 190),
             (255.5, 180), (256.5, 172)]]
# The drawing arm: forearm (elbow up to the hand at the cheek) and upper arm (elbow to shoulder).
FOREARM = [(3, 160), (10, 149), (15, 143.5), (20, 139.5), (25, 137), (30, 134.5), (35, 132.5), (40, 130.5),
           (45, 128), (50, 126.5), (55, 125), (60, 124.5), (70, 125.5), (80, 127), (80, 141), (60, 140), (58, 137),
           (55, 137.5), (50, 140), (45, 144), (40, 150.5), (35, 155), (30, 159), (25, 160.5), (20, 163), (14, 165),
           (8, 164)]
UPPER_ARM = [(4, 164), (10, 168.5), (15, 171.5), (20, 173), (25, 174.5), (30, 175.5), (35, 176.5), (40, 177.5),
             (45, 177.5), (50, 177), (58, 175), (63, 173), (63, 157), (55, 155), (50, 156.5), (45, 157.5), (40, 154),
             (35, 155), (30, 159), (25, 160.5), (20, 163)]
# Between forearm and upper arm, in the crook of the drawn arm.
CROOK = [(43, 150.5), (50, 143.5), (55, 140.5), (58, 140), (58, 150.5), (50, 153), (45, 153.5)]
# Between Odysseus' legs, above the crouching suitor: on the contours, for the flood.
LEGS = [(89, 314), (100, 318), (113, 319), (118, 310), (125, 304), (131, 304), (136, 310), (145, 315), (153, 320),
        (161, 325), (167, 330), (178, 340), (189, 350), (193, 360), (197, 370), (200, 375), (205, 381), (195, 385),
        (190, 380), (180, 375), (176, 369), (150, 369), (139, 374), (128, 378), (118, 384), (113, 390), (108, 395),
        (101, 400), (97, 406), (92, 410), (72, 410), (71, 400), (70, 370), (61, 351), (70, 340), (80, 327)]
# The same, a little inside: the ghostly lines and the wall's ruling there go.
LEGS_FAINT = [(90, 320), (112, 322), (120, 313), (131, 310), (160, 330), (188, 356), (194, 374), (178, 366),
              (150, 366), (138, 371), (126, 376), (117, 381), (112, 386), (105, 392), (99, 397), (94, 404),
              (75, 406), (74, 368), (65, 350)]
# The faint figure behind Odysseus: only its head and its raised foot are drawn. Both are body;
# the ruled wall and the stray marks between them, left of Odysseus' leg, go.
GHOST_HEAD = [(41, 251), (48, 249), (56, 249), (63, 251), (68, 250), (64, 262), (58, 275), (53, 288), (46, 294),
              (41, 290), (38, 280), (37, 268), (38, 258)]
GHOST_FOOT = [(18, 436), (23, 430), (30, 423), (38, 416), (45, 410), (49, 406), (54, 418), (57, 430), (52, 436),
              (40, 437), (25, 437)]
GHOST_BG = [(0, 236), (40, 236), (40, 249), (37, 255), (36, 262), (36, 270), (37, 280), (39, 292), (44, 296),
            (45.5, 300), (41.5, 310), (38.5, 320), (36.5, 330), (33.5, 340), (34.5, 350), (36.5, 360), (37.5, 370),
            (38.5, 380), (41.5, 390), (44.5, 400), (43, 405), (40, 410), (30, 420), (20, 430), (14, 437), (0, 437)]
# Below the first shield-bearer's thigh: the ruled wall left of the table, and the strip under his
# hanging tunic, down to the table's top.
SHADE_B = [(419, 339), (421, 339), (419, 345), (420, 346), (420, 371), (415, 378), (414, 383), (403, 386), (398, 392),
           (392, 385), (386, 385), (393, 378), (397, 371), (404, 348), (412, 342)]
UNDER_B = [(472, 333), (479, 344), (483, 353), (473, 353), (470, 355), (469, 354), (456, 354), (455, 355), (449, 354),
           (448, 355), (432, 355), (431, 356), (427, 356), (426, 353), (427, 337), (432, 338), (452, 352), (457, 353),
           (462, 348), (465, 342), (471, 336)]
# The ruled floor seen between the fallen men, the feet and the cushion.
FL_A = [(434, 439), (486, 437), (489, 421), (519, 418), (519, 428), (505, 431), (492, 434), (489, 440), (489, 451.5),
        (434, 451.5)]
FLOOR_MID = [(491, 462.5), (520, 462.5), (545, 461), (550, 460.5), (555, 457), (560, 455), (565, 447.5), (570, 446.5),
             (580, 442.5), (590, 442.5), (600, 441.5), (606, 445.5), (612, 447.5), (620, 448.5), (630, 453),
             (640, 461.5), (645, 462.5), (655, 463.5), (650, 466.5), (642, 467), (637, 468), (635, 472), (635, 482),
             (491, 482)]
# The suitor lying under the centre: his faint outline will not hold a flood once the floor is open.
MAN4 = [(521, 380), (537, 377), (545, 379), (563, 374), (581, 372), (594, 371), (603, 372), (608, 376), (612, 390),
        (612, 410), (609, 425), (604, 436), (590, 441), (570, 446), (560, 450), (550, 459), (520, 461), (497, 460),
        (491, 455), (491, 444), (495, 435), (505, 432), (521, 430), (521, 410), (521, 395)]
# The ruled sliver between the centre suitor's leg and the lying man's head.
BY_ARROW = [(518, 355), (520, 355), (526, 367), (526, 375), (522, 376), (519, 379), (513, 378), (509, 381), (509, 383),
            (512, 385), (515, 385), (513, 390), (517, 393), (517, 396), (519, 398), (521, 396), (520, 394), (521, 392),
            (521, 398), (517, 402), (518, 407), (512, 396), (506, 380), (506, 375), (511, 360)]
# The overturned table: open between its post, its rail and the first shield-bearer's shin, and above the rail.
TABLE_IN = [(350, 328), (359, 328), (365, 331), (370, 339), (371, 346), (359, 363), (344, 393), (342, 395), (340, 394),
            (344, 389), (344, 385), (341, 381), (339, 381), (335, 378), (330, 379), (327, 381), (332, 362), (333, 353),
            (331, 351), (330, 350), (327, 353), (328, 356), (326, 359), (322, 379), (320, 383), (315, 387), (314, 392),
            (313, 392), (314, 379), (322, 338), (323, 337), (325, 339), (329, 340), (331, 345), (333, 344), (337, 346),
            (341, 345), (346, 340), (346, 336), (344, 334), (344, 332)]
ABOVE_RAIL = [(330, 286), (382, 286), (384, 291), (384, 296), (383, 297), (384, 304), (391, 308), (400, 308),
              (400, 309), (390, 317), (384, 320), (378, 328), (370, 320), (357, 315), (347, 316), (339, 320),
              (333, 316), (330, 313)]
# The fleeing suitor's arm, raised across his face: its outline is too faint to hold a flood.
ARM_F = [(397, 170), (404, 165), (410, 162), (422, 160), (432, 159.5), (440, 160), (446, 163), (446, 178), (441, 200),
         (431, 200), (422, 196), (410, 192), (400, 187), (394, 181), (392, 176), (393, 172)]
# Between the raised bar and the cloak of the suitor at the right.
CUP_GAP = [(807, 163), (811, 163), (819, 168), (820, 176), (818, 180), (818, 187), (804, 180), (802, 180), (799, 178),
           (781, 173), (781, 172), (783, 170), (790, 169)]
# Between the legs of the suitor with the sword, from his kilt down to the floor.
E_GAP = [(723.5, 383), (727, 376.5), (731, 372.5), (740, 368.5), (750, 368.5), (760, 375.5), (770, 371.5),
         (780, 384.5), (790, 380.5), (800, 386.5), (806, 387.5), (811, 392), (830, 407), (846, 425), (846, 482),
         (694, 482), (694, 460), (696, 448), (703.5, 440), (710.5, 430), (726, 420), (721.5, 410), (723.5, 400)]
# Behind his back heel, out to the plate's edge.
RIGHT_EDGE = [(870, 395), (900, 395), (900, 467), (897, 467), (896, 452), (892, 446), (884, 436), (876, 424), (870, 412)]

# The fight over Patroclus (Iliad 17).
# The shaded shield behind the man in scale armour: its inside, ruled, with the grip.
SHIELD = [(399, 149), (434, 150), (446, 172), (456, 180), (456, 250), (445, 264), (428, 281), (409, 280),
          (397, 262), (394, 250), (386, 181), (388, 170), (393, 160)]
SHIELD_RULING = [[(386, 179.4), (386, 175), (387, 172), (388, 169), (389, 166), (391, 163), (392, 160), (394, 157), (396, 155),
                  (399, 153), (416, 153), (419, 155), (428, 157.5), (432, 158.5), (436, 163), (438.5, 165), (440, 167),
                  (446, 171), (451, 174), (451, 181.5), (408, 181.5), (406, 179.4)],
                 (447, 183, 454, 203), (415, 203, 427, 236), (431, 203, 442, 236), (447, 203, 454, 236),
                 (410, 237, 420, 252), (403, 238, 420, 252), (434, 237, 443, 242), (434, 244, 443, 248),
                 (447, 237, 454, 244), (447, 244, 451, 248), (420, 247, 434, 248),
                 [(443.5, 252.5), (449, 252.5), (447.5, 256.5), (442, 256.5), (442.5, 254)],
                 [(402, 248), (449, 248), (449, 251), (438.5, 252), (438, 259), (441, 262), (438.5, 267), (436, 271),
                  (433.5, 275), (432, 279), (429, 283), (426.5, 286), (417, 288), (414, 285), (410, 281), (406.5, 277),
                  (403, 273), (400, 269), (398.5, 265), (399, 262), (399, 252)]]
# The legs of the man behind the snake shield, ruled dark: the ruling goes, the outlines stay.
REAR_RULING = [(790, 248, 794, 260),
               [(788, 272), (791, 272), (790.5, 276), (792, 280), (794, 285), (797, 290), (798, 295), (800, 300), (802, 305),
                (803, 310), (804, 315), (805, 320), (807, 325), (812, 330), (817, 333), (823, 336), (827.5, 339),
                (830.5, 342), (833.5, 345), (834.5, 348), (835, 351), (835.5, 354), (838, 357), (839.5, 360),
                (841.5, 363), (843, 366), (844, 369), (845.5, 372), (846.5, 375), (848, 378), (849.5, 381),
                (851.5, 384), (852.5, 387), (853.5, 390), (855.5, 393), (857.5, 396), (860, 399), (862, 402),
                (860, 404.5), (857, 406.5), (857, 408.4), (844.5, 408.4), (844.5, 391), (841, 389), (839, 387),
                (837, 385), (835, 383), (833, 381), (831, 379), (829, 377), (827.5, 375), (823, 374), (820, 368), (818, 362),
                (817, 358), (815, 354), (812, 350), (803, 344), (800, 341), (796, 337), (795.5, 331), (795, 325),
                (795, 320), (794, 315), (793, 310), (792, 305), (790, 300), (789, 295), (787, 290), (785.5, 285),
                (786, 280), (787.5, 275)],
               [(682, 240), (716, 240), (712, 243), (710, 246), (706, 249), (704, 252), (701, 255), (698, 257.5),
                (696, 257.5), (692, 255), (690, 252), (688, 249), (685, 246), (684, 243)],
               [(693, 265), (694, 265), (689.5, 270), (686.5, 275), (682, 280), (679, 285), (675.5, 290), (672, 295),
                (670, 300), (668, 300), (669, 295), (673, 290), (675.5, 285), (678.5, 280), (683, 275), (687, 270)],
               [(685, 324.5), (695, 324.5), (695, 330), (699.5, 331), (699.5, 345), (698.5, 346), (698.5, 355),
                (697.5, 356), (697.5, 365), (696.5, 366), (696.5, 375), (695, 376), (695, 391), (684.5, 391),
                (684.5, 373), (683, 372), (683, 366), (681, 365), (681, 356), (679, 355), (679, 337), (680, 336),
                (685, 329)],
               [(840.5, 409.6), (851, 409.6), (848, 412), (845.5, 413.5), (843, 414.6), (840.5, 414.6)],
               [(677, 393.5), (697, 393.5), (697, 402.5), (668, 402.5), (668, 401.5), (670, 399.6), (673, 397.5),
                (675, 395.5)]]
# The ruled ground beyond them, on the right.
FAR_GROUND = [(808, 300), (900, 300), (900, 349), (840, 349), (838, 345), (836.5, 342), (834, 340), (830, 337),
              (826, 334), (819, 331), (814, 327), (810, 321), (808, 311)]
# Between the legs of the man with the snake shield, down through the ruled ground.
STRIDE = [(742, 290), (744, 290), (745, 294), (746, 298), (746, 302), (747, 305), (749, 309), (750, 312), (752, 316),
          (754, 320), (756, 324), (759, 328), (761, 332), (763.5, 336), (766, 340), (767, 344), (770, 348), (773, 352),
          (776, 355), (779, 359), (781, 363), (784, 368), (787, 372), (790, 376), (793, 380), (797, 385), (800, 390),
          (803, 395), (806, 399), (808, 404), (811, 408), (810, 415), (805, 417.5), (780, 417.5), (775, 419.5),
          (703, 419.5), (703, 404), (702, 402.5), (702, 392), (700.5, 391), (700.5, 381), (702, 380), (702, 367),
          (703.5, 366), (703.5, 346), (705.5, 345), (705.5, 331), (703, 330), (703, 320), (706, 316.5), (711, 313.5),
          (717, 309.5), (723, 305.5), (729, 301.5), (735, 297.5), (739, 294)]
# Ruled ground shut in by the legs: between Ajax's back leg and the snake shield-bearer's front leg; above
# Patroclus' arm, beside his head; between that front leg and the dark leg behind it.
V_LOW = [(611, 346), (642, 346), (637, 350), (635, 355), (633, 360), (630, 365), (628, 370), (626, 375), (624.5, 378),
         (622.5, 378), (621, 375), (619, 370), (617, 365), (615.5, 360), (614, 355), (612, 350)]
HEAD_RIGHT = [(566, 372), (598, 372), (600, 376), (602, 380), (603, 384), (604, 387.5), (585, 387.5), (578, 385),
              (573, 383), (570, 381), (567, 378), (566, 375)]
SHIN_GAP = [(673, 356), (675.5, 356), (676, 360), (677, 365), (677.5, 370), (678.5, 375), (679, 380), (679, 387),
            (677, 389), (674, 390), (672, 391), (670, 392.5), (668, 393.5), (666, 395), (663, 396.5), (658, 397.5),
            (653.5, 398.5), (653.5, 380), (655.5, 377), (657.5, 375), (660, 373), (665, 371), (666.5, 369), (669, 365),
            (671, 360)]
# Shut-in background, each outline a little outside the gap's own contours.
SPEAR_ARM = [(32, 149), (104, 153), (105, 158), (121, 156), (124, 166), (124, 171), (122, 173), (113, 178), (102, 181),
             (64, 181), (55, 172), (34, 157), (32, 155)]
RAISED_ARM = [(190, 83), (231, 89), (231, 95), (219, 107), (215, 117), (219, 129), (220, 140), (220, 143), (203, 145),
              (189, 137), (183, 136), (184, 91)]
SHOULDERS = [(159, 122), (165, 122), (165, 136), (169, 144), (191, 158), (207, 166), (216, 168), (216, 178), (219, 185),
             (219, 192), (212, 192), (198, 179), (193, 177), (188, 169), (177, 160), (169, 157), (157, 159), (158, 150),
             (155, 144), (154, 132), (158, 131)]
UNDER_ARM = [(187, 197), (193, 197), (201, 203), (211, 207), (225, 220), (245, 228), (250, 233), (248, 261), (241, 271),
             (235, 271), (231, 267), (221, 255), (219, 249), (209, 235), (191, 218), (187, 205)]
KILT = [(187, 279), (193, 279), (197, 287), (201, 287), (219, 302), (221, 321), (202, 334), (183, 362), (176, 362),
        (169, 354), (159, 345), (153, 336), (142, 331), (129, 330), (129, 324), (138, 317), (160, 307), (180, 291), (187, 290)]
FEET = [(230, 337), (237, 338), (255, 364), (261, 375), (261, 383), (250, 391), (244, 391), (243, 393), (234, 396),
        (232, 399), (225, 400), (211, 399), (204, 392), (204, 389), (197, 385), (196, 379), (191, 375), (191, 369),
        (210, 354), (218, 351)]
FEET2 = [(272, 359), (281, 360), (302, 380), (306, 391), (310, 394), (310, 402), (294, 402), (280, 398), (279, 386), (273, 372)]
OVER_LEGS = [(382, 256), (395, 258), (403, 273), (415, 285), (426, 291), (426, 298), (419, 303), (425, 319), (425, 332),
             (429, 357), (404, 356), (393, 355), (387, 337), (374, 315), (374, 297), (368, 292), (357, 291), (356, 288),
             (352, 284), (348, 283), (346, 279), (346, 273), (366, 271), (377, 263)]
AJAX_ARM = [(375, 82), (437, 86), (443, 114), (446, 116), (446, 119), (450, 124), (452, 126), (452, 133), (440, 134),
            (434, 134), (417, 128), (403, 127), (398, 117), (387, 106), (376, 91)]
AJAX_LEGS = [(494, 269), (521, 269), (528, 279), (545, 296), (551, 307), (574, 329), (580, 347), (591, 356), (598, 366),
             (598, 370), (602, 371), (602, 377), (583, 377), (582, 373), (578, 374), (577, 377), (571, 377), (570, 374),
             (562, 374), (562, 370), (558, 366), (553, 365), (551, 362), (535, 363), (529, 355), (526, 346), (521, 341),
             (515, 339), (508, 341), (473, 341), (460, 346), (454, 346), (452, 331), (446, 320), (446, 312), (460, 297),
             (481, 283)]
SNAKE_ARM = [(757, 70), (768, 70), (768, 76), (747, 91), (739, 99), (733, 99), (731, 95), (721, 81), (722, 74)]
BEHIND = [(818, 212), (825, 212), (833, 219), (844, 224), (857, 227), (861, 230), (862, 240), (870, 259), (870, 270),
          (866, 274), (846, 272), (795, 262), (795, 253), (791, 244), (791, 236), (802, 228), (810, 218)]

PLATES = {
    'iliad': {
        'src': 'app/public/art/flaxman/iliad-book-07.png',
        'erase': [(188, 497, 320, 515)],   # the last ruled lines, too close together to pick out
        'hatch': [GAP, STEP, HEM, UNDER_AJAX],
        'holes': [((400, 120), None),        # under the crossed staffs
                  ((225, 330), GAP),         # between the herald and Hector
                  ((290, 400), STEP), ((191, 495), STEP),
                  ((90, 497), HEM),
                  ((460, 440), UNDER_AJAX),
                  ((510, 130), CROOK),       # inside Ajax's raised arm
                  ((400, 340), UNDER_SHIELDS)],
    },
    'odyssey': {
        'src': 'app/public/art/flaxman/odyssey-book-12.png',
        'hatch': [],
        'holes': [((232, 200), BETWEEN), ((325, 150), PIPER), ((370, 215), LAP)],
        # the far shore, a ruled line out to the ship; a skull the plate's edge cuts in half
        'erase': [(602, 349, 712, 358), (0, 392, 62, 470)],
        'loose': 150,
        'fade': (30, 20),
    },
    # The other heroes' plates, one each.
    'iliad-chariot': {
        'src': 'app/public/art/flaxman/iliad-book-22.png',
        'faint': [DUST, [(598, 330), (612, 300), (650, 300), (655, 380), (600, 386)]],   # and the shadow under the horses
        'fill': [FLYER, FAR_LEG],
        'open': WHEELS + [UNDER_HECTOR],
    },
    'iliad-patroclus': {
        'src': 'app/public/art/flaxman/iliad-book-17.png',
        'erase': SHIELD_RULING + REAR_RULING + [FAR_GROUND],
        'fill': [SHIELD],
        'open': [STRIDE, V_LOW, HEAD_RIGHT, SHIN_GAP],
        'holes': [((60, 168), SPEAR_ARM), ((210, 111), RAISED_ARM), ((195, 166), SHOULDERS), ((220, 235), UNDER_ARM),
                  ((170, 320), KILT), ((225, 380), FEET), ((290, 385), FEET2), ((385, 300), OVER_LEGS),
                  ((416, 105), AJAX_ARM), ((500, 321), AJAX_LEGS), ((740, 78), SNAKE_ARM),
                  ((830, 245), BEHIND)],
    },
    'iliad-ships': {'src': 'app/public/art/flaxman/iliad-book-11.png'},
    'iliad-achilles': {'src': 'app/public/art/flaxman/iliad-book-01.png'},
    'odyssey-bow': {
        'src': 'app/public/art/flaxman/odyssey-book-22.png',
        'hatch': [BOW_LOW, LEGS_FAINT],
        'holes': [((200, 80), BOW_TOP), ((200, 220), BOW_LOW), ((110, 345), LEGS)],
        'faint': [BOW_LOW, LEGS_FAINT],
        'open': [BOW_SIDE, CROOK, GHOST_BG, SHADE_B, UNDER_B, FL_A, FLOOR_MID, E_GAP, RIGHT_EDGE, BY_ARROW, TABLE_IN, ABOVE_RAIL, CUP_GAP] + BOW_SEAM,
        'erase': [(897, 355, 900, 482)],   # the plate's frame
        'fill': [FOREARM, UPPER_ARM, GHOST_HEAD, GHOST_FOOT, MAN4, ARM_F],
    },
    'odyssey-argos': {
        'src': 'app/public/art/flaxman/odyssey-book-17.png',
        # the ruled floor: left of the cloak; between the legs and the staff; between the staff and the dog
        'faint': [[(0, 335), (224, 335), (224, 400), (232, 408), (250, 416), (281, 418), (285, 440), (0, 440)],
                  [(355, 352), (398, 352), (408, 432), (355, 432)],
                  [(414, 360), (552, 360), (552, 366), (515, 396), (494, 412), (470, 430), (420, 440)]],
        # the dark ruled strokes under the feet, the staff's tip and the dog
        'erase': [(130, 493, 289, 522),
                  [(352, 502.5), (398, 501.5), (399.5, 500), (400.5, 493.5), (419, 493.5), (422, 497.5), (432, 499.5),
                   (436, 493), (442, 486), (450, 484), (531, 484), (531, 502), (545, 504), (545, 522), (367, 522),
                   (367, 520), (369, 513), (368.5, 508.5), (360, 506.5), (352, 503.5)],
                  (376, 460, 408, 473),   # two strokes left of the staff, by the far hind paw
                  # a ruled stroke just under the dog's belly
                  [(505, 457.5), (530, 457.3), (538, 456.3), (546, 455.3), (552, 456.3), (560, 455.5), (566, 455.5),
                   (566, 463), (505, 463)],
                  # the fan of ruled strokes beyond the dog's head
                  [(801.5, 405.5), (830, 388), (885, 385), (885, 445), (845, 446), (839.5, 439.5), (833.5, 434), (828, 424),
                   (822, 416.5), (812, 409), (803, 408)]],
        'holes': [((380, 440), None)],   # between his legs and the staff
        'fill': [[(360, 42), (372, 33), (385, 31.5), (396, 34), (404, 41), (408.5, 50), (409.5, 60), (406, 70), (400, 77),
                  (392, 78.5), (385, 75), (375, 70), (362, 60)],   # Odysseus' head
                 [(312.5, 0), (319, 0), (321, 9), (323.5, 13), (324, 25), (329, 29), (331.5, 28.5), (332.5, 35), (331, 40),
                  (334, 55), (336.5, 61), (328, 62), (324.5, 50), (319.5, 31), (315.5, 15)]],   # the top of the staff
        'crop': (214, 0, 852, 522),
    },
    'odyssey-mentor': {
        'src': 'app/public/art/flaxman/odyssey-book-03.png',
        'holes': [((395, 420), [(372, 300), (425, 300), (430, 440), (445, 446), (430, 460), (366, 460)]),    # between Mentor's staff and his cloak
                  ((500, 450), None),    # between Mentor's legs
                  ((612, 420), None),    # between Telemachus' spear and his back leg
                  ((700, 440), None)],   # between Telemachus' legs
        'fill': [[(465.5, 30), (473, 30), (464, 73), (456.5, 73)]],   # Mentor's staff below the knob
        'open': [[(641.5, 123.5), (643.5, 123), (653.5, 135.5), (647.5, 146.5), (639.5, 146.5)],   # under Telemachus' chin
                 [(617, 320), (618.5, 320), (618.5, 346), (616.5, 346)]],   # his spear and the drapery
        'crop': (342, 0, 860, 485),   # the town and the empty left half go
    },
    'odyssey-bard': {'src': 'app/public/art/flaxman/odyssey-book-08.png'},
}


def runs(mask: np.ndarray, length: int, axis: int) -> np.ndarray:
    """Pixels of `mask` that lie in a straight run of at least `length` along `axis`."""
    win = sliding_window_view(mask, length, axis=axis).all(axis=-1)
    out = np.zeros_like(mask)
    for k in range(length):
        if axis == 1:
            out[:, k:k + win.shape[1]] |= win
        else:
            out[k:k + win.shape[0], :] |= win
    return out


def as_img(mask: np.ndarray) -> Image.Image:
    return Image.fromarray((mask * 255).astype('uint8')).copy()   # a copy: fromarray's image cannot be drawn on


def grow(mask: np.ndarray, px: int) -> np.ndarray:
    return np.array(as_img(mask).filter(ImageFilter.MaxFilter(2 * px + 1))) > 0


def shrink(mask: np.ndarray, px: int) -> np.ndarray:
    return np.array(as_img(mask).filter(ImageFilter.MinFilter(2 * px + 1))) > 0


def outline(shape, poly) -> np.ndarray:
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon(poly, fill=255)
    return np.array(im) > 0


def strokes(ink: np.ndarray, where: np.ndarray, length: int) -> np.ndarray:
    """Ruled strokes inside `where`: level runs of ink at least `length` long and only a few pixels tall."""
    return runs(ink, length, axis=1) & ~runs(ink, 5, axis=0) & where


def cut(alpha: np.ndarray, hatch=(), holes=(), erase=(), faint=(), close=(), open=(), fill=()):
    """(line, body): the plate's ink without the ground shading, and the figures' bodies."""
    h, w = alpha.shape
    rubbed = np.zeros(alpha.shape, dtype=bool)
    for box in erase:
        if len(box) == 4 and not isinstance(box[0], tuple):
            x0, y0, x1, y1 = box
            rubbed[y0:y1, x0:x1] = True
        else:
            rubbed |= outline(alpha.shape, box)
    # FAINT outlines: ruled shading (dust, a floor, a sky) is engraved lighter
    # than the contours. Inside these, ink goes unless it is dark at its core.
    core = np.array(Image.fromarray(alpha).filter(ImageFilter.MaxFilter(3)))
    for poly in faint:
        rubbed |= (core < FAINT) & outline(alpha.shape, poly)
    # OPEN outlines: background by hand, where shading too dark to lift fills
    # a shut-in gap (between the spokes of a wheel).
    opened = np.zeros(alpha.shape, dtype=bool)
    for poly in open:
        opened |= outline(alpha.shape, poly)
    rubbed |= opened
    alpha = np.where(rubbed, 0, alpha).astype(alpha.dtype)
    ink = alpha > 40
    pad = 3 * RADIUS + 4
    big = np.zeros((h + 2 * pad, w + 2 * pad), dtype=bool)
    big[pad:pad + h, pad:pad + w] = ink
    if close:
        # CLOSE: strokes laid over breaks in a contour, for the flood only. Flaxman
        # lets a far limb's outline trail off into dashes; a body needs it shut.
        shut = as_img(big)
        for path in close:
            ImageDraw.Draw(shut).line([(x + pad, y + pad) for x, y in path], fill=255, width=2)
        big = np.array(shut) > 0
    # Round dilation: blur, then keep anything the ink reached.
    wall = as_img(big).filter(ImageFilter.GaussianBlur(RADIUS / 2)).point(lambda v: 255 if v > 14 else 0)
    ImageDraw.floodfill(wall, (0, 0), 128)
    inside = np.array(wall) != 128
    # Round erosion, to take the dilation back off the outer edge.
    inside = np.array(as_img(inside).filter(ImageFilter.GaussianBlur(RADIUS / 2)).point(lambda v: 255 if v > 241 else 0)) > 0
    inside = inside[pad:pad + h, pad:pad + w]

    # Ruled strokes: long level runs of ink no more than a few pixels tall.
    ruled = np.zeros_like(ink)
    for poly in hatch:
        ruled |= outline(ink.shape, poly)
    stroke = strokes(ink, ruled, 9)
    # Not the last few pixels of a stroke: where it runs into a contour, the contour must hold.
    core = np.zeros_like(stroke)
    core[:, 3:-3] = sliding_window_view(stroke, 7, axis=1).all(axis=-1)
    stroke = core
    thin = np.array(as_img(ink & ~stroke).filter(ImageFilter.GaussianBlur(1.2))) > 20

    gone = np.zeros_like(ink)
    for (x, y), poly in holes:
        stop = thin | ~outline(ink.shape, poly) if poly else thin
        if stop[y, x]:
            # On a line: start from the nearest clear spot within a few pixels.
            near = [(abs(dx) + abs(dy), x + dx, y + dy) for dx in range(-6, 7) for dy in range(-6, 7)
                    if 0 <= y + dy < h and 0 <= x + dx < w and not stop[y + dy, x + dx]]
            if not near:
                raise SystemExit(f'hole {x},{y} starts on a line')
            _, x, y = min(near)
        im = as_img(stop)
        ImageDraw.floodfill(im, (x, y), 128)
        gone |= np.array(im) == 128
    # A hole takes with it the ink it surrounds: shading, and the ends of ruled lines.
    swallowed = shrink(grow(gone, 4), 4)
    line = alpha.copy()
    line[swallowed] = 0
    body = inside & ~grow(swallowed, 1) & ~opened
    # FILL outlines: a body by hand, drawn just inside its contour, where the
    # contour is too broken to hold a flood.
    for poly in fill:
        body |= outline(alpha.shape, poly)
    return line, body


def attached(ink: np.ndarray, seed: np.ndarray) -> np.ndarray:
    """The ink joined to `seed` through ink."""
    kept = seed & ink
    while True:
        more = grow(kept, 2) & ink
        if (more == kept).all():
            return kept
        kept = more


def marks(ink: np.ndarray, least: int) -> np.ndarray:
    """The ink in joined marks of at least `least` pixels."""
    h, w = ink.shape
    seen = np.zeros_like(ink)
    out = np.zeros_like(ink)
    for y0, x0 in zip(*np.nonzero(ink)):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        todo, mark = [(y0, x0)], []
        while todo:
            y, x = todo.pop()
            mark.append((y, x))
            for ny in range(max(y - 1, 0), min(y + 2, h)):
                for nx in range(max(x - 1, 0), min(x + 2, w)):
                    if ink[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        todo.append((ny, nx))
        if len(mark) >= least:
            ys, xs = zip(*mark)
            out[ys, xs] = True
    return out


def save(mask: Image.Image, name: str, quality=62):
    full = mask
    for suffix, width in (('', full.width), ('-480', 480), ('-320', 320)):
        im = full if width == full.width else full.resize((width, round(full.height * width / full.width)), Image.LANCZOS)
        Image.merge('RGBA', (Image.new('L', im.size, 255),) * 3 + (im,)).save(
            f'{OUT}/{name}{suffix}.webp', quality=quality, alpha_quality=80, method=6)
        print(f'{OUT}/{name}{suffix}.webp', im.size)


def regions(body: np.ndarray, ink: np.ndarray, least=350):
    """Shut-in areas of a cut, largest first, as (x, y, size): where to look for background kept by mistake."""
    free = as_img(body & ~grow(ink, 1)).point(lambda v: 255 if v else 0)
    found = []
    arr = np.array(free)
    for y in range(4, arr.shape[0], 6):
        for x in range(4, arr.shape[1], 6):
            if arr[y, x] == 255:
                ImageDraw.floodfill(free, (x, y), 100)
                now = np.array(free)
                area = (now == 100)
                if area.sum() >= least:
                    ys, xs = np.nonzero(area)
                    k = len(ys) // 2
                    found.append((int(xs[k]), int(ys[k]), int(area.sum())))
                now[area] = 0
                free = Image.fromarray(now).copy()
                arr = now
    return sorted(found, key=lambda r: -r[2])


args = sys.argv[1:]
preview = args[args.index('--preview') + 1] if '--preview' in args else None
only = args[args.index('--only') + 1].split(',') if '--only' in args else None
if '--out' in args:
    OUT = args[args.index('--out') + 1]
for name, cfg in PLATES.items():
    if only and name not in only:
        continue
    alpha = np.array(Image.open(cfg['src']).convert('RGBA'))[..., 3]
    line, body = cut(alpha, **{k: cfg[k] for k in ('hatch', 'holes', 'erase', 'faint', 'close', 'open', 'fill') if k in cfg})
    ink = line > 40
    solid = shrink(body, 3)                      # the bodies without the loose lines
    keep = attached(ink | body, solid)
    if 'loose' in cfg:
        below = np.zeros_like(ink)
        below[cfg['loose']:] = True
        keep |= marks(ink & below, SPECK)
    near = grow(solid, 4)                        # a body and the contour round it
    flesh = np.array(as_img(shrink(body, 1)).filter(ImageFilter.GaussianBlur(0.8)), dtype=float)
    figure = np.maximum(flesh * (1 - line / 255.0) * near, line * ~near) * grow(keep, 1)
    x0, y0, x1, y1 = cfg.get('crop', (0, 0, alpha.shape[1], alpha.shape[0]))
    figure = figure[y0:y1, x0:x1]
    if 'fade' in cfg:
        left, right = cfg['fade']
        ramp = np.ones(figure.shape[1])
        if left:
            ramp[:left] = np.linspace(0, 1, left)
        if right:
            ramp[-right:] = np.linspace(1, 0, right)
        figure = figure * ramp
    figure = Image.fromarray(figure.astype('uint8'))
    save(figure, f'{name}-figure', quality=74)
    if preview:
        # The cut on its field at twice the size, with the plate's own
        # coordinates along a grid and the shut-in areas numbered by size.
        field = (34, 86, 122) if 'odyssey' in cfg['src'] else (98, 28, 53)
        w, h = figure.size
        p = Image.new('RGB', (w, h), field)
        p.paste((246, 240, 228), mask=figure)
        p.save(f'{preview}/{name}.png')
        p = p.resize((w * 2, h * 2), Image.LANCZOS)
        d = ImageDraw.Draw(p)
        for gx in range((x0 // 50 + 1) * 50, x1, 50):
            d.line([((gx - x0) * 2, 0), ((gx - x0) * 2, h * 2)], fill=(255, 210, 0) if gx % 100 == 0 else (150, 130, 60), width=1)
            if gx % 100 == 0:
                d.text(((gx - x0) * 2 + 3, 2), str(gx), fill=(255, 230, 0))
        for gy in range((y0 // 50 + 1) * 50, y1, 50):
            d.line([(0, (gy - y0) * 2), (w * 2, (gy - y0) * 2)], fill=(255, 210, 0) if gy % 100 == 0 else (150, 130, 60), width=1)
            if gy % 100 == 0:
                d.text((3, (gy - y0) * 2 + 2), str(gy), fill=(255, 230, 0))
        for i, (rx, ry, size) in enumerate(regions(body, ink)[:40]):
            print(f'  {name} area {i}: ({rx}, {ry}) {size}px')
            d.text(((rx - x0) * 2 - 6, (ry - y0) * 2 - 6), str(i), fill=(230, 0, 60))
        p.save(f'{preview}/{name}-grid.png')
