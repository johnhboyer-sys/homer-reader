"""Flaxman's plates cut to solid figures.

The poems' heroes (the home page, /start/, the poem indexes, the landing
pages, the poem cards) are fields of flat colour, wine for the Iliad and sea
for the Odyssey, with a group from each poem set on its field as a solid
shape. A book's plate in the poem's book list and at the head of its page is
the same cut, in the poem's colour on the page. A line drawing has no body,
so this writes, per plate, app/public/art/solid/<name>.webp: the figures as
solid shapes, the engraved lines inside them cut clean through so the ground
shows as the line, and the loose lines that touch them (spears, staffs, a
ground line) kept as they are. Each is also written 480 and 320 px wide.
They are alpha masks; the page gives them their colour. A whole plate is
named for its file (iliad-book-07); iliad-achilles and odyssey-bard are one
figure each, cropped from Iliad 1 and Odyssey 8 for the poem cards.

A plate's outlines are constants above PLATES. Give a new plate's constants
a prefix of their own (I17_, O22_): they share one namespace, and a second
CROOK silently replaces the first.

Method for the bodies: thicken the ink a little to close hairline gaps, flood
the outside from the border, keep what the flood cannot reach. That also keeps
background the figures shut in between them, so each plate lists HOLES: a
point in such a gap, flooded out to the engraved lines, with an optional
outline the flood may not leave (the lines have breaks). HATCH outlines mark
Flaxman's ruled ground shading under the duel: inside them the ruled strokes
do not stop a flood, and whatever ink a hole swallows comes off the plate too.
ERASE boxes and outlines take off ink outright; FAINT, UNRULE, OPEN, FILL and CLOSE
are the hand tools for a plate the flood cannot read (see cut()). Ink that touches no body is plate dirt and
is dropped, except below LOOSE, where the Sirens' flowers and bones lie apart
on the shore; there a mark goes only if it is smaller than SPECK pixels. KEEP outlines hold loose ink that is
picture whatever its size (a starry sky, the rays of a glory). FADE lets the Sirens' plate run out softly at its sides, where
the scan's frame cuts the shore and the ship.

Needs Pillow and numpy; neither is a build dependency, and the output is
committed. Run from the repo root:

    python3 scripts/hero-figures.py [--only <name>,<name>] [--preview <dir>] [--out <dir>]
"""
import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

OUT = 'app/public/art/solid'
RADIUS = 3
SPECK = 30
FAINT = 165


# The Sirens: between the first two; inside the piper's arm, under her flute; between her arm and the third.
BETWEEN = [(221, 152), (246, 146), (240, 250), (222, 250)]
PIPER = [(289, 116), (312, 113), (336, 134), (352, 150), (352, 170), (344, 182), (338, 200), (308, 204),
         (303, 190), (298, 162), (293, 144), (290, 130)]
LAP = [(338, 202), (356, 180), (364, 172), (398, 196), (408, 190), (402, 215), (404, 254), (380, 254),
       (350, 250), (322, 244), (312, 234)]


# Penelope carries the great bow to the suitors (Odyssey 21).
# The first maid's face, neck and the hair under her band: the profile is too faint to hold a flood.
O21_FACE = [(302.5, 201), (302, 214), (300, 224), (297.5, 229.5), (305, 236), (326, 241), (337, 237), (339.5, 234),
            (340, 227), (342, 224.5), (357, 224), (358.5, 222), (359.5, 213), (361, 209), (364, 207.5), (368, 205.5),
            (369.5, 203), (369.5, 186), (369, 170), (366, 164), (355, 160), (330, 165), (300, 175), (292, 185),
            (290, 195), (291.5, 205), (301.5, 202)]
# The first maid's back, from her shoulder to her hip: its outline is too faint to hold a flood.
O21_BACK = [(274, 415), (285, 400), (300, 405), (330, 440), (340, 560), (330, 640), (290, 650), (271, 648),
            (271.5, 630), (272, 600), (272, 560), (273, 545), (274, 520), (275, 500), (271, 480), (271, 455), (272, 430)]
# Her robe's back edge down to the trailing fold: the floor ruling runs into it.
O21_BACK_LOW = [(271.5, 600), (270.5, 617), (268.5, 627), (267.5, 637), (264, 664), (260.5, 677), (252.5, 694),
                (243.5, 707), (237.5, 724), (232.5, 744), (229.5, 764), (226, 781), (223.5, 789), (221.5, 797),
                (245, 797), (265, 760), (285, 700), (290, 650), (285, 600)]
# The fold of her chiton that trails on the ground behind her.
O21_TRAIN = [(221, 802), (228, 796), (274, 798), (276, 856), (266, 856), (254, 849), (244, 843), (232, 838),
             (212, 836), (210.5, 830), (211, 824), (214, 816), (219, 806)]
# The ruled floor lines behind her heel, left of that fold.
O21_GROUND = [(55, 826), (212, 826), (212, 838), (232, 840), (244, 845), (254, 851), (262, 856), (266, 859),
              (266, 866), (55, 866)]
# Penelope's neck and the hand that holds her veil to her face.
O21_NECK = [(752, 216), (760, 215), (770, 217), (785, 216), (795, 218), (803, 226), (806, 238), (800, 250),
            (785, 252), (760, 250), (752, 245)]
# The casket's right foot and the corner of its base above it.
O21_CASKET_FOOT = [(600, 331), (609, 331), (612, 334), (614, 337), (616, 341), (617, 345), (613, 348.5), (608, 346),
                   (604, 341), (600, 339)]
# The ruled floor: left of the first maid; between the second maid's front leg and Penelope. Kept a few px off
# the faint contours; the strokes that reach those contours come off by UNRULE, which keeps the contours.
O21_FLOOR_L = [(0, 580), (262, 580), (262, 640), (258, 664), (254, 677), (247, 694), (238, 707), (232, 724),
               (227, 744), (224, 764), (220, 781), (216, 795), (0, 795)]
O21_BACK_RULE = [(240, 600), (276, 600), (274, 640), (270, 664), (266, 680), (258, 698), (249, 711), (243, 728),
                 (238, 746), (235, 766), (231, 783), (228, 797), (205, 797), (205, 600)]
O21_FLOOR_M = [(580, 600), (668, 600), (652, 660), (640, 705), (630, 735), (620, 760), (612, 785), (549, 785),
               (551, 774), (555, 751), (560, 721), (565, 677), (572, 620)]
O21_GAP_RULE = [(555, 640), (680, 640), (660, 680), (648, 710), (638, 735), (628, 760), (620, 785), (550, 785)]
# Under the second maid's robe and front foot: the floor ruling below its top stroke, which stays as her ground.
O21_UNDER_FOOT = [(486, 809.5), (597, 809.5), (597, 826), (486, 826)]


# Iliad 18: the ruled sea round the Nereids
I18_SEA_LEFT = [(0, 385), (44, 385), (38, 395), (32, 405), (30, 420), (31, 435), (35, 444), (44, 447), (52, 449.5),
                (60, 454.5), (63, 458), (62, 462), (59.5, 470), (58.5, 480), (58, 490), (55, 494), (40, 498), (20, 503),
                (3, 510), (0, 511)]
I18_SEA_FACE = [(73, 384), (113, 383), (118, 392), (123, 403), (129, 412), (130, 416), (120, 418.5), (110, 421.5),
                (100, 424.5), (92, 427), (82, 425), (82, 420), (80, 413), (77, 406), (73.5, 401), (72, 396)]
# the sea under the lowest Nereid's breast, between it and the drapery: its top follows her contour
I18_SEA_BELLY = [(162, 515.5), (170, 513.5), (178, 512.8), (188, 512.8), (194, 513.3), (198, 516), (201, 520),
                 (190, 521.5), (175, 522), (162, 522)]
I18_SEA_LOW = [(153, 556), (160, 556), (170, 567), (184, 585), (150, 585), (152, 575), (153, 565)]
# the sea below the drapery's tail and the legs: its upper edge follows the drapery's lower contour
I18_SEA_BOTTOM = [(252, 551), (262, 546), (272, 541), (283, 536), (292, 531), (299, 527.5), (305, 526),
                  (320, 523.3), (335, 521.6), (343, 521), (348, 518.5), (352, 516), (356, 513.5), (361, 510.5),
                  (368, 505.5), (376, 500), (384, 493.5), (392, 486), (400, 488), (420, 478), (440, 468), (460, 458), (580, 470), (585, 520), (640, 520), (640, 585), (259.5, 585), (250, 570), (245, 557)]
# the stubs of sea ruling on the back of the upper-left Nereid's hair
I18_HAIR_RULE = [(22, 399), (42, 398), (45, 403), (41, 415), (41, 440), (45, 446), (22, 446)]
# the Nereid's legs under the water, between the drapery and the plate's foot: body, its ruling off, with the
# sea's stubs against their outer contours
I18_LEGS = [(161, 555), (238, 553), (253, 585), (190, 585)]
I18_LEGS_RULING = [(150, 557), (262, 556), (272, 585), (150, 585)]
# what is left of that ruling inside the two legs, rubbed out between their contours
I18_LEGS_IN = [[(167, 557.5), (190, 557.5), (210, 584.5), (192, 584.5)],
               [(195.5, 557.5), (238.5, 557.5), (253, 584.5), (215, 584.5)]]


# Athena tells sleeping Penelope of her son (Odyssey 4).
# The end of the phantom's drapery, cut by the plate's left edge, down to its lowest fold's outer line.
O04_DRAPE_END = [(0, 364), (6, 358), (12, 354), (20, 349), (30, 347), (42, 348), (50, 357), (58, 352), (66, 350),
                 (75, 352), (85, 356), (100, 357), (125, 355), (140, 352), (140, 438), (130, 442.5), (120, 445.5),
                 (110, 449.5), (100, 454.5), (90, 456.5), (80, 459.5), (70, 460.5), (60, 462.5), (50, 463.5), (40, 462.5),
                 (32, 460.5), (28, 458.5), (25, 455.5), (22, 453.5), (15, 453.5), (0, 453.5)]
# The ruled floor left of the couch, split round the lamp stand (pole, knobs, tripod), which stays; one row
# (y 527-528, x 95-185) stays as the lamp's ground line.
O04_FLOOR_W = [(0, 457), (15, 457), (25, 462), (35, 463), (48, 466), (65, 464), (80, 462), (95, 458), (110, 452.5), (125, 447), (137.5, 442.5),
               (137.5, 473.5), (130.5, 474), (130, 485), (136.5, 486), (136.5, 490.5), (130.5, 491), (130.5, 499.5),
               (126.5, 504.5), (123, 511), (118, 515), (112, 513.5), (108, 512.5), (102.5, 514.5), (101, 522),
               (103, 526.2), (95, 526.2), (95, 529), (105, 529), (105, 571), (0, 571)]
O04_FLOOR_E = [(145, 439.5), (150, 437.5), (175, 424.5), (200, 411), (225, 395.5), (250, 376), (270, 359.5), (277, 353),
               (283, 347.5), (290, 343.5), (303, 346.5), (301.5, 350), (297.5, 355), (295.5, 360), (283.5, 375),
               (265.5, 390), (255.5, 400), (253.5, 410), (251.5, 420), (249.5, 430), (249.5, 440), (250, 488), (282, 488), (282, 571), (105, 571), (105, 529),
               (185, 529), (185, 526.2), (110.5, 526.2),
               (110.5, 525.8), (117.5, 523.5), (122.5, 521.5), (127.5, 516.5), (130, 511), (133.5, 506), (139.5, 505.8),
               (146.5, 505.8), (149, 509.5), (151.5, 515), (155, 519.5), (160, 522.3), (164, 524), (167.5, 526),
               (174.5, 525.5), (177, 520.5), (174, 515), (168, 512), (168.5, 505), (164.5, 501), (158.5, 498.5),
               (153, 496.5), (152, 491), (145, 490.5), (145, 486), (152, 485), (151.5, 474), (145, 473.5)]
# Under the couch: left of the hanging cloak (and beside the near leg, below the side face's base); right of it
# to the far leg; between the two right legs. Each is split round one row of the ruling, kept as the ground line:
# y 562-563 on the left, y 555-556 on the right.
O04_UNDER_L = [(331, 482), (519.5, 482), (519.5, 533), (510, 537.5), (497, 541), (484, 544), (481, 551), (480, 561.3),
               (317.5, 561.3), (317.5, 554.5), (313.5, 554.5), (313.5, 537.5), (331, 537.5)]
O04_UNDER_L_LOW = [(287, 564.6), (479, 564.6), (480, 571), (287, 571)]
O04_UNDER_R = [(682, 482), (773, 482), (773, 526), (769, 539), (814, 539), (814, 554.2), (620, 554.2), (616, 550),
               (621.5, 545), (628, 540), (639.5, 530), (649.5, 520), (657.5, 510), (666.5, 500), (675.5, 490)]
O04_UNDER_R_LOW = [(624, 557.6), (814, 557.6), (814, 563.5), (852, 563.5), (849.5, 553), (849.5, 538), (900, 536),
                   (900, 571), (560, 571), (567, 568.5), (577, 565.5), (592, 562.5), (624, 558)]
O04_LEGS = [(803.5, 482), (814, 482), (814, 539), (803.5, 539)]
# The ruled floor between the couch's tassel and its near left leg, under the frame.
O04_FRINGE_GAP = [(277.5, 478.5), (285.5, 478.5), (285.5, 489), (268, 489), (272, 486), (276, 482)]


# Eurycleia knows Odysseus by his scar (Odyssey 19).
# The ruled wall behind Eurycleia and above Odysseus' knee.
O19_WALL = [(470, 0), (900, 0), (900, 483), (866, 483), (862, 472), (852, 455), (842, 440), (832, 438), (799, 440),
            (801, 430), (804, 420), (803, 410), (804, 400), (805, 390), (805, 380), (803, 370), (802, 360), (801, 350),
            (797, 340), (791, 330), (794, 320), (793, 310), (790, 300), (786, 290), (780, 280), (774, 270), (767, 260),
            (759, 250), (749, 240), (729, 230), (721, 228), (719, 215), (717, 205), (711, 195), (704, 180), (690, 168),
            (670, 160), (645, 170), (637, 195), (632, 215), (645, 234), (662, 240), (670, 250), (669, 260), (666, 270),
            (669, 280), (663, 289), (655, 295.5), (600, 295.5), (590, 293), (578, 286), (570, 280), (545, 275), (520, 255),
            (470, 240)]
# The ruled floor: under Penelope's chair and dress; under Odysseus' chair; round his far leg and the basin.
O19_FLOOR_L = [(0, 440), (258, 440), (258, 456), (300, 460), (312, 456), (312, 483), (0, 483)]
O19_UNDER_SEAT = [(369, 390), (480, 390), (480, 457), (472, 457), (472, 447), (466, 439), (455, 434), (440, 433), (425, 431),
                  (405, 420), (380, 402), (369, 397)]
O19_FLOOR_M = [(487, 330), (560, 330), (600, 380), (640, 420), (690, 440), (700, 483), (487, 483)]
# Between Eurycleia's two arms and Odysseus' thigh, a little inside all three contours.
O19_ARMS = [(596, 321), (610, 323), (620, 325), (634, 327.3), (650, 327.8), (660, 327.5), (656, 331), (643.7, 340),
            (628, 352), (624.5, 354), (621.5, 352), (611.2, 340), (598, 325)]
# Under Odysseus' shin, down to the basin's rim.
O19_UNDER_SHIN = [(565, 345), (600, 380), (625, 410), (660, 432), (690, 440), (690, 452), (560, 455), (540, 450), (548, 410),
                  (556, 370)]
# Under Penelope's chair: between the front leg and the lampstand; between the lampstand and the back leg.
O19_CHAIR_1 = [(137, 384), (183, 384), (183, 410), (180, 418), (180, 437), (183, 455), (183, 465), (180, 475), (172, 483),
               (76, 483), (82, 478), (89, 472), (96, 467), (101, 462), (107, 457), (111, 452), (116, 447), (119, 442),
               (122, 437), (125, 432), (127, 427), (129.5, 422), (131, 417), (132.5, 412), (133.5, 407), (135, 402),
               (136.5, 395)]
O19_CHAIR_2 = [(198, 384), (209, 384), (210, 392), (211, 402), (212, 407), (213, 412), (215, 417), (217, 422), (219, 427),
               (221, 432), (224, 437), (227, 442), (230, 447), (234, 452), (237, 457), (243, 462), (247.5, 466), (250.5, 468),
               (254, 470), (256.5, 472), (260, 474), (263, 476), (267, 478), (270, 480), (273.5, 482), (274, 483), (200, 483),
               (198, 470)]
# The ruled wall between the footstool's right end and Odysseus' chair leg.
O19_BY_STOOL = [(477.5, 452), (484, 452), (484, 483), (476, 483), (476, 478), (476.5, 474), (475.5, 470), (474.5, 466.5),
                (477.5, 462), (478, 459)]
# Beside the lampstand's foot, below its ball: the ruled floor either side of it, and the ruling across the stem.
O19_LAMP_L = [(180, 458), (182, 458), (182, 467), (182.5, 475), (185.5, 476), (185.5, 483), (172, 483), (180, 475)]
O19_LAMP_R = [(198, 458), (198.5, 467), (198.5, 475), (194.5, 476), (194.5, 483), (200, 483)]
O19_LAMP_STEM = [(185, 475.5), (196, 475.5), (196, 483), (185, 483)]
# The floor's ruling across the front leg's foot.
O19_LEG_TIP = [(18, 466), (75, 466), (75, 483), (18, 483)]
# The chair's two saber legs.
O19_FRONT_LEG = [(116, 383), (133, 383), (133, 395), (131, 407), (129, 417), (125, 427), (120, 437), (113, 447), (104, 457),
                 (93, 467), (80, 477), (70, 482), (25, 482), (30, 478), (52, 472), (66, 467), (76, 462), (83, 457), (89, 452),
                 (94, 447), (98, 442), (101, 437), (105, 432), (107, 427), (110, 422), (111, 417), (113, 412), (114, 407),
                 (116, 400)]
O19_BACK_LEG = [(212, 382), (226, 382), (227, 402), (230, 417), (234, 427), (239, 437), (246, 447), (254, 457), (262, 465),
                (268, 472), (258, 476), (250, 468), (244, 462), (236, 452), (229, 442), (223, 432), (219, 422), (215, 412),
                (213, 402)]
# The ends of the wall's ruling along Eurycleia's back.
O19_BACK_RULE = [(732, 229), (752, 238), (762, 248), (770, 258), (777, 268), (783, 278), (789, 288), (793, 300), (796, 310),
                 (797, 320), (795, 330), (800, 340), (804, 350), (805, 360), (806, 370), (808, 380), (807, 400), (806, 410),
                 (807, 420), (803, 430), (802, 438), (816, 438), (822, 380), (812, 300), (798, 270), (775, 240), (745, 224)]
# Eurycleia's right foot, toes under, its sole in ruled shadow.
O19_FOOT = [(817, 444), (826, 440), (832, 437), (840, 438), (846, 445), (848, 455), (852, 462), (858, 470), (861, 478),
            (861, 482), (815, 482), (816, 460)]
# The basin below its rim: its sides are not drawn.
O19_BASIN = [(561, 452), (565, 447), (580, 444), (620, 443), (660, 444), (670, 448), (672, 455), (672, 483), (561, 483)]
# Odysseus' far foot, ruled dark and so close that 'unrule' cannot part the strokes: its inside is erased, and
# the foot stays solid inside its outline (O19_FAR_SHIN).
O19_FAR_FOOT = [(538, 466.5), (548.5, 466.5), (549, 483), (539.5, 483), (538, 475)]
# The ruled wall's last strokes above the basin's rim.
O19_ABOVE_RIM = [(583, 436), (645, 436), (645, 441), (620, 441.5), (583, 442), (567, 446), (566, 440)]
# The ruled wall between his far shin and the basin, above that foot.
O19_BY_FOOT = [(540.5, 447), (557, 447), (558.5, 452), (558, 456), (555, 460), (549, 463.5), (537.5, 463.5), (538.5, 455)]
# Odysseus' far leg, standing in shadow under the chair.
O19_FAR_SHIN = [(553, 322), (560, 338), (564, 350), (560, 362), (555, 372), (553, 392), (549, 410), (544, 428), (538, 446),
                (534, 462), (536, 465.5), (549.5, 465.5), (550, 476), (551, 483), (509, 483), (509, 380), (512, 362), (522, 350),
                (536, 338), (546, 328)]


# The Harpies carry off the daughters of Pandareus (Odyssey 20).
# Ruled sky above the left Harpy's wing.
O20_SKY_TOP = [(58, 0), (370, 0), (370, 56), (215, 56), (205, 62), (192, 60), (175, 54), (155, 49), (130, 42),
               (100, 31), (58, 12)]
# Ruled sky below the wing's long feathers and left of their tips, down to the Harpy's arm.
O20_SKY_LEFT = [(58, 61.5), (90, 69), (112, 74.5), (128, 79), (131, 85), (133, 95), (136, 105), (138, 115), (139, 125),
                (141, 135), (139, 143), (130, 150), (122, 155), (115, 162), (109, 172), (105, 182), (103, 186),
                (97, 193), (85, 197), (58, 197)]
# The sky's ruling over and under the wing, where it touches the feathers: it goes, the feathers stay.
O20_WING_RULE = [(58, 5), (110, 22), (150, 38), (215, 50), (215, 66), (150, 64), (135, 72), (128, 84), (58, 70)]
# The wing's long feathers, running out to the frame.
O20_WING_L = [(58, 17), (100, 35), (130, 46), (150, 52), (140, 56), (132, 62), (128, 76), (115, 73), (103, 69.5),
              (88, 67), (72, 63), (58, 59.5)]
# The right-hand Harpy's open wing, top right.
O20_WING_R = [(702, 44), (712, 38), (722, 30), (735, 22), (750, 14), (765, 7), (780, 2), (795, 1), (820, 9), (850, 19),
              (876, 29), (876, 33), (860, 35), (820, 37), (790, 37), (770, 36), (755, 40), (740, 44), (725, 47),
              (710, 48)]
# Ruled shading across that Harpy's body and the sky beside it.
O20_SKY_RIGHT = [(643, 67), (690, 67), (712, 55), (730, 48), (860, 48), (860, 125), (750, 125), (745, 106),
                 (643, 104)]
# The same ruling right of her arm and under her body, as dark as her lines: it goes, her claws stay.
O20_RULE_R = [(728, 48), (860, 48), (860, 125), (643, 125), (643, 107), (700, 107), (728, 95), (730, 70)]
# The two lit clouds at bottom left, each on its own scalloped outline. The upper one runs at its right into its
# ruled dark end, out to the left maiden's robe; the line where the lower cloud passes in front of it is shared
# by both, so it cuts as one thin line. The ruling beyond the upper cloud's right end is its shadow, and goes.
O20_CLOUD_UP = [(118, 424), (118, 416), (119, 414), (121, 411), (123, 408.5), (127, 406), (133, 403), (137, 401),
                (140, 399.5), (150, 399), (158, 398.5), (161, 400.5), (164, 400), (168, 398.5), (172, 398), (180, 398.5),
                (186, 399), (190, 398), (194, 397), (199, 396), (203, 396.5), (206, 398), (209, 398), (211, 397),
                (213, 394), (216, 391.5), (220, 389), (226, 387.5), (235, 387.5), (243, 387.5), (247, 389), (251, 391.5),
                (256, 392.5), (260, 393), (266, 393.5), (272, 393.5), (276, 394), (284, 396), (288, 398), (291, 400.5),
                (294, 405), (297, 411), (298, 416), (296.5, 421.5), (293, 426), (289, 428.5), (283, 428), (275, 428), (268, 428.5), (260, 430), (252, 432),
                (247, 434), (240, 436), (233, 438.5), (226, 439.5), (220, 438.5), (213, 438), (209, 437.5), (205, 439),
                (200, 440), (196, 441), (192, 440), (188, 439), (183, 440), (170, 439.5), (167, 438), (163, 436.5),
                (160, 437.5), (155, 438), (150, 437.5), (142, 436.5), (138, 436), (133, 434), (129, 432), (125, 430.5),
                (122, 429), (119, 425)]
# The lower cloud, in front of it. Its right side is not drawn: two soft lobes down to where its bottom lobe ends.
O20_CLOUD_LOW = [(213, 442), (218, 441.5), (223, 440.5), (226, 439.5), (233, 438.5), (240, 436), (247, 434), (252, 432),
                 (260, 430), (268, 428.5), (275, 428), (283, 428), (289, 428.5), (292, 436), (294, 445), (292.5, 453),
                 (288.5, 459), (291.5, 466), (292, 475), (290, 484), (286, 491), (285, 495), (283, 497), (280, 499),
                 (277, 501), (274, 502), (268, 502.5), (268, 505), (266, 508), (263, 509.5), (258, 510.5), (250, 512),
                 (244, 511), (238, 510), (232, 511), (226, 510.5), (222, 509), (220, 507), (219, 504.5), (214, 504),
                 (208, 502.5), (203, 501), (199, 499), (197, 497), (194, 494), (192, 491), (191, 487), (191, 483),
                 (193, 479), (195, 476), (197.5, 473.5), (195, 470), (194, 465), (194, 460), (195, 457), (197, 453),
                 (199, 450), (202, 447.5), (206, 445.5), (210, 444)]
# The ruling inside the upper cloud's right end goes (clear of the line between the clouds).
O20_SHADE = [(276, 411), (318, 409), (321, 427), (300, 427.5), (290, 427), (282, 426), (276, 422)]
# The ruled shadow between the upper cloud's end and the left maiden's robe, running down her robe, and the
# cross-hatched point it hangs in under the curl of her robe: shading, it goes, out to the robe's contour.
O20_WEDGE = [(291.5, 430.5), (295, 428), (298.5, 424), (300, 416), (299.5, 410.5), (305, 408), (314.8, 407),
             (315, 415), (316.5, 421), (318.5, 425), (319.8, 429), (320.8, 432), (322.5, 435),
             (323.8, 438), (324.8, 441), (326, 443.5), (328.5, 445.5), (331, 447.5), (333.5, 449.3), (335.5, 451),
             (337, 453), (339.5, 455.5), (341.8, 457.5), (344, 459), (347, 460.3), (351, 461.3), (353.5, 463),
             (354, 468.5), (358, 471.2), (365, 472.5), (372, 472.3), (375.5, 472.5), (377.5, 476), (378, 480),
             (379.5, 484), (381.5, 487.5), (384, 490.5), (384, 500), (330, 500), (300, 470), (297, 440)]
# The ruled cloud passing behind the maidens' feet: its ruling goes, all but the line the hems stand on.
O20_BAND = [(382, 463), (640, 463), (640, 481.8), (538, 481.8), (538, 477), (382, 477)]
# The same cloud coming out at the right, where the last maiden's foot rests on it: its lit lobe, which is drawn.
O20_BANK = [(641, 466), (643, 457), (652, 452), (662, 451), (673, 452), (682, 456), (689, 461.5), (694, 468),
            (695.5, 476), (693, 484), (688, 489.5), (683, 483), (681, 480.5), (677, 482), (673, 484.5),
            (669, 486), (662, 487.5), (656, 488), (650, 489), (645, 488.5), (641, 482)]
# The ruled strokes that run on to the right of it have no outline of their own: shading, and it goes.
O20_BANK_SHADE = [(696, 450), (896, 450), (896, 513), (689, 513), (689, 491), (694.5, 485), (697, 476), (695.5, 467), (691, 460)]
# Its ruling, clear of the foot on it, so the foot keeps its outline.
O20_BANK_RULE = [(647, 450), (896, 450), (896, 513), (660, 513), (660, 490), (655.5, 488.5), (656, 483), (655.5, 478),
                 (652.5, 473), (650.5, 467.5), (647, 462)]
# The right-hand Harpy's body under the ruling, with its talons.
O20_HARPY = [(643, 66), (651, 59), (657, 52), (668, 46), (685, 43), (695, 42), (703, 48), (712, 57), (719, 66), (723, 75),
             (724, 84), (722, 88), (732, 91), (742, 96), (748, 100), (747, 104), (740, 104), (725, 99), (710, 97),
             (700, 100), (690, 103), (670, 103), (655, 103), (645, 101), (643, 95)]
# The flap of cloth behind the third maiden's shoulder, inside its thin lines.
O20_FLAP = [(639.5, 245.5), (649.5, 249.5), (650, 264.5), (640, 259.5)]


# Demodocus (Odyssey 8): the ruled wall behind him, round the front of his footstool (where the crop cuts it off,
# a flood started on the wall would get in and swallow its drawing).
O08B_WALL = [(0, 0), (309, 0), (309, 541), (158, 541), (158, 577), (309, 577), (309, 607), (0, 607)]
# Inside the lyre's frame, above the sound box and round his right hand: the strings, his raised left hand and
# the wall ruled behind them. The ruling comes off ('unrule'); strings and hand stay.
O08B_LYRE_IN = [(114.5, 170), (120, 168.5), (130, 167), (140, 165), (150, 163.5), (160, 161.5), (170, 160), (180, 158.5),
           (184, 158), (187, 170), (191, 180), (194, 190), (196, 200), (197, 210), (196, 220), (194.5, 230),
           (193, 234), (186, 235.3), (166, 235.3), (160, 235.5), (156, 237), (153, 238.5), (150.5, 240.5), (148, 243),
           (146.5, 247), (145, 252), (143.5, 257), (142.5, 262), (139.5, 267), (136.5, 271), (134.5, 275), (132, 275),
           (129, 273.5), (127.5, 272), (125.5, 270), (123.5, 268), (122.5, 265), (121.5, 260), (121.5, 255), (123.5, 251),
           (125.5, 248), (124, 246.5), (120, 244.5), (117, 242.5), (115.5, 240.5), (116.5, 237.5), (120, 235.5),
           (122.5, 233.5), (122.5, 228), (121.5, 225), (120.5, 221), (119.5, 219), (118.5, 216), (117.5, 213), (119.5, 211),
           (118.5, 209), (121.5, 207), (122.5, 205), (122.5, 203), (121.5, 202), (118.5, 199), (116.5, 197), (114.5, 195),
           (112.5, 191), (110.5, 188), (110.5, 185), (112.5, 183), (113.5, 181), (113.5, 179), (115.5, 177), (113.5, 175)]
# The yoke and the right arm of the lyre, too slim to stay solid with the inside opened: the arm's
# inner contour goes with the opening, and the arm keeps its width from its outer one.
O08B_YOKE = [(108, 160.5), (120, 158.5), (130, 156.5), (140, 155.5), (150, 153), (160, 152), (170, 150.5), (180, 149),
        (190, 147.5), (200, 146), (200, 155.5), (190, 156.5), (180, 158), (170, 159.5), (160, 161), (150, 163),
        (140, 164.5), (130, 165.5), (120, 166.5), (110, 169)]
O08B_ARM = [(180, 158), (187.5, 158), (189.5, 170), (194, 180), (197, 190), (198.5, 200), (199.5, 210), (198.5, 220),
       (197.5, 230), (197, 237), (187.5, 237), (189, 230), (190, 220), (191, 210), (190, 200), (188, 190), (185, 180),
       (182, 170)]
# The wall seen between the strings round his raised hand: one strip between each two strings, so the strings
# stay as lines, each stopping at the hand's outline so the finger lines inside it stay. Their ruling is lifted
# with the lyre's inside (O08B_LYRE_IN, unruled).
O08B_STRING_GAPS = [
    [(118, 169), (114.5, 170), (113.5, 175), (115.5, 177), (113.5, 179), (113.5, 181), (113, 183), (110.5, 185),
     (110.5, 188), (114.5, 195), (122.5, 203), (122.5, 205), (121, 207), (118.5, 209), (119.5, 211), (117.5, 213),
     (122.5, 228), (122.5, 233.5), (116.5, 237.5), (115.5, 240.5), (117, 242.5), (124, 246.5), (125.5, 248),
     (121.5, 255), (121.5, 260.5), (122, 264), (123.5, 268), (129, 273.5), (131.5, 275), (132, 275), (130, 272),
     (130, 271), (132, 256), (118, 169)],
    [(123.5, 168), (121, 168.5), (121, 169), (133.5, 249), (134, 249), (135, 243.5), (124, 168)],
    [(127, 167.5), (137, 236.5), (138, 233), (128, 167.5)],
    [(132.5, 166.5), (130.5, 167), (130.5, 168), (140, 226.5), (141.5, 223), (133, 166.5)],
    [(138.5, 165.5), (135.5, 166), (137.5, 179.5), (141, 179.5), (139, 165.5)],
    [(139, 187), (143, 217), (143.5, 217), (146, 211), (145.5, 209), (143, 193), (139, 187)],
    [(143, 164.5), (141.5, 165), (141.5, 166), (143.5, 179), (144, 183.5), (146, 184.5), (146.5, 184.5), (143, 164.5)],
    [(146, 196.5), (147.5, 206), (148, 206), (149, 202), (149, 200), (149, 199), (146.5, 196.5)],
    [(150, 163.5), (146.5, 164), (148, 173), (149, 171.5), (151.5, 171), (150, 163.5)],
    [(166, 229.5), (164.5, 234.5), (163.5, 236), (167, 236), (166, 229.5)],
    [(169.5, 216.5), (168, 223.5), (170, 236), (173, 236), (170, 216.5)],
    [(166.5, 160.5), (164, 161), (164, 162), (165, 168), (168.5, 179.5), (170, 182), (167, 160.5)],
    [(173, 200.5), (171.5, 210), (175.5, 236), (179, 236), (173, 200.5)],
    [(184, 158), (169.5, 160), (171, 169), (187, 169), (184, 158)],
    [(171, 169), (172.5, 179), (173, 179), (176, 171), (178.5, 169)],
    [(179, 169), (181, 171), (181, 175), (179, 179), (191, 179), (187, 169)],
    [(179, 179), (175, 188), (174.5, 192), (181.5, 236), (186, 236), (193, 234), (193.5, 233.5), (195, 229),
     (197, 211), (196, 199.5), (194.5, 191), (191, 179)],
]
# His left hand, raised behind the strings: the thumb out to the left, the first finger, the middle fingers up to
# the yoke, the last finger raised to the right; and the forearm running down from it behind his right hand to
# the sound box. Drawn to the outer edge of its outline, so the fingers are wide enough to stay solid; the strings
# and finger lines are cut through it.
O08B_HAND = [(136.5, 181), (139, 179.5), (143, 183), (147.5, 185), (147.5, 178), (148, 173), (149, 171.5),
            (153, 171.5), (151.5, 166), (151, 163.5), (163, 161.5), (163.5, 164), (166, 171), (168.5, 180),
            (170.5, 183), (172, 180), (174, 175.5), (176.5, 171), (178.5, 169), (180.8, 171), (180.5, 175),
            (178.5, 180), (176, 185), (174.5, 189), (173.5, 195), (172.5, 202), (171, 210), (168.5, 220), (166, 229),
            (164, 235), (160, 236), (156, 237.5), (153, 239), (150.5, 241), (148, 244), (146.5, 248), (145, 253),
            (143.5, 258), (142.5, 262), (139.5, 267), (136.5, 271), (134.5, 275), (132, 275), (130, 272), (131, 262),
            (133, 252), (135.5, 242), (139, 230), (143, 218), (147, 207), (150, 200), (147, 197), (142, 192),
            (138.5, 186)]
# The wall seen between the front edge of his robe and the heel of his sandal, above the footstool; and between
# the sandal's instep and the side of the next footstool.
O08B_INSTEP = [(249.5, 501), (308.5, 501), (308.5, 530.7), (303.8, 530.9), (303.8, 534.4), (297.8, 534.4),
               (297.3, 531.6), (291, 530.9), (289, 528.4), (281, 528.4), (273, 527), (269.5, 525.3), (266, 523.3),
               (262, 521.3), (259, 518), (257.5, 514.5), (252, 513.8), (249.5, 512.5)]
O08B_HEEL = [(207, 514.5), (211.5, 514.5), (212.5, 518), (211.5, 522), (210.5, 526), (210.5, 530), (209.5, 534.3),
             (195.5, 534.3), (198.5, 530), (200.5, 526), (202.5, 522), (204, 518.5), (205.5, 516)]
# Ruling stubs left along the cloth hanging from his lyre.
O08B_CLOTH_EDGE = [(243, 245), (253, 245), (253, 315), (243.5, 315)]
# The shapes Flaxman rules dark on the footstool's front (the end scrolls, the lobes under the scalloped edge, the
# band along the foot): the ruling is too close for 'unrule' (it stacks into upright runs and stays as speckle), so
# it is rubbed off inside each shape's outline, which stays as a line on the solid front. The front's lower edge is
# only the last ruled stroke, shut for the flood.
O08B_STOOL_SHADE = [
    [(171, 561), (173, 557.5), (176, 557.5), (176.5, 575), (171, 575)],
    [(188.5, 557), (191, 555), (196, 555.5), (199, 557.3), (200.5, 559.3), (201.8, 561), (203.5, 563), (205.5, 564.8),
     (208, 566.3), (211, 568.3), (250, 568.3), (254, 567.3), (258, 565), (262, 562.5), (265.5, 560), (268, 559.3),
     (273, 559.3), (274.5, 561.5), (273, 565), (269.5, 568), (270.5, 571), (273.5, 573), (277, 575), (192.5, 575),
     (192.5, 562.5), (188.5, 561)],
    [(286.5, 552), (289, 550.8), (294, 551.2), (296.5, 553), (296, 554.2), (291.5, 554.5), (291, 557), (290.5, 560.5),
     (289.5, 562.5), (292, 564), (293.5, 566), (294, 571), (293, 573.5), (287, 573.5), (286.5, 568), (286.5, 562)],
]
O08B_FOOTSTOOL_FOOT = [(158, 576.5), (309, 576.5)]
# Past the footstool's right end, the corner of the next one: its ink goes, and the end is shut for the flood, so
# the stool ends on its own outline.
O08B_NEXT_STOOL = [(307.6, 528), (309, 528), (309, 582), (307.6, 582)]
O08B_STOOL_END = [(306.5, 529), (306.5, 577)]
# The wall seen between the skirts of his robe, down to the ground line.
O08B_BETWEEN_SKIRTS = [(83, 501.5), (89.5, 501.5), (91, 506), (94, 510), (97, 514), (99, 518), (101, 522), (103, 526),
                  (105.5, 530), (109, 534), (113, 538), (116, 542), (119, 546), (121, 548), (126, 552), (127, 554),
                  (131, 558), (137, 562), (138, 566), (144, 568), (146.5, 571.5), (50, 571.5),
                  (50, 567), (56, 562), (58, 558), (63, 552), (65, 548), (69, 540), (72, 532), (74, 528), (75, 524),
                  (76, 520), (76, 518), (79, 516), (82, 513)]

# Iris leads wounded Aphrodite to Ares (Iliad 5).
# Ruled sky over the end of Aphrodite's drapery, at the plate's right edge, down to its outline.
I05_EDGE = [(815, 340), (900, 340), (900, 398), (892, 398), (878, 383.5), (863, 368.5), (848, 357), (828, 348.5),
            (815, 345.5)]
# The point of the field between the wing's longest feather and the one over it, where the two lines close
# in on the feather tip below.
I05_WING_TIP = [(482.5, 156), (486, 154.2), (497, 154.2), (497, 159.8), (490, 158.8), (485, 157.6)]
# Sky shut in by the rainbow's arcs: under the lower wing's tip above Aphrodite's head; between the
# arcs and the top of her drapery (three strips, round the short arc that starts there).
I05_SKY = [[(482, 237), (480, 222), (486, 216.5), (505, 206.5), (528, 208), (550, 209.5), (574, 214), (590, 214.5),
            (598, 216.5), (575, 224), (555, 230.5), (542, 233), (535, 226), (523, 218.5), (513, 219.5), (500, 227.5),
            (487, 236)],
           [(590, 236.6), (610, 230.3), (630, 223.9), (645, 219.2), (660, 214.5), (668, 212), (668, 229.7),
            (660, 231.9), (645, 235.8), (630, 236.5), (610, 237.5), (590, 238.4)],
           [(669, 211.9), (690, 204.9), (710, 198.6), (714, 198.5), (710, 202.6), (690, 211.1), (669, 220.7)],
           [(669, 223.2), (685, 216.4), (700, 210), (708, 206.6), (708, 216.5), (700, 219.1), (685, 223.9), (669, 229.4)]]
# Specks: one under the wing that shuts a sliver of sky in against an arc; three ticks inside the lower cloud.
I05_SPECK = [(534, 168, 540, 175), (385, 535, 391, 547), (463, 558, 471, 568), (663, 521, 672, 531)]
# Ares' crest, to the ends of its strands (two notches opened between them).
I05_CREST = [(93, 113), (95, 105.5), (100, 95), (106, 88), (114, 82), (122, 77), (130.5, 72), (142, 68), (152, 66),
             (163.5, 66), (175, 67.8), (186, 71.8), (195.5, 78.2), (202, 84.8), (207, 93), (210, 100), (200, 106),
             (170, 100), (140, 100), (110, 108), (96, 118)]
# The long strips hanging below Ares' kilt: one band, its lines cut through, out to the outermost strip and
# down to their ends.
I05_STRIPS = [(12, 286), (62, 286), (80, 318), (91, 337), (84, 343.5), (67, 344), (53, 342.5), (40, 342), (26, 344.5),
              (12, 345), (8, 345.5), (1.5, 337), (2.5, 328), (3.5, 320), (4.5, 305), (5.5, 295), (7.5, 287)]
# The two arcs where they cross Ares' leg (it hangs in front of them).
I05_ARCS_LEG = [[(215, 375.6), (240, 352.6), (240, 357.6), (215, 380.6)],
                [(226, 387.1), (247, 367.2), (247, 372.2), (226, 392.1)]]
# The two clouds under Aphrodite. Where her drapery lies over them their ruling comes off and the drapery's
# strands stay.
I05_UNDER_DRAPE = [(488, 408.5), (505, 409), (525, 416), (543, 423), (568, 433), (593, 443), (618, 453), (640, 464),
                   (643, 471), (658, 478), (683, 504.5), (708, 505), (737, 507.5), (742, 511.5), (741, 509),
                   (720, 507.5), (695, 505.5), (675, 502), (662, 496), (645, 489), (628, 483), (624, 478), (626, 470),
                   (622, 463), (600, 454), (590, 452), (575, 448), (560, 440), (543, 430), (520, 417), (505, 410),
                   (497, 404), (488, 404)]
# The same clouds as one solid shape, along the outer edge of their engraved outline (taking the ruling
# off lets the flood in), round the gap between them and on into its crack and the hooked line where the
# upper cloud's second lobe ends over the lower one: that line stays cut through, between the lobes.
I05_CLOUDS = [(499.5, 406.5), (509.5, 406.5), (530.5, 410.5), (623.5, 446.5), (643.5, 460.5), (666.5, 470.5),
              (689.5, 495.5), (712.5, 495.5), (742.5, 499.5), (743.5, 502.5), (739.5, 504.5), (739.5, 510.5),
              (736.5, 516.5), (731.5, 521.5), (719.5, 528.5), (688.5, 537.5), (679, 538.5), (670, 536), (663, 533.5),
              (661, 534.5), (657.5, 541), (650, 548.5), (643.5, 553), (639.5, 555.5), (625.5, 557.5), (620.5, 561.5),
              (602.5, 566.5), (596, 567.5), (566, 568), (558.5, 567.5), (551.5, 568.5), (546.5, 563.5),
              (525.5, 557.5), (521.5, 566.5), (511.5, 571.5), (479.5, 571.5), (453.5, 571.5), (436.5, 573.5),
              (425, 573), (424.5, 566), (423.5, 559.5), (421.5, 561), (414, 567), (405, 574.5), (397.5, 576.5),
              (360.5, 579.5), (350.5, 576.5), (338.5, 569.5), (333.5, 561.5), (333.5, 555.5), (342.5, 545.5),
              (346.5, 534.5), (353.5, 524.5), (368.5, 513.5), (387.5, 503.5), (406.5, 498.5), (426.5, 497.5),
              (433.5, 494.5), (455.5, 495.5), (467.5, 491.5), (490.5, 490.5), (494.5, 482.5), (500.5, 477.5),
              (502, 479), (509, 479), (512, 480), (515.5, 481.5), (518, 476.5), (523, 466.8), (527, 466),
              (530, 467.5), (530.5, 465.5), (526.5, 463.5), (521, 464), (514, 466.8), (510, 469), (504, 470.5),
              (498, 471), (486.5, 472.5), (479, 470), (474, 464), (472.5, 459.5), (470, 463), (460, 465),
              (448.5, 467.5), (426.5, 466.5), (416.5, 461.5), (412.5, 457.5), (411.5, 451.5), (427.5, 432.5),
              (437.5, 427.5), (450.5, 416.5), (464.5, 412.5), (485.5, 412.5), (497.5, 410.5)]
# Every line inside the clouds where Aphrodite's drapery does not lie over them, ruling and outline: the edge
# of the solid shape is then the cloud's outline, clean.
I05_CLOUD_INK = [(496.5, 407.5), (560.5, 443.5), (575.5, 449.5), (599.5, 454.5), (621.5, 463.5), (625.5, 470.5),
                 (623.5, 478.5), (628.5, 484.5), (659.5, 495.5), (675.5, 503.5), (720.5, 508.5), (741.5, 508.5),
                 (741.5, 512.5), (732.5, 522.5), (719.5, 529.5), (691.5, 537.5), (662.5, 537.5), (652.5, 548.5),
                 (641.5, 555.5), (625.5, 557.5), (619.5, 562.5), (614.5, 562.5), (602.5, 568.5), (548.5, 569.5),
                 (544.5, 565.5), (527.5, 559.5), (523.5, 568.5), (513.5, 573.5), (480.5, 573.5), (434.5, 575.5),
                 (423.5, 574.5), (418.5, 569.5), (399.5, 578.5), (358.5, 581.5), (348.5, 578.5), (335.5, 570.5),
                 (331.5, 563.5), (331.5, 553.5), (340.5, 543.5), (344.5, 532.5), (351.5, 522.5), (366.5, 511.5),
                 (385.5, 501.5), (404.5, 496.5), (424.5, 495.5), (431.5, 492.5), (453.5, 493.5), (465.5, 489.5),
                 (488.5, 488.5), (492.5, 480.5), (497.5, 476.5), (496.5, 474.5), (484.5, 474.5), (471.5, 470.5),
                 (465.5, 466.5), (450.5, 469.5), (424.5, 468.5), (417.5, 465.5), (410.5, 459.5), (409.5, 449.5),
                 (425.5, 430.5), (435.5, 425.5), (448.5, 414.5), (462.5, 410.5), (483.5, 410.5)]
# The far-off battle on the plain below (chariots and a file of soldiers), with the ruled plain and the ruled sky
# right of the lower cloud: cut, all of it (the owner's ruling), so the clouds end the picture. Where the outline
# runs over the lower cloud it takes only ink the cloud has shed already.
I05_BATTLE = [(545, 540), (745, 530), (820, 536), (836, 541), (900, 541), (900, 615), (545, 615)]
# Ares' lower leg, knee to toe: where the arcs cross it, both its contours are broken.
I05_SHIN = [(186, 274), (196, 273), (199, 280), (202, 290), (205, 300), (212, 310), (219, 320), (224, 330), (229, 340),
            (235, 350), (240, 360), (242, 366), (246, 372), (250, 377), (256, 382), (270, 386), (285, 392), (296, 394),
            (302, 396), (298, 398), (240, 398), (230, 398), (225, 396), (220, 388), (214, 380), (208, 373), (200, 364),
            (196, 358), (188, 351), (184, 341), (180, 328), (178, 316), (178, 304), (185, 288)]


# Nausicaa and her maids at play (Odyssey 6).
# The first maid's skirt and flying cloak, left open by Flaxman.
O06_GIRL1 = [(50, 273), (77, 265), (99, 267), (106, 276), (109, 300), (117, 320), (118, 440), (116, 500), (105, 506),
             (92, 514), (80, 517), (32, 519), (31, 470), (20, 444), (14, 418), (10, 386), (38, 350), (47, 334), (47, 300)]
# The ruled floor between her skirt and the kneeling maid's thigh.
O06_W_LEFT = [(128, 452), (130, 452), (132, 465), (136.5, 470), (141, 485), (146.5, 500), (150, 512), (146, 520),
              (132, 521), (128, 514), (124, 508), (124, 490), (125, 470)]
# Between the kneeling maid and Nausicaa: ruled sky above, ruled floor below, down to the trailing dress.
O06_KNEEL_GAP = [(180, 250), (282, 250), (274.5, 263), (271, 281), (274, 291), (280, 300), (292, 302), (309, 300),
                 (312, 320), (310, 340), (304, 360), (298, 385), (292, 410), (295, 430), (301, 450), (307, 470),
                 (310, 485), (310, 500), (314.5, 501), (314.5, 513), (300, 513), (294.5, 512), (293, 508), (291.5, 504), (283, 497), (271, 489), (255, 481), (240, 475),
                 (227, 474), (229, 460), (230, 440), (231, 420), (230, 400), (227, 385), (219, 371), (214, 364),
                 (211, 351), (206, 336), (207.5, 325), (207.5, 295), (205, 279), (200, 272),
                 (190, 265), (182, 261)]
# Between the cloth Nausicaa holds up and the third maid's cloak and skirt.
O06_CLOTH_GAP = [(489, 228), (512, 236), (516, 247), (516, 284), (519, 296), (528, 295), (534, 293), (540, 291),
                 (546, 291), (543.5, 300), (545.5, 311), (546.5, 321), (549, 331), (549.5, 341), (548, 351), (546, 361),
                 (544, 371), (540, 381), (535, 391), (531.5, 397), (528.5, 403), (526.8, 407.5), (526.5, 403), (527.5, 396), (528.5, 381), (528.5, 371), (527.5, 361),
                 (525.5, 351), (521.5, 341), (518.5, 331), (514.5, 321), (512.5, 311), (505.5, 301), (499.5, 291),
                 (493.5, 281), (487, 271), (483.5, 262), (479.5, 251), (478.5, 245), (481, 238)]
# Under the third maid's outstretched arm, between her skirt and the fourth maid's.
O06_W34 = [(653, 297), (680, 297), (704, 299), (699, 320), (690, 342), (684, 355), (684, 366), (681, 385), (677, 399),
           (672, 406), (668.5, 411.5), (666.8, 414.5), (667, 410), (667.5, 405), (666.5, 398), (661, 385), (657, 368), (649, 350), (641, 335), (638, 320), (640, 304)]
# Inside the kneeling maid's raised arm: between the arm and her head and throat.
O06_ARM_LOOP = [(132, 283), (141, 277), (150, 274.5), (158, 277.5), (166, 282.5), (174, 287), (180, 291.5), (180, 300),
                (180, 310), (177.5, 317), (175, 320), (174.5, 312), (174, 304), (170.5, 299.5), (166.5, 293.5), (163, 288.5),
                (150, 287), (141, 282.5)]
# Athena's forearm, up to the hand with the spindle: only its lower contour is drawn.
O06_FOREARM = [(199, 100), (207, 96), (214, 99), (229, 110), (229, 127), (221, 124), (205, 106)]
# The sun's disc behind Athena: a thin circle (centre 386, 115; radius 89), engraved in dots that the flood
# cannot hold. A strip 5 px wide along it joins it to Athena, so its own ink is kept as a line.
O06_SUN = [(297.9, 88.3), (302.5, 76.4), (308.7, 65.1), (316.4, 54.9), (325.5, 45.8), (335.7, 38.1), (347, 31.9),
           (358.9, 27.3), (371.4, 24.4), (384.2, 23.3), (397, 24), (409.6, 26.4), (421.7, 30.6), (433.1, 36.4),
           (443.6, 43.8), (453, 52.5), (461.1, 62.5), (467.7, 73.5), (472.7, 85.3), (475.3, 94.5), (470.5, 95.7),
           (468, 86.9), (463.2, 75.7), (457, 65.4), (449.4, 55.9), (440.5, 47.7), (430.6, 40.7), (419.8, 35.2),
           (408.3, 31.3), (396.4, 28.9), (384.3, 28.3), (372.2, 29.4), (360.4, 32.1), (349.1, 36.4), (338.5, 42.3),
           (328.8, 49.6), (320.2, 58.2), (312.9, 67.9), (307, 78.5), (302.7, 89.8)]
# The ruled floor and the shadows under the hems, between the feet.
O06_FLOOR = [(28, 526, 56, 532), [(126, 506), (146, 506), (146, 546), (117, 546), (117, 529), (126, 529)],
             [(203, 530), (208, 524), (213, 519), (217, 516.5), (276, 516.5), (276, 531), (203, 531)], (552, 518, 573, 520), (818, 506, 900, 540)]
# The ruled shadow under Nausicaa's hem, behind her forward foot: its ruling goes, the shape is filled (O06_HEM_N).
O06_WEDGE = [(343.5, 518.5), (358, 518.5), (366, 519), (376, 518), (386, 517.5), (390.5, 521), (391.5, 525.5), (380, 526),
             (360, 525.5), (343.5, 526.5)]
# The same under her hem's right end, left of her back foot, down to the line at y 529.
O06_WEDGE2 = [(431.5, 520.5), (445, 520.5), (449, 522), (451, 525), (453.5, 528.5), (431.5, 528.5)]
# The ruled floor among the middle feet: right of Nausicaa's back foot, round the third maid's foot, the shadow
# under that maid's hem, and the floor under the ground line out to x 590.
O06_MID_FLOOR = [(464, 511.5), (462.5, 509), (462, 505), (461.5, 499), (470, 499.5), (478, 500.5), (484, 502), (492, 503.5),
                 (498.5, 503.5), (498.5, 505), (496.5, 507), (494.5, 509), (492.5, 511), (491, 512), (491.5, 518), (493, 524), (495.5, 528.5), (500, 531), (510, 531), (512.5, 527),
                 (513.5, 520), (515, 512), (517.5, 506.5), (530, 506), (541, 506.5), (545, 508), (546.5, 511), (547.5, 514.5),
                 (549.5, 519.5), (548, 520), (549, 523.5), (590, 523.5), (590, 546), (482, 546), (483.5, 541), (483, 535),
                 (482.5, 531), (478.5, 526.5), (474.5, 523), (471.5, 520), (468, 516.5)]
# The left maid's front foot and Nausicaa's back foot, whose contours run into the floor's ruling.
O06_FEET = [[(104.5, 508), (112, 507), (119, 507.5), (123, 510), (125, 515), (122, 520), (118, 525), (115, 530), (113.5, 535),
             (113.5, 542), (111, 544), (98, 544), (98, 541), (101.5, 537), (103, 530), (103.5, 518)],
            [(449.5, 515), (453.5, 514.5), (456.5, 512), (459.5, 511), (461.5, 514), (464.5, 516), (466.5, 518), (467.5, 520),
             (469.5, 522), (471.5, 524), (475.5, 526), (477.5, 528), (478.5, 530.5), (480, 534), (480.5, 538), (479.5, 540.5),
             (468.5, 540.5), (465, 539.5), (461.5, 537.5), (459.5, 535), (458, 531), (457, 528), (455, 525), (453.5, 522.5),
             (451.5, 520), (450, 518)]]
# Nausicaa's forward foot, and the shadowed hem behind it down to the engraved line under it.
O06_FOOT_N = [(292, 532), (297, 528), (303, 524), (308, 520), (312, 517), (317, 515.5), (325, 515.5), (334, 516),
              (338, 518), (341, 520), (341, 527), (330, 527), (322, 526), (316, 528), (312, 530.5), (305, 532), (298, 533),
              (293, 533.5)]
O06_HEM_N = [(342, 518), (360, 518.5), (368, 518), (380, 515.5), (386, 515), (392, 521), (395, 528), (386, 528),
             (370, 527.5), (356, 527), (343, 528)]
O06_HEM_N2 = [(430, 518), (443, 513), (447, 515), (451, 520), (455, 525), (457, 530), (430, 530)]
# Between the left maid's two feet, under her hem: ruled shadow.
O06_FEET_GAP = [(91.5, 508.5), (101, 508.5), (101, 533), (92, 533), (91.5, 517)]
# A sliver of her hem above the front foot, between two of its lines.
O06_HEM_L = [(104, 507), (109.5, 502), (114, 503), (120, 506), (112, 507.5)]
# Stubs: the floor line running on past the kneeling maid's robe tip into Nausicaa's hem, and the end of the
# left maid's hem edge poking below its corner.
O06_STUBS = [(292, 511, 310, 518), (29, 520, 38, 524)]

# Nausicaa directs Odysseus to the palace (Odyssey 7).
# Between Odysseus and the maid with the jar: the ruled wall and the gap below it.
O07_G_OD = [(108, 250), (175, 250), (175, 447), (150, 447), (108, 432)]
# Under the reins: between Nausicaa, the cart's front and the mule's back, above the pole.
O07_REINS = [(402, 128), (600, 160), (600, 190), (545, 185), (500, 205), (478, 240), (462, 300), (424, 300), (424, 250),
             (433, 240), (433, 177), (402, 177)]
# Below the pole, between the cart and the mule's hind leg.
O07_POLE = [(424, 318), (505, 308), (500, 340), (490, 360), (486, 400), (483, 446), (424, 446)]
# Between the spokes of the wheel, below the cart's floor band (the two narrow sectors by the lower-left
# and the downward spoke stay shut).
O07_SPOKES = [[(298.5, 399), (338, 399), (340, 402), (334.5, 405.5), (322, 413), (312, 418.5), (306, 422), (302, 424),
               (300, 419), (298.5, 410)],
              [(336, 414), (349.5, 413), (349.5, 453), (340, 451.5), (331, 449.5), (325, 447), (319, 443.5), (316, 441),
               (317.5, 436), (321.5, 432), (325.5, 428), (329.5, 424), (332.5, 420)],
              # between the down spoke and the next, where they part
              [(355.8, 426), (359.5, 426), (361.5, 431), (363, 438), (365, 445), (366, 448.5), (356, 449.5)],
              [(365, 413), (370, 412), (374, 414), (378, 416.5), (382, 418.5), (386, 420.5), (390, 422.5), (394, 424.5),
               (395.5, 426.5), (393.5, 428), (390.5, 433), (385.5, 439), (381, 443), (377.5, 445.5), (372, 446.5),
               (371.5, 445), (368.5, 438), (366, 430), (365.5, 424), (364.5, 418)],
              [(368, 402.5), (378, 404), (386, 405), (394, 406), (400, 406.5), (403, 407.5), (403.5, 412), (401, 416.5),
               (399, 420.5), (394, 418.5), (386, 413.5), (378, 409.5), (370, 405.5)]]
# Above the whip, under the reins, down to the mule's back (opened by hand so the whip stays).
O07_ABOVE_WHIP = [(452, 151), (466, 155), (483, 159), (500, 161), (517, 163), (530, 165), (539.5, 167),
                  (539.5, 182.5), (530, 184.5), (520, 187.5), (510, 195), (505, 199),
                  (500, 203), (496, 207.5), (493, 206), (490, 200), (480, 190), (470, 180), (461, 170), (451, 160), (447, 153)]
# The far mule's back and rump, drawn faint above the near mule's back under the reins.
O07_FAR_BACK = [(543, 170.5), (560, 171.5), (580, 173), (580, 180.5), (560, 181), (543, 182)]
# The ruled wall behind Odysseus, at the plate's edge, up to his back.
O07_WALL_L = [(0, 250), (8.5, 250), (9, 264), (11, 274), (12.8, 284), (13, 330), (0, 330)]
# Between the maid's skirt and the wheel, below the cart's band.
O07_BEHIND_WHEEL = [(265.5, 396), (298, 396), (300, 448), (265.5, 448)]
# The ruled back panel of the cart, behind its scroll.
O07_PANEL = [(271, 287), (320, 287), (325, 305), (319, 328), (304, 351), (286, 373), (272, 383)]
# The floor below its top stroke, which stays as the ground line: by hand, under the feet, the hem, the wheel and
# the hooves that stand lower on it.
O07_FLOOR = [(37, 445.5), (84.5, 445.5), (84.5, 455), (86, 457.3), (138, 457.3), (141, 455.5), (142, 446.5),
             (154, 446.5), (156, 451), (160, 456), (166, 459.5), (175, 462), (185, 464.5), (214, 464.5), (222, 465.5),
             (240, 465.5), (244, 461), (245, 457), (246.5, 448), (253, 447.5), (256, 453.5), (272, 453.5), (276.5, 450),
             (278, 446.5), (290, 443.5), (297.5, 443.5), (301.5, 446), (304.5, 450), (310.5, 454), (316.5, 458),
             (324.5, 461.5), (330, 464), (336, 466), (342, 467.5), (366, 467.5), (373, 466), (377, 464.5), (383, 462),
             (388.5, 459), (392.5, 456), (396, 453), (400, 450), (403, 446.3),
             (488, 446.3), (490, 449), (493, 455), (496.5, 459.5), (505, 461), (515, 461), (523, 460.5), (525.5, 456.5),
             (523, 450), (519, 446.3), (552, 446.3), (554, 448.5), (557, 451), (560, 452.5), (562, 446.3), (654, 446.3),
             (654.5, 459), (670, 459.8), (685, 459.5), (700, 458.5), (750, 458.5), (752, 450.5), (778, 450.5),
             (795, 449), (815, 449.7), (832, 450.5), (834, 446.3), (900, 446.3), (900, 467.5), (61.5, 467.5), (61.5, 460),
             (60.5, 456), (57, 452.5), (52, 451), (46, 450), (41, 449)]
# The opening behind the cart's curved front rail, out to the rail's inner contour.
O07_RAIL = [(281, 284), (336, 276), (341, 300), (336, 330), (321, 355), (301, 376), (281, 382)]
# The two mules' heads at the plate's edge, and their chest and forelegs: outlines too open to hold.
O07_HEADS = [(862, 98), (866, 88), (872, 82), (878, 80), (884, 80), (888, 86), (887, 95), (890, 110), (894, 125), (898, 140),
             (900, 148), (900, 188), (894, 186), (889, 188), (884, 196), (875, 201), (866, 198), (860, 186), (855, 170),
             (858, 150), (860, 120), (856, 105)]
# Between the two forelegs, below the knee where their contours cross, down to the hooves.
O07_LEG_GAP_L = [(808, 339.5), (805.5, 341), (803.5, 351), (801.5, 361), (801.5, 366), (797.5, 376), (797.5, 381),
                 (799.5, 391), (801.5, 401), (804.5, 411), (807.5, 416), (810.5, 421), (811.5, 426), (815.5, 431),
                 (818, 434)]
O07_LEG_GAP_R = [(808, 339.5), (806.5, 341), (809.5, 346), (811, 351), (813.5, 361), (815.5, 371), (818.5, 376),
                 (821, 381), (824, 391), (826.5, 396), (828.5, 406), (830, 411), (831, 421), (830.5, 431), (826, 434),
                 (818, 434)]
O07_LEG_GAP = O07_LEG_GAP_L + O07_LEG_GAP_R[::-1]
# The near mule's far ear, open at its tip.
O07_EAR = [(858.5, 71), (873.5, 82.5), (874, 86), (868, 90), (862, 86), (859, 80)]
O07_FORELEGS = [(790, 215), (838, 212), (829, 250), (825, 277), (828, 295), (831, 343), (838, 387), (845, 427), (855, 436),
                (866, 442), (840, 446), (818, 446)] + O07_LEG_GAP_R[::-1] + O07_LEG_GAP_L[1:] + [(818, 446), (800, 446),
                (790, 440)]
# Between the mules' hind legs, each below the point where the far leg comes out from behind the near one;
# and under the belly, between the far mule's leg and the leading maid's skirt.
# Between Odysseus's legs below his cloak's hem: from the back shin (x 31) to the line falling from the hem to
# the front heel, down to the top floor stroke.
O07_OD_LEGS = [(30, 410), (59, 410), (85, 437), (85, 447), (30, 447)]
# The wedge between the water jar's lower right side and the forearm that holds it.
O07_JAR_WEDGE = [(235, 62), (235.5, 70), (236, 78), (236.5, 84), (228, 85), (227, 82), (228.5, 76), (230.5, 70), (233, 64)]
# Between the near mule's tail and its thigh, below the pole: faint tail hairs over background.
O07_TAIL_GAP = [(485, 320.5), (504, 320.5), (502.5, 326), (500.5, 333), (498, 339), (494, 345), (490, 350), (487, 352), (485, 352)]
# Between the leading maid's mantle edge and the mule's foreleg, below the mantle's border, down to where the
# floor's flood already opens it.
O07_MANTLE_GAP = [(754, 323.5), (758, 322.5), (763.5, 318.5), (769.5, 314.5), (773.5, 313), (773.5, 328), (771.5, 336),
                  (769.5, 344), (766.5, 352), (766.5, 364), (764.5, 372), (762.5, 376), (759.5, 380), (758.5, 388),
                  (757.5, 396), (756.5, 402), (754, 402)]
O07_HIND1 = [(503, 372), (530, 372), (548, 446), (500, 446)]
O07_HIND2 = [(575, 360), (588, 360), (605, 446), (568, 446)]
O07_BELLY = [(626, 303), (676, 303), (676, 446), (626, 446)]

# Demodocus (Odyssey 8): the ruled wall behind him.
O08_WALL = [(0, 0), (309, 0), (309, 607), (0, 607)]
# Inside the lyre's frame, above the sound box and round his right hand: the strings, his raised left hand and
# the wall ruled behind them. The ruling comes off ('unrule'); strings and hand stay.
O08_LYRE_IN = [(114.5, 170), (120, 168.5), (130, 167), (140, 165), (150, 163.5), (160, 161.5), (170, 160), (180, 158.5),
               (184, 158), (187, 170), (191, 180), (194, 190), (196, 200), (197, 210), (196, 220), (194.5, 230),
               (193, 234), (186, 235.3), (166, 235.3), (160, 235.5), (156, 237), (153, 238.5), (150.5, 240.5), (148, 243),
               (146.5, 247), (145, 252), (143.5, 257), (142.5, 262), (139.5, 267), (136.5, 271), (134.5, 275), (132, 275),
               (129, 273.5), (127.5, 272), (125.5, 270), (123.5, 268), (122.5, 265), (121.5, 260), (121.5, 255), (123.5, 251),
               (125.5, 248), (124, 246.5), (120, 244.5), (117, 242.5), (115.5, 240.5), (116.5, 237.5), (120, 235.5),
               (122.5, 233.5), (122.5, 228), (121.5, 225), (120.5, 221), (119.5, 219), (118.5, 216), (117.5, 213), (119.5, 211),
               (118.5, 209), (121.5, 207), (122.5, 205), (122.5, 203), (121.5, 202), (118.5, 199), (116.5, 197), (114.5, 195),
               (112.5, 191), (110.5, 188), (110.5, 185), (112.5, 183), (113.5, 181), (113.5, 179), (115.5, 177), (113.5, 175)]
# The yoke and the right arm of the lyre, too slim to stay solid with the inside opened: the arm's
# inner contour goes with the opening, and the arm keeps its width from its outer one.
O08_YOKE = [(108, 160.5), (120, 158.5), (130, 156.5), (140, 155.5), (150, 153), (160, 152), (170, 150.5), (180, 149),
            (190, 147.5), (200, 146), (200, 155.5), (190, 156.5), (180, 158), (170, 159.5), (160, 161), (150, 163),
            (140, 164.5), (130, 165.5), (120, 166.5), (110, 169)]
O08_ARM = [(180, 158), (187.5, 158), (189.5, 170), (194, 180), (197, 190), (198.5, 200), (199.5, 210), (198.5, 220),
           (197.5, 230), (197, 237), (187.5, 237), (189, 230), (190, 220), (191, 210), (190, 200), (188, 190), (185, 180),
           (182, 170)]
# The wall seen between the strings round his raised hand: one strip between each two strings, so the strings
# stay as lines, each stopping at the hand's outline so the finger lines inside it stay. Their ruling is lifted
# with the lyre's inside (O08_LYRE_IN, unruled).
O08_STRING_GAPS = [
    [(118, 169), (114.5, 170), (113.5, 175), (115.5, 177), (113.5, 179), (113.5, 181), (113, 183), (110.5, 185),
     (110.5, 188), (114.5, 195), (122.5, 203), (122.5, 205), (121, 207), (118.5, 209), (119.5, 211), (117.5, 213),
     (122.5, 228), (122.5, 233.5), (116.5, 237.5), (115.5, 240.5), (117, 242.5), (124, 246.5), (125.5, 248),
     (121.5, 255), (121.5, 260.5), (122, 264), (123.5, 268), (129, 273.5), (131.5, 275), (132, 275), (130, 272),
     (130, 271), (132, 256), (118, 169)],
    [(123.5, 168), (121, 168.5), (121, 169), (133.5, 249), (134, 249), (135, 243.5), (124, 168)],
    [(127, 167.5), (137, 236.5), (138, 233), (128, 167.5)],
    [(132.5, 166.5), (130.5, 167), (130.5, 168), (140, 226.5), (141.5, 223), (133, 166.5)],
    [(138.5, 165.5), (135.5, 166), (137.5, 179.5), (141, 179.5), (139, 165.5)],
    [(139, 187), (143, 217), (143.5, 217), (146, 211), (145.5, 209), (143, 193), (139, 187)],
    [(143, 164.5), (141.5, 165), (141.5, 166), (143.5, 179), (144, 183.5), (146, 184.5), (146.5, 184.5), (143, 164.5)],
    [(146, 196.5), (147.5, 206), (148, 206), (149, 202), (149, 200), (149, 199), (146.5, 196.5)],
    [(150, 163.5), (146.5, 164), (148, 173), (149, 171.5), (151.5, 171), (150, 163.5)],
    [(166, 229.5), (164.5, 234.5), (163.5, 236), (167, 236), (166, 229.5)],
    [(169.5, 216.5), (168, 223.5), (170, 236), (173, 236), (170, 216.5)],
    [(166.5, 160.5), (164, 161), (164, 162), (165, 168), (168.5, 179.5), (170, 182), (167, 160.5)],
    [(173, 200.5), (171.5, 210), (175.5, 236), (179, 236), (173, 200.5)],
    [(184, 158), (169.5, 160), (171, 169), (187, 169), (184, 158)],
    [(171, 169), (172.5, 179), (173, 179), (176, 171), (178.5, 169)],
    [(179, 169), (181, 171), (181, 175), (179, 179), (191, 179), (187, 169)],
    [(179, 179), (175, 188), (174.5, 192), (181.5, 236), (186, 236), (193, 234), (193.5, 233.5), (195, 229),
     (197, 211), (196, 199.5), (194.5, 191), (191, 179)],
]
# His left hand, raised behind the strings: the thumb out to the left, the first finger, the middle fingers up to
# the yoke, the last finger raised to the right; and the forearm running down from it behind his right hand to
# the sound box. Drawn to the outer edge of its outline, so the fingers are wide enough to stay solid; the strings
# and finger lines are cut through it.
O08_HAND = [(136.5, 181), (139, 179.5), (143, 183), (147.5, 185), (147.5, 178), (148, 173), (149, 171.5),
            (153, 171.5), (151.5, 166), (151, 163.5), (163, 161.5), (163.5, 164), (166, 171), (168.5, 180),
            (170.5, 183), (172, 180), (174, 175.5), (176.5, 171), (178.5, 169), (180.8, 171), (180.5, 175),
            (178.5, 180), (176, 185), (174.5, 189), (173.5, 195), (172.5, 202), (171, 210), (168.5, 220), (166, 229),
            (164, 235), (160, 236), (156, 237.5), (153, 239), (150.5, 241), (148, 244), (146.5, 248), (145, 253),
            (143.5, 258), (142.5, 262), (139.5, 267), (136.5, 271), (134.5, 275), (132, 275), (130, 272), (131, 262),
            (133, 252), (135.5, 242), (139, 230), (143, 218), (147, 207), (150, 200), (147, 197), (142, 192),
            (138.5, 186)]
# Below his cloak's hem, between the throne's front post and the line that falls from the hem to the post's
# foot: left unruled where the wall beside it is ruled, so drapery, not wall.
O08_UNDER_CLOAK = [(25.5, 460), (30, 461), (37, 465.5), (41.5, 470.5), (45.5, 475.5), (47, 481), (48, 485), (47, 490), (45.5, 495), (44, 500), (42, 505), (41, 510), (40, 515), (39, 520), (37, 525), (33.5, 530), (29, 535), (26.5, 540), (22.5, 545), (21, 552), (20, 557.5), (10, 561.5), (0, 566), (0, 525), (16.5, 525), (17.5, 520), (18.5, 510), (19.5, 500), (20.5, 490), (21.5, 480), (23, 475), (23, 465)]
# The wall seen between the skirts of his robe, down to the ground line.
O08_BETWEEN_SKIRTS = [(83, 501.5), (89.5, 501.5), (91, 506), (94, 510), (97, 514), (99, 518), (101, 522), (103, 526),
                      (105.5, 530), (109, 534), (113, 538), (116, 542), (119, 546), (121, 548), (126, 552), (127, 554),
                      (131, 558), (137, 562), (138, 566), (144, 568), (146.5, 571.5), (50, 571.5),
                      (50, 567), (56, 562), (58, 558), (63, 552), (65, 548), (69, 540), (72, 532), (74, 528), (75, 524),
                      (76, 520), (76, 518), (79, 516), (82, 513)]
# The wall between the youth's toes, Alcinous's foot below them and the corner of the footstool under it.
O08_TOES = [(307, 470.8), (338.5, 470.8), (335.5, 472.8), (332.5, 474.8), (327.5, 476.3), (324.2, 478.5), (323.5, 482),
            (324.5, 484.5), (327, 486.5), (331, 489.8), (345, 491.5), (352, 492.3), (346, 492.8), (339, 494),
            (335.5, 496.5), (333.5, 499), (332, 502), (330.5, 504), (328.5, 507), (328.5, 509), (329.5, 511),
            (329, 514.5), (325.5, 517), (321.5, 519), (319, 518.5), (315.5, 515), (312.5, 511.8), (308.5, 510.8),
            (307, 510.8)]
# The wall seen between the front edge of his robe and the heel of his sandal, above the footstool; and between
# the sandal's instep and the side of the next footstool.
O08_HEEL = [(207, 514.5), (211.5, 514.5), (212.5, 518), (211.5, 522), (210.5, 526), (210.5, 530), (209.5, 534.3),
            (195.5, 534.3), (198.5, 530), (200.5, 526), (202.5, 522), (204, 518.5), (205.5, 516)]
O08_INSTEP = [(249.5, 501), (308.5, 501), (308.5, 530.7), (303.8, 530.9), (303.8, 534.4), (297.8, 534.4),
              (297.3, 531.6), (291, 530.9), (289, 528.4), (281, 528.4), (273, 527), (269.5, 525.3), (266, 523.3),
              (262, 521.3), (259, 518), (257.5, 514.5), (252, 513.8), (249.5, 512.5)]
# Ruling stubs left along the cloth hanging from his lyre.
O08_CLOTH_EDGE = [(243, 245), (253, 245), (253, 315), (243.5, 315)]
# The ruled wall right of Demodocus, out to the youth's back, knee, shin and foot.
O08_WALL_R = [(300, 60), (440, 60), (440, 341), (415, 343), (409, 350), (404, 370), (397, 388), (386, 410), (375, 435),
              (366, 450), (355, 460), (342, 469), (330, 475), (320, 480), (312, 490), (310, 500), (300, 500)]
# The shapes Flaxman rules dark on the footstools' fronts (the end scrolls, the lobes under the scalloped edge,
# the band along the foot): the ruling is too close for 'unrule' (it stacks into upright runs and stays as
# speckle), so it is rubbed off inside each shape's outline, which stays as a line on the solid front.
O08_STOOL_SHADE = [
    [(171, 561), (173, 557.5), (176, 557.5), (176.5, 575), (171, 575)],
    [(188.5, 557), (191, 555), (196, 555.5), (199, 557.3), (200.5, 559.3), (201.8, 561), (203.5, 563), (205.5, 564.8),
     (208, 566.3), (211, 568.3), (250, 568.3), (254, 567.3), (258, 565), (262, 562.5), (265.5, 560), (268, 559.3),
     (273, 559.3), (274.5, 561.5), (273, 565), (269.5, 568), (270.5, 571), (273.5, 573), (277, 575), (192.5, 575),
     (192.5, 562.5), (188.5, 561)],
    [(286.5, 552), (289, 550.8), (294, 551.2), (296.5, 553), (296, 554.2), (291.5, 554.5), (291, 557), (290.5, 560.5),
     (289.5, 562.5), (292, 564), (293.5, 566), (294, 571), (293, 573.5), (287, 573.5), (286.5, 568), (286.5, 562)],
    [(309.5, 557), (311.5, 557), (312, 562.5), (316, 563.5), (316.5, 573.5), (309.5, 573.5)],
    [(335.5, 559.5), (339, 558.5), (348, 558.5), (350.5, 560.5), (352.5, 562.5), (355, 564.5), (357.5, 566.5),
     (360, 568.5), (361.5, 570.5), (361, 572.3), (332.5, 572.3), (332.5, 564), (333.5, 561.5)],
    [(444.5, 559.8), (448, 558.8), (455, 558.8), (458.5, 560), (460.5, 562), (460.5, 572.5), (423, 572.5),
     (426, 569.5), (430, 567.3), (434, 565), (437.5, 562.5), (441, 560.8)],
    [(540, 579), (543, 578), (543.5, 583), (545.5, 586.8), (553, 587.6), (553.5, 589.3), (540, 589.3)],
    [(556, 588.5), (560, 586.6), (564, 584.2), (568, 581.6), (572, 580.2), (576, 579.8), (582, 580), (586, 581.4),
     (589, 583.6), (590.5, 586.2), (591, 589.3), (553.5, 589.3)],
    [(595.5, 589.3), (596, 587), (598, 584.3), (600.5, 581.8), (603.5, 580.2), (608, 579.4), (612, 579.4),
     (616, 580.3), (619.5, 582), (622, 584), (624.5, 586), (628, 587.6), (629, 589.3)],
    [(640.5, 576.5), (642.8, 576.5), (642.8, 589.3), (629.5, 589.3), (629.5, 587), (633, 585.5), (638, 584.5),
     (640.5, 582)],
]
# The top of the king's footstool, ruled too close for 'unrule' (the strokes stack into upright runs): rubbed
# clean as far as the struts.
O08_STOOL_TOP = [(584.5, 553), (645, 553), (653.5, 566), (584.5, 566)]
# The bard's footstool: its top, ruled in shadow between the line under his foot and the front edge, and its
# right end; ruling off, the surface stays solid.
O08_BARD_STOOL_TOP = [(187, 537.5), (306, 537.5), (306, 544.8), (187, 544.8)]
# The footstools' lower edge is only the last ruled stroke: shut for the flood.
O08_FOOTSTOOL_FOOT = [[(158, 576.5), (470, 576.5)], [(515, 590), (660, 590)]]
# The stools stand against the ruled wall: it shows between their legs and is opened by flood, each
# pocket held under the seat rails (ruled level, as the wall is).
O08_STOOLS = [(495, 455), (900, 455), (900, 607), (495, 607)]
O08_POCKET_L = [(510, 466), (539, 462), (538, 490), (533, 515), (522, 538), (510, 552), (496, 552), (498, 520)]
O08_POCKET_M = [(551, 464), (580, 464), (588, 520), (565, 545), (545, 545)]
O08_POCKET_R = [(578, 464), (628, 464), (615, 505), (590, 530), (578, 525)]
# Under Odysseus' seat, out to his robe and down under the sole of his sandal to the ground line.
O08_UNDER_SEAT = [(725, 494), (827, 494), (827, 586.5), (702, 586.5), (702, 578), (712, 570), (724, 561), (738, 551),
                  (725, 548)]
# Odysseus' sandalled feet under his robe, either side of his stool's front leg: the near one from the hem down
# to its sole, the far one below its instep strap.
O08_FEET = [[(701.5, 553), (733, 552), (728, 556), (720, 560), (711, 565), (704, 571), (701.5, 574)],
            [(671, 549), (681, 550), (690, 552), (690.5, 588), (668, 588), (668, 580), (671, 577)]]
# The far foot is ruled (in shadow): its ruling comes off, the sandal straps stay.
O08_FAR_FOOT_RULED = [(671.5, 553), (689.5, 555), (689.5, 587), (671.5, 587)]
# The ruled wall between the end of the king's footstool and the leg of his stool.
O08_STOOL_END_GAP = [(658, 558), (661.5, 558), (661.5, 574), (660, 578), (660, 589), (658, 589)]
# The slim back leg of his stool, its inside opened by the floods either side; and the ruling stubs left
# along the legs and under the slim leg's foot.
O08_SLIM_LEG = [(829.5, 494), (835, 494), (835, 577), (838.5, 579), (839, 583), (836, 585), (829, 585), (826.5, 583),
                (827, 579), (829.5, 577)]
O08_LEG_SIDES = [[(837, 497), (849.5, 497), (849.5, 587), (840.5, 587), (840.5, 576), (837, 576)], [(862, 497), (874, 497), (874, 587), (862, 587)]]
# Between the legs at the right: the wall and floor, by hand (a flood here swallows the slim leg).
O08_BETWEEN_LEGS = [(839.5, 497), (846.5, 497), (846.5, 587), (839.5, 587)]
O08_POCKETS = ([((x, y), O08_POCKET_L) for x, y in ((522, 515), (530, 478))]
               + [((x, y), O08_POCKET_M) for x, y in ((562, 490), (566, 468))]
               + [((595, 480), O08_POCKET_R), ((780, 530), O08_UNDER_SEAT)])
# The ruled wall seen through Alcinous's folding stool, between its legs and rails, above his footstool: left
# of the rail that runs down to the footstool, between that rail and the near leg, between the near leg and the
# upright, and right of the upright under the robe's edge.
O08_UNDER_STOOL = [
    [(586, 545), (588, 542.5), (592, 539), (595, 538.5), (600, 542.5), (604, 544.5), (608, 548.5), (616, 550.5),
     (616, 552.5), (586, 552.5)],
    [(605, 529.5), (609, 526), (613, 523), (617, 520.5), (619, 523), (624.5, 530), (628.5, 536), (633.5, 542),
     (637, 546), (640, 549), (632, 546), (626, 543), (620.5, 540.5), (614, 537), (610.5, 534.5), (606.5, 532)],
    [(632, 512), (636, 507.5), (640, 503.5), (644, 507.5), (648, 512.5), (652, 518.5), (656, 522.5), (660.5, 527),
     (660.5, 552.5), (656, 549.5), (652, 545.5), (648, 542.5), (644, 537.5), (640, 532.5), (636, 526.5), (632, 519.5)],
    [(671.5, 538.5), (676, 542.5), (680, 545), (684, 547), (686.5, 548.5), (686.5, 552.5), (671.5, 552.5)],
]
# The ruled floor below the ground line (one stroke, y 588-590, kept under the stools' legs), and right of the
# front leg.
O08_FLOOR = [[(670, 591), (686, 591), (686, 596), (670, 596)],
             [(702, 591), (848, 591), (848, 607), (702, 607)],
             [(865, 483), (900, 483), (900, 607), (872, 607), (872, 589), (865, 587)]]


# Circe and Odysseus (Odyssey 10).
# The table's left leg, lion head to paw: its edge is the ends of its ruling.
O10_LEG = [(80, 250), (100, 250), (139, 250), (140, 284), (141, 290), (141, 300), (141, 302), (142, 306), (142, 318), (146, 322), (146, 334),
           (145.5, 338), (144.5, 346), (144.5, 386), (143.5, 390), (143.5, 406), (142.5, 410), (142.5, 422), (141.5, 426),
           (141.5, 434), (140.5, 438), (139.5, 442), (139.5, 446), (139.5, 450.5), (96.5, 450.5), (96.5, 446), (98, 443),
           (98.5, 440), (99.5, 438), (101, 436), (103.5, 434), (107, 431.5), (109.5, 429.5), (113, 427), (114, 424),
           (115, 418), (113, 412), (110, 405), (106, 398), (102, 388), (98, 378),
           (94, 368), (91, 360), (89, 350), (87, 341), (84, 330), (82, 315), (83, 302), (86, 296), (91, 290),
           (96, 286), (100, 284), (88, 281), (82, 275), (79, 266), (82, 258)]
O10_LEG_RULING = [[(79, 254), (128, 254), (128, 290), (100, 290), (100, 281), (79, 281)], [(100, 284), (128, 284), (135, 290), (141, 300), (141, 302), (142, 306), (142, 318), (146, 322), (146, 334),
           (145.5, 338), (144.5, 346), (144.5, 386), (143.5, 390), (143.5, 406), (142.5, 410), (142.5, 422), (141.5, 426),
           (141.5, 434), (140.5, 438), (139.5, 442), (139.5, 446), (99, 446),
                  (80, 300), (82, 290)]]
O10_FLOOR_L = [(0, 416), (111, 416), (112, 421), (111.5, 425), (107.5, 429), (104, 431.5), (100, 434), (97.5, 437),
               (95.5, 440), (93.5, 443), (92.5, 446), (91.5, 450), (91.5, 453.5), (139.5, 453.5), (139.5, 472), (0, 472)]
# The sideboard's paw foot: its ruling goes, its claws stay.
O10_PAW = [(94, 424), (141, 424), (141, 449.5), (94, 449.5)]
# The second cup on the table: its right side is broken.
O10_CUP = [(424, 176), (444, 175), (444, 192), (442, 205), (439, 216), (436, 221), (428, 221), (424, 212), (422, 198), (421, 185)]
# The table's front between the attendant and Circe's chair: solid, its ruling off.
O10_G1 = [(231.5, 253), (235, 253), (240, 259), (245.5, 268.5), (247.5, 274), (248.5, 277), (248.5, 280), (251.5, 283), (252.5, 286),
          (253.5, 289), (254.5, 292), (255.5, 295), (257.5, 298), (259.5, 301), (259.5, 304), (262.5, 307), (263.5, 310),
          (264.5, 313), (261.5, 316), (256.5, 319), (252.5, 322), (251.5, 325), (250.5, 328), (249.5, 331), (248.5, 334),
          (248.5, 337), (245.5, 340), (245.5, 347), (264.5, 349), (265.5, 352), (269.5, 355), (270.5, 361), (271.5, 364),
          (271.5, 376), (270.5, 379), (269.5, 382), (268.5, 385), (268.5, 388), (267.5, 391), (266.5, 394), (266.5, 397),
          (264.5, 400), (263.5, 403), (261.5, 406), (260.5, 409), (259.5, 412), (257.5, 415), (255.5, 418), (255.5, 421),
          (253.5, 424), (250.5, 427), (249.5, 430), (247.5, 433), (245.5, 436), (241.5, 439), (239.5, 442), (236.5, 444),
          (234.5, 441)]
# Under the seat: the strip between the near leg and the far leg's line; right of that line; right of the
# hanging drapery. Each runs down through the ruled floor.
O10_STRIP = [(271, 346.5), (296.5, 346.5), (295.5, 358), (295.5, 376), (294.5, 382), (292.5, 390), (289.5, 398),
             (286.5, 404), (284.5, 410), (280.5, 414), (276.5, 420), (274.5, 424), (271.5, 428), (266.5, 434),
             (261.5, 440), (255.5, 446), (247.5, 446),
             (253.5, 440), (258.5, 434), (263.5, 428), (266.5, 424), (268.5, 420), (272.5, 414), (274.5, 410),
             (276.5, 406), (278.5, 400), (280.5, 396), (282.5, 390), (284.5, 384), (285.5, 376), (285.5, 366),
             (284.5, 362), (282.5, 358), (279.5, 354), (275, 350.5)]
O10_SEAT = [(300, 362), (305.5, 364), (307.5, 368), (309.5, 372), (310, 376), (311.5, 378), (312.5, 380), (312.5, 392),
            (311.5, 394), (311.5, 404), (310.5, 408), (310.5, 412), (311.5, 414), (314.5, 416), (317.5, 420),
            (320.5, 422), (323, 424), (328.5, 428), (328.5, 446), (259.5, 446), (261.5, 444), (265.5, 440), (270.5, 436), (271.5, 432), (275.5, 428),
            (277.5, 424), (280.5, 420), (282.5, 416), (285.5, 412), (287.5, 408), (289.5, 404), (292.5, 400),
            (293.5, 396), (295.5, 392), (296.5, 388), (297.5, 384), (298.5, 380), (299.5, 376), (299.5, 364)]
# Below the table's foot (y 446, the level of its paw) the ruled floor goes: under the seat and the strip.
O10_FLOOR_SEAT = [(328.5, 446), (328.5, 468), (241, 468), (238, 463), (240, 458), (243, 455), (252.5, 452), (257.5, 448),
                  (259.5, 446), (255.5, 446), (248.5, 452), (244, 455), (241.5, 452), (243.5, 450), (247.5, 446)]
# Under Odysseus' seat: between his robe and the front leg, and between the three legs.
O10_C1 = [(635.5, 333), (648.5, 333), (650.5, 335), (651.5, 338), (652.5, 341), (654.5, 344), (655.5, 350), (655.5, 359),
          (654.5, 362), (654.5, 368), (653.5, 371), (652.5, 377), (651.5, 380), (650.5, 383), (649.5, 386), (648.5, 392),
          (646.5, 395), (645.5, 398), (644.5, 401), (642.5, 404), (641.5, 407), (639.5, 410), (638.5, 410), (637.5, 407),
          (635.5, 404), (634.5, 401), (633.5, 398), (632.5, 392), (632.5, 383), (633.5, 380), (633.5, 371), (634.5, 368),
          (634.5, 359), (635.5, 356)]
O10_C2 = [(682.5, 334.5), (686.5, 334.5), (686.5, 345), (686.5, 350), (687.5, 356), (687.5, 362), (688.5, 365), (688.5, 368), (689.5, 371),
          (689.5, 374), (690.5, 377), (691.5, 380), (692.5, 383), (693.5, 386), (694.5, 389), (696.5, 392), (697.5, 395),
          (699.5, 398), (701.5, 401), (704.5, 404), (706.5, 407), (709.5, 410), (712.5, 413), (716.5, 416), (719.5, 419),
          (723.5, 422), (728.5, 425), (728.5, 426.5), (650.5, 426.5), (653.5, 422), (655.5, 419), (657.5, 416),
          (659.5, 413), (661.5, 410), (663.5, 407), (665.5, 404), (667.5, 401), (668.5, 398), (670.5, 395), (671.5, 392),
          (672.5, 389), (674.5, 386), (674.5, 383), (676.5, 380), (676.5, 377), (677.5, 374), (678.5, 371), (679.5, 368),
          (679.5, 365), (680.5, 362), (680.5, 359), (681.5, 356), (681.5, 350)]
O10_C3 = [(704.5, 334), (736.5, 334), (736.5, 356), (737.5, 359), (738.5, 362), (738.5, 368), (739.5, 371), (740.5, 374),
          (741.5, 377), (742.5, 380), (743.5, 383), (744.5, 386), (746.5, 389), (747.5, 392), (749.5, 395), (750.5, 398),
          (752.5, 401), (754.5, 404), (757.5, 407), (759.5, 410), (762.5, 413), (765.5, 416), (768.5, 419), (772.5, 422),
          (775.5, 425), (751.5, 425), (745.5, 422), (740.5, 419), (736.5, 416), (732.5, 413), (729.5, 410), (726.5, 407),
          (724.5, 404), (721.5, 401), (719.5, 398), (717.5, 395), (715.5, 392), (713.5, 389), (712.5, 386), (711.5, 383),
          (709.5, 380), (709.5, 377), (708.5, 374), (707.5, 371), (707.5, 368), (706.5, 365), (706.5, 362), (705.5, 359),
          (705.5, 350), (704.5, 347)]
O10_SEAT_R = [(368.5, 356.5), (374.5, 356.5), (374.5, 372), (375.5, 374), (376.5, 378), (377.5, 380), (377.5, 384),
              (378.5, 386), (379.5, 388), (379.5, 390), (380.5, 392), (381.5, 394), (382.5, 396), (382.5, 398),
              (383.5, 400), (384.5, 402), (385.5, 404), (386.5, 406), (387.5, 408), (388.5, 410), (389.5, 412),
              (389.5, 414), (392.5, 416), (393.5, 418), (395.5, 420), (396.5, 422), (397.5, 424), (397.5, 426),
              (401.5, 428), (401.5, 430), (403.5, 433), (403.5, 446), (362.5, 446), (363.5, 406), (362.5, 404), (362.5, 390), (363.5, 388), (367.5, 386), (369.5, 384),
              (368.5, 378)]
O10_FLOOR_SEAT_R = [(403.5, 446), (403.5, 448), (400, 452), (399.5, 466), (363, 466), (362.5, 450), (362.5, 446)]
# The shadow under the table's top and its right leg, between Circe's lap and the lion head: the ruling goes,
# the wand stays (one outline above it, one below).
O10_BAND = [(357, 249.5), (476, 249.5), (479, 258), (484, 271), (489, 281), (493, 291), (495, 301), (495, 303),
            (465, 290), (462, 279), (440, 266), (417, 257), (400, 261), (390, 260), (380, 257), (370, 253), (362, 250.5)]
# The table's front right of Circe's hand, above the line over the wand.
O10_FRONT_R = [(402, 252.5), (478, 252.5), (478, 278), (466, 278), (460, 274.5), (450, 269.5), (440, 265), (420, 261.5),
               (402, 259.5)]
O10_LION = [(484, 249.5), (494, 249.5), (494, 257), (492, 262), (484, 262)]
O10_LEG_R = [(464, 268), (500, 268), (502, 300), (498, 316), (492, 330), (484, 348), (476, 346), (468, 330), (463, 313),
             (462, 290)]
# The table's right end, lion head and leg, filled to its drawn edge.
O10_RIGHT_END = [(470, 243.5), (480, 243.5), (496, 245.5), (502, 250.5), (508.5, 258.5), (502, 263.5), (500, 267.5),
                 (496.5, 274.5), (498.5, 280), (499.5, 289.5), (500, 299.5), (498.5, 313.5), (494.5, 325.5), (488.5, 337.5),
                 (482.5, 347), (478, 345), (471, 330), (466, 313), (465, 299), (464.5, 282), (470, 270)]
# Circe's chair, its right crescent leg: between the thick inner curve and the thin outer one.
O10_LEG_C = [(378, 352), (396, 352), (394, 360), (393, 370), (393.5, 380), (395.5, 390), (399.5, 400), (405, 410),
             (410.5, 420), (418, 430), (421, 434), (423.5, 438), (426, 442), (430, 446), (434, 449),
             (437.5, 451), (440, 453), (443, 455), (445, 457), (436, 458), (432, 455), (426, 451), (423, 449), (421, 447),
             (418.5, 445), (416, 442), (413, 439), (410, 436), (406, 432), (403, 427), (397.5, 420), (391, 410), (386, 400), (382, 390), (380, 380),
             (378, 370), (377, 360)]
# The hem of Circe's robe, a ribbon between two wavy lines, hanging over the ruled wall under her chair.
O10_HEM = [(316, 405), (322, 410), (327, 413), (331, 415), (331, 425), (325, 425), (320, 421), (319.5, 418), (319.5, 409)]
# Odysseus' cloak below his elbow: its far edge is a faint broken line.
O10_CLOAK = [(654, 162), (677, 162), (675, 170), (671, 180), (668, 190), (666, 196), (662, 200), (658, 204), (656, 208),
             (654, 206)]
# The loop on the side of Odysseus' chair.
O10_LOOP = [(775, 297), (786, 297), (791, 302), (790, 308), (785, 308), (775, 306)]
# Loose ends of ink under the lion's jaw.
O10_JAW = (86, 281, 97, 289)


# Zeus sends the delusive Dream to Agamemnon (Iliad 2).
# The sky round the group (its stars, the ruled arcs of heaven, the rays): everything more than 2 or 3 px outside the
# figures, the throne, the dais, the cloud it stands on, the Dream and the cloud under her robe. Traced from the cut,
# left and right of the spear; close along the two clouds' scalloped edges and the Dream's robe, so no ruling stubs.
I02_SKY_A = [(363, 0), (899, 0), (899, 627), (807, 627), (806, 623), (805, 619), (803, 614), (800, 609), (797, 606),
             (790, 603), (782, 603), (779, 601), (777, 597), (775, 593), (771, 589), (768, 587), (764, 584),
             (759, 582), (749, 581), (748, 568), (744, 560), (735, 558), (733, 548), (729, 540), (724, 534),
             (729, 527), (735, 523), (739, 520), (744, 516), (750, 511), (754, 506), (759, 501), (764, 496),
             (768, 492), (774, 486), (781, 481), (787, 476), (791, 470), (792, 466), (792, 442), (789, 428), (790, 427), (790, 414), (794, 413),
             (794, 399), (793, 397), (794, 395), (799, 393), (799, 389), (803, 388), (804, 383), (806, 380),
             (806, 373), (800, 371), (800, 368), (809, 364), (810, 359), (813, 356), (814, 351), (814, 339),
             (803, 335), (803, 333), (807, 326), (807, 319), (800, 315), (780, 314), (779, 309), (776, 304),
             (767, 304), (754, 309), (750, 313), (739, 314), (734, 319), (731, 319), (727, 323), (724, 323),
             (720, 327), (720, 339), (712, 339), (710, 346), (710, 354), (712, 358), (718, 358), (720, 356),
             (720, 354), (723, 352), (728, 354), (728, 357), (726, 359), (724, 365), (715, 365), (711, 367),
             (706, 372), (706, 374), (699, 379), (699, 383), (692, 384), (685, 391), (682, 397), (680, 407),
             (678, 411), (676, 420), (676, 427), (674, 428), (674, 430), (671, 433), (669, 433), (665, 437),
             (663, 441), (663, 451), (662, 452), (660, 457), (656, 459.5), (651, 461.5), (647, 463.5), (643, 466),
             (640, 468), (637, 471), (635, 473), (634.5, 474), (634.5, 460), (633, 456.5), (622.5, 456.5), (622.5, 445),
             (619, 440), (610, 440), (608, 442), (608, 437), (601, 432), (595, 432), (593, 436),
             (589, 428), (590, 420), (587, 411), (582, 386), (582, 381), (575, 360), (585, 358), (587, 355),
             (587, 349), (585, 346), (574, 346), (572, 347), (570, 343), (573, 299), (574, 295), (576, 294),
             (576, 286), (574, 276), (574, 257), (572, 255), (572, 251), (569, 250), (567, 247), (563, 247),
             (561, 245), (548, 246), (546, 250), (542, 250), (541, 254), (538, 255), (535, 258), (532, 274),
             (529, 271), (524, 269), (522, 263), (523, 258), (523, 229), (524, 224), (534, 224), (535, 223),
             (536, 196), (534, 194), (528, 193), (525, 190), (525, 187), (521, 183), (518, 183), (517, 179),
             (504, 179), (503, 184), (500, 184), (497, 187), (497, 191), (489, 191), (490, 190), (490, 183),
             (492, 175), (511, 171), (521, 167), (540, 157), (542, 154), (549, 154), (552, 151), (561, 146),
             (576, 132), (585, 119), (596, 108), (609, 109), (610, 108), (626, 106), (632, 101), (635, 101),
             (640, 97), (640, 90), (639, 89), (617, 90), (609, 87), (612, 84), (612, 80), (617, 79), (617, 72),
             (616, 71), (605, 71), (600, 75), (600, 77), (597, 80), (590, 83), (586, 87), (586, 90), (583, 91),
             (567, 104), (554, 110), (539, 119), (530, 129), (516, 130), (498, 137), (493, 137), (490, 135),
             (482, 135), (481, 134), (475, 134), (468, 136), (468, 132), (464, 128), (462, 128), (462, 116),
             (460, 114), (461, 113), (461, 105), (456, 102), (456, 100), (453, 98), (457, 97), (457, 87), (454, 85),
             (452, 77), (442, 69), (433, 69), (428, 67), (420, 67), (416, 69), (415, 71), (410, 71), (406, 76),
             (406, 83), (403, 84), (401, 88), (401, 91), (396, 98), (396, 103), (394, 106), (393, 114), (391, 117),
             (391, 128), (389, 128), (387, 130), (387, 134), (385, 136), (385, 138), (373, 139), (370, 141),
             (358, 140), (350, 143), (350, 140), (348, 135), (346, 134), (346, 131), (347, 130), (347, 121),
             (350, 105), (350, 94), (353, 93), (354, 88), (353, 72), (355, 65), (356, 44), (357, 41), (360, 38),
             (360, 27), (358, 26), (362, 19), (362, 11), (360, 10), (360, 5), (363, 3)]
I02_SKY_B = [(0, 0), (350, 0), (351, 10), (348, 13), (349, 26), (346, 29), (346, 40), (347, 41), (346, 53),
             (345, 56), (337, 64), (335, 68), (335, 71), (322, 91), (320, 100), (320, 135), (319, 136), (319, 142),
             (323, 161), (329, 174), (331, 175), (331, 183), (329, 192), (327, 220), (326, 221), (324, 246),
             (322, 255), (322, 264), (320, 272), (318, 299), (317, 301), (312, 302), (308, 306), (307, 283),
             (306, 279), (300, 274), (290, 271), (280, 271), (265, 274), (262, 277), (261, 290), (264, 291),
             (265, 295), (270, 296), (273, 299), (278, 300), (278, 301), (274, 303), (268, 303), (263, 305),
             (259, 309), (250, 309), (244, 311), (242, 313), (241, 318), (241, 325), (245, 341), (245, 363),
             (246, 364), (245, 380), (246, 381), (246, 387), (248, 388), (251, 395), (251, 401), (254, 402),
             (256, 407), (256, 413), (261, 424), (239, 436), (231, 432), (225, 432), (224, 434), (222, 432),
             (214, 433), (213, 434), (213, 441), (216, 444), (221, 444), (227, 446), (223, 446), (220, 449),
             (210, 451), (206, 455), (206, 463), (207, 464), (212, 464), (216, 464), (217, 462), (225, 461),
             (230, 459), (234, 460), (235, 465), (254, 466), (254, 521), (246, 523), (233, 523), (228, 525),
             (224, 527), (220, 528), (216, 529), (213, 531), (210, 533), (207, 535), (204, 536), (201, 538),
             (202, 541), (201, 543), (199, 545), (196, 546), (192, 548), (189, 550), (187, 552), (185, 554),
             (184, 556), (183, 558), (183, 562), (180, 563), (178, 565), (176, 566), (174, 568), (172, 570),
             (169, 572), (167, 574), (165, 576), (162, 578), (158, 580), (153, 582), (150, 584), (147, 586),
             (146, 588), (144, 590), (143, 592), (140, 594), (135, 596), (133, 598), (131, 600), (130, 602),
             (128, 604), (127, 606), (126, 608), (126, 610), (125, 612), (124, 614), (123, 616), (123, 627),
             (0, 627)]

# The throne's ruling goes; the throne stays solid: the cross-bar and post of its back, the hatched side under
# Zeus' seat (left of his shin) and the ruled front (right of it).
I02_THRONE = [[(488, 197), (530, 197), (530, 219.5), (488, 219.5)],
              [(505, 223), (518, 223), (518, 260), (505, 260)],
              [(373, 382), (378, 382), (382, 400), (386, 410), (389, 425), (391, 442.5), (350, 442.5), (356, 428), (361, 418),
               (366, 408), (370, 398), (371, 388)],
              [(413, 379), (420, 382), (424, 385.5), (430, 388.5), (436, 394.5), (440, 397.5), (445, 399.5), (452, 401.5),
               (463, 402.5), (463, 425), (413, 425)]]
# The knob on the throne post: its ruling off, solid inside its outline.
I02_KNOB = [(508, 184, 515, 186), (503, 188, 520, 193)]
I02_KNOB_BODY = [(507, 180.5), (516, 180.5), (518, 183), (518, 186), (522, 187), (524, 189), (524, 194), (499, 194),
                 (499, 188), (502, 186), (504, 183)]
# Between Zeus' flank and the throne's post, under the cross-bar, down to the curve of the seat: open.
I02_UNDER_BAR = [(483, 221), (504, 221), (504, 264), (476, 258), (477, 250)]
# The small triangle between Zeus' raised forearm and the spear, under his hand: open.
I02_ARM_GAP = [(338, 99), (341, 99), (341, 107), (340, 108), (340, 113), (339, 113), (339, 102), (338, 101)]
# The spear beside it, from the hand down to where it runs along the arm: solid over both its lines (once
# the triangle is open, its strip is too thin to stand as a body on its own).
I02_SPEAR_LOW = [(342, 95), (349, 95), (349, 104), (347.5, 112), (347, 120), (340, 120), (340, 112), (341.5, 104)]
# The cross-bar's left end above that gap stays whole.
I02_BAR_END = [(486, 198), (503, 198), (503, 219.5), (486, 219.5)]
# The toe cap of Zeus' right sandal, ruled dark: solid. Its ruling is too dense for 'unrule' and is rubbed out
# inside the cap, short of the line along the tops of the toes.
I02_TOE_CAP = [(592, 435), (596, 433.5), (613, 433.5), (617, 437), (620, 442), (621, 446), (604, 446), (594, 444)]
I02_TOE_CAP_RULING = [(595, 436), (612, 435.5), (615, 438), (617, 442), (608, 442.5), (600, 443), (596, 441)]
# Star dots beside the edge of Zeus' mantle.
I02_DOTS = (574, 344, 592, 360)
# A star touching the Dream's hair.
I02_STAR = (708, 339, 719, 356)
# The top of Zeus' spear, above his hand: two hairlines that would not hold a body; solid.
I02_SPEAR = [(352.5, 0), (361, 0), (358, 30), (356, 45), (354.5, 60), (344.5, 60), (347.5, 45), (349.5, 30)]


# Hector rebukes Paris before Helen (Iliad 6).
# Helen's chair: its curved back leg between its two contours, and the bracket under the seat with the top of
# the leg below it, out to the leg's right-hand line.
I06_CHAIR_LEG = [(100, 468), (124, 468), (121, 490), (117, 510), (110, 527), (101, 542), (92, 555), (81, 567), (74, 577),
                 (58, 577), (67, 567), (77, 555), (85, 542), (92, 527), (97, 510), (100, 490)]
I06_BRACKET = [(85, 451), (97, 450.5), (104, 447.5), (106.5, 451), (107, 455), (109, 459), (111, 462), (113, 464.5),
               (116, 466.5), (120, 469), (103, 469), (100, 465.5), (95, 463), (86, 462)]
# The back post above it, from the backrest down to the seat, between its two lines.
I06_POST = [(51, 369), (53.5, 375), (55.5, 381), (57, 387), (59.5, 395), (62, 401), (67, 410), (73, 420), (80, 430),
            (87.5, 440), (91, 444), (94, 448), (104, 447), (106, 468), (100, 470), (100, 440),
            (90, 425), (80, 410), (70, 395), (62, 381), (55, 375)]
# Where the post meets the bracket, up to the post's thick inner line.
I06_JOINT = [(91.5, 444), (95, 441.5), (101, 440.5), (103.5, 443), (106, 446), (107.5, 449), (106.5, 451), (97, 451),
             (94, 448.5)]
# Blank paper under Helen's seat, between the chair's back leg and her drapery and foot, down to the floor line.
I06_UNDER_SEAT = [(137, 476.5), (145.5, 476.5), (144.5, 480), (143.5, 490), (144.5, 500), (142.5, 510), (141.5, 520),
                  (140.5, 530), (139.5, 540), (139, 552), (131, 554.5), (127, 556.5), (122, 559.5), (118, 562), (114, 565),
                  (110, 569), (108, 572), (84, 572.5), (82, 570), (86, 566), (93.5, 560), (98, 556), (103.5, 550),
                  (111.5, 540), (118.5, 530), (123.5, 520), (128.5, 510), (131.5, 500), (133.5, 490), (136, 480)]
# Helen's hem and the chair's front leg where they run off the bottom edge.
I06_HEM = [(196, 568), (240, 566), (280, 562), (292, 560), (292, 577), (196, 577)]
# Paris' armour behind him, ruled dark: the corslet left of his legs.
I06_CORSLET = [(289, 420), (291, 400), (293, 390), (297, 381), (303, 375), (316, 374), (319, 380), (319, 400), (321, 415),
               (323, 428), (332, 438), (345, 449), (362.5, 452.5), (361.5, 461), (360.5, 464), (359.5, 467), (358.5, 471),
               (358.5, 476), (357.5, 479), (357.5, 483), (356.5, 487), (356.5, 490), (357, 497), (350, 510), (343, 522),
               (337, 532), (330, 542), (324, 550), (321, 556), (291, 560), (291, 512), (290.5, 506), (290.5, 476), (289, 470)]
# Up to his leg's contour (fill only), and the corslet's foot under the far leg's sole.
I06_CORSLET_EDGE = [(354, 452), (361, 452), (361, 468), (359, 472), (359, 484), (357, 488), (356, 496), (351, 499)]
I06_CORSLET_FOOT = [(291, 560), (321, 556), (331, 566), (340, 577), (291, 577)]
# The dome of the helmet on top of it, open on its left.
I06_HELMET = [(301, 352), (306, 352), (310, 353), (313, 354.5), (315.5, 357), (319, 362), (320, 372), (310, 372), (303, 376), (297, 381), (296, 372),
              (297, 362)]
# Paris' far leg, between the corslet and his near leg, cut off by the plate's bottom edge.
I06_FAR_LEG = [(357, 497), (350, 510), (343, 522), (337, 532), (330, 542), (324, 550), (321, 554), (330, 563), (338, 570),
               (345, 577), (356, 577), (354, 565), (355, 550), (360, 537), (367, 530), (362, 515)]
# The left edge of his near leg, where it crosses the far one.
I06_NEAR_LEG = [(357, 492), (375, 492), (375, 530), (367, 531), (362, 515)]
# The shaded shape between his legs, inside its own outline.
I06_BETWEEN = [(367, 530), (372, 548), (376, 563), (378, 577), (356, 577), (354, 565), (355, 550), (360, 537)]
# His near foot along the plate's bottom edge, under the shield.
I06_NEAR_FOOT = [(380, 560), (398, 553), (446, 553), (452, 562), (457, 577), (378, 577), (378, 568)]
# The shield behind his near leg: either side of its inner line; right of the bow, beside and under the box; right of his cloak's tip.
I06_SHIELD = [[(399, 493), (422, 493), (422, 514), (426, 516.5), (430.5, 518), (431.5, 522), (433.5, 525.5),
               (434.5, 529), (436.5, 531), (437.5, 534.5), (438.5, 536), (440.5, 540), (441.5, 543.5), (442.5, 546),
               (444.5, 550.5), (446.5, 553), (399, 553)],
              [(429, 493), (476, 493), (476, 553), (449.5, 553), (448.5, 550), (446, 545), (444.5, 543), (443.5, 540), (442.5, 536),
               (441.5, 534.5), (439.5, 531), (438.5, 529), (437.5, 525.5), (436.5, 522), (435.5, 518.5), (429, 514)],
              [(483, 462), (494, 462), (502, 463.5), (504, 467), (504, 503), (526, 503), (526, 548), (481, 551), (480.5, 520), (481, 495),
               (482, 480)],
              [(454, 463), (476, 463), (476, 494), (436, 494), (440, 484), (446, 476), (452, 468)]]
# A pocket of the heap under the box's lower-left corner that the flood empties.
I06_BOX_CORNER = [(503, 494), (509, 494), (509, 504), (503, 504)]
# The fluted foot under it, out to Hector's spear.
I06_BASE = [(450, 556), (488, 550), (530, 549), (545, 562), (553, 577), (440, 577), (432, 570)]
# The sky shut in by Hector's spear, his crest, his face and his raised hand, down into the crook of his arm
# between the forearm and the cloak over the upper arm. Its edge runs one pixel off the engraved lines: along the
# shaft and the back of the hand, under the crest's front curl and into the notch beside it, down the helmet's
# crown line, the face, chin and neck, and down both sides of the crook.
I06_SPEAR_GAP = [(684, 48), (690, 55), (695, 63), (696, 69), (697, 70), (705, 70), (705, 76), (706, 76.5),
                 (711, 76.5), (712, 76), (713, 73.5), (714, 71), (717, 68), (718, 67), (720, 66), (723, 66), (723, 67),
                 (722, 68), (722, 73), (723, 74), (723, 75.5), (725, 76), (726, 77), (728, 78), (726, 79), (721, 84),
                 (721, 86), (720, 87), (720, 89), (714, 95), (709, 96), (709, 98), (708, 99), (708, 104), (707, 105),
                 (707, 115), (708, 116), (708, 118), (710, 120), (710, 121), (711, 122), (711, 123), (710, 124),
                 (710, 137), (711, 138), (715, 139), (715, 140), (717, 142), (717, 144), (718, 145), (718, 146),
                 (717, 147), (717, 148), (718, 149), (718, 150), (720, 152), (721, 153), (725, 154), (734, 155),
                 (735, 157), (736, 159), (736, 160), (735, 161), (733, 162), (731, 163), (729, 164), (726, 167),
                 (724, 169), (724, 170), (722, 173), (721, 174), (721, 175), (720, 176), (719, 178), (718, 180),
                 (717, 182), (716, 183), (715, 184), (713, 185), (712, 186), (712, 187), (710, 188), (712, 189.5),
                 (712, 190.5), (708, 191), (706, 191), (705, 190), (704, 188), (703, 186.5), (702, 184), (700, 182),
                 (698, 180), (694, 175), (685, 166), (683, 163), (682, 161.5), (681, 159.5), (680, 157.5), (678, 155),
                 (677, 153), (675, 151), (674, 149.5), (673, 148), (673, 146.5), (674, 145), (675, 143.5), (675, 137),
                 (674.5, 134.5), (675, 132), (674, 129.5), (673, 127.5), (672, 126), (671, 125), (670, 123.5),
                 (669, 122), (668, 121), (667, 119.5), (668, 117), (670, 108), (672, 99), (674.5, 88), (677, 77),
                 (679.5, 66), (682, 52), (683, 49)]
# The narrow point of sky between the shaft and the underside of his forearm, just below the hand.
I06_HAND_WEDGE = [(658, 159.6), (658, 161), (659, 162), (659, 163), (660, 164), (660, 165), (661, 166), (656, 166),
                  (657, 165), (657, 161)]
# The blank point of paper under Helen's seat between her skirt's last fold and the chair's front leg, down to the
# folds of the hem that rise behind the leg.
I06_FRONT_LEG_GAP = [(186, 496), (186, 510), (187, 516), (186, 520), (185, 524), (184, 530), (183, 534), (182, 540),
                     (181, 544), (180, 548), (179, 552), (177, 556), (176, 560), (175, 562), (174, 564), (173, 566),
                     (172, 569), (194, 569), (195, 568), (197, 565), (197, 562), (198, 558), (199, 556), (200, 553),
                     (201, 550), (201, 546), (202, 544), (203, 542), (202, 540), (200, 536), (199, 534), (198, 532),
                     (196, 530), (195, 528), (194, 525), (193, 522), (192, 520), (191, 517), (190, 514), (189, 510),
                     (188, 508), (186.5, 504)]
# The point of sky between the cloak's edge and the curved foot of the shield hanging behind Hector.
I06_SHIELD_TIP = [(804, 347), (805, 350), (806, 353), (808, 356), (810, 359), (804, 359)]
# A pocket inside his spear's shaft that the flood misses.
I06_SHAFT = [(599, 405), (599.8, 405), (597.8, 417), (597, 417)]
# Between Hector's legs, from the fork under his kilt (up into its point) down to his feet.
I06_STRIDE = [(738, 420.5), (740, 424), (742, 432), (746, 440), (752, 448), (757, 456), (759, 464),
              (761, 472), (763, 480), (766, 488), (769, 496), (772, 504), (775, 512), (777, 520), (780, 528),
              (782, 536), (784, 544), (784, 548), (783, 552), (781, 556), (774, 560), (769, 564), (764, 568),
              (757, 570.5), (749.5, 572), (747, 574.5), (686, 574.5), (684.5, 572), (682.5, 568), (682.5, 560), (684.5, 556),
              (688.5, 548), (693.5, 540), (697.5, 532), (701.5, 524), (705.5, 516), (709.5, 508), (715.5, 500), (717.5, 496),
              (719.5, 488), (719.5, 468), (718.5, 456), (717.5, 448), (722, 440), (724.5, 436), (725.5, 432), (728.5, 428),
              (730.5, 425.5), (733, 421.5), (733.5, 419.5), (735, 418.5), (736.5, 419.5)]


# Hector's body prepared before Priam (Iliad 24).
# The leaning man's far leg, ruled dark: the leg stays body.
I24_FAR_LEG = [(200, 217), (210.5, 217), (210.5, 237), (208, 261), (203, 279), (199, 285), (190, 290), (183, 295),
               (176, 299), (162, 310), (155, 315), (149, 320), (145, 327), (144, 331), (146, 337), (150, 342),
               (135, 342), (133, 337), (133, 331), (137, 321), (155, 301), (158, 297), (163, 291), (171, 281),
               (187, 261), (196, 237)]
# Its ruled half: solid under the ruling, which stays as drawn (its right contour, in the upper stretch, is only
# the ruled ends).
I24_FAR_LEG_RULE = [(202.5, 214), (215, 214), (215, 250), (209.5, 255), (207.5, 262), (206.5, 271), (203.5, 280),
                    (199, 286), (187.5, 292), (183.5, 295), (181.5, 298), (174.5, 301), (166.5, 307), (152.5, 316),
                    (147.5, 322), (145.5, 328), (145.5, 334), (149.5, 340), (152.5, 345.5), (136.5, 345.5),
                    (133.5, 340), (132.5, 334), (131.5, 328), (135.5, 322), (141.5, 316), (148.5, 307), (153.5, 301),
                    (156.5, 298), (164, 289), (174.5, 280), (183, 271), (186.5, 262), (190.5, 253), (193, 244),
                    (196.5, 232), (199.5, 220)]
# Priam's cap: its right side is drawn in dashes.
I24_CAP = [(87.5, 79), (90, 75.5), (94, 75.5), (96.5, 78), (97, 82), (103, 83), (113, 85), (118, 89), (117, 99),
           (91, 113), (86.5, 107), (83.5, 96), (85.5, 86)]
# The back of the leaning man's cap, hanging behind his head, ruled: solid, its ruling and the little knot kept.
I24_FLAP = [(324.5, 98.5), (331, 98.5), (336, 100.5), (339, 104), (340, 108), (340.5, 114.5), (339, 116.5),
            (334.5, 117.5), (332, 119), (331.5, 124), (330, 129), (325, 131), (323.5, 120), (323.5, 104)]
# The shadow under his jaw, lightly ruled: solid with its ruling, ending in a soft edge where the ruling stops.
I24_CHIN = [(292, 133), (300, 131), (316, 128), (322, 125), (331, 125), (331.5, 130), (330, 134), (322, 138),
            (312, 142), (301, 143), (294, 141)]
# His far arm, reaching down from under his face to Hector's head, lightly ruled: solid with its ruling.
I24_FAR_ARM = [(283, 133), (290, 135), (291.5, 140), (292, 150), (293, 157.5), (286, 158), (277, 158), (277, 150),
               (278.5, 142), (280, 136)]
# Under the stooping man's bent front leg: the paper between the thigh, the shin and the shaded far leg.
I24_UNDER_KNEE = [(211, 209), (256, 209), (233, 252), (209, 290)]
# Beyond the shaded far leg's shin and foot: the paper between it, the end of the lowest step and the log under it.
I24_BEYOND_SHIN = [(193, 295), (184, 300), (173, 308), (161, 316), (155, 321), (151, 327), (151.5, 335), (154, 341),
                   (157, 346), (164, 347), (167, 350.5), (201.5, 351), (200, 347), (198.5, 341), (198, 324),
                   (194.5, 318), (194.5, 297)]
# Beside the bowed women: the shaded end of the top logs and the log end below it, by their heads: solid, ruling kept.
I24_WEDGE = [(641, 291), (657, 291), (664, 302), (664.5, 308), (660, 315), (654.5, 322), (651, 326), (647, 331),
             (643, 336), (639.5, 341), (636.5, 345), (636, 347.5), (632.5, 347.5), (632, 338), (630, 332), (633, 328.5),
             (638, 326.5), (640.5, 321), (640.8, 313)]
# Under the kneeling woman, cross-hatched shadow between the log end and her knee: solid, its hatching kept.
I24_UNDER = [(723, 392), (732, 387), (750, 395), (772, 410), (776, 415), (777, 422), (723, 422)]
# The fall of her cloak behind her, ruled dark with its folds drawn over the ruling: solid, the ruling kept.
I24_CLOAK = [(845, 330), (852.5, 330), (853.5, 336), (853.5, 342), (854.5, 346), (855.5, 350), (856.5, 356),
             (857.5, 360), (858.5, 364), (859.5, 368), (860.5, 374), (861.5, 380), (863.5, 384), (864.5, 388),
             (866.5, 392), (869.5, 396), (872.5, 400), (874.5, 404), (880, 405.5), (878, 408),
             (860, 408), (845, 407), (838, 400), (838, 340)]
# The dark end of her cloak on the ground beyond her foot, running off the plate's right edge, ruled too close
# for 'unrule': body with its ruling, down to where it leaves the plate.
I24_SOLE = [(879, 405.5), (886, 407), (899, 412), (899, 444), (894.5, 432.5), (889, 419), (883, 410)]
# Between Priam and the stooping man: the paper between Priam's forearm and the drape hanging from it on one
# side and the man's back and thigh on the other, from the hand down to where the lines meet by the knee.
I24_PRIAM_GAP = [(158, 138), (156, 140), (153, 145), (152, 150), (151, 155), (150, 160), (148, 165), (147, 170),
                 (145, 175), (144, 180), (146, 185), (147, 190), (149, 195), (150, 200), (151, 205), (151, 210),
                 (153, 220), (154, 230), (155, 240), (155, 250), (155, 256), (156, 256), (157, 250), (157, 240),
                 (157, 230), (157, 220), (158, 210), (158, 205), (156, 200), (152, 195), (150, 190), (149, 185),
                 (148, 180), (148, 175), (149, 170), (151, 165), (152, 160), (154, 155), (156, 150), (159, 145),
                 (161, 140), (164, 136)]
# The sliver between Priam's beard and his raised forearm.
I24_BEARD_GAP = [(139, 125), (139, 131), (139.5, 136), (140, 140), (138.5, 143), (137, 147.5), (137, 141),
                 (137, 135), (138, 131)]
# Between the hem of Priam's robe and the top of the step, out to the stooping man's raised near heel.
I24_HEEL_GAP = [(58, 352), (64, 348), (69, 345), (94, 344.5), (99, 345), (106, 348), (110, 350.5), (100, 351),
                (86, 351), (75, 352.5), (62, 353.5)]
# Under the raised sole of his near foot: between it, the end of Priam's hem and the step.
I24_SOLE_GAP = [(117, 346), (118, 346), (121, 347.5), (123, 349), (125, 350), (126, 351), (113, 351), (114, 350),
                (115, 348.5), (116, 347)]
# Beyond the round end of the lowest slab, under the end of her cloak, where it runs off the plate.
I24_TOE_GAP = [(891, 442), (893, 444.5), (896, 447), (899, 449.5), (899, 454), (889, 454), (890, 451), (891, 449)]
# Guards for the floods: under the shroud's hanging end, beside its border; under the bending man's arms,
# between them, his belt, his thigh and the shroud's border; two pockets among the arms on the pyre.
I24_SHROUD_GAP = [(486, 249), (497, 249), (507, 291), (468, 291)]
I24_UNDER_ARMS = [(540, 191), (580, 184), (587, 212), (563, 262), (559, 281), (519, 230)]
I24_ARMS_L = [(366, 332), (381, 332), (381, 346), (366, 346)]
I24_ARMS_R = [(466, 334), (480, 334), (480, 349), (466, 349)]
# The bottom course of logs, cut by the plate's edge: solid up to and over the join with the course above.
I24_LOGS = [(0, 449), (150, 449), (160, 444), (610, 444), (620, 449), (900, 449), (900, 473), (0, 473)]

# Achilles' tent (Iliad 1): Achilles alone, cut from the Iliad 1 plate. His side of the plate takes the plate's
# own shapes (iliad-book-01), so he looks the same on the card as at the head of the book.
# The armour stand's two tapering legs under the cuirass, ruled dark: solid, with their ruling, the knee mark and
# the line between the legs drawn on them.
I01A_STAND_LEGS = [(100.5, 264), (140, 264), (140, 295), (147, 300), (142, 310), (137, 320), (131, 332), (125, 341),
                   (119.5, 349), (116, 353), (113.5, 350), (110.5, 340), (107, 330), (104.5, 320), (102.5, 310), (101, 300),
                   (99.5, 280)]
# The helmet's plume on the stand: a fan of fine feathers, too faint to stand as lines; kept as one solid fan
# out to the feather tips, its edge toothed where the feathers end.
I01A_PLUME = [(112, 94), (104, 92), (96, 89), (89, 85), (87, 80), (94, 75.5), (94, 68), (100, 64.5), (101, 55), (106.5, 56),
              (111, 49), (117, 52), (121, 47.5), (125, 54), (128, 61), (134, 55), (141, 50.5), (147.5, 50), (149, 56),
              (155, 59), (153, 66), (158, 72), (164, 77), (166, 83), (160, 89), (152, 93), (143, 97), (130, 93), (120, 92)]
# The back of the helmet below the bowl's rim, out to its faint dotted contour.
I01A_HELMET_BACK = [(108.5, 106), (106, 110), (105, 114), (104.8, 118), (105.5, 123), (107, 128), (109.5, 132.5),
                    (112, 135), (114, 134), (114, 110), (110, 106)]
# The ruled wall seen under the chair and the stretched leg: either side of the stand's pole, between the
# hanging cloth and the far foot, behind the far foot to the chair's leg, and from the leg to the shield.
I01A_UNDER = [[(111.5, 391.5), (119, 382.5), (122.5, 378), (122.5, 391.5)],
              [(132, 391.5), (132, 374), (145.5, 360.5), (146.3, 361.5), (146.3, 375.8), (141, 376.3), (140.7, 384.2),
               (138, 384.6), (138, 391.5)],
              [(178.5, 347.5), (180.5, 348), (186, 357), (191.5, 366), (192.5, 372), (191.5, 379), (188, 386), (183, 388.5),
               (178.5, 389)],
              [(219.5, 321.5), (225.5, 321.5), (226.5, 327), (227.3, 330), (227.3, 391.5), (198, 391.5), (201, 388.5),
               (210, 382), (217, 377.5), (219, 374), (219.5, 368)],
              [(239, 331), (243, 329), (243.5, 335), (243.5, 360), (244.5, 365), (245.5, 370), (246, 375), (248, 380),
               (250, 385), (253, 390), (255, 393.5), (255.5, 395.3), (238.8, 395.3)]]
# His footstool: solid, to its own contours, on past the chair's leg to the shield; the toes and the chair's foot
# stay drawn on it. Its end right of the chair's leg is ruled dark: solid, with its ruling.
I01A_STOOL = [(26, 392.5), (228, 392.5), (238, 396), (256, 397.5), (265, 401), (271, 405), (277, 410), (284, 415.5),
              (230, 415.5), (180, 418.5), (128, 420.5), (100, 423), (80, 423), (52, 418), (26, 412.5)]
I01A_STOOL_DOT = (78, 405, 86, 408)   # a dark dot under the sole, on the footstool's top
# The dotted edge across the footstool's top, left of the chair's leg: faint, it goes. The ruled end right of the
# leg stays, with its ruling.
I01A_STOOL_TOP = [(26, 392.5), (227, 392.5), (227, 418), (180, 418.5), (128, 420.5), (100, 423), (80, 423), (52, 418),
                  (26, 412.5)]
# The cuirass's shoulder pieces, between the shoulder guards and the neck: solid up to the line from each guard's
# top to the helmet's foot.
I01A_SHOULDER_L = [(97, 134), (104, 131.5), (110, 129), (113, 128.5), (114, 140), (116, 147), (117, 154), (108, 154),
                   (100, 151.5), (97, 146)]
I01A_SHOULDER_R = [(137, 131), (144, 131.5), (151, 133), (151.5, 136), (151.5, 150), (137, 150)]
# The shield's outer rim where it meets the field (its right side, round to the floor): a thin margin of the shield
# kept outside the rim's dark outer band, so the band stays drawn as the shield's edge instead of merging into the
# field. The ends of the wall's ruling inside that margin go.
I01A_RIM_OUT = [(328, 294), (334, 298.5), (339, 303.5), (343.5, 308.5), (347.5, 313.5), (350.5, 318.5), (353, 324),
                (355, 329), (356.5, 334), (357.5, 339), (358.5, 344), (359, 350), (359, 356), (358.5, 362),
                (357.5, 370), (356.5, 375), (354.5, 381), (352.5, 386), (350.5, 391), (347.5, 396.5), (343.5, 401.5),
                (340.5, 404.5), (338.5, 407), (335, 410), (330, 412.5), (323, 414.5), (316, 415.5)]
I01A_RIM = I01A_RIM_OUT + [(300, 405), (320, 380), (335, 340), (320, 305), (320, 298)]
I01A_RIM_STUBS = I01A_RIM_OUT + [(316.5, 414.5), (321.5, 413.2), (327.5, 411.2), (331.5, 409.2), (333.8, 408),
                                 (337.8, 405), (338.8, 403), (341.8, 400), (345.8, 395), (348.8, 390), (350.8, 385),
                                 (352.8, 380), (354.8, 375), (355.8, 370), (356.8, 362), (357.6, 356), (357.8, 350),
                                 (356.8, 344), (355.8, 340), (354.8, 335), (352.8, 330), (350.8, 325), (348.8, 320),
                                 (345.8, 315), (341.8, 310), (337.8, 305), (332.8, 300), (327.8, 296)]
# The floor under the shield goes, as on iliad-book-01: the shield's rim keeps its own outline down to the card's foot.
I01A_FLOOR = [(282, 416.5), (290, 421), (300, 421.5), (312, 421), (322, 418.5), (331, 414), (338, 408.5), (342, 404),
              (362, 404), (362, 423), (282, 423)]
# The ruled wall behind his foot, above the footstool's back edge (where the ruling stops) and up to the instep.
I01A_BEHIND_FOOT = [(32, 385), (82, 385), (76, 388.5), (70, 390), (64, 392), (60, 393.5), (55, 395.5), (51.5, 397.5),
                    (32, 397.5)]
# The dark blocks behind the sword (part of the seat): solid, with their ruling and contours.
I01A_BLOCK = [[(304, 241.5), (320.5, 241.5), (319.5, 252), (318, 264), (307, 264.5)],
              [(290.5, 267), (298, 267), (299.5, 289), (290, 289)]]
# Everything right of the sword and the shield goes: the ruled wall, Patroclus, Briseis, the heralds. The
# outline hugs the sword and the shield's rim (the plate's own opening there, carried to the edge).
I01A_RIGHT = [(361, 0), (900, 0), (900, 423), (341.5, 423), (341.5, 404), (346.5, 396), (350.5, 390), (353.5, 384),
              (355.5, 378), (357.5, 372), (357.2, 366), (357.2, 360), (357.2, 354), (357.2, 348), (357.5, 342),
              (356.5, 336), (354.5, 330), (352.5, 324), (349.5, 318), (345.5, 312), (340.5, 306), (334.5, 300), (333, 294),
              (329, 288), (328, 278), (324.5, 266), (322.5, 262), (322.5, 242), (322, 238.5), (307, 238.5), (308.5, 233),
              (309.5, 228), (310, 222), (310.5, 212), (361, 212)]


# Strife over the ships (Iliad 11).
# The cloud under her: ruled lighter than her contours.
I11_CLOUD_LEFT = [(26, 318), (50, 316), (62, 318.5), (95, 311), (112, 307), (130, 312), (150, 314), (163, 315), (170, 322),
              (176, 345), (190, 372), (130, 385), (90, 410), (60, 440), (26, 440)]
# The ruled cloud between the drapery's outer edge and the top of her thigh, which the faint pass leaves as a wedge.
I11_THIGH_WEDGE = [(166, 334), (173, 334.3), (178, 340.5), (183, 346.5), (188, 353), (192, 359), (195, 364), (198, 369),
                   (200.5, 371.5), (197, 374.5), (192, 376.8), (186, 378.8), (176, 380.3), (166, 381.3)]
I11_CLOUD_BELOW = [(26, 440), (60, 445), (110, 425), (200, 415), (290, 412), (300, 416), (420, 416), (470, 402), (520, 396),
               (560, 400), (560, 470), (26, 470)]
# The veil's rim over her head, between its outer edge and the fold under it.
I11_VEIL_EDGE = [(384, 84), (396, 79.5), (404, 78.5), (408, 77.5), (412, 76.6), (420, 76.6), (424, 77.6), (430, 80.5), (436, 84), (452, 90), (460, 93.5), (468, 98), (484, 107.5),
             (500, 117.5), (516, 130), (524, 136), (500, 130), (460, 110), (420, 95), (390, 96)]
# Outside the veil's rim: the faint outer line breaks into pale dots past the body's edge; they go.
I11_VEIL_RIM_OUT = [(420.7, 76.1), (435.4, 80.4), (450.7, 86.4), (462.4, 92.9), (475.7, 100.4), (485.4, 106.4),
                    (495.7, 113.1), (505.4, 120.9), (515.7, 129.7), (522.4, 134.9), (527.4, 138.1), (535, 138.1),
                    (535, 70), (420.7, 70)]
# and the body reaches that line (its center), so the line holds the edge.
I11_VEIL_RIM = [(420.3, 76.7), (435, 81), (450.3, 87), (462, 93.5), (475.3, 101), (485, 107), (495.3, 113.7),
                (505, 121.5), (515.3, 130.3), (522, 135.5), (527, 138.7), (523, 143.7), (511.3, 135.3), (501, 126.5),
                (491.3, 118.7), (481, 112), (471.3, 106), (458, 98.5), (446.3, 92), (431, 86), (416.3, 81.7)]
# A pocket of the veil behind her head, under the fold line, which the flood reaches through a hairline gap.
I11_VEIL_POCKET = [(377.5, 83.5), (381, 82.3), (386, 82.5), (392, 81), (398, 79.5), (405, 78.5), (410, 80), (410, 87.5), (400, 90.7),
                   (390, 93.8), (380, 97), (377.5, 96)]
# The upper torch's flame, cut by the plate's top edge: its left part, out to the curl at the edge and the tongues
# under it (the indent between the tongues stays open, in to the curl at x 636), and its right part beside the torch head.
I11_FLAME_LEFT = [(590.5, 0), (707, 0), (700, 8), (690, 17), (681, 24), (670.5, 36), (664, 44), (659, 46.5), (650, 46.7),
                  (643, 45.7), (630, 43.7), (619, 43), (614.5, 42), (612.5, 38.5), (613.5, 35.5),
                  (616, 34.6), (620, 34), (625, 33.5), (630, 32.9), (634.5, 32), (636, 30.8), (632, 30.1), (626, 30.4),
                  (620, 30.6), (614, 30), (611, 28),
                  (604, 25.5), (601.5, 22), (597, 20), (591, 16.5), (586.5, 12), (586, 7), (588.5, 0)]
# The thin indent of background between the flame's upper tongue and the tongue under it, in to the curl where
# their lines meet at x 636.
I11_FLAME_INDENT = [(611.5, 30.5), (614, 30.2), (620, 30.8), (626, 30.4), (632, 29.9), (635.5, 30.4), (634.5, 31.6),
                    (630, 32.4), (625, 33), (620, 33.4), (616, 34.1), (613, 35.2), (611, 34.5)]
# The same kind of indent in the lower torch's flame: the notch between its two lower tongues runs on into the
# narrow curl at x 763.
I11_FLAME_INDENT_LOW = [(744, 84.6), (750, 85), (756, 85), (762, 85.3), (762.5, 85.8), (756, 86.8), (750, 87.6),
                        (746, 88.2), (744, 88)]
# A crumb of the upper flame's contour at the plate's top edge, outside the flame.
I11_FLAME_CRUMB = [(713, 0), (718, 0), (718, 3.5), (713, 3.5)]
I11_TORCH_FLAME = [(662, 52), (670.5, 36), (681, 24), (690, 17), (700, 8), (707, 1), (709, 0.5), (716, 5), (719.5, 10),
                   (720, 19), (717, 24.5), (712, 27.5), (705, 28), (701, 32), (697.5, 40), (695.5, 47), (691.5, 52)]
# The dark ruled fold under her dress (the hem's shaded underside): solid, its hatching kept as drawn lines, its
# edges on the drawn edges: the top of the hatched band, the curved lower hem, and the first fold line on the right.
I11_LENS = [(276, 414), (289, 410.5), (300.5, 408.5), (310.5, 406.5), (320.5, 403), (330.5, 400.5), (340.5, 396.5),
            (350.5, 392.5), (360, 389.5), (362, 398), (359, 404), (355, 413), (352, 421), (348, 425.5), (344, 428), (337, 430),
            (329, 430.3), (320.5, 430), (314, 429.3), (308, 427.5), (301.5, 424.5), (296.5, 421.8), (292.5, 418), (285, 415.5)]
# The dense ruled band along the fold's lower edge, right of the hem's shaded underside: solid like the underside,
# its ruling kept.
I11_BAND = [(350, 394.5), (357, 391.5), (363, 389.5), (369, 386.5), (375, 384.5), (381, 380.5), (387, 377.5), (393, 372.5),
            (397, 370.5), (401.5, 369), (406, 367.5), (409.5, 366.8), (405, 371.5), (402, 376), (401, 383), (398, 388), (393, 388.5), (387, 389.5), (381, 390.5), (375, 391.5), (369, 393), (365, 396), (362, 400),
            (357, 400.5), (350, 399)]
# The notch between the hem's two lobes under the band: cloud seen through it, open up to where its lines meet.
I11_NOTCH = [(363.5, 409), (365, 411), (365.5, 414), (364.5, 416.5), (366.5, 418.5), (369.5, 420.5), (373, 422.5),
             (377, 424.5), (356, 424.5), (358.5, 420), (359.5, 416), (360.8, 413), (362.2, 410)]
# Cloud strokes right of the dress, as dark as its contours: up to the swag of the hem and the hem's own edge.
I11_CLOUD_RIGHT = [(386, 427.5), (395, 427.5), (404, 425.8), (412.5, 423), (420, 418), (426, 412), (429.5, 406),
                   (432, 402.8), (452, 402.8), (455, 399), (459, 392.5), (463, 388), (466, 383), (469, 375), (475, 370),
                   (520, 370), (520, 430), (386, 430)]
# The leftmost hull, open to the plate's edge; a stern horn and a stern post the sea floods took.
I11_HULL_A = [(25, 600.5), (42, 601.5), (55, 603), (75, 603.5), (96, 603.5), (106, 603), (104, 608), (99, 611), (94, 614),
          (92, 617), (25, 617)]
# Two pockets of that hull where it passes behind the next ship's prow, which the sea flood reaches.
I11_HULL_A_BEHIND = [(100, 600), (112, 600), (112, 611), (101, 617), (89, 617), (89, 611), (100, 611)]
I11_HORN_F = [(419, 526), (418, 530), (418, 535), (419.5, 540), (423.5, 545), (428.5, 550), (436, 555), (427, 555.5),
          (419.5, 550.5), (415.5, 545.5), (413, 540), (413, 535), (413.5, 530), (416, 527)]
I11_STEM_G = [(489, 533), (494, 532), (500, 537), (508, 542), (512, 544), (511, 549), (505, 548), (498, 546), (492, 540)]
# The sky and sea ruled over the ships.
# The strip of sea between the first ship's stern curve and its prow, above the rowers' heads, held by a ruled dash.
I11_STERN_SEA = [(107.5, 585), (127, 585), (126.5, 588), (124.5, 591), (116, 591.3), (112, 591.3), (108, 591)]
I11_SEA = [(0, 440), (900, 440), (900, 617), (0, 617)]
# The sea's ruling over the four left ships, down to their rowers: off by 'unrule', which leaves the upright stems and
# horns, so no stubs of ruling stay along their edges.
I11_SEA_STUBS = [(25, 480), (340, 480), (340, 568), (25, 568)]

# Sleep flees to Night (Iliad 14). Below the tops of Night's wings everything is body: her wings and mantle
# (ruled dark; the ruling stays, as drawn shading), her hooded head, and the clouds Sleep lies on, which run off
# the plate's sides. Open: the sky above her hood, and on each side between hood and wing down to her shoulders;
# the paper under the lowest cloud and drapery outlines along the bottom; and one wedge beside Sleep's wing tip.
I14_LEFT_WING = [(0, 356), (20, 350.5), (40, 343.5), (60, 336.5), (80, 330.5), (100, 325.5), (120, 319.5),
                 (140, 314.5), (160, 310.5), (180, 306.5), (200, 302.5), (220, 301.5), (240, 301.5), (260, 300.5),
                 (280, 305.5), (300, 308.5), (309.5, 314), (315.5, 321), (317.5, 328), (315.5, 335), (315, 342),
                 (312.5, 349), (308.5, 356), (302.5, 363), (294.5, 370), (288.5, 377), (283.5, 384), (279.5, 391), (276.5, 398),
                 (274.5, 405), (273.5, 412), (275.5, 419), (277.5, 426), (280.5, 433), (288, 440), (294.5, 441), (295, 453),
                 (0, 453)]
I14_RIGHT_WING = [(770, 388.5), (760, 382.5), (750, 376.5), (740, 372.5), (730, 366.5), (720, 360.5), (710, 355.5),
                  (700, 350.5), (690, 346.5), (680, 341.5), (670, 337.5), (660, 332.5), (650, 329.5), (640, 325.5),
                  (630, 322.5), (620, 319.5), (610, 315.5), (600, 313.5), (590, 310.5), (580, 307.5), (570, 304.5),
                  (560, 302.5), (550, 300.5), (540, 298.5), (530, 295.5), (520, 294.5), (510, 294.5), (500, 293.5),
                  (490, 293.5), (480, 294.5), (470, 294.5), (460, 296.5), (450, 299.5), (445.5, 303), (443, 305.5),
                  (437.5, 314), (437.5, 321), (436.5, 328), (437.5, 335), (440.5, 342), (444.5, 349), (448.5, 356), (452.5, 363),
                  (457.5, 370), (461.5, 377), (465.5, 384), (470.5, 391), (473.5, 398), (474.5, 405), (474.5, 412), (472.5, 419),
                  (471.5, 426), (469.5, 433), (469, 440), (464.5, 447), (461, 453), (770, 453)]
# Down to the lower outlines of the cloud and of Sleep's drapery along the plate's bottom: the paper under them
# is background. Split at x 390 to go round the wedge of background between the left cloud's lobe, Sleep's wing
# tip and his drapery (I14_WEDGE).
I14_BELOW_L = [(0, 452), (390, 452), (390, 695.5), (382, 695.5), (377, 693.5), (372, 691.5), (367, 689.5), (362, 688.5),
               (357, 689.5), (352, 692.5), (342, 694.5), (332, 695.5), (329, 697.5), (327.5, 704), (334.5, 709), (339.5, 714),
               (342.5, 719), (344.5, 724), (346.5, 729), (347.5, 734), (348.5, 739), (348.5, 744), (347.5, 749), (346.5, 754),
               (345.5, 759), (344.5, 764), (350, 765), (355, 760), (360, 755), (366, 750), (370, 745), (375, 740),
               (381, 735), (386, 730), (390, 725.5), (390, 864), (384, 860), (376, 855), (360, 854), (344, 853),
               (340, 852), (336, 855), (332, 859), (328, 861), (324, 864), (320, 867), (316, 870), (304, 870),
               (296, 868), (288, 867), (280, 870), (272, 873), (264, 874), (252, 873), (240, 871), (228, 870),
               (216, 868), (204, 866), (196, 864), (192, 864), (188, 868), (184, 873), (176, 875), (168, 877),
               (160, 877), (152, 873), (144, 868), (140, 861), (136, 859), (128, 862), (120, 865), (112, 867),
               (100, 869), (88, 870), (76, 868), (72, 866), (68, 865), (64, 876), (60, 881), (56, 886), (52, 889),
               (48, 892), (44, 894), (40, 896), (36, 897), (33, 900), (0, 900)]
I14_BELOW_R = [(390, 452), (770, 452), (770, 900), (595, 900), (593, 891), (592.5, 888), (591.5, 884),
               (590.5, 880), (590.5, 860), (591.5, 856), (592.5, 852), (593.5, 848), (595.5, 844), (597.5, 840),
               (599, 836), (602, 832), (603, 829), (593, 831), (585, 835), (578, 839), (572, 843), (564, 847),
               (556, 852), (548, 856), (540, 859), (532, 863), (524, 866), (516, 869), (508, 872), (504, 879),
               (500, 885), (496, 889), (488, 890), (480, 890), (472, 887), (464, 884), (456, 884), (448, 882),
               (440, 881), (432, 879), (424, 877), (416, 875), (408, 872), (400, 868), (392, 865), (390, 864),
               (390, 725.5), (392, 725), (398, 720), (403, 715), (409, 710), (415, 705), (421, 700), (427, 695),
               (434, 687), (437, 682.5), (432, 683.5), (422, 687.5), (412, 690.5), (402, 693.5), (392, 695.5), (390, 695.5)]
# Mark 3 (361, 720): paper shut in between the left cloud's lobe (its edge bulges into it), the underside of
# Sleep's wing tip and the upper line of his drapery: background, open.
I14_WEDGE = [(329, 697.5), (332, 695.5), (342, 694.5), (352, 692.5), (357, 689.5), (362, 688.5), (367, 689.5), (372, 691.5),
             (377, 693.5), (382, 695.5), (392, 695.5), (402, 693.5), (412, 690.5), (422, 687.5), (432, 683.5), (437, 682.5),
             (434, 687), (427, 695), (421, 700), (415, 705), (409, 710), (403, 715), (398, 720), (392, 725),
             (386, 730), (381, 735), (375, 740), (370, 745), (366, 750), (360, 755), (355, 760), (350, 765),
             (344.5, 764), (345.5, 759), (346.5, 754), (347.5, 749), (348.5, 744), (348.5, 739), (347.5, 734), (346.5, 729),
             (344.5, 724), (342.5, 719), (339.5, 714), (334.5, 709), (327.5, 704)]
# Her hooded head, out to the hood's own outline (the ruling's removal opens it); the sky on each side of the hood
# runs down to where the hood meets the wing.
I14_HOOD = [(326, 362), (332, 357), (338, 354), (344, 351), (350, 349), (356, 347), (368, 346), (392, 346), (398, 347),
            (404, 348), (410, 350), (416, 352), (423, 356), (429.5, 363), (434.5, 370), (437.5, 377),
            (440.5, 384), (443.5, 391), (446.5, 398), (448.5, 405), (450.5, 412), (453.5, 419), (455.5, 426),
            (458.5, 433), (462, 440), (463.5, 447), (463.5, 453), (293, 453), (293.5, 447), (296.5, 440), (298.5, 433),
            (300.5, 426), (302.5, 419), (305.5, 412), (307.5, 405), (309.5, 398), (311.5, 391), (314.5, 384),
            (317.5, 377), (320.5, 370)]
# Stars drawn small with broken outlines, which no flood shuts in: solid pale stars, their ink taken off, to sit
# with the other stars (the half star on the left edge, three in the middle of the sky, one over the left wing's tip).
I14_STARS = [[(0, 79), (2, 77.5), (5, 79), (5.5, 83), (9.5, 84), (9.5, 87), (4.5, 87.5), (4.5, 91), (0, 91)],
             [(360, 153), (364, 149.5), (368, 149.5), (372, 152), (374, 156), (370, 159), (365, 159.5), (361, 156)],
             [(459.5, 187), (463, 183), (465, 181), (468, 184.5), (472, 186.5), (472, 189), (468, 191), (467.5, 193.5),
              (464, 194), (460, 191)],
             [(432, 230), (434, 226.5), (440, 226.5), (443, 229), (444.5, 232), (441, 234.5), (438.5, 236.5), (435, 235)],
             [(260.5, 285.5), (265, 283.5), (266, 280.5), (269.5, 280.5), (270, 283.5), (274, 285), (273, 288),
              (270, 288.5), (270, 292), (266, 292), (265, 288.5), (261.5, 287)]]
# Plate dirt inside the solid clouds.
I14_DIRT = [(40, 516, 43, 520), (250, 562, 254, 566), (449, 564, 459, 569), (175, 577, 179, 581),
    (68, 579, 71, 582), (260, 580, 264, 584), (221, 581, 225, 584), (758, 583, 762, 587), (263, 585, 268, 589),
    (396, 596, 400, 600), (133, 597, 136, 601), (397, 612, 400, 616), (108, 615, 111, 618), (162, 631, 166, 635),
    (297, 638, 300, 641), (424, 643, 428, 646), (722, 660, 726, 664), (199, 663, 202, 666), (196, 664, 199, 667),
    (1, 681, 5, 685), (125, 683, 129, 687), (26, 702, 29, 706), (230, 720, 235, 724), (153, 729, 156, 732),
    (17, 730, 21, 734), (720, 742, 724, 745), (375, 750, 379, 755), (40, 752, 45, 757), (5, 757, 9, 761),
    (4, 761, 8, 765), (7, 768, 10, 772), (736, 775, 741, 779), (740, 776, 744, 779), (216, 777, 220, 781),
    (269, 786, 272, 789), (134, 823, 138, 826), (733, 825, 738, 829), (473, 829, 477, 833), (109, 834, 113, 838),
    (135, 835, 142, 841), (115, 858, 119, 862), (124, 870, 129, 875), (224, 875, 228, 880), (173, 881, 177, 885),
    (593, 893, 598, 897)]

# Sleep and Death bear Sarpedon home (Iliad 16).
# The plate's frame rule at the left.
I16_FRAME = (19, 0, 27, 537)
# The ruled sky, line by line where it runs up to Death's helmet, the small wing and Sleep's arm.
I16_SKY = [(31, 30, 500, 158), (499, 146, 505, 155), (31, 158, 435, 172), (31, 172, 438, 190), (436, 181, 450, 189),
           (186, 194, 210, 206), [(266, 195), (470, 195), (490, 197), (503, 200), (503, 205), (266, 205)],
           (284, 213, 510, 222)]
# The sky stroke that runs up under the small wing's lower edge, shutting a sliver of sky.
I16_WING_SKY = [(450, 182), (462, 182.5), (469, 184.5), (475, 186.5), (475, 189), (450, 189)]
# Two specks below the far wing.
I16_SPECKS = [(507, 213, 514, 220), (262, 197, 267, 203)]   # and the end of a sky stroke at the helmet's crest
# Sleep's far leg, ruled for shadow from his hip down to the foot, and the ruled patch above it under
# Sarpedon's beard: solid, with the ruling kept as drawn shading.
I16_LEG = [(579, 324), (604, 323), (615, 329), (621, 332.5), (620, 335), (617, 337), (616, 340), (615, 343), (614, 345),
           (614, 348), (619, 347), (623, 345), (627, 343), (632.5, 341), (633.5, 340), (638, 341), (656, 348), (675, 353), (695, 360), (696, 363),
           (692, 366), (684, 366), (678, 362), (675, 357), (662, 358), (650, 362), (637, 368), (618, 378),
           (604, 387), (598, 390), (596, 370), (589, 355), (577, 348), (573, 338)]
# The blank triangle between the leg's upper patch, the leg below it and the contour over them: background.
I16_TRIANGLE = [(621, 332.5), (624, 332.5), (627, 335), (630, 337), (632.5, 339), (632.5, 341), (627, 343), (623, 345),
                (619, 347), (614, 348), (614, 345), (615, 343), (616, 340), (617, 337), (620, 335)]
# The tip of the far wing's long feathers and their lower edge, which had gone to the field.
I16_FEATHER_TIP = [(630, 228), (650, 231), (670, 233), (683, 231), (686, 234), (683, 237.5), (665, 236), (645, 233.5),
                   (630, 231)]
# The hill and the town of Lycia at the foot of the plate, cut by its lower edge and by the frame.
I16_HILL = [(26, 509), (31, 506), (45, 503), (60, 500), (70, 501), (85, 503), (100, 510), (112, 517), (125, 513), (132, 509),
            (140, 503), (146, 495), (155, 491), (165, 490), (175, 493), (185, 495), (191, 496), (197, 496.5), (203, 498.5),
            (207, 503), (208, 509), (212, 510), (218, 508.5), (224, 510.5), (227, 515), (232, 518), (242, 523), (252, 530), (260, 537), (26, 537)]


# The chariot of Achilles (Iliad 22). The dust is one solid shape, its ruling kept as lines (owner, 2026-12-09):
# from the flying figure's far leg to the chariot, behind Hector's legs and the far wheel, to the ground.
# Its right edge follows the ragged contour where Flaxman's ruling ends.
I22_DUST = [(241, 222), (250, 219), (262, 217), (278, 216), (290, 216), (297, 219), (305, 222), (311, 225),
            (318, 229), (322, 232), (326, 236), (331, 240), (333, 244), (337, 248), (341, 251), (345, 254),
            (350, 256), (356, 257), (361, 260), (366, 263), (371, 265), (377, 268), (382, 271), (385, 274),
            (387, 278), (388, 282), (392, 285), (396, 288), (398, 300), (399, 318), (399, 336), (487, 338),
            (487, 360), (489, 372), (492, 381), (496, 389), (501, 396), (505, 399), (380, 399), (366, 388),
            (352, 365), (330, 360), (300, 362), (250, 365), (200, 369), (170, 370), (130, 373), (100, 374),
            (90, 376), (82, 380), (81, 405), (79, 410), (72, 406), (68, 394), (65, 383), (62, 374), (62, 368),
            (66, 366), (73, 362), (80, 354), (85, 345), (89, 337), (94, 329), (101, 320), (109, 314), (116, 308),
            (122, 302), (125, 298), (135, 291), (150, 283), (162, 274), (172, 265), (179, 259), (200, 245),
            (220, 233)]
# The flying figure's torso, thigh and lifted leg: outlined in dashes. Not the ruled gap left of her hip.
I22_FLYER = [(246.5, 200), (246.5, 208), (244.5, 212.5), (242, 215.5), (238.5, 218), (234, 222), (229, 228), (222, 233), (214, 239), (206, 244),
             (200, 249), (193, 254), (186, 259), (180, 262), (175, 265), (165, 272), (150, 283), (120, 296),
             (99, 304), (60, 282), (34, 268), (15, 270), (9, 268), (9, 263), (22, 252), (31, 252), (40, 253.5),
             (46, 257), (52, 258.5), (58, 259.8), (64, 261.3), (70, 263), (76, 265), (82, 266.5), (86, 268.5),
             (89, 271), (92, 274), (96, 277.5), (99, 280), (101, 281), (114, 270), (130, 257), (145, 244), (146, 222), (160, 212), (190, 200),
             (215, 186), (232, 186), (240, 192), (246, 196)]
# The ruled background between her cloak, her hip and her thigh (owner: "negative space with hatching. cut that").
I22_HIP_GAP = [(100, 236), (106, 229), (111, 223), (115, 219.5), (121, 218.5), (129, 218.5), (140, 223.5),
               (145, 225), (145, 243), (141, 244.5), (135, 249), (127, 255), (120, 261), (115, 266), (110, 270.5),
               (105, 275), (99, 278.5), (95, 277), (85, 270), (85, 240)]
# The top rim of her veil, above her head-line; the bite in her cloak's left edge; the top of her lifted foot.
I22_VEIL_TOP = [(96, 157.5), (100, 153.5), (104, 150.5), (109, 147.5), (114, 145.5), (119, 144), (128, 142), (136, 140),
                (142, 139), (150, 139.5), (160, 139.5), (173, 139.5), (173, 150), (165, 156), (156, 156.5), (130, 156.5), (110, 156.5), (100, 157.5)]
I22_CLOAK_EDGE = [(55, 183), (58, 183), (58, 200), (54.5, 201), (54, 192), (54.5, 186)]
# Under Hector's head, between his hair and face and the ground line.
I22_UNDER_HEAD = [(124, 396), (132, 393), (145, 393.5), (160, 395), (175, 398), (190, 402), (200, 405.5), (215, 406.5),
                  (240, 406.5), (250, 403), (262, 400), (266, 404), (262, 409), (245, 411), (230, 412.5), (200, 411.5),
                  (175, 410), (150, 409.5), (130, 408), (122, 404)]
I22_INSTEP = [(25.5, 255.5), (28.5, 251.5), (31.5, 249.5), (35, 249.5), (37.5, 250.5), (39.5, 252.5), (41.5, 255),
              (43.5, 257.5), (40, 259), (28, 259)]
# The chariot's rail: two nested loops. Inside the outer loop (round the inner one) and inside the inner loop: background.
I22_RAIL_OUT = [(400, 240), (403, 228), (410, 221), (420, 218), (435, 216), (445, 215), (460, 214), (480, 213), (500, 214),
                (512, 217), (518, 225), (520, 235), (517, 245), (510, 252), (500, 256), (470, 254), (445, 253),
                (430, 252), (420, 252.5), (408, 252), (402, 249)]
I22_RAIL_IN = [(441, 244), (441, 236), (443, 230), (447, 225), (453, 221), (460, 219), (466, 218.5), (480, 222), (498, 223),
               (506, 228), (508, 236), (504, 245), (495, 250), (475, 251), (460, 249), (446, 247)]
# The outer loop's rail at its top left, (394-425, 216-227): too narrow on the slant to hold as a body, so it
# showed as its two lines with the field between. Solid for its whole width, out to both engraved lines.
I22_RAIL_BEND = [(409, 215.4), (406, 216.4), (404.4, 217.6), (402.4, 218.6), (401.4, 219.6), (400.4, 220.6), (399.4, 221.6),
                 (397.6, 222.8), (396.6, 224.4), (395.8, 225.6), (396.2, 226.6), (403.8, 226.6), (405.4, 225.4),
                 (407.4, 224.4), (408.4, 223.4), (410.4, 222.4), (412.4, 221.4), (415.4, 220.4), (417.4, 219.4), (421.4, 218.4), (425.4, 217.4), (425.4, 216.4)]
# The rail's lower left corner, and the far side of the car, a faint line from the rail down to the floor.
I22_RAIL_FOOT = [(398, 256.5), (402, 256.5), (408, 257.5), (412, 258), (412, 261.5), (406, 261.5), (403, 260), (400, 258.5)]
I22_CAR_SIDE = [(447, 262.5), (442, 271), (438.5, 277), (435, 281.5), (425, 289.5), (420, 293), (416, 298), (415, 303), (430, 303),
                (437, 288), (443, 272)]
# Between Achilles' near shin and the faint line beside it, under the rail.
I22_BY_SHIN = [(481, 261), (482.5, 264), (482.5, 276), (480, 280), (469, 280.5), (471.5, 275), (475.5, 268.5), (478.5, 263)]
# Background shut in round Achilles: under his reins arm, between his chest and the reins, under his kilt's
# fringe; and between the far horse's neck and the near horse's mane, under the reins.
I22_UNDER_ARM = [(556, 112), (600, 116), (600, 152), (556, 152)]
I22_BY_CHEST = [(538, 140), (560, 140), (560, 180), (538, 180)]
I22_UNDER_KILT = [(512, 195), (548, 195), (548, 213), (512, 213)]
I22_NECK_GAP = [(664, 150), (672, 153), (680, 155), (688, 158), (696, 159.5), (693, 165), (690, 176), (694, 183), (694, 193),
                (696, 199), (690, 202), (684, 202), (681, 192), (679, 181), (674, 171), (668, 161)]
# Below the chariot's floor, inside the near wheel: open between the spokes, except the horses' hooves and,
# in the lower left window, the far wheel's rim with the dust behind it.
I22_WHEELS = [[(554, 353), (570.5, 354.5), (569, 358), (567, 362), (566, 365.5), (568, 369), (570, 372), (569.5, 376),
               (570.5, 380), (573, 384), (576, 382.5), (578, 379), (580, 375), (583, 371), (585.5, 367), (583, 376),
               (577.5, 383), (569, 390), (563.5, 394), (561.5, 394.5), (552, 360)],
              [(546, 385), (552, 398.5), (546, 400), (540, 400.4), (528, 397.8), (519, 393), (515, 390), (513.7, 388.3),
               (530, 370), (535, 364.5), (535.8, 372), (536.5, 380), (540, 384.5)],
              [(533, 349), (516, 348.5), (514.5, 352), (513, 358), (512, 363), (510, 368), (508.5, 373), (507.5, 378),
               (506.3, 381.7), (534.5, 351)]]
I22_BACK_RIM = [(496, 347), (513, 348), (512, 355), (510.5, 360), (509.5, 365), (507, 370), (505, 375), (504, 381), (503, 386),
                (500, 382), (498, 373), (496, 362)]
# Two hooves seen through the near wheel (ruled, kept with their ruling).
I22_HOOF_A = [(538.5, 358), (541, 356.5), (545, 357), (546.5, 362), (547.5, 370), (548.5, 376), (549, 380), (545, 382),
              (541, 381.5), (539, 379), (538.5, 374), (538.5, 367), (538, 362)]
I22_HOOF_B = [(572.5, 354.5), (571, 358), (569.5, 362), (568.5, 365), (570, 368), (572, 371), (571.5, 375), (572, 379),
              (573.5, 381), (575.5, 380), (577, 377), (578, 373), (580.5, 370), (582.5, 366), (583.5, 360), (584.5, 355)]
# Background slivers: under the chariot's floor beside the right spoke; between the wheel's rim and a hoof.
I22_SPOKE_GAP = [(552, 337.8), (575, 337.8), (574.5, 345), (570, 344.5), (560, 343.5), (552, 342.5)]
I22_RIM_GAP = [(588.5, 384), (589.5, 384), (589.5, 394), (583.8, 394), (586, 389)]
# Under the near horse's tail, between the near wheel's rim and the far horse's ruled hind leg, (596-607, 318-356).
I22_TAIL_GAP = [(603.8, 318.2), (607, 317.8), (606.6, 322), (605.5, 326), (604.6, 330), (604.5, 334), (602.6, 338),
                (601.6, 341), (600.6, 344), (599.6, 347), (598.6, 350), (597.6, 353), (596.8, 355.5), (596.6, 355.5),
                (596.6, 333), (596.4, 328.6), (598.4, 325.6), (600.4, 323.4), (601.6, 321.4), (603.4, 319.4)]
# Between the far horse's ruled hind leg and the near horse's hind leg.
I22_LEG_GAP = [(609, 330), (613, 318), (622, 308), (632, 298), (640, 290), (660, 290), (662, 300), (650, 314), (638, 320),
               (632, 330), (628, 345), (626, 360), (624, 375), (623, 386), (615, 388), (610, 382), (609, 365)]

# Aphrodite presents Helen to Paris (Iliad 3).
# The ruled floor under the chair, between the chair's leg, Aphrodite's veil, her heel and the top of her cloud.
I03_CHAIR_FLOOR = [(92, 469), (100, 469), (104, 475.5), (110, 475), (115, 474), (118.5, 473.5), (119.5, 482.5),
                   (121, 485), (125, 486), (130, 487), (134, 488.5), (138, 490), (142, 492), (146, 493.5), (150, 496.5),
                   (152, 499), (147, 500.5), (146, 504), (145, 505), (140, 506), (140, 507), (139, 508), (135, 509), (133, 510),
                   (132, 511), (130, 512), (118, 513), (115, 514), (111, 515), (102, 516), (99, 517), (97, 518), (95, 519),
                   (93, 520), (91, 521), (90, 522), (88, 523), (86, 524), (85, 525), (83, 526), (81, 527), (79, 528), (78, 529),
                   (76, 530), (75, 531), (74, 532), (64, 532), (66, 531), (67, 530), (74, 518), (80, 505), (85, 492), (88, 480)]
# The cloud Aphrodite stands on: top contour (where the floor's ruling ends, its lobes drawn faint), her sole,
# Helen's hem, its scalloped underside. Its left lobe runs in front of the chair's leg, up to the faint line
# that parts them.
I03_CLOUD = [(45, 551), (45, 548), (46, 547), (46, 544), (47, 543), (47, 542), (48, 541), (49, 540), (50, 539), (51, 538),
             (53, 537), (54, 536), (55, 535), (57, 534), (60, 533), (73, 533), (75, 531), (76, 530), (78, 529), (79, 528),
             (81, 527), (83, 526), (85, 525), (86, 524), (88, 523), (90, 522), (91, 521), (93, 520), (95, 519), (97, 518),
             (99, 517), (102, 516), (111, 515), (115, 514), (118, 513), (130, 512), (132, 511), (133, 510), (135, 509),
             (139, 508), (140, 507), (140, 506), (145, 505), (146, 504), (150, 501), (165, 500),
             (180, 503), (196, 508), (212, 512), (226, 515), (237, 518), (237.5, 537), (240, 540), (246, 541.5),
             (248, 545), (248.5, 549.5), (218, 549.5), (213, 551), (203, 557), (188, 559), (173, 559), (167, 557),
             (163, 554), (158, 555), (153, 558), (143, 564), (130, 570), (113, 573), (95, 573), (78, 569), (63, 563),
             (52, 558)]
# Where the cloud's left lobe overlaps the chair's leg, (36-65, 529-552): leg and cloud are one solid shape, the
# faint line that parted them rubbed out, down to where the leg's inner contour and the cloud's underside meet.
I03_JOIN = [(52.5, 529.5), (63, 529.5), (65, 531.5), (62, 533), (56, 536), (51, 540), (48, 545), (47, 549), (45.4, 551.8),
            (43.6, 552.2), (40, 551.5), (35.5, 550.5), (37.5, 548), (39.5, 546), (41.5, 544), (43.5, 542), (45.5, 540),
            (47, 538), (48.5, 536), (49.5, 534), (51, 532)]
I03_JOIN_LINE = [(57.5, 532.2), (60.5, 531.4), (61, 533.6), (57, 535), (54, 537), (52, 538.2), (47.5, 541.5), (46.5, 543),
                 (45.6, 545), (45.6, 551.4), (42.4, 551.4), (42.4, 546), (43.5, 543), (45, 541), (50, 536.5), (53, 535)]
I03_JOIN_SHUT = [(60, 532), (53, 536), (46, 541), (44, 546), (43.5, 552)]   # the rubbed-out line, still a wall for the flood
# Between Aphrodite's front leg and the edge of Helen's skirt: blank wall, from the lowest fold of the hanging
# drape down to the ruled floor (I03_UNDER_HEM).
I03_GAP = [(218.5, 352), (231.5, 341), (232.5, 345), (231.5, 360), (230.5, 380), (229, 400), (227.5, 415), (226.5, 430),
           (226, 445), (226, 459), (222.5, 458), (223, 450), (223, 440), (222, 431), (219, 422), (215.5, 414),
           (212.5, 405), (210, 395), (208.5, 387), (211, 380), (214.5, 373), (218.5, 364)]
# The floor under Aphrodite's hanging drapery, between her leg and Helen's skirt.
I03_UNDER_HEM = [(208.5, 466), (210, 462), (213.5, 459.5), (218, 458.5), (223, 459), (227.5, 461.5), (231, 463),
                 (235.5, 463), (235.5, 504.5), (226, 504.5), (221.5, 500.5), (216.5, 496.5), (211.5, 492),
                 (208, 486.5), (207, 478)]
# The ruled floor under the couch, round Helen's train, to the couch's back leg.
I03_UNDER_COUCH = [(364, 462), (400, 462), (440, 464), (480, 465), (520, 466), (540, 468), (560, 470), (580, 471),
                   (600, 473), (620, 474), (660, 476), (680, 475), (700, 473), (715, 469), (730, 468), (740, 461),
                   (778, 462), (779, 545), (788, 560), (793, 575), (800, 585), (806, 593), (452, 593), (452, 575),
                   (449, 565), (449, 550), (443, 544), (425, 542), (400, 538), (380, 535), (366, 532)]
# Ruled strokes across the chair's leg, and the ends that stick out left of it.
I03_LEG_RULING = [(71, 480), (70, 492), (64, 508), (57, 522), (51, 531), (61, 531), (70, 518), (75, 507), (80, 495),
                  (82, 482)]
# The ruling ends that stick out left of the chair's leg, up to its outer contour.
I03_LEG_STUBS = [(0, 500), (60, 500), (60, 505), (57.5, 510), (55, 516), (53, 521), (50, 526), (48, 531), (45.5, 534),
                 (43.5, 537), (40.5, 540), (36, 544), (0, 544)]
# The chair's front leg, between its two contours (the flood gets in once the floor is open).
I03_LEG = [(61, 452), (67, 466), (69.5, 480), (67.5, 492), (62.5, 508), (55.5, 522), (48.5, 532), (42, 540), (44, 543),
           (45, 541), (48, 538), (52, 535), (56, 533), (60, 531), (64.5, 529), (71.5, 517), (77.5, 504), (82.5, 491), (85.5, 480), (86.5, 465), (80, 452)]
# The dark floor shadow under the feet, and the ruling right of the couch's front leg.
I03_SHADOW = [[(50, 555), (63, 561), (78, 567), (95, 571), (113, 571), (130, 568), (143, 562), (153, 556), (158, 553),
               (163, 552), (167, 555), (173, 557), (188, 557), (203, 555), (213, 551), (247, 551), (249, 553.5),
               (251, 557), (253.5, 563), (256.5, 568), (260.5, 573), (265, 577), (271, 579), (271, 593), (50, 593)],
              [(855, 538), (900, 538), (900, 593), (830, 593), (834, 584), (837, 578), (839, 575), (841, 572), (846, 569),
               (848.5, 564), (851, 560), (854, 557), (854, 553), (851, 549), (852, 544), (853, 541)]]
# The tip of the drapery hanging beside Helen's skirt, its left contour lost in the shadow.
I03_DRAPE_TIP = [(250, 551), (252.5, 556), (255, 562), (258, 567.5), (262, 572.5), (267, 576.5), (280, 577),
                 (280, 548), (252, 546)]
# Ruling stubs left at Helen's hem and off the tip of her train; a speck of the cloud's underside contour just
# right of where it parts from the chair's leg.
I03_STUBS = [(252, 574, 276, 584), (43, 555, 51, 560),
             [(447, 546), (458, 546), (458, 577), (445, 577), (444, 568), (445, 558), (447, 552)]]


# Ajax defends the ships from fire (Iliad 15).
# The ship: the deck under Ajax, and the stern's hull below its post. The hull runs down to the fallen man's
# back and knee. Below the deck, the ship's side is solid out to the plate's left edge (I15_SHIP).
I15_DECK = [(0, 256), (318, 256), (318, 298), (20, 298), (20, 304), (0, 304)]
# Dirt on the paper in and under the plank's left end.
I15_DECK_DIRT = [(0, 299, 14, 303), (0, 306, 16, 308)]
# The cloak's tip above its top stroke: too thin to hold body, it showed as loose specks.
I15_CLOAK_TIP = (482, 248, 495, 255)
I15_HULL = [(314, 207), (330, 203), (345, 199), (418, 199), (428, 250), (436, 298), (436, 312), (432, 326), (420, 324),
            (410, 320), (400, 316), (390, 312), (380, 315), (373, 322), (362, 336), (347, 352), (332, 366), (324, 374), (316, 383)]
# Ruled sky: above the two helmets at the right; left of the third torch-bearer's face; between the last
# crest and the torch; right of the last torch arm; left of the star shield. The last four, under the horse
# shield either side of the falling man's sword, are a shaded body, not sky (owner, 2026-12-09): filled, ruling kept.
I15_SKY = [[(711, 99), (783, 99), (784, 104), (779, 112), (775, 119), (768, 121), (758, 118), (748, 116), (727, 116),
            (721, 110), (716, 104)],
           [(706, 126), (709, 130), (712, 135), (715, 138), (718, 141), (719, 145), (718, 149), (716, 152), (714, 155),
            (715, 158), (716, 161), (712, 162), (706, 163), (706, 150), (706, 135)],
           [(826, 101), (861, 101), (852, 113), (845, 121), (836, 124), (830, 122), (828, 112)],
           [(882, 100), (900, 100), (900, 186), (884, 179), (860, 172), (844, 166), (842, 162), (848, 152), (855, 142),
            (860, 132), (861, 125), (870, 113)],
           [(442, 217), (475, 217), (478, 228), (484, 238), (490, 245), (484, 248.5), (476, 253.5), (466, 260.5),
            (457, 269.5), (451.5, 277.5), (451, 288), (444, 282), (441, 276)],
           [(603, 209), (610, 211), (620, 214), (628, 216), (627, 221), (625, 228), (623, 233), (620, 237), (617, 240),
            (610, 241), (604, 244), (598, 247), (590, 244), (586, 241), (590, 236), (595, 230), (599, 224), (601, 217)],
           [(624, 240), (630, 243), (636, 247), (640, 252), (642, 258), (640, 263), (634, 262), (628, 258), (624, 252),
            (620, 246)],
           [(633, 217), (661, 217), (661, 272), (652, 280), (646, 280), (645, 266), (644, 258), (642, 250), (638, 244),
            (633, 239), (629, 235), (630, 228), (632, 221)],
           [(634, 262), (639, 263), (639, 276), (632, 279), (630, 272), (632, 266)]]
# Ruled ground shut in by the fallen: under the falling man's raised arm (a shaded body, filled with its ruling
# kept, like the last four I15_SKY outlines); between the legs of the man lying at the left; by the crouching man's head.
I15_GAPS = [[(564, 264), (588, 264), (598, 268), (608, 271), (618, 275), (628, 280), (633, 284), (630, 291), (627, 294),
             (625, 298), (622, 302), (619, 306), (616, 310), (614, 314), (611, 318), (609, 321), (604, 321), (600, 308),
             (597, 298), (594, 290), (586, 284), (576, 281), (566, 281)],
            [(400, 391), (434, 391), (433, 400), (429, 412), (424, 425), (421, 433), (418, 433), (412, 423), (405, 409),
             (399, 396)],
            # between the legs of the man with the sword, above the man in mail: the bare patch left of his ruled
            # far leg
            [(614, 347), (624, 344), (623, 350), (628, 361), (635, 370), (638, 380), (640, 389), (647, 396), (649, 400),
             (630, 404), (610, 409), (593, 413), (589, 412), (595, 404), (601, 397), (604, 388), (608, 370)],
            # either side of the crouching man's head, and right of it at the plate's edge
            [(808, 418), (810, 418), (812, 424), (815, 430), (818, 435), (805, 436), (803, 430), (805, 423)],
            [(848, 418), (849, 418), (851, 424), (853, 430), (855, 433), (843, 433), (847, 427), (849, 421)],
            [(893, 424), (900, 424), (900, 439), (893, 439)]]
# The two ruled strips right of the striding warrior's leg, from his hem down to the man in mail: solid, their
# ruling kept as drawn. The bare slit between them is background (owner, 2026-12-09), I15_SLIT.
I15_FAR_SHADE = [[(628, 344), (642, 338.5), (642, 341), (642.5, 345), (645.5, 350), (647.5, 355), (649.5, 360),
                  (650.5, 365), (652.5, 370), (655.5, 375), (660.5, 380), (664.5, 385), (669, 388), (672, 390.5),
                  (678, 392), (665, 397), (655, 398), (645, 392), (642, 384), (638, 370), (630, 358), (626, 350)],
                 [(644, 338.5), (660, 343), (672, 348), (678, 355), (684, 364), (685, 378), (683, 388), (678, 391.5),
                  (674, 391.5), (673.5, 388), (672.5, 385), (669.5, 380), (668.5, 375), (667.5, 370), (664.5, 365),
                  (660.5, 360), (656.5, 355), (651.5, 350), (646.5, 345), (644, 341)]]
# Ajax's back leg, from his kilt down to his foot on the deck, behind the hanging sword: the flood took it.
I15_BACK_LEG = [(149, 152), (154, 152), (160, 157), (167, 160), (170, 165), (174, 170), (176, 174), (160, 191),
                (140, 205), (123, 220), (114, 231), (108, 241), (104, 251), (83, 251), (86, 244), (88, 238), (91, 230),
                (95, 222), (100, 214), (107, 206), (113, 202), (118, 198), (124, 190), (129, 182), (134, 174),
                (138, 166), (143, 158)]
# The gap between the left Trojan's leg and Ajax's back leg, under the Trojan's arm, down to the deck.
I15_LEG_GAP = [(69, 203), (90, 196), (104, 196), (108, 204), (100, 214), (93, 226), (86, 240), (82, 252), (77, 252),
               (74, 236), (70, 220)]
# Ruled ground round the kneeling man's foot: between the drapery's folds left of it, its strokes come off; under
# it, between the drapery's last fold and the foot, it is opened down to the ground line.
I15_FLOOR_L = [(470, 405), (548, 405), (548, 428), (513, 428), (470, 446)]
I15_UNDER_FOOT = [(513, 431.5), (530, 444), (533, 445.5), (474, 445.5), (490, 440.2), (505, 433.3)]
# Ruled ground under the man in mail's hand: under his palm, and under his sleeve right of his fingers.
I15_UNDER_HAND = [[(579, 434.5), (587, 435.5), (587.5, 443), (579, 443)],
                  [(606, 434.5), (630, 434.5), (630, 446), (606, 446)]]
I15_UNDER_FINGERS = (578, 444, 606, 448)   # the ruling under his fingertips
# The last strokes of ruling under the third torch-bearer's chin, inside the shield's rim.
I15_UNDER_CHIN = [(705, 162), (713, 162), (713, 165), (711, 167.5), (705, 167.5)]
# The bare slit between those two strips: open, from the first strip's edge to the second strip's line.
I15_SLIT = [(642.5, 341), (643.5, 341), (646, 345), (651, 350), (656, 355), (660, 360), (664, 365), (667, 370),
            (668, 375), (669, 380), (672, 385), (673, 388), (672.5, 389.5), (669.5, 388), (665, 385), (661, 380),
            (656, 375), (653, 370), (651, 365), (650, 360), (648, 355), (646, 350), (643, 345)]
# Bare paper right of the second strip, under the hem, down to the man in mail's back (bound for its hole).
I15_MAIL_GAP = [(668, 337), (690, 335), (702, 333), (707, 349), (689, 390), (684, 390), (683, 364), (673, 348)]
# The small triangle of paper between the lines on his back, right of that: open (too small for a hole).
I15_MAIL_TRI = [(725, 400), (727, 400), (728, 402), (729, 403), (729.5, 405), (730, 406), (717, 406), (719, 405),
                (720, 404), (721.5, 403), (722, 402), (724, 401)]
# The ship's side below the deck: solid from the plate's left edge to the stern's line, which runs on below the
# lying man's knee (412, 360) to his back (397, 398); the ruled ground right of that line stays open.
I15_SHIP = [(0, 300), (398, 300), (415, 352), (414.5, 357.5), (397.5, 397.5), (404, 410), (411, 424), (417.5, 434.5),
            (420, 454), (0, 454)]
# Dirt on the paper of that ship's side, down to the lying men's outlines.
I15_SHIP_DIRT = [(0, 307), (330, 307), (330, 355), (312, 382), (285, 395), (265, 396), (240, 394), (228, 401),
                 (224, 417), (218, 426), (205, 428.5), (185, 433), (166, 439), (155, 446), (150, 454), (0, 454)]
# The top corner of the shaded leg behind the falling man, up to the stern's line.
I15_CORNER = [(485.5, 254.5), (488.5, 250.5), (491.5, 247.5), (494.5, 245.5), (497.5, 248.5), (500, 252), (496, 254.5)]
# Inside Ajax's spear just below his fist: open, or the pocket there fills and takes the cord beside it (the
# spear itself is solid over it, I15_THIN).
I15_FIST_GAP = [(150, 29), (153.5, 29), (160, 36.5), (157, 36.5)]
# Shafts where they cross the field: solid for their whole width, each from body to body. Ajax's spear above his
# fist at the plate's top; from his fist to his body; from his body to the stern's curve; and from the hull's
# right line to its point. The Trojan's spear from his helmet to Ajax's leg. The butts of the first two torches.
I15_THIN = [[(113, 0), (123.5, 0), (127.5, 5), (126.5, 8.5), (124.8, 10.5)],
            [(149.3, 24), (207.5, 75.5), (205, 82), (147, 30)],
            [(292.7, 151.5), (328.5, 183), (325.6, 187.5), (292.1, 158)],
            [(436.5, 277.5), (454.4, 294), (455.3, 296.5), (459, 300.5), (464.5, 305.5), (470.5, 310.5),
             (476.5, 315.5), (480, 319.5), (481, 323), (478, 323.5), (476, 322.5), (474, 321.5), (472, 320.5),
             (469, 318.5), (463, 315.5), (458, 312.5), (455, 310.5), (451, 308.5), (447.5, 306.5), (443, 304.5),
             (442, 303), (441.5, 301), (442, 299.5), (451.5, 299.5), (452.4, 299), (437, 286)],
            [(119.5, 82.75), (183, 114.5), (180, 117), (111.5, 84.1)],
            [(428, 66.5), (424.5, 69.5), (420.5, 72.5), (417, 75.5), (414, 78.5), (412.5, 81), (413, 83), (415, 84.5),
             (417, 84), (419, 82.5), (420.5, 81), (424.5, 78), (428.5, 75), (432, 72), (433, 71)],
            [(555.5, 69.5), (553.5, 72.5), (552, 74.5), (549.5, 76), (547, 77.5), (545, 79), (545.3, 81.5),
             (546.5, 83.5), (548.5, 83.5), (551, 81.5), (554, 80.5), (556, 79.5), (556.5, 72)]]
# Ruled ground showing through above the kneeling man's drapery: its strokes come off, the folds stay.
I15_GROUND = [(466, 394), (500, 394), (512, 398), (512, 404), (500, 410), (490, 418), (466, 418)]
# The cloak flying from the last warrior's shoulder: its far edge runs off the plate.
I15_DRAPE = [(838, 175), (858, 178), (878, 186), (898, 197), (898, 214), (895, 232), (892, 250), (885, 262), (872, 270),
             (866, 276), (862, 270), (857, 248), (851, 228), (843, 212), (838, 195)]
# The forearm and hand of the man crouched at the right, along the plate's bottom edge.
I15_FOREARM = [(742, 448), (756, 444), (770, 441), (782, 439), (800, 436), (815, 436), (830, 434), (845, 431), (855, 432),
               (866, 437), (878, 440), (884, 446), (886, 454), (742, 454)]
# The left Trojan's arm, stretched along the top of the plate from its left edge to the helmeted head.
I15_ARM = [(0, 46), (4, 44), (8, 42), (12, 40.5), (20, 40), (28, 40.5), (32, 41), (36, 42), (40, 43), (44, 44), (48, 45),
           (52, 45.5), (56, 46), (60, 47), (64, 48), (68, 51), (72, 53), (76, 56), (78, 58), (80, 60), (79.5, 72), (71, 72),
           (68, 69), (64, 65), (60, 61.5), (50, 61), (40, 61.5), (32, 62), (26, 63), (20, 64), (14, 64), (10, 62),
           (8, 66), (4, 64.5), (0, 60)]
# A leg behind the falling man, ruled for shadow: solid, its ruling kept, with the bare wedge between it and the
# man's back left out (I15_WEDGE); and the ruled strip beside it under his arm.
I15_CLOAK = [[(482, 257), (500, 256), (520, 258), (535, 261), (530, 269), (523, 278), (517, 279.5), (512, 281), (506, 283),
              (500, 284.5), (494, 286), (484, 286.5), (482, 288), (486, 291.5), (490, 295), (494, 299), (496, 302),
              (491, 309), (486, 316), (484, 318), (480, 316), (471, 307), (461, 295), (455.5, 285), (455.5, 280),
              (459, 276), (462.5, 272), (466, 268), (469.5, 264), (474, 260), (478, 257)],
             [(538, 262), (546, 260), (536, 282), (526, 291), (521, 289)]]

# The wedge of bare paper between the shaded leg's two parts and the falling man's back: open.
I15_WEDGE = [(483, 289), (490, 287), (496, 286.5), (503, 285), (509, 283), (513, 281.5), (516.5, 280), (517, 282),
             (513, 286), (511.5, 290), (510, 293), (506, 296), (502.5, 299), (499, 301), (496, 299.5), (493, 296.5),
             (490, 293.5), (487, 291.5)]
# Two shaded legs below the kneeling man's body, between his drapery and his arm, joined at the foot: solid, ruled.
I15_HIND_LEGS = [(509, 355), (516.5, 357), (516.5, 380), (518, 383.5), (523, 384), (529, 382.5), (530.5, 378),
                 (530.5, 360), (532, 357), (545, 355), (548, 357), (547, 370), (546.5, 388), (530, 389.5), (512, 390),
                 (498, 390), (500, 383), (503, 375), (506, 365)]
# The bare gap between those two legs, and the ruled ground below them down to the kneeling man's foot.
I15_BETWEEN = [[(520, 360), (527.5, 360), (528, 370), (528, 377.5), (525.5, 380), (521, 380.5), (519.5, 377), (519.5, 366)],
               [(497, 392.5), (512, 392), (530, 391.5), (547, 391), (551, 391), (557, 395), (563, 403), (564, 414),
                (560, 425), (557, 437), (549, 440), (540, 437), (530, 430), (525, 420), (523, 408), (514, 401),
                (500, 406), (495, 403)]]
# The lying man's outstretched arm and body below his long contour, running off the plate's bottom edge.
I15_LOW_ARM = [(155, 454), (160, 451.5), (165, 449.5), (167, 445), (170, 442), (175, 440), (180, 439), (200, 437), (240, 437),
               (260, 438), (280, 440), (300, 442), (320, 441), (340, 439), (380, 436), (400, 435.5), (419, 435.5),
               (421, 454)]
# The bare piece of the crouching man's limb left of the ruled ground by his head: the flood took it.
I15_CROUCH_LIMB = [(782.5, 421), (785, 421.5), (788, 423.5), (790, 425.5), (794, 427), (796, 429.5), (801, 430), (801.5, 437),
                   (796, 438.5), (789, 439.5), (782.5, 439.5)]
# Paper above the horse shield's rim, left of the raised torch's handle.
I15_RIM_GAP = [(666, 88.5), (672, 90.5), (678, 93.5), (683, 96), (686, 95), (686.5, 88), (686, 83), (676, 83), (668, 84)]
# Ajax's spear where it crosses the gaps (below his fist, and between the stern post and his body), and the cord
# from the Trojan's hand up to Ajax's arm: the gaps' floods took them.
I15_SPEAR = [[(140, 25), (156, 25), (219, 84), (205, 84)], [(273.5, 143), (286.5, 143), (339, 192), (326, 192)],
             [(116, 44), (186, 18), (192, 23), (121, 54)],
             # the Trojan's spear, from his hands to Ajax's body
             [(104, 73.5), (185, 114), (185, 122.5), (104, 82)]]
# The top stroke of the ruled ground under that knee, left standing across the opened gap.
I15_KNEE_STROKE = [(406, 386.5), (433, 386.5), (433, 390.5), (406, 390.5)]
# Background shut in: under the knee of the man lying across the hull, right of the stern's line; between that man's
# back and the spear; between the kneeling man's arm and the striding leg; round the raised arm by the horse shield;
# between the round shield and the striding warrior; under the last crest; under the second helmeted chin; in the
# left group, between Ajax's arm and the cord, between the Trojan's spear and his arm, under that arm, beside the
# sword hilt, beside the baldric; under Ajax's hand on the spear.
I15_HOLES = [((420, 378), [(399, 392), (414, 357), (421, 361), (448, 391), (438, 392)]),
             ((455, 325), None), ((585, 350), None), ((737, 275), None), ((809, 158), None), ((764, 162), None),
             ((165, 28), None), ((185, 55), None), ((138, 38), None), ((132, 99), None), ((125, 140), None),
             ((97, 145), None), ((74, 156), None), ((258, 139), None), ((693, 360), I15_MAIL_GAP)]

# Achilles and the river Scamander (Iliad 21).
# Between Achilles' raised sword arm, the blade, his face and his shoulder (a rim of body kept round the black plume,
# following the plume's own edge).
# The black shadow under the crest's lower edge: rubbed out to its outline, so the crest stays whole against
# the field instead of dissolving into it.
I21_CREST_SHADE = [(440, 63), (446, 64), (452, 68), (456, 71), (462, 73.5), (466, 75.5), (469.5, 78.5), (470.5, 81.5), (469, 83.3), (464, 83.3), (460, 82.6),
                   (452, 81.3), (442, 80.8), (439.5, 78), (439.5, 70)]
I21_SWORD_ARM = [(402, 52), (436, 51), (436, 60), (435, 66), (434.5, 74), (434.5, 80), (435.5, 83.5), (438, 85.5), (442, 86.3),
                 (452, 86.3), (460, 87.3), (466, 89), (470, 93), (472, 97), (462, 104), (456, 140), (440, 146), (402, 135)]
# Between Achilles' legs, down to the back of the man crouching under them and the thigh of the man on his back.
I21_LEGS = [(452, 346), (482, 345), (509, 365), (529, 378.5), (546, 393), (539.5, 417), (536.5, 437), (533.5, 460),
            (534, 488), (520, 486), (512, 477), (506, 469), (502, 461), (492.5, 447), (483, 437.5), (458, 428),
            (437, 425), (400, 429), (417, 392)]
# Right of his right leg: under the shield, round the reaching arm, down to the arm of the man on his back.
I21_RIGHT_LEG = [(506, 212), (550, 212), (560, 235), (640, 262), (646, 273), (652, 286), (670, 288), (671, 309),
                 (660, 311), (653, 318), (655, 345), (658, 362), (661, 390), (666, 415), (673, 436), (662, 460),
                 (657, 474), (653, 477), (638, 484), (623, 488), (608, 496), (600, 489), (592, 483), (580, 475.5),
                 (568, 473), (555, 478), (564, 420), (574, 390), (560, 360), (540, 330), (506, 300)]
# The ruled sky right of the raised foot, and under the second man's outstretched arm: ruling off, contours kept.
I21_SKY = [(728, 193), (900, 193), (900, 262), (760, 262), (758, 299), (742, 299), (722, 283), (733, 258), (745, 240),
           (737, 214)]
I21_SKY_OPEN = [(741, 193), (900, 193), (900, 262), (766, 262), (762, 286), (766, 301), (744, 301), (742, 293), (742, 288),
                (729, 284.5), (730, 276), (735, 267), (738, 260), (746, 254.5), (756.5, 248), (756.5, 238), (749.5, 232),
                (747, 224), (745, 214), (741.5, 204)]
I21_UNDER_ARM = [(834, 364), (860, 347), (876, 345), (884, 340), (900, 340), (900, 385), (826, 385)]
# The cloud in that sky carries nobody: it goes, outline and all, with the ruled strip under it.
I21_CLOUD = [(766, 286), (775, 268), (800, 261), (818, 249), (850, 250), (880, 255), (900, 260), (900, 341), (884, 339),
             (882.5, 333), (882.5, 324), (877, 321.5), (875, 317), (869, 313.5), (862, 311.5), (855, 313.5), (851, 320.5),
             (830, 326.5), (806, 333), (801, 333), (786.5, 325.5), (773.5, 317), (767.7, 307.5), (765, 302), (758, 300.5),
             (758, 288)]
# The ruled sliver between the shield's outer rim and the raised shin: ruling off, then opened.
I21_RIM_RULING = [(727, 212), (726.5, 238), (719, 250), (711, 261), (706, 265), (682, 262), (681, 258), (724, 214)]
I21_RIM_GAP = [(725, 218), (724.5, 237), (717, 249), (710.5, 259), (705, 262.5), (684, 260.5), (688, 255), (699, 243),
               (712, 229.5), (722, 219)]
# The shaded shapes either side of Achilles' left shin (the prone man's leg and buttock in shadow, and the dark
# band beside them): solid, their ruling kept as drawn lines. Each is filled by hand along its contour.
I21_DRAPE = [(321, 432), (324, 430), (327, 428), (330, 427), (333, 425.7), (336, 424.6), (339, 423.8), (342, 423.5),
             (345, 423), (348, 423), (352, 423.5), (350, 432), (345, 442), (342, 452),
             (339, 462), (336, 472), (333, 481), (335, 490), (339, 495), (334, 499), (325, 499), (315, 492), (305, 486),
             (298, 481), (295, 476), (295, 463), (307, 462), (310, 452), (313, 443), (318, 435)]
I21_BAND = [(295.5, 432), (297, 432), (300, 440), (303.5, 450), (305, 457), (310.5, 465), (319.5, 475), (327.5, 483),
            (334, 489), (331, 494), (319, 494.5), (309, 486.5), (300, 480), (295.5, 474)]
I21_SHADE_B = [(377.5, 466), (381, 465), (386, 470), (390, 477), (395, 483), (405, 485), (414, 487), (415, 492), (416, 499),
               (418.5, 506), (400, 510.5), (372, 510.5), (360, 507.5), (352, 503), (350, 497), (353.5, 493.5), (357.5, 487),
               (363, 481), (366.5, 475), (371, 468)]
# The narrow foot of the blank wedge between the band and the shaded leg, where their contours meet.
I21_WEDGE_FOOT = [(306.5, 446), (309.5, 446), (309, 455), (308, 461), (307.5, 461), (307, 455)]
# Achilles' sword: the blade is filled as far towards the point as a body will hold (I21_BLADE); from there to
# its engraved point it is one solid taper, both edge lines included (I21_BLADE_POINT, a 'thin' outline). Its
# edges widen onto the outer sides of the edge lines over x 503-515, so the two parts join without a step.
I21_BLADE = [(500, 24.2), (505, 23.6), (510, 23.1), (514, 23.4), (517, 24.4), (520, 25.4), (516, 27.5), (510, 29.5),
             (505, 31.3), (500, 33.2)]
I21_BLADE_POINT = [(503, 25), (507, 24), (511, 23), (514, 22), (519, 21.5), (524, 21), (528, 20.5), (530.5, 21), (531, 22.5),
                   (530, 23), (528, 23.5), (526, 24.5), (524, 25.5), (522, 26.5), (520, 27.5), (518, 28.5), (515, 29.5),
                   (510, 30.5), (505, 31.2), (503, 31.5)]
# The sea, solid, its wave lines cut into it. Left: the stream under the river god's hand from the crests of its
# curls down, the water between it and the big wave, and the big wave inside its outer curve, down to the plate's
# foot and along under the drowning man's arm to the crouching man, and out to the plate's left edge (owner,
# 2026-12-09): the wave's outer curve is a cut line in it.
I21_SEA_L = [(0, 299.5), (5, 295.5), (10, 294.5), (15, 297), (19, 297.3), (22.5, 295), (23, 290), (21.5, 286.5),
             (21.5, 280), (22.5, 277.5), (25, 279), (26.5, 282.5), (29, 282), (32, 285), (34, 289.5), (37, 289.3), (41, 291),
             (44, 295), (46, 299), (47.5, 297), (49.5, 290), (48.5, 287.5), (52, 285), (56, 285.5), (68, 287), (79, 291), (100, 298.5), (120, 305), (140, 311.5), (160, 317.5),
             (172, 322), (205, 335), (240, 370), (265, 400), (280, 430), (282, 470), (290, 500), (330, 512), (350, 516),
             (365, 513), (410, 515), (422, 520), (430, 510), (440, 530), (450, 559), (0, 559)]
# Right: from the upper row of scallops and the spray at their end down to the plate's foot, round the hip of the
# man on his back.
I21_SEA_R = [(722, 440), (732, 435.5), (736, 433), (740, 429), (744, 426), (748, 423), (752, 424), (756, 425), (760, 426),
             (764, 426.5), (768, 425.5), (772, 424.5), (776, 421.5), (780, 422), (784, 424.5), (788, 425.5), (792, 426.5),
             (796, 426.5), (800, 425.5), (804, 424.5), (808, 423.5), (812, 420.5), (816, 421.5), (820, 421.5), (824, 419.5),
             (828, 420.5), (832, 421.5), (836, 422.5), (839, 416), (842, 416), (848, 413), (852, 411.8), (856, 411.3),
             (860, 412.8), (866, 414), (870, 413.2), (873, 413.5), (876, 418), (879.5, 426), (881.8, 435), (882.5, 444),
             (881.5, 452), (879.5, 456), (877, 462), (875.5, 468), (872.5, 474), (875, 477.5), (879.5, 480), (885.5, 486),
             (891, 492), (892.5, 498), (893.5, 504), (900, 509), (900, 559), (650, 559), (680, 520), (700, 480), (712, 455)]
# Specks of dirt in the scan that now lie on the solid sea.
I21_SEA_SPECKS = [(34, 312, 39, 317), (68, 448, 73, 453), (134, 476, 140, 479), (136, 441, 140, 444), (814, 507, 819, 512),
                  (816, 463, 820, 467), (833, 554, 838, 558), (850, 529, 856, 534),
                  (0, 558, 30, 559)]   # the scan's faint edge along the plate's foot, bottom left

# Iliad 19: the bier's right end, solid under the seated mourner, its ruling kept; to the rail's level (y 405)
I19_BIER = [(586, 333), (600, 324), (690, 324), (694, 331), (740, 338), (757, 345), (745, 353), (733, 358),
            (720, 362), (711, 369), (707, 380), (707, 395), (708, 405), (646, 405), (642, 402), (637, 399),
            (630, 395), (624, 392), (617, 389), (613, 386), (609, 383), (603.5, 380), (602, 374), (600, 368),
            (598, 362), (595, 356), (593, 350), (590, 344), (587, 338)]
# The shaded sheet hanging from the bier, below the rail's level, down to its hem: the heavy stroke at y 436-437
# left of Achilles' back leg and at y 429-431 right of it. Solid, its ruling kept. The outline carries on round
# that leg (traced row by row along the outer edge of its two contour lines) down to its foot at the plate's
# foot, so the leg stays solid too.
I19_SHEET = [(544, 405), (707.5, 405), (707.5, 417), (710, 422), (716.5, 427), (718, 431.5),
             (667.5, 431.5), (667.5, 432), (669.5, 434), (670.5, 436), (671.5, 438), (672.5, 440),
             (673.5, 442), (675.5, 444), (676.5, 446), (676.5, 448), (678.5, 450), (679.5, 452),
             (679.5, 454), (681.5, 456), (682.5, 458), (684.5, 460), (687.5, 462), (685.5, 464),
             (687.5, 466), (688.5, 468), (690.5, 470), (694.5, 472), (696.5, 474), (697.5, 476),
             (698.5, 478), (700.5, 480), (703.5, 482), (706.5, 484), (707.5, 486), (707, 497),
             (706, 506), (689.5, 506), (688.5, 504), (686.5, 502), (683.5, 500), (682.5, 498),
             (681.5, 496), (682.5, 494), (681.5, 492), (681.5, 490), (678.5, 488), (679.5, 486),
             (678.5, 484), (676.5, 482), (676.5, 480), (674.5, 478), (675.5, 476), (674.5, 474),
             (669.5, 472), (667.5, 470), (665.5, 468), (664.5, 466), (665.5, 464), (664.5, 462),
             (662.5, 460), (660.5, 458), (659.5, 456), (656.5, 454), (652.5, 452), (653.5, 450),
             (651.5, 448), (648.5, 446), (645.5, 444), (643.5, 442), (641.5, 440), (638.5, 438),
             (638.5, 437.6), (545, 437.6), (546, 421), (544, 412)]
# Below the hem the ruled ground is background (owner, 2026-12-09): open, left of the back leg (from Achilles'
# front foot, over the stool) and right of it (to the kneeling woman's dress). NOT the two hatched shapes that
# hang below the hem against that leg (owner, same day: "better still have the hatched legs in the areas beneath
# the bottom of the sheet"): the cross-hatched triangle left of the leg (630-690, 449-506) and the small ruled
# one right of it (668-690, 432-450) stay solid with their strokes; the openings stop on their outer lines.
# They also stop at the outer edge of the leg's contours: erasing contour ink lets the outer flood into his body.
I19_UNDER_SHEET = [[(544.5, 437.6), (638.5, 437.6), (638.5, 438), (641.5, 440), (643.5, 442), (645.5, 444),
                    (648.5, 446), (651.5, 448), (651.5, 449.5), (646.5, 451), (645.5, 452), (644.5, 454),
                    (643.5, 456), (642.5, 458), (642.5, 460), (641.5, 462), (640.5, 464), (640.5, 466),
                    (639.5, 470), (638.5, 472), (636.5, 476), (635.5, 478), (634.5, 480), (633.5, 482),
                    (632.5, 484), (632.5, 470.5), (631, 467.6), (535.5, 467.6), (536.5, 466),
                    (537.5, 465), (538.5, 464), (539.5, 463), (540.5, 462), (540.5, 448), (541.5, 447),
                    (541.5, 443), (544.5, 442)],
                   [(690.5, 431.5), (718.6, 431.5), (718.6, 506.5), (709.5, 506.5), (709.5, 490), (707.5, 488),
                    (707.5, 486), (706.5, 484), (703.5, 482), (700.5, 480), (698.5, 478), (697.5, 476),
                    (696.5, 474), (694.5, 472), (690.5, 470), (688.5, 468), (687.5, 466), (685.5, 464),
                    (687.5, 462), (684.5, 460), (682.5, 458), (681.5, 456), (679.5, 454), (679.5, 452),
                    (680, 450), (681, 448), (682, 446), (683, 444), (685, 442), (686.5, 440), (688, 438),
                    (690, 436), (690.5, 434)]]
# the bier seen between his legs, above the rail's level
I19_BIER_GAP = [(547.5, 366), (552, 371), (558, 377), (565, 384), (572, 391), (580, 398), (588, 405.5), (547.5, 405.5)]
# Thetis' head, neck and shoulder above the shield (her contour is too broken to hold a flood)
I19_THETIS = [(44, 178), (50, 170), (56, 163), (63, 160), (75, 159), (90, 156), (103, 151), (110, 146), (112, 138),
              (110, 128), (112, 121), (118, 118), (124, 117), (132, 121), (145, 128), (160, 133), (170, 138), (173, 141),
              (166, 146), (160, 150), (155, 153), (154, 158), (151, 162), (149, 166), (146, 169), (140, 171.5), (136, 173),
              (133, 174.5), (130, 175), (126, 173.5), (123, 171.5), (120, 173), (117, 174.5), (108, 173), (100, 170), (85, 169), (70, 170), (58, 172), (50, 176)]
# The blank paper under Thetis' chin, above the shield's rim; and the sliver in front of her lips and chin, with the
# stray dots in it.
I19_UNDER_CHIN = [(118, 175.2), (120.5, 174), (123, 173), (126, 175.2), (129, 177), (133, 177.5), (133, 182),
                  (129, 179.8), (125, 177.5), (121, 175.8)]
I19_BY_NOSE = [(160.5, 155.5), (156.5, 160.5), (153.3, 165.5), (150.5, 169.7), (148.5, 172.5), (158, 177), (166, 160)]
# The blank paper between Thetis' robe, the bier's scrolled end and the helmet's crest.
I19_BIER_END_GAP = [(156.5, 365), (158.5, 369), (161.5, 375), (165.5, 381), (169.5, 385), (174.5, 389), (179.5, 393),
                    (170.5, 395), (164.5, 397), (159.5, 399), (155.5, 403), (148.5, 407), (145.5, 410), (143.5, 414),
                    (141.5, 414), (142.5, 408), (144.5, 401), (146.5, 393), (148.5, 387), (150.5, 380), (152.5, 373),
                    (154.5, 365)]
# Round the seated mourner's arms: under his elbow and forearm, above the bier, left of the bier's post; the sliver
# between his far forearm and the dashed top of his near one, below his hair.
I19_UNDER_ELBOW = [(704, 297), (708, 305), (712, 309), (715, 310), (719, 310), (728, 305), (731, 305), (744, 297),
                   (744, 300), (752, 316), (753, 321), (751, 333), (739, 332), (738, 331), (711, 331), (706, 330),
                   (701, 327), (695, 313), (695, 309), (701, 303)]
I19_ARM_CROOK = [(730, 273.5), (736.5, 268), (740.5, 262.5), (743, 256), (746, 253.5), (749.5, 256.5), (749, 262),
                 (748, 266.5), (744, 267.5), (739, 270.5), (733, 273.5)]
# The wedge between the folds at the foot of the kneeling woman's dress.
I19_DRESS_GAP = [(757, 468), (769, 478), (768, 485), (763, 494), (760, 503), (760, 497), (759, 496), (759, 479),
                 (758, 478), (758, 470)]
# Achilles' hand beside his head, its fingers on Patroclus' shoulder: filled to the fingertips.
I19_HAND = [(316.5, 276.5), (321, 273), (326, 269), (331, 265.5), (334, 264), (335.5, 266), (339, 268), (343, 270),
            (347, 271), (349, 277)]
# the footstool under Achilles' foot, up to its top line (now that the sheet no longer covers it)
I19_STOOL = [(471, 469.8), (520, 468.8), (545, 467.8), (628, 467.6), (628, 506), (471, 506)]
# the bier's turned foot under the helmet, ruled dark all over: solid, its ruling kept
I19_BIER_FOOT = [(225.5, 464), (238, 464), (238.5, 477), (241.5, 479), (241.5, 486), (240.5, 489), (239.5, 492),
                 (238.5, 496), (237, 500), (235, 506), (223.5, 506), (224.5, 500), (226, 496), (227.5, 492),
                 (230.5, 488), (230, 480), (227.5, 477), (225.5, 476)]
# the outlined box between Thetis and the helmet
I19_BOX = [(90.5, 475.5), (117, 475.5), (115.5, 478), (114, 482), (113, 486), (111.5, 489), (110, 492), (108.5, 495),
           (106, 498), (103, 501), (101, 506), (90.5, 506)]

GAP = [(214, 203), (238, 203), (238, 256), (233, 256), (233, 288), (252, 288), (252, 256), (247.8, 256), (249.8, 248),
       (251, 240), (252, 232), (254, 224), (255, 216), (256.5, 206), (258, 203), (258, 177), (262, 177), (292, 180), (296, 240), (302, 262), (300, 272),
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
# Hector's rear foot, on tiptoe behind his shin: from the greave's lower edge down between the ruled strip by
# the herald's heel (x 178) and the instep (x 198), its toes running right under the instep's curve to their
# tip at x 237 on the plate's bottom edge.
I07_FOOT = [(178, 478), (176, 474), (199, 454), (198.5, 501), (201, 502), (205, 503.2), (209, 505), (211, 506),
            (212.5, 507), (214, 508.5), (216, 509.5), (219, 510.5), (236, 510.5), (239, 512), (239, 515),
            (180.5, 515), (180.5, 480)]
# The ruled floor, as 'unrule' outlines laid over the contours that edge it, so the strokes come off right up to
# each outline and leave no stubs: above Hector's rear shin; under it, between his legs; under the herald's hem;
# under Ajax's rear foot. Each keeps a few px off the level lines in its way (the calf's top at y 406, the hem
# and the robe's folds at y 467-478, the foot straps at y 500).
I07_RULED = [[(195, 376), (241, 376), (236, 396), (230, 403), (195, 403)],
             [(197, 453), (197, 497), (345, 497), (345, 440), (330, 407), (270, 407), (268, 412), (266, 418),
              (258, 423), (250, 424)],
             [(30, 515), (30, 490), (38, 474), (112, 471), (114, 479), (131, 479), (133, 481.5), (144, 487.5), (152, 488),
              (157, 515)],
             [(395, 474), (540, 474), (540, 515), (377, 515), (368, 503), (371, 490), (380, 478)]]
# The heralds' staffs above the figures, knobs and rods, from each knob to the body it meets (the left staff to
# Ajax's fist, the right staff to Hector's crest): opened, so no speckled lump is left inside a knob or at the
# crossing, and kept, so they read as line, the knobs as Flaxman drew them.
I07_STAFFS = [[(343, 24), (356, 26), (372, 31), (378, 40), (492, 92.2), (490, 99.3), (370, 48), (352, 50), (341, 42)],
              [(341, 122), (489, 40), (493, 30), (505, 22), (516, 21), (523, 25), (520, 38), (510, 46), (497, 49),
               (346.5, 131.5)]]
# The shaded back of Hector's crest, engraved nearly solid black: taken off and filled, so the crest keeps its
# whole outline instead of losing that edge to the field.
I07_CREST_BACK = [(318, 90), (321, 80), (321.5, 73), (328, 72.5), (335, 73.5), (336, 75.5), (332, 79.5), (329.5, 82), (328.5, 88),
                  (327.8, 95), (327.8, 104), (328.3, 111), (324, 112.5), (318.5, 108)]
# The blade of Hector's sword, below the guard: its two edge lines run together at the point, so the cut lost
# the last 12 px of it. Taken off and filled to the outer edges, point and all.
I07_BLADE = [(238.5, 199), (255.5, 199), (254.5, 216), (253.5, 224), (252.5, 230), (251.5, 236), (250.5, 240),
             (249.5, 245), (248.5, 252), (247.5, 256), (246.5, 260), (245.5, 264), (244.5, 268), (243.8, 271.5), (240, 271.5), (239.3, 268),
             (238.5, 264)]
I07_BLADE_LINES = [(237, 206), (257.5, 206), (246, 266.6), (238, 266.6)]
# Round the point of that blade: GAP leaves it out, so the hole there cannot swallow the point's line, and this
# U, 5 px wide, opens the field round it instead.
I07_POINT = [(233, 256), (238, 256), (238, 266), (239, 270), (239.8, 276), (240, 281), (241.5, 282.2), (243, 281),
             (243, 276), (244, 270), (245, 266), (246.2, 262), (246.2, 256), (252, 256), (252, 288), (233, 288)]
# The foot of the V of field between the two shields' rims.
I07_RIMS = [(434.8, 217), (439, 217), (437.2, 222), (436.4, 225.5), (435.9, 227.5), (435.4, 225.5), (434.9, 222)]
# The field between the herald's robe and Hector's thigh, above the calf, opened right up to the robe's edge so
# no stubs of the ruling stay on it.
I07_ROBE_EDGE = [(198.5, 378), (226, 378), (226, 403.5), (205, 403.5), (203.5, 400), (204, 395), (202.5, 390), (200, 385)]
# Ruled nooks of field beside Ajax's rear foot, behind the heel, under the instep and along the heel's doubled
# line at the plate's edge: the ruling goes, and a hole takes the field back up to the contour.
I07_NOOKS = [[(316, 502.5), (326.5, 502.5), (324.6, 507.6), (316, 507.6)],
             [(368.5, 500.6), (375, 500.6), (375, 509), (366.6, 509), (364.6, 506.4)],
             [(316, 508.6), (324.5, 508.6), (324.5, 515), (316, 515)]]
# Ajax's front toes, under the heavy line of the big toe, out to its tip at the plate's edge.
I07_AJAX_TOES = [(578, 506), (584, 509), (590, 510.5), (596, 511.5), (597.5, 512.5), (598.5, 515.5), (578, 515.5)]
# The second toe's heavy line under it, which at hero size reads as a notch cut out of the foot.
I07_AJAX_TOE_LINE = [(582, 511.6), (595, 511.6), (596.5, 512.5), (597.5, 513.5), (598.5, 515.5), (582, 515.5)]
# The toes of the right-hand herald's front foot, where they run off the plate's bottom edge, taken up to the
# top of their heavy line so the sliver under it is wide enough to stay solid.
I07_TOES = [(677, 515), (678, 513.5), (684, 512), (690, 510.8), (694, 509.5), (698, 507.5), (702, 505.5), (708, 505), (712, 505),
            (712, 515)]
# The heavy lower half of that line, which leaves no paper under it for the toes to show.
I07_TOE_LINE = [(676, 515.5), (677, 513.8), (685, 512.8), (691, 511.8), (695, 510.6), (699, 508.6), (702.5, 507), (702.5, 515.5)]
# The little toe of his back foot, a loop at the plate's bottom edge, joined to the foot.
I07_BACK_TOE = [(818, 515.5), (820, 514), (824, 512.2), (826, 511.4), (834, 511.4), (835.5, 510), (839, 515.5)]
# The heavy strokes inside that toe, which break it into specks at hero size.
I07_BACK_TOE_LINES = [(820, 515.5), (823.5, 513), (826, 512.3), (834, 512.3), (835.5, 511), (838, 515.5)]
# Scraps of field left solid along the figures' outer edges, in the corners where two contours meet and in
# thin seams beside a contour: each opened up to the contour's ink. The owner's marks first (Ajax's arm and helmet,
# the foot of the V between the shields, the robe's edge by Hector's calf, the calf's lower edge), then the rest.
I07_EDGE = [[(528, 166), (531, 163), (531, 169)],                       # under Ajax's arm, by the helmet
            [(484, 172), (486, 174), (484, 175)],                       # where his arm meets the shield's rim
            [(436, 303), (437, 301), (438, 302), (438, 303)],           # the foot of the V between the shields
            [(202, 401), (203, 401), (203.5, 405.5), (208, 407.3), (204, 408.6), (203, 409.3), (202, 409)],   # robe and calf
            [(235.5, 429.8), (239.5, 428.8), (241, 430), (241, 433), (233, 433), (233, 431.5)],   # under Hector's rear calf
            [(485, 135), (486, 134), (486, 137), (485, 136)],           # the corner inside Ajax's raised arm
            [(616, 165), (617, 162), (619, 164)],                       # under the spear by Ajax's crest
            [(702, 195), (705, 196), (704, 198)],                       # the right-hand herald's arm
            [(233, 202), (237, 201), (238, 201), (238, 204)],           # under the left herald's arm, by the hilt
            [(345, 289), (346, 287), (348, 289)],                       # the top of the gap under the shields
            [(255, 311), (256, 312), (256, 313), (255, 314)],           # beside Hector's kilt
            [(261, 326), (262, 323), (263, 322), (266, 326), (266, 327), (264, 329), (261, 327)],   # between two lappets
            [(562, 327), (563, 327), (563, 330), (562, 329)],           # Ajax's side, under the shield
            [(313, 356), (314, 354), (316, 357), (313, 357)],           # the top of the gap between Hector's legs
            [(363, 398), (364, 399), (364, 400), (363, 401)],
            [(506, 352), (508, 350), (509, 352)],                       # the top of the gap under Ajax
            [(718, 397), (722, 396), (723, 399), (718, 398)],           # the right-hand herald's robe
            [(400, 399), (404, 399), (403, 403), (402, 405), (399, 407), (396, 409), (394, 411), (392.4, 413), (391, 415),
             (389, 417), (390, 415), (392, 413), (392, 411), (394, 409), (397, 407), (398, 405), (399, 403)],   # between Hector's knee and the leg behind
            [(277.5, 179), (277.5, 178), (279.5, 176), (281.5, 174), (283.5, 172), (285.5, 170), (287, 168), (289, 166),
             (291, 165), (293, 164), (296, 163), (299, 163), (298, 165), (298, 167), (297, 169), (296, 171), (295, 173),
             (293, 175), (292, 176), (292, 179)],                       # Hector's back, under the crest's stray strand
            [(191, 354), (193.5, 354), (193.5, 365), (191, 365)],       # beside the left herald's robe
            [(210, 245), (212.5, 244), (212.5, 256), (210, 256)],
            [(257, 193), (258, 195), (260, 200), (260, 201), (257, 202)],   # between the blade and the crest's tail
            [(346, 137), (348, 141), (347, 141), (346, 139)],           # under Hector's helmet
            [(106, 155), (107, 155), (107, 156)],                       # a curl at the back of the left herald's head
            [(108, 467), (112, 466), (112, 467)],                       # the left herald's hem
            [(125, 478), (128, 478), (128, 479)],
            [(147, 491), (148, 492), (148, 497), (147, 492)],
            [(157, 148), (158, 145), (158, 150)],                       # in the left herald's beard
            [(100, 268), (101, 269), (100, 270)],                       # his elbow
            [(454, 325), (455, 326), (454, 327)],                       # the rim of Ajax's shield
            [(499, 359), (502, 357), (502, 358), (501, 359)],           # under Ajax's kilt
            [(838, 482), (839, 484), (838, 485)],                       # the right-hand herald's hem
            [(166, 511), (167, 507), (168, 504), (168, 505), (167, 511)],   # the left herald's front heel
            [(436, 227), (437, 225), (437, 226), (436, 228)],           # the V between the shields' rims
            [(548, 124), (549, 124), (551, 125), (552, 126), (548, 127)]]   # the last corner inside Ajax's arm, by his helmet
# The spear and the staffs, solid for their whole width where they cross the field: the left-hand rod from its
# knob to Ajax's fist, the right-hand rod from its knob to Hector's crest, the spear's lower half where it crosses
# the field inside Ajax's raised arm (its upper line stays, against the fist and crest), both knobs, the spear's point past
# Ajax's crest, and the blade of Hector's sword from its guard to the point.
I07_THIN = [[(376, 42.1), (499, 96.9), (499, 102.1), (376, 47.5)],
            [(341, 126.6), (492, 40.1), (492, 46.4), (341, 132.8)],
            [(506, 101.2), (556, 123.6), (556, 127.2), (506, 105.3)],   # the spear's lower edge, across the field inside Ajax's arm
            [(349, 26), (352, 26), (352, 28), (351, 29), (352, 30), (357, 30), (358, 29), (362, 30), (366, 36), (368, 35),
             (370, 37), (370, 39), (371, 40), (373, 38), (375, 38), (377, 40), (377, 48), (376, 47), (373, 49), (370, 49),
             (369, 47), (370, 46), (369, 45), (364, 46), (361, 42), (356, 43), (348, 36), (347, 37), (345, 37), (345, 34),
             (347, 32), (346, 31), (348, 29), (348, 27)],
            [(512, 23), (513, 23), (516, 27), (518, 27), (518, 29), (517, 30), (519, 32), (519, 35), (517, 37), (514, 35),
             (511, 36), (505, 42), (503, 43), (501, 43), (500, 42), (498, 46), (493, 46), (489, 48), (489, 39), (491, 37),
             (493, 35), (495, 36), (497, 33), (501, 30), (508, 30), (511, 27), (511, 24)],
            [(616.5, 121.5), (620, 122.5), (624, 124), (630, 127.8), (636, 131.2), (640, 133.8), (642.5, 135.6), (640, 136.8),
             (636, 135.8), (630, 134.4), (624, 133), (618, 132), (616.5, 131.5)],
            [(238.6, 203), (256.4, 203), (255.6, 210), (254.8, 215), (253.7, 220), (253.5, 225), (252.6, 230), (251.8, 235),
             (250.8, 240), (249.5, 245), (249.2, 250), (248.5, 252), (247.8, 255), (247.2, 258), (246.7, 260), (246.4, 262),
             (245.7, 264), (245.4, 266), (245.1, 268), (244.6, 270), (244.2, 272), (243.8, 274), (243.4, 277), (242.9, 279),
             (242.3, 280.6), (241.6, 281.2), (241, 280.6), (240.3, 279), (239.7, 276), (239.6, 269), (238.7, 262),
             (238.7, 250), (238.4, 240)]]
# The field between the right-hand herald's feet, under his hem.
I07_BETWEEN = [(735, 515), (737, 503), (743, 476), (762, 475), (772, 486), (800, 488), (830, 482), (840, 480),
               (843, 492), (839, 505), (828, 512), (820, 515)]


# Boreas and Zephyrus kindle the pyre of Patroclus (Iliad 23).
# Patroclus, lying on the pyre above the jars: his outline is broken by the ruled sky.
I23_PATROCLUS = [(358, 108), (365, 102), (380, 98), (388, 97), (396, 96), (410, 96), (424, 99), (440, 101), (452, 104),
                 (464, 105), (472, 110), (476, 116), (474, 121), (360, 121)]
# The ruled sky left of the cloud behind the winds, and above Patroclus.
I23_SKY_LINES = [(286, 16, 366, 21), (288, 32, 369, 37), (288, 52, 380, 57), (288, 68, 380, 73), (300, 84, 392, 89),
                 (415, 84, 473, 89)]
# The sky between the cloud's curved underside and Patroclus, up to the hair of the south wind.
I23_UNDER_CLOUD = [(416, 85), (430, 79), (445, 72), (460, 65), (471, 61), (473, 72), (475, 86)]
# The woodpile, out to the contours round it (the breath, the jars, the leg, the clouds): left and right of
# the leg. It is filled solid; what touches it is body too, so it reaches over the contours a little.
I23_PILE_L = [(438, 205), (473, 204), (482, 189), (492, 178), (501, 178), (513, 190), (520, 198), (523, 202),
              (557, 202), (561, 196), (567, 186), (573, 177), (584, 177), (592, 186), (599, 196), (603, 201),
              (615, 201), (610, 215), (608, 223), (606, 234), (604, 243), (601, 251), (602, 254), (604, 258),
              (621, 266), (641, 280), (660, 289), (680, 299), (683, 314), (683, 332), (645, 332), (624, 328),
              (611, 325), (600, 325), (590, 326), (579, 324), (559, 323), (551, 319), (542, 314), (537, 312),
              (532, 307), (524, 294), (517, 286), (505, 280), (492, 278), (479, 275), (464, 270), (445, 261),
              (423, 257), (410, 257), (397, 256), (405, 246), (411, 239), (418, 230), (422, 224), (427, 218),
              (431, 212)]
I23_PILE_R = [(682, 180), (708, 180), (745, 181), (764, 181), (765, 179), (771, 170), (783, 165), (792, 165),
              (800, 172), (807, 189), (807, 205), (806, 216), (788, 217), (756, 218), (748, 220), (746, 236),
              (745, 249), (766, 250), (761, 256), (764, 262), (723, 264), (703, 272), (693, 288), (679, 289), (666, 282), (654, 276),
              (645, 270), (637, 260), (636, 247), (635, 239), (642, 227), (652, 217), (656, 207), (667, 195),
              (676, 174)]

# The cloud filling the left of the plate, under Boreas's cloud and the breath, down to its lobes over the
# slope: Flaxman leaves its left side open, so it runs to the plate's edge, and below its last lobe it ends
# on a soft curve (the paper under it, above the slope, stays open). Its top follows the lobes, the arc and
# the scallops; the sky above them stays open.
I23_CLOUD_W = [(0, 147), (8, 131), (14, 117), (18, 102), (22, 90), (26, 80), (32, 75), (38, 75), (44, 76), (50, 78),
               (56, 80), (62, 86), (68, 95), (74, 94), (80, 93), (86, 93), (92, 96), (98, 97), (104, 101),
               (110, 106), (116, 116), (122, 114), (128, 112), (134, 111), (140, 111), (146, 114), (152, 113),
               (158, 114), (164, 117), (170, 120), (176, 124), (182, 130), (188, 137), (194, 146), (198, 150),
               (200, 156), (202, 162), (203, 168), (203, 174), (202, 180), (199, 186), (198, 190), (199, 193),
               (203, 198), (204, 199), (210, 195), (216, 194), (222, 194), (228, 193), (234, 195), (238, 197),
               (240, 197), (246, 200), (252, 198), (258, 196), (264, 196), (270, 195), (276, 198), (282, 202),
               (288, 202), (294, 204), (300, 209), (312, 220), (328, 226), (336, 250), (326, 286), (290, 306),
               (250, 322), (215, 345), (214, 365), (205, 376), (186, 380), (168, 364), (150, 374), (132, 388),
               (114, 396), (100, 398), (92, 405), (82, 412), (60, 418), (30, 424), (0, 430)]
# The left cloud bank at the plate's left edge above the lobes: left of the curved line that runs down from the top
# edge (28,3) into the lobe tip (17,61), out to the plate's edge.
I23_CLOUD_NW = [(0, 0), (27.5, 0), (29, 4), (30.5, 6), (31.7, 8), (32.6, 10), (33.4, 13), (33.6, 15), (33.2, 17), (32.8, 20),
                (32.8, 30), (32.6, 35), (32.3, 37), (31.8, 39), (31.3, 41), (30.6, 43), (29.6, 45), (28.4, 46.5), (27.2, 48),
                (25.6, 49.5), (24.4, 51.5), (23.2, 54), (22.2, 56.5), (20.8, 59), (19, 60.3), (17, 60.3), (16.8, 61.8),
                (20, 64), (23, 67), (26, 72), (28, 80), (22, 90), (18, 102), (14, 117), (8, 131), (0, 147)]
# The same cloud below the slope: from the left cloud's lobes down past the pall's left outline, the sleeping man's
# head and hair and the top log to the end of the bottom log, out to the plate's edge.
I23_CLOUD_SW = [(0, 415), (30, 413), (60, 408), (90, 402), (100, 410), (108, 420), (109.5, 426), (108.5, 428), (106.5, 430),
                (105, 432), (103, 434), (100.5, 436), (97.5, 438), (94, 440), (89.5, 442), (85.5, 444), (82.5, 446),
                (79.5, 448), (77.5, 450), (75.5, 452), (73, 454), (70, 456), (68, 458), (65.5, 460), (63, 462), (61, 464),
                (58, 465.5), (52, 465.5), (48, 466.5), (46, 467.5), (45, 468.5), (44, 469.5), (43, 470.5), (42, 471.5),
                (41, 472.5), (40, 473.5), (39, 474.5), (38.5, 476), (38, 478), (38, 480), (38.5, 482), (36, 483.3), (32, 484),
                (29, 484.7), (27.5, 486), (27, 488), (25.5, 489.5), (22.5, 490.3), (21, 491.3), (20, 492.3), (19, 493.5),
                (18.5, 495), (17.5, 497), (17, 499), (16.5, 501), (16.5, 503), (17.5, 505), (19, 506.5), (20.5, 507.5),
                (23, 509), (25.5, 510.2), (23.5, 511.2), (22, 512.2), (21, 513.3), (20, 514.5), (19, 515.5), (18.5, 516.5),
                (17.5, 518), (16.5, 520), (16, 522), (15.5, 524), (12, 525.3), (8, 525.7), (6, 526.3), (4.5, 527.5),
                (3, 529), (2, 530.5), (1.3, 532), (0.6, 533.5), (0, 534.5)]
# Plate dirt and a faint scratch on the paper of those two parts of the cloud.
I23_EDGE_DIRT = [(12, 17, 22, 37), (4, 46, 10, 52), (0, 100, 18, 153), (7, 422, 17, 432), (7, 459, 15, 467)]
# Specks of plate dirt on the left cloud's open paper (it keeps clear of every drawn line in the cloud).
I23_CLOUD_DIRT = [[(0, 150), (8, 126), (14, 110), (20, 98), (28, 92), (52, 93), (55, 104), (70, 107), (98, 110),
                  (108, 118), (116, 127), (160, 127), (170, 132), (178, 140), (182, 146), (176, 153), (150, 156),
                  (142, 160), (142, 174), (160, 178), (176, 186), (190, 198), (194, 208), (210, 212), (290, 212),
                  (298, 220), (300, 240), (232, 244), (226, 247), (182, 251), (168, 258), (164, 270), (166, 280),
                  (184, 280), (188, 288), (214, 288), (216, 318), (198, 322), (194, 336), (194, 346), (150, 350),
                  (102, 350), (100, 386), (88, 388), (86, 404), (72, 407), (70, 418), (40, 421), (0, 425)],
                  [(176, 160), (186, 158), (196, 160), (199, 166), (199, 172), (197, 180), (195, 180), (186, 172),
                   (178, 166)],
                  (163, 172, 170, 177)]
# The smoke rolling up from the pyre, its outline broken where it meets the ruling and the plate's edge.
I23_SMOKE = [(422, 352), (445, 350), (465, 346), (480, 336), (490, 326), (498, 319), (512, 315), (530, 314),
             (538, 322), (556, 323), (575, 325), (590, 329), (615, 328), (635, 330), (652, 333), (668, 334),
             (676, 336), (700, 339), (720, 336), (744, 334), (737, 342), (733, 350), (733, 355), (737, 359), (741, 363), (744, 367), (747, 371),
             (749, 375), (751, 380), (752, 398), (756, 404), (761, 410), (762, 420), (761, 430), (755, 437), (745, 446), (725, 452), (715, 455), (730, 470), (736, 495), (728, 514), (705, 524),
             (696, 543), (470, 543), (462, 520), (462, 505), (472, 490), (480, 470), (470, 440), (440, 420), (422, 410)]

# Under the pile: the strip between its foot and the cloud tops below, the cloud right of the flying wind's
# shin, and the puffs of smoke between the smoke and the lower right cloud. All are cloud: the field must not
# show through them.
I23_PILE_FOOT = [(490, 305), (530, 305), (545, 309), (560, 317), (600, 319), (640, 323), (676, 326), (678, 337),
                 (640, 335), (600, 333), (560, 329), (540, 325), (520, 321), (500, 319), (488, 312)]
I23_UNDER_R = [(700, 262), (722, 257), (760, 255), (764, 256), (767, 265), (775, 267), (776, 285), (770, 302), (756, 315), (744, 334),
               (720, 336), (705, 335), (698, 320), (696, 300), (698, 280), (702, 270)]
# The cloud between the smoke, the lower right cloud and the fallen man: down past his arm to the log he lies
# on, with the slit under his body closed.
I23_POCKET = [(752, 397), (786, 397), (787, 437), (790, 445), (785, 460), (770, 476), (760, 484), (752, 490), (800, 492),
              (899, 492), (899, 499), (740, 499), (742, 510), (738, 522), (728, 522), (726, 505), (728, 470), (712, 458),
              (740, 444), (752, 438), (756, 420)]
# The lower right cloud's foot, down to the fallen man's back.
I23_CLOUD_FOOT = [(786, 430), (899, 430), (899, 476), (880, 470), (860, 461), (840, 452), (820, 446), (800, 442), (790, 447)]
# The far shin of the flying wind, behind the near one: opened to the flood once the pile's ruling went.
I23_SHIN = [(681, 285), (700, 283), (701, 300), (701, 320), (700, 337), (684, 340), (681, 325), (680, 300)]
I23_PUFFS = [(718, 330), (730, 320), (745, 316), (760, 313), (772, 317), (783, 328), (785, 345), (786, 370), (784, 400),
             (752, 400), (745, 380), (735, 355), (725, 340)]

# Ruled gaps between the jars' rounded bottoms, and the ruled strip under the second jar.
I23_JAR_GAPS = [[(336, 179), (340, 186), (345, 194), (351, 201), (358, 207), (367, 211), (380, 212), (392, 210), (388, 217),
                 (384, 221), (356, 222), (342, 219), (334, 214), (324, 208), (326, 196), (330, 189)],
                [(413, 180), (422, 190), (412, 198), (404, 203), (401, 201), (406, 192), (410, 185)]]


# The clouds on the right: the upper one under the north wind's foot, the lower one above the fallen man.
I23_CLOUD_R = [[(811, 162), (818, 148), (826, 140), (834, 135), (843, 131), (862, 131), (886, 131), (899, 134), (899, 236),
                (880, 240), (866, 234), (855, 230), (837, 229), (817, 229), (811, 224), (806, 216), (804, 205), (804, 190),
                (805, 178), (807, 168)],
               [(805, 236), (820, 233), (840, 234), (855, 234), (868, 238), (899, 244), (899, 436), (786, 436), (785, 400),
                (784, 370), (782, 350), (780, 338), (783, 330), (770, 320), (755, 319), (756, 313), (760, 309), (770, 302),
                (774, 296), (777, 285), (776, 272), (774, 266), (777, 259), (781, 254), (785, 248), (790, 244), (797, 239)]]
# The north wind's back, against the opened sky: its line has breaks, so it is closed for the flood.
I23_BACK = [(767, 72), (776, 76), (780, 80), (782, 84), (785, 90), (786, 96), (788, 100), (792, 104), (795, 108), (799, 112),
            (803, 116)]
# The underside of the north wind's outstretched arm: the far cloud's edge that sealed the sky under it went
# with the sky, and the arm's line has breaks, so it too is closed for the flood.
I23_ARM = [(718, 42), (735, 36), (760, 38), (790, 37), (808, 36), (822, 34)]
# Where the upper right cloud sits on the lower one: one body, their shared line cut through it.
I23_CLOUD_SEAM = [(809, 224), (830, 226), (860, 229), (880, 232), (899, 232), (899, 250), (870, 242), (850, 238),
                  (830, 236), (810, 238), (804, 236)]
# The long log the fallen man lies on, and the bottom row of logs behind the smoke.
I23_LOGS_BR = [(740, 496), (885, 496), (899, 494), (899, 543), (696, 543), (700, 530), (712, 522), (728, 517), (735, 505)]
# The ruled sky round the north wind: above his arm and right of his fist, down to his leg, and under his
# arm down to his back (the same sky as the blank paper above his arm). The far cloud's edge that crosses it (x 800) is ruled like the sky and goes with it.
I23_SKY_R = [[(745, 1), (899, 1), (899, 118), (890, 114), (878, 108.5), (868, 104), (860, 99.5), (852, 94.5), (847, 96.5),
              (842, 102), (822, 109), (806, 115), (803, 108), (803, 100), (798, 104), (796, 110), (790, 101), (783, 88), (773, 73),
              (760, 68), (750, 67), (745, 66), (740, 61), (739, 55), (740, 48), (744, 43), (760, 42), (785, 40), (800, 40),
              (815, 39), (825, 37), (828, 28), (828, 15), (822, 10), (812, 8), (806, 11), (790, 15), (768, 18), (745, 21)]]

# Left of the bodies: the pyre's ruled slope rising to a peak, and the puff of smoke against it. The slope
# is ruled dark and stays solid, its ruling kept as shading. The puff is open at the bottom, so its outline is
# closed by hand.
I23_SLOPE = [(112, 359), (127, 364), (160, 356), (168, 356), (182, 362), (200, 372), (210, 390), (212, 412), (212, 436),
             (190, 444), (150, 455), (110, 465), (70, 472), (62, 467), (69, 460), (78, 451), (89, 443.5), (100, 437.5),
             (106, 431.5), (103, 426), (95, 422), (87, 419.5), (80, 417), (88, 413),
             (94, 403), (100, 394), (112, 391), (127, 385), (132, 374)]
# The dark hair of the man below: solid inside its outline, its ruling kept as shading.
I23_HAIR_FILL = [(19, 493), (21, 489.5), (25, 487), (28, 485.5), (34, 485), (43, 484.5), (49, 485), (44, 488), (37, 491),
                 (32, 494), (30, 499), (28, 503), (24, 505.5), (20, 504), (18.5, 499)]
# The log end at the plate's bottom left corner, open to the edge; and the plate's frame rule along the bottom.
I23_LOG_CORNER = [(0, 534), (2, 531), (4, 529), (7, 527.5), (12, 527), (16, 528), (18, 532), (20, 536), (0, 536)]
I23_FRAME = (0, 539, 130, 543)
# A pocket of the smoke under one of its curls, left open between the curl and the smoke's outline above.
# Along the cloud's outline right of the pile, where the pile and the cloud meet: body on both sides (slivers
# between the fills showed the field as smudges on the line).
I23_SEAMS = [[(774, 267), (782, 262), (782, 302), (767, 302), (767, 268)],
             [(805, 214), (813, 214), (813, 239), (795, 239), (798, 235), (803, 233), (808, 231), (806, 224), (804, 218)]]
I23_CURL = [(434, 352), (436, 349), (440, 346.5), (445, 345), (452, 344.5), (458, 344), (464, 345.5), (463, 350), (445, 353)]
# The head of a body at the slope's foot, whose outline the slope's ruling closed.
I23_HEAD = [(208, 414), (222, 410), (235, 418), (238, 432), (232, 445), (215, 446), (207, 435)]
# The slope's lower edge, which the ruling used to shut: closed for the flood, so the man below stays body.
I23_SLOPE_EDGE = [[(56, 471), (100, 461), (150, 450), (187, 441), (212, 434)]]

# Plate dirt inside the clouds.
I23_DIRT = [(815, 158, 899, 226), (830, 316, 838, 324), (612, 355, 618, 361), (570, 358, 578, 364), (672, 393, 680, 400),
            (636, 410, 648, 420), (674, 414, 682, 421), (742, 345, 748, 352), (655, 352, 663, 358), [(792, 249), (830, 247), (830, 292), (786, 292), (786, 258)],
            (504, 363, 510, 369), (555, 468, 561, 474), (542, 498, 548, 504), (563, 530, 569, 536),
            (883, 499, 889, 505), (700, 524, 711, 533)]

# The puff of cloud behind Boreas's head, open at the plate's top edge.
I23_PUFF = [(243, 4), (258, 3), (264, 6), (268, 10), (269, 20), (276, 27), (281, 33), (283, 42), (282, 50), (278, 56),
            (266, 59), (250, 59), (233, 57), (232, 40), (232, 25), (235, 14), (240, 7)]

# The top of Zephyrus's cloud, cut by the plate's top edge.
I23_CLOUD_TOP = [(371, 2), (545, 2), (552, 5), (559, 9), (565, 13), (570, 18), (574, 22), (577, 27), (582, 35),
                 (584, 50), (584, 70), (583, 86), (560, 90), (540, 88), (530, 60), (515, 42), (490, 46), (430, 46), (400, 48), (383, 48), (376, 42), (372, 34),
                 (370, 20), (369, 10)]

# The mantle arching over the south wind's head, out to its outer line, and the cloud under it.
I23_MANTLE = [(545, 2), (568, 2), (588, 20), (600, 53), (602, 75), (600, 96), (580, 98), (560, 99), (543, 99), (546, 88)]


# The fight over Patroclus (Iliad 17).
# The shaded shield behind the man in scale armour: its inside, solid, its ruling and the arm holding it kept as
# drawn.
I17_SHIELD = [(399, 149), (434, 150), (446, 172), (456, 180), (456, 250), (445, 264), (428, 281), (409, 280),
          (397, 262), (394, 250), (386, 181), (388, 170), (393, 160)]
# The far legs, ruled dark, stay solid with their ruling. The far leg left of the snake shield-bearer's front
# shin, with its foot in the ruled shadow, filled to the engraving's edges.
I17_REAR_FOOT = [(686, 325.5), (691, 323.5), (697, 321.5), (699.5, 328), (701.5, 335), (702, 343), (701.5, 352),
                 (700.5, 362), (699, 372), (697, 377), (697, 398), (700, 403), (700, 410.5), (690, 411), (678, 410.5), (667, 409.5), (659, 407.5),
                 (658, 404), (664, 400.5), (671, 397), (677, 393), (682, 389), (681, 380), (679.5, 370), (679, 360),
                 (679, 348), (680.5, 338), (683, 330)]
# The ruled ground beyond them, on the right.
I17_FAR_GROUND = [(808, 300), (900, 300), (900, 349), (840, 349), (838, 345), (836.5, 342), (834, 340), (830, 337),
              (826, 334), (819, 331), (814, 327), (810, 321), (808, 311)]
# Between the legs of the man with the snake shield, down through the ruled ground.
I17_STRIDE = [(742, 290), (744, 290), (745, 294), (746, 298), (746, 302), (747, 305), (749, 309), (750, 312), (752, 316),
          (754, 320), (756, 324), (759, 328), (761, 332), (763.5, 336), (766, 340), (767, 344), (770, 348), (773, 352),
          (776, 355), (779, 359), (781, 363), (784, 368), (787, 372), (790, 376), (793, 380), (797, 385), (800, 390),
          (803, 395), (806, 399), (808, 404), (811, 408), (810, 415), (805, 417.5), (780, 417.5), (775, 419.5),
          (703, 419.5), (703, 404), (702, 402.5), (702, 392), (700.5, 391), (700.5, 381), (702, 380), (702, 367),
          (703.5, 366), (703.5, 346), (705.5, 345), (705.5, 331), (703, 330), (703, 320), (706, 316.5), (711, 313.5),
          (717, 309.5), (723, 305.5), (729, 301.5), (735, 297.5), (739, 294)]
# Ruled ground shut in by the legs: between Ajax's back leg and the snake shield-bearer's front leg; above
# Patroclus' arm, beside his head; between that front leg and the dark leg behind it.
I17_V_LOW = [(611, 346), (642, 346), (637, 350), (635, 355), (633, 360), (630, 365), (628, 370), (626, 375), (624.5, 378),
         (622.5, 378), (621, 375), (619, 370), (617, 365), (615.5, 360), (614, 355), (612, 350)]
I17_HEAD_RIGHT = [(566, 372), (598, 372), (600, 376), (602, 380), (603, 384), (604, 387.5), (585, 387.5), (578, 385),
              (573, 383), (570, 381), (567, 378), (566, 375)]
I17_SHIN_GAP = [(673, 356), (675.5, 356), (676, 360), (677, 365), (677.5, 370), (678.5, 375), (679, 380), (679, 387),
            (677, 389), (674, 390), (672, 391), (670, 392.5), (668, 393.5), (666, 395), (663, 396.5), (658, 397.5),
            (653.5, 398.5), (653.5, 380), (655.5, 377), (657.5, 375), (660, 373), (665, 371), (666.5, 369), (669, 365),
            (671, 360)]
# The wedge of paper between the second man's back and the top edge of the scale armour.
I17_SCALE_GAP = [(297, 224), (304, 224), (303, 225), (301, 226), (299, 227), (299, 228), (297, 229), (296, 230), (295, 231),
                 (295, 229), (296, 228), (296, 226), (297, 225)]
# The little triangle of paper between Ajax's elbow and the top of the shaded shield, open to the field.
I17_ELBOW_GAP = [(399, 146), (402, 146), (404, 147), (403, 148), (401, 149), (399, 150)]
# The paper right of the hand that grips the snake shield-bearer's heel, between it and the ruled shadow, up along
# the calf's contour to where the gap below it begins.
I17_HAND_GAP = [(656, 373), (661, 373), (661, 396), (657, 399), (651, 400), (650, 403), (647, 403), (647, 402), (646, 401),
                (646, 397), (645, 396), (645, 395), (644, 394), (643, 393), (641, 392), (640, 391), (641, 390), (643, 389),
                (644, 388), (645, 387), (646, 386), (646, 385), (647, 384), (648, 383), (648, 382), (650, 381), (651, 380), (651, 379), (652, 378), (653, 377),
                (654, 376), (655, 375), (656, 374)]
# The sliver of paper between that calf and his shaded far leg, above the gap.
I17_CALF_GAP = [(674, 348), (675, 347), (675, 351), (676, 353), (676, 357), (672, 357), (672, 354), (673, 351)]
# Between the left man's stretched back leg and the thigh of the man in scale armour, under his scales.
I17_SKIRT_GAP = [(283.5, 301), (286, 307), (290, 313), (295, 319), (299.5, 325), (303.5, 331), (308.5, 337),
                 (313.5, 343), (318.5, 349), (323.5, 355), (327.5, 361), (331.5, 367), (332.5, 373), (330.5, 379),
                 (328, 385), (323, 385), (317.5, 379), (314.5, 373), (311.5, 367), (308.5, 361), (305.5, 355),
                 (301.5, 349), (297.5, 343), (294.5, 337), (289.5, 331), (282.5, 325), (275.5, 319), (268.5, 313),
                 (272.5, 307), (279.5, 301)]
# The sliver between the right man's front calf and his shaded back heel.
I17_HEEL_GAP = [(826.5, 378), (829.5, 381), (832.5, 384), (835.5, 387), (837.5, 390), (838.5, 393), (840.5, 396),
                (840.5, 399), (839.5, 402), (837.5, 405), (837.5, 408), (836.5, 411), (834.5, 411), (832.5, 408),
                (831.5, 405), (830.5, 402), (829.5, 399), (828.5, 396), (828.5, 393), (827.5, 390), (826.5, 387),
                (825.5, 384), (825.5, 381), (824.5, 378)]
# The spear heads, solid to their engraved outlines (the outline's ink goes, so the head reads as one pale shape).
I17_HEADS = [[(104, 145.5), (116, 148.5), (129, 152), (134.5, 153.5), (132, 155), (120, 157.5), (103, 159.5), (106, 157),
              (110, 155.5), (110, 149.5), (105, 147.5)],
             [(279, 88), (309, 101), (308, 102), (276, 103), (278, 100), (282, 98), (283, 96), (281, 93), (278, 89)],
             [(632, 78), (635, 78), (641, 81), (648, 81), (648, 84), (643, 85), (637, 89), (612, 87), (614, 85), (620, 84)]]
# Where each head's ink comes off: the part the cut draws as body. Thin barbs and points keep their ink and so are
# drawn as line; the first head keeps its outline where it lies over the man behind it.
I17_HEAD_CORES = [[(109, 147), (113.5, 147.5), (117.5, 157.5), (109, 158), (110, 155), (110, 149)],
                  [(282, 92), (288, 92), (297, 96), (298, 97), (298, 102), (282, 102), (282, 98), (283, 97)],
                  [(632, 78), (635, 78), (641, 81), (641, 86), (637, 89), (636, 88), (625, 88), (624, 87), (624, 82)]]
# The last strokes of the ruled shadow, left of the right man's front toes.
I17_TOE_RULING = [(768, 409), (798, 409), (799.5, 415), (799.5, 425), (768, 425)]
# The cross-hatched toes of the leg that ends on the ground at (250, 395): solid, hatching kept.
I17_SHADED_TOES = [(232.5, 397.5), (235, 393.5), (240, 391), (245, 389.5), (250, 389.5), (252, 393), (252, 398), (233, 398.5)]
# Shut-in background, each outline a little outside the gap's own contours.
I17_SPEAR_ARM = [(32, 149), (104, 153), (105, 158), (121, 156), (124, 166), (124, 171), (122, 173), (113, 178), (102, 181),
             (64, 181), (55, 172), (34, 157), (32, 155)]
I17_RAISED_ARM = [(190, 83), (231, 89), (231, 95), (219, 107), (215, 117), (219, 129), (220, 140), (220, 143), (203, 145),
              (189, 137), (183, 136), (184, 91)]
I17_SHOULDERS = [(159, 122), (165, 122), (165, 136), (169, 144), (191, 158), (207, 166), (216, 168), (216, 178), (219, 185),
             (219, 192), (212, 192), (198, 179), (193, 177), (188, 169), (177, 160), (169, 157), (157, 159), (158, 150),
             (155, 144), (154, 132), (158, 131)]
I17_UNDER_ARM = [(187, 197), (193, 197), (201, 203), (211, 207), (225, 220), (245, 228), (250, 233), (248, 261), (241, 271),
             (235, 271), (231, 267), (221, 255), (219, 249), (209, 235), (191, 218), (187, 205)]
I17_KILT = [(187, 279), (193, 279), (197, 287), (201, 287), (219, 302), (221, 321), (202, 334), (183, 362), (176, 362),
        (169, 354), (159, 345), (153, 336), (142, 331), (129, 330), (129, 324), (138, 317), (160, 307), (180, 291), (187, 290)]
I17_FEET = [(230, 337), (237, 338), (255, 364), (261, 375), (261, 383), (250, 391), (244, 391), (243, 393), (234, 396),
        (232, 399), (225, 400), (211, 399), (204, 392), (204, 389), (197, 385), (196, 379), (191, 375), (191, 369),
        (210, 354), (218, 351)]
I17_FEET2 = [(272, 359), (281, 360), (302, 380), (306, 391), (310, 394), (310, 402), (294, 402), (280, 398), (279, 386), (273, 372)]
I17_OVER_LEGS = [(382, 256), (395, 258), (403, 273), (415, 285), (426, 291), (426, 298), (419, 303), (425, 319), (425, 332),
             (429, 357), (404, 356), (393, 355), (387, 337), (374, 315), (374, 297), (368, 292), (357, 291), (356, 288),
             (352, 284), (348, 283), (346, 279), (346, 273), (366, 271), (377, 263)]
I17_AJAX_ARM = [(375, 82), (437, 86), (443, 114), (446, 116), (446, 119), (450, 124), (452, 126), (452, 133), (440, 134),
            (434, 134), (417, 128), (403, 127), (398, 117), (387, 106), (376, 91)]
I17_AJAX_LEGS = [(494, 269), (521, 269), (528, 279), (545, 296), (551, 307), (574, 329), (580, 347), (591, 356), (598, 366),
             (598, 370), (602, 371), (602, 377), (583, 377), (582, 373), (578, 374), (577, 377), (571, 377), (570, 374),
             (562, 374), (562, 370), (558, 366), (553, 365), (551, 362), (535, 363), (529, 355), (526, 346), (521, 341),
             (515, 339), (508, 341), (473, 341), (460, 346), (454, 346), (452, 331), (446, 320), (446, 312), (460, 297),
             (481, 283)]
I17_SNAKE_ARM = [(757, 70), (768, 70), (768, 76), (747, 91), (739, 99), (733, 99), (731, 95), (721, 81), (722, 74)]
I17_BEHIND = [(818, 212), (825, 212), (833, 219), (844, 224), (857, 227), (861, 230), (862, 240), (870, 259), (870, 270),
          (866, 274), (846, 272), (795, 262), (795, 253), (791, 244), (791, 236), (802, 228), (810, 218)]

# The spears, solid for their whole width where they cross the field (each long side on the outer edge of one of
# the shaft's two engraved lines); none where a hand grips them or they pass behind a shield.
# The left man's spear: the butt left of his fist, the shaft from fist to head, and the head's barbs and base
# (its point lies over the man behind, and keeps its outline there).
I17_SPEAR_A = [[(0, 143), (4, 143), (4, 147), (0, 147)],
               [(20, 145), (31, 145), (103, 150), (103, 155), (31, 150), (20, 149)],
               [(103, 150), (107, 150), (104, 147), (104, 146), (110, 147), (112, 148), (112, 158), (107, 159), (103, 159),
                (103, 158), (106, 156), (108, 155), (103, 155)]]
# The sliver of field between the left man's spear and the top of his forearm, by his fist.
I17_ARM_WEDGE = [(32, 151), (41, 151), (41, 154), (34, 154), (33, 152)]
# The second man's raised spear: butt to fist; fist to head (along the top of his helmet the shaft's lower line
# stays, as the helmet's own outline); the head, barbs and point.
I17_SPEAR_B = [[(85, 66), (86, 65), (103, 67), (169, 77), (169, 81), (94, 70), (86, 68), (85, 68)],
               [(191, 80), (208, 83), (276, 93), (276, 97), (257, 94), (257, 92), (254, 92), (247, 91), (239, 90), (233, 89), (232, 90), (208, 87),
                (191, 84)],
               [(276, 93), (281, 93), (279, 90), (279, 88), (283, 90), (309, 101), (309, 102), (283, 103), (276, 103),
                (276, 102), (279, 100), (282, 98), (282, 97), (276, 97)]]
# Ajax's spear: butt to fist, and fist to the crest of his helmet (the head lies over the crest).
I17_SPEAR_C = [[(267, 71), (268, 70), (282, 70), (353, 76), (353, 81), (285, 76), (268, 74), (267, 73)],
               [(374, 78), (415, 81), (436, 83), (436, 88), (400, 85), (374, 83)]]
# The snake shield-bearer's spear: head, shaft to the shield's rim, rim to fist, fist to the plate's edge.
I17_SPEAR_D = [[(612, 86), (632, 79), (634, 79), (641, 80), (645, 81), (645, 84), (643, 85), (641, 86), (639, 87),
                (637, 89), (631, 89), (626, 88), (612, 87)],
               [(645, 81), (659, 79), (670, 78), (666, 82), (653, 84), (645, 84)],
               [(718, 72), (750, 69), (770, 67), (770, 71), (718, 76)],
               [(797, 63), (832, 59), (900, 51), (900, 55), (808, 66), (797, 67)]]
# The right man's low spear: from his shaded leg to his fist, and on from the fist to the plate's edge.
I17_SPEAR_E = [[(797, 260), (856, 272), (864, 274), (864, 279), (820, 270), (797, 265)],
               [(888, 280), (895, 280), (900, 281), (900, 285), (894, 285), (888, 284)]]

# The gods enter the battle (Iliad 20).
# Inside the arc of the left goddess's veil, between it and her back.
I20_VEIL = [(28, 48), (95, 48), (95, 128), (115, 150), (40, 185), (18, 150)]
# The ruled cloud above the warrior's crest, the shield and the bearded god's arm.
I20_CLOUD = [(232, 0), (418, 0), (418, 37), (408, 39), (402, 41), (396, 44), (390, 46), (384, 48.5), (380, 51),
             (376, 53.5), (371, 56.5), (367, 59), (363.5, 62), (360, 65), (358, 69), (357, 73), (356, 77), (355.5, 81),
             (355.5, 90.5), (352, 90.5), (348, 89.5), (336, 89.5), (332, 92), (328, 91.5), (324, 92.5), (320, 92.5),
             (316, 94.5), (312, 97.5), (304, 99.5), (298, 99.5), (288, 101), (287, 70), (288, 55), (281, 36), (260, 33),
             (240, 34), (232, 30)]
# Between the bearded god's arm and his side, ruled.
I20_ARMGAP = [(377, 78.5), (386, 77.5), (391, 77.5), (390, 84), (388.5, 90), (387, 96.5), (376, 96.5), (375.5, 90),
              (376.5, 84)]
# Inside the bow: above the arrow (held a few px off the string, which the hole would otherwise eat); below the
# bow arm.
I20_BOW_TOP = [(739, 12), (786, 60), (786, 122), (690, 100), (680, 85), (690, 52), (703, 44), (720, 29), (733, 18)]
I20_BOW_LOW = [(715, 132), (782, 132), (782, 145), (735, 202), (722, 202)]
# The ruled ground: left, under the back foot (round the toes); the block between the legs.
I20_GROUND_L = [(15, 378), (141, 378), (141, 382), (141, 386), (138.5, 390), (137.5, 394), (136.5, 398), (135.5, 402),
                (136, 406.5), (143, 406.5), (143.5, 402.5), (145.5, 400.5), (147.5, 398), (149.5, 396), (150, 393),
                (151, 390), (154, 386), (157.5, 382), (160, 378), (236, 378), (236, 355), (270, 355), (270, 370),
                (295, 370), (301, 384), (313, 398), (320, 410), (324, 420), (336, 431), (348, 441), (350, 443), (15, 443)]
# The warrior's back foot, where it reaches into the ruled ground: filled out to its contours.
I20_TOES = [(143, 382), (154, 382), (150, 390), (147, 396), (143, 402), (139, 404), (138.5, 398), (140, 390)]
# Between the front shin and the sandalled leg, below the hem.
I20_GROUND_M = [(318, 315.5), (371, 315.5), (371, 325), (376, 345), (384, 361), (384, 368), (385, 380), (382, 396), (380, 430),
                (368, 432), (357, 422), (349, 408), (341, 388), (332, 368), (324, 339), (321, 320), (319, 316.5)]
# The ruled and hatched shadow left of the god's striding leg, below the hanging cloth.
I20_SHADE = [(386, 366), (388, 368.5), (388, 380), (386.5, 394), (382, 394), (385, 380)]
# The hatched end of cloth hanging behind the youth's near leg, below his far leg: solid, its fold lines and
# hatching kept.
I20_CLOTH = [(376, 312), (400, 311), (402.5, 316), (402, 323), (399.5, 330), (396, 338), (392.5, 347), (390.5, 355),
             (389.5, 363), (388, 364.5), (385, 361), (383, 356), (381.5, 351), (378, 345.5), (374.5, 340), (372.5, 333),
             (373.5, 325), (375.5, 315)]
# The youth's far leg, hatched, reaching back behind the warrior's knee from his hip: solid inside its wavy upper
# contour, its rising contour to the hip, the near leg (x 400) and its lower line (y 311-313); its ruling kept.
I20_FAR_LEG = [(307.5, 301), (315, 299.5), (325, 297), (335, 293.5), (340, 291), (350, 291), (360, 292.5), (366, 292.5),
               (371, 290.5), (374.5, 286.5), (381, 276.5), (389, 263.5), (395.5, 254), (398.5, 250.5), (398.5, 310),
               (310, 310), (308, 306)]
# Under the central goddess's hem, left of her foot.
I20_GROUND_C = [(411, 382), (414, 384), (430, 387), (450, 394), (463, 399), (465, 418), (411, 418)]
# Ruled shading right of her drapery, and right of the staff. (The fine strokes that shade the central goddess's
# veil stay: a shaded part keeps its hatching.)
I20_FAINT = [[(510, 356), (550, 356), (550, 395), (492, 395), (500, 380)],
             [(603, 206), (629, 206), (682, 266), (603, 266)], [(641, 206), (700, 206), (700, 266), (694, 266)]]   # each side of the staff
# The ruled sky crossed by the long staff: the ruling goes, the staff stays whole.
I20_STAFF_SKY = [(603, 206), (700, 206), (700, 266), (603, 266)]
# The right-hand group: under the runner's outstretched leg; the cloud they stand on (its right half is
# dashed: filled along its scallops).
I20_UNDER_LEG = [(869, 360), (880, 362), (890, 367), (896, 374), (896, 380), (870, 379), (868, 370)]
# The runner's outstretched leg runs off the plate's edge, and his back leg is outlined faintly: fill both.
I20_RUN_LEG = [(858, 346), (866, 348), (876, 350), (884, 354), (891, 358), (899, 362), (899, 371), (895, 368), (890, 364),
               (883, 361), (876, 358), (868, 355), (860, 353)]
I20_BACK_LEG = [(840, 358), (852, 351), (858, 362), (862, 374), (862, 386), (856, 386), (849, 374), (840, 364)]
I20_CLOUD_R = [(812, 398), (826, 394), (832, 388), (836, 382), (842, 380), (850, 382), (856, 388), (859, 393), (863, 389),
               (868, 385), (876, 383.5), (884, 386.5), (887, 392), (886, 398), (880, 400), (876, 402), (874, 408), (868, 411),
               (860, 413), (852, 412), (846, 407), (842, 403), (836, 404), (812, 408)]
# A dashed puff of cloud behind the runner holds no one: it goes.
I20_PUFF = [(864, 300), (900, 300), (900, 350), (885, 347), (870, 340), (863, 328)]
# The owner's marks (seventh pass). Gaps of field shut in among the figures: opened by a flood that stops at the
# engraved lines and may not leave its outline ('holes'), or by hand where the gap is a sliver ('open').
# Above the left goddess's spear, under her veil, behind her back.
I20_VEIL_TOP = [(55, 44), (112, 40), (112, 52), (92, 76), (58, 60)]
# Her spear between that gap and the field below it: the two floods would take it with them, so it comes back as
# drawn.
I20_SPEAR_KEEP = [(39.3, 54.3), (50.7, 51.7), (104.7, 78.7), (97.3, 83.3)]
# Where the spear meets her back it passes too close to her body to show as a loose line: solid there, its
# lines cut through it.
I20_SPEAR_END = [(83.5, 68.4), (92.5, 72.9), (91.5, 80.1), (82.5, 75.6)]
# Behind the warrior's helmet: between his hair, the raised cheek-piece and the spear.
I20_NAPE = [(213, 116), (239, 115), (239, 143), (213, 143)]
# Among the hair strands at his back.
I20_STRANDS = [(192, 166), (203, 164), (207, 172), (207, 192), (199, 192), (193, 178)]
# Between the warrior's side and the rim of his shield, above the hatched corner.
I20_RIM_GAP = [(281.5, 187), (286, 187.5), (300, 211), (290, 213), (283, 224), (281.5, 224)]
# Under the shield: round the hanging cloth ends, down to the youth's far leg.
I20_UNDER_SHIELD = [(292, 236), (306, 232), (330, 228), (360, 225), (398, 211), (398, 249), (395, 252), (388, 262),
                    (380, 275), (373, 285), (370, 289), (360, 291), (340, 289.5), (325, 295.5), (309, 299.5), (300, 278),
                    (292, 252)]
# Under the archer's bow arm, above her veil.
I20_UNDER_ARM = [(672, 111), (690, 116), (712, 123), (730, 130), (742, 130), (742, 136), (716, 134), (705, 134.5),
                 (690, 139.5), (679, 142), (666, 137), (670, 120)]
# Right of the runner's companion's leg, under the runner's back leg, above the cloud.
I20_LEG_GAP = [(833, 356), (838, 358), (856, 374), (857, 384), (850, 386), (845, 381.5), (836, 379), (833, 378.5)]
# Under the line below the bearded god's spear, above the central goddess's head, left of the staff.
I20_UNDER_SPEAR = [(472, 95), (474.6, 94.3), (476, 93.6), (492, 93.6), (493, 94.6), (499.5, 95), (500.5, 94), (503, 93.4),
                   (506, 92.4), (518, 92.3), (519.5, 93.5), (520.5, 94.5), (521.5, 95.5), (522, 97), (522, 99.3),
                   (513, 99.3), (512.5, 98.4), (505.5, 98.4), (503.5, 99.3), (495, 99.3), (494.5, 98.4), (480, 98.4),
                   (479.5, 99.4), (471.5, 99.4), (471.5, 95.5)]
# Between his beard and the blade's edge, down to his hand.
I20_BEARD_GAP = [(483, 63.5), (490.5, 63.5), (490, 65), (488, 66), (486, 67), (485, 68), (483, 69), (483, 72), (482, 73),
                 (482, 76), (481, 77.5), (480, 79), (479, 80.5), (479, 81), (478, 82), (477, 83), (476, 84.4),
                 (475, 85.5), (466.5, 85.5), (467, 82), (470, 81), (471, 80), (473, 79), (474, 78), (475, 77), (476, 76),
                 (477, 74), (477, 73), (478, 72), (478, 69), (479, 68), (480, 67), (481, 66), (482, 65)]
# Between the youth's thigh and the goddess's drapery behind him.
I20_THIGH_GAP = [(447, 244), (456, 232), (459, 234), (460, 254), (446, 254)]
# Under the warrior's chin, and the sliver between his face and the shield rim.
I20_CHIN = [(277.5, 132.5), (282, 132.5), (281, 134.5), (280, 136.5), (279, 138), (278.6, 141.5), (270.6, 141.5),
            (270.6, 137.5), (271.5, 135.5), (273, 134.3), (276.5, 133.5)]
# Under the archer's chin, above her arrow (open to the field on the right).
I20_ARCHER_CHIN = [(670.5, 86.5), (679, 86), (681, 85), (684, 84.5), (692, 84.5), (692, 95.5), (688, 95), (683, 94),
                   (678, 92.5), (674.5, 91.3), (671, 90), (670, 88.5)]
# Each side of her bowstring where it runs from her hand up behind her hair.
I20_STRING_L = [(639.5, 70.5), (644.5, 70.5), (645.6, 72.4), (644.8, 74), (643.5, 75.4), (642.6, 76.2), (641.5, 75),
                (640.5, 73)]
I20_STRING_R = [(650, 74.2), (652.5, 74.2), (654.3, 75.3), (654.3, 76.5), (653.3, 77.5), (652.3, 78.5), (651.3, 79.5),
                (649.6, 80.4), (645.4, 80.4), (644.3, 79.5), (644.3, 78.4), (646.3, 77.4), (647.4, 76.4), (648.3, 75.4),
                (649.3, 74.5)]
# Between the warrior's back thigh and the hanging end below his kilt, open to the field below.
I20_TASSEL_GAP = [(268, 310.5), (270, 311), (271, 312), (272, 313), (273, 314), (274, 315), (275, 316), (274, 317), (274, 318),
                  (273, 319), (272, 320), (271, 321), (269, 322), (268, 323), (269, 324), (269, 325), (268, 326),
                  (268, 327), (267, 328), (266, 329), (266, 330), (265, 331), (265, 332), (264, 333), (264, 339),
                  (257, 339), (257, 337), (258, 335), (259, 333), (260, 331), (261, 329), (262, 327), (263, 325),
                  (264, 322), (265, 320), (266, 316), (267, 313), (268, 311)]
# The stubs of the ground ruling left along the warrior's front shin and heel, and right of the shin: rubbed out up
# to its contour.
I20_SHIN_L = [(296, 366), (299, 370), (301, 372), (302, 374), (304, 376), (306, 378), (307, 380), (308, 382), (309, 384),
              (311, 386), (312, 388), (313, 390), (314.5, 392), (316, 394), (317.5, 396), (319, 398), (321, 400.5),
              (322, 402), (323.5, 404), (325, 406), (325.5, 408), (326, 410), (326, 412), (325, 414), (324.5, 416),
              (324, 419), (324, 422.5), (329, 424.4), (334, 424.6), (335, 426), (336, 428), (337, 429), (338, 430),
              (339, 431), (340, 432.5), (341.5, 434), (343, 435), (344.5, 436.5), (346, 438), (348, 439), (350, 440),
              (352, 441), (355, 442), (355, 443), (340, 443), (330, 434), (318, 422), (314, 411), (308, 400),
              (296, 386), (290, 372)]
I20_SHIN_R = [(331, 366), (333, 372), (333.5, 376), (334.5, 380), (336.5, 384), (337.5, 388), (338.5, 392), (339.5, 394.5),
              (340.5, 397.5), (342.5, 401), (345, 405), (346, 407.5), (350, 408), (372, 408), (372, 366)]
# The archer's bowstring between the slivers each side of it (I20_STRING_L, I20_STRING_R): a thin solid strip. Where it lies close to her hand or her hair its ink
# is lifted, so the strip shows pale (a line that close to a body is cut dark into it); in the middle, clear of
# both, the ink itself stays and shows pale.
I20_STRING = [(649.8, 75.4), (643.3, 79.9), (640.7, 76.1), (647.2, 71.6)]
I20_STRING_INK = [[(640.7, 76.1), (644.5, 73.5), (644.5, 78.6), (643.3, 79.9)],
                  [(644.5, 73.4), (647.2, 71.6), (649.2, 74.5), (644.5, 74.5)]]
# The same stubs each side of the youth's sandalled foot.
I20_SANDAL_L = [(378, 387), (390, 389), (390, 397.5), (389, 400.5), (388, 401.5), (387, 402.5), (386, 403.5), (385, 404.5),
                (384, 406.5), (383, 407.5), (383.5, 408.5), (384, 409.5), (385, 410.5), (386, 411.5), (386.5, 413),
                (387, 414.5), (388, 415.5), (388.5, 417), (389.5, 419.5), (390, 423.5), (391, 427), (379, 430)]
I20_SANDAL_R = [(407.3, 392.5), (415, 392.5), (415, 412.5), (410.3, 412.5), (410.3, 411.2), (408.2, 410.5), (408, 404.5),
                (407.3, 400)]
# The hatched corner between the warrior's side and his shield rim: solid, its hatching kept.
I20_RHOMB_FILL = [(288, 213), (296, 210), (307, 221), (306, 232), (301, 238), (292, 233), (285, 224)]
# The row of ships along the foot of the plate runs off its bottom edge: shut it there for the flood.
I20_SHIPS_EDGE = [(636, 442), (899, 442), (899, 418)]
# The shafts where they cross the field, solid from outer line to outer line: the left goddess's spear (veil to
# hand; hand to the field pocket under the warrior's crest), the staff from the goddess's hand to its knob, and
# the archer's arrow (nock to bow; hand to point).
I20_SPEAR_THIN = [[(46, 50), (92, 75), (92, 80), (46, 57)],
                  [(154, 108), (162, 112), (214, 141), (222, 143), (222, 149), (214, 145), (174, 124), (154, 113)]]
I20_STAFF_THIN = [[(628, 209), (636, 209), (708, 284), (713, 285), (715, 286), (713, 288), (712, 289), (711, 291),
                   (710, 292), (707, 293), (705, 293), (706, 288)]]
I20_ARROW_THIN = [[(674, 93), (768, 120), (768, 125), (740, 117), (674, 95)],
                  [(784, 126), (789, 127), (790, 127), (791, 125), (793, 125), (795, 127), (801, 132), (806, 134),
                   (806, 135), (800, 134), (790, 134), (789, 131), (784, 130)]]
# Under the warrior's jaw, between the jaw line, the collar and the shield's rim: field.
I20_THROAT = [(269, 142), (278, 142), (278, 144), (277, 145), (277, 147), (268, 147), (267, 146), (262, 146),
              (261, 145), (261, 143), (268, 143)]
# Outside the shield's rim at top left, the scraps between the sky's ruling and the rim.
I20_RIM_SCRAPS = [(296, 92), (328, 92), (326, 93), (323, 94), (320, 95), (317, 96), (315, 97), (313, 98), (311, 99),
                  (310, 100), (308, 101), (307, 102), (305, 103), (303, 104), (302, 105), (301, 106), (296, 106)]

# The ruled sky, as 'open' outlines: traced by machine from a flood that runs through the ruling and stops at
# the engraved contours, 1 px short of them (a few outlines pass round a figure and back, to leave it out).
I08_SKY = [
    [(323.5, 3.5), (322.5, 4.5), (289.5, 4.5), (287.5, 8.5), (294.5, 8.5), (294.5, 11.5), (280.5, 11.5),
     (278.5, 13.5), (273.5, 14.5), (274.5, 16.5), (281.5, 16.5), (282.5, 20.5), (270.5, 19.5), (270.5, 18.5),
     (252.5, 19.5), (252.5, 23.5), (254.5, 23.5), (254.5, 27.5), (250.5, 27.5), (248.5, 29.5), (247.5, 32.5),
     (249.5, 32.5), (249.5, 36.5), (242.5, 35.5), (234.5, 39.5), (236.5, 40.5), (236.5, 44.5), (226.5, 44.5),
     (223.5, 46.5), (212.5, 47.5), (212.5, 48.5), (201.5, 47.5), (201.5, 46.5), (192.5, 44.5), (192.5, 49.5),
     (197.5, 49.5), (197.5, 53.5), (189.5, 53.5), (187.5, 56.5), (185.5, 56.5), (184.5, 58.5), (189.5, 58.5),
     (189.5, 61.5), (176.5, 61.5), (176.5, 62.5), (172.5, 62.5), (169.5, 64.5), (160.5, 64.5), (160.5, 63.5),
     (152.5, 63.5), (147.5, 60.5), (126.5, 59.5), (128.5, 81.5), (127.5, 81.5), (127.5, 84.5), (125.5, 84.5),
     (125.5, 88.5), (128.5, 88.5), (128.5, 87.5), (143.5, 88.5), (146.5, 86.5), (153.5, 86.5), (152.5, 84.5),
     (147.5, 84.5), (147.5, 81.5), (154.5, 81.5), (155.5, 84.5), (162.5, 83.5), (165.5, 80.5), (171.5, 78.5),
     (171.5, 76.5), (164.5, 77.5), (164.5, 73.5), (183.5, 73.5), (183.5, 72.5), (188.5, 71.5), (189.5, 69.5),
     (182.5, 69.5), (183.5, 65.5), (200.5, 66.5), (201.5, 72.5), (205.5, 72.5), (207.5, 74.5), (209.5, 74.5),
     (209.5, 71.5), (214.5, 71.5), (214.5, 69.5), (217.5, 68.5), (217.5, 65.5), (227.5, 65.5), (229.5, 74.5),
     (219.5, 74.5), (219.5, 75.5), (221.5, 75.5), (221.5, 77.5), (228.5, 78.5), (228.5, 81.5), (219.5, 81.5),
     (219.5, 83.5), (216.5, 83.5), (216.5, 84.5), (220.5, 84.5), (220.5, 82.5), (224.5, 82.5), (224.5, 85.5),
     (226.5, 84.5), (246.5, 85.5), (246.5, 89.5), (241.5, 89.5), (241.5, 90.5), (247.5, 93.5), (253.5, 93.5),
     (253.5, 99.5), (256.5, 101.5), (256.5, 104.5), (258.5, 104.5), (258.5, 107.5), (255.5, 107.5), (255.5, 110.5),
     (253.5, 112.5), (252.5, 124.5), (251.5, 124.5), (251.5, 129.5), (249.5, 133.5), (252.5, 134.5), (253.5, 137.5),
     (256.5, 138.5), (256.5, 146.5), (257.5, 146.5), (258.5, 141.5), (264.5, 141.5), (263.5, 145.5), (267.5, 153.5),
     (266.5, 159.5), (306.5, 160.5), (306.5, 162.5), (310.5, 162.5), (310.5, 165.5), (311.5, 163.5), (314.5, 163.5),
     (314.5, 162.5), (321.5, 162.5), (325.5, 164.5), (326.5, 163.5), (337.5, 163.5), (338.5, 168.5), (344.5, 169.5),
     (349.5, 172.5), (349.5, 176.5), (343.5, 176.5), (343.5, 178.5), (340.5, 179.5), (341.5, 181.5), (362.5, 182.5),
     (361, 170), (359, 150), (358, 130), (357.5, 125.5), (352, 124.5), (346.5, 124.5), (344.5, 121.5),
     (336.5, 121.5), (328.5, 122.5), (328.5, 124.5), (321.5, 124.5), (321.5, 122.5), (311.5, 122.5), (311.5, 119.5),
     (316.5, 119.5), (316.5, 113.5), (313.5, 113.5), (313.5, 110.5), (309.5, 111.5), (307.5, 106.5), (306.5, 108.5),
     (303.5, 108.5), (303.5, 109.5), (297.5, 108.5), (297.5, 101.5), (299.5, 101.5), (300.5, 99.5), (303.5, 99.5),
     (307.5, 103.5), (308.5, 99.5), (307.5, 97.5), (305.5, 97.5), (305.5, 94.5), (308.5, 94.5), (309.5, 92.5),
     (320.5, 90.5), (322.5, 89.5), (322.5, 86.5), (334.5, 87.5), (336.5, 85.5), (346.5, 83.5), (346.5, 82.5),
     (339.5, 82.5), (339.5, 79.5), (346.5, 79.5), (346.5, 74.5), (342.5, 74.5), (342.5, 58.5), (370.5, 59.5),
     (367.5, 57.5), (367.5, 53.5), (366.5, 54.5), (356.5, 54.5), (356.5, 53.5), (345.5, 54.5), (345.5, 51.5),
     (353.5, 51.5), (354.5, 46.5), (348.5, 46.5), (348.5, 43.5), (362.5, 42.5), (362.5, 33.5), (368.5, 33.5),
     (368.5, 32.5), (389.5, 33.5), (388.5, 39.5), (390.5, 40.5), (406.5, 41.5), (406.5, 36.5), (400.5, 36.5),
     (400.5, 33.5), (407.5, 33.5), (408.5, 30.5), (413.5, 28.5), (414.5, 24.5), (430.5, 24.5), (430.5, 27.5),
     (423.5, 27.5), (423.5, 29.5), (429.5, 29.5), (429.5, 30.5), (433.5, 30.5), (433.5, 27.5), (431.5, 27.5),
     (431.5, 23.5), (420.5, 23.5), (420.5, 20.5), (417.5, 19.5), (418.5, 14.5), (414.5, 14.5), (413.5, 11.5),
     (412.5, 12.5), (385.5, 12.5), (385.5, 9.5), (392.5, 9.5), (392.5, 4.5), (391.5, 5.5), (352.5, 5.5),
     (353.5, 7.5), (352.5, 12.5), (347.5, 11.5), (347.5, 13.5), (343.5, 13.5), (343.5, 12.5), (334.5, 12.5),
     (334.5, 9.5), (340.5, 9.5), (337.5, 7.5), (337.5, 4.5), (323.5, 4.5), (323.5, 3.5), (321.5, 21.5),
     (323.5, 24.5), (324.5, 23.5), (337.5, 24.5), (337.5, 27.5), (329.5, 27.5), (327.5, 29.5), (328.5, 36.5),
     (305.5, 37.5), (305.5, 34.5), (316.5, 34.5), (316.5, 31.5), (313.5, 30.5), (312.5, 24.5), (317.5, 24.5),
     (317.5, 21.5), (321.5, 21.5), (323.5, 3.5), (323.5, 3.5), (303.5, 49.5), (304.5, 50.5), (303.5, 56.5),
     (305.5, 57.5), (305.5, 59.5), (307.5, 58.5), (316.5, 58.5), (316.5, 59.5), (317.5, 58.5), (328.5, 58.5),
     (328.5, 61.5), (317.5, 61.5), (317.5, 62.5), (300.5, 61.5), (299.5, 64.5), (294.5, 64.5), (293.5, 60.5),
     (288.5, 58.5), (288.5, 55.5), (290.5, 54.5), (289.5, 50.5), (291.5, 50.5), (291.5, 48.5), (295.5, 48.5),
     (297.5, 50.5), (303.5, 49.5), (323.5, 3.5)],
    [(252.5, 11.5), (251.5, 11.5), (251.5, 15.5), (253.5, 14.5), (258.5, 15.5), (258.5, 13.5), (269.5, 12.5),
     (269.5, 11.5)],
    [(183.5, 91.5), (178.5, 93.5), (178.5, 94.5), (182.5, 94.5), (182.5, 97.5), (176.5, 97.5), (176.5, 98.5),
     (168.5, 97.5), (168.5, 98.5), (162.5, 99.5), (163.5, 104.5), (149.5, 104.5), (149.5, 109.5), (153.5, 110.5),
     (153.5, 108.5), (157.5, 108.5), (157.5, 111.5), (154.5, 111.5), (154.5, 112.5), (157.5, 114.5), (160.5, 124.5),
     (161.5, 124.5), (162.5, 132.5), (164.5, 132.5), (164.5, 135.5), (162.5, 135.5), (161.5, 141.5), (164.5, 141.5),
     (164.5, 142.5), (165.5, 141.5), (178.5, 141.5), (174.5, 137.5), (174.5, 127.5), (179.5, 119.5), (179.5, 116.5),
     (182.5, 116.5), (187.5, 112.5), (186.5, 110.5), (182.5, 110.5), (182.5, 107.5), (191.5, 108.5), (192.5, 106.5),
     (195.5, 105.5), (195.5, 104.5), (190.5, 104.5), (190.5, 103.5), (182.5, 103.5), (182.5, 100.5), (194.5, 100.5),
     (194.5, 101.5), (199.5, 100.5), (199.5, 98.5), (197.5, 98.5), (197.5, 95.5), (195.5, 95.5), (195.5, 91.5)],
    [(43.5, 110.5), (42.5, 110.5), (42.5, 114.5), (43.5, 114.5), (42.5, 123.5), (45.5, 123.5), (45.5, 122.5),
     (52.5, 123.5), (52.5, 126.5), (45.5, 126.5), (45.5, 138.5), (55.5, 138.5), (55.5, 139.5), (58.5, 139.5),
     (60.5, 141.5), (65.5, 141.5), (65.5, 142.5), (69.5, 142.5), (69.5, 139.5), (78.5, 139.5), (78.5, 142.5),
     (71.5, 142.5), (71.5, 143.5), (77.5, 143.5), (77.5, 144.5), (86.5, 146.5), (86.5, 149.5), (76.5, 148.5),
     (77.5, 155.5), (79.5, 156.5), (100.5, 156.5), (100.5, 150.5), (91.5, 151.5), (91.5, 143.5), (87.5, 143.5),
     (87.5, 140.5), (92.5, 141.5), (92.5, 135.5), (91.5, 135.5), (92.5, 129.5), (89.5, 129.5), (88.5, 120.5),
     (77.5, 120.5), (77.5, 117.5), (82.5, 117.5), (82.5, 116.5), (86.5, 117.5), (87.5, 116.5), (86.5, 111.5)],
    [(46.5, 141.5), (45.5, 143.5), (48.5, 143.5), (53.5, 147.5), (75.5, 148.5), (75.5, 147.5), (70.5, 147.5),
     (70.5, 146.5), (58.5, 145.5), (58.5, 144.5)],
    [(91.5, 183.5), (88.5, 184.5), (88.5, 188.5), (85.5, 188.5), (85.5, 192.5), (87.5, 192.5), (89.5, 187.5),
     (92.5, 185.5), (102.5, 185.5), (106.5, 187.5), (106.5, 183.5)],
    [(96.5, 188.5), (93.5, 189.5), (91.5, 192.5), (91.5, 194.5), (95.5, 194.5), (95.5, 197.5), (90.5, 197.5),
     (90.5, 202.5), (78.5, 202.5), (77.5, 198.5), (71.5, 199.5), (71.5, 203.5), (82.5, 203.5), (82.5, 206.5),
     (66.5, 207.5), (66.5, 209.5), (78.5, 208.5), (78.5, 211.5), (66.5, 212.5), (66.5, 217.5), (73.5, 217.5),
     (73.5, 214.5), (76.5, 214.5), (76.5, 213.5), (95.5, 213.5), (95.5, 214.5), (109.5, 213.5), (106.5, 207.5),
     (106.5, 204.5), (105.5, 204.5), (105.5, 192.5), (102.5, 192.5), (101.5, 189.5)],
    [(89.5, 217.5), (88.5, 217.5), (88.5, 221.5), (106.5, 222.5), (104.5, 220.5), (95.5, 219.5), (94.5, 217.5)],
    [(107.5, 222.5), (106.5, 222.5), (106.5, 227.5), (110.5, 227.5), (110.5, 232.5), (118.5, 232.5), (111.5, 224.5)],
    [(118.5, 258.5), (116.5, 262.5), (116.5, 267.5), (114.5, 267.5), (114.5, 271.5), (110.5, 271.5), (110.5, 275.5),
     (106.5, 276.5), (106.5, 280.5), (102.5, 280.5), (102.5, 285.5), (95.5, 285.5), (95.5, 290.5), (99.5, 289.5),
     (100.5, 287.5), (108.5, 283.5), (116.5, 275.5), (119.5, 269.5), (120.5, 263.5), (121.5, 263.5), (121.5, 259.5),
     (122.5, 259.5), (122.5, 258.5)],
    [(126.5, 263.5), (125.5, 264.5), (127.5, 264.5), (127.5, 267.5), (124.5, 267.5), (122.5, 271.5), (122.5, 273.5),
     (125.5, 273.5), (125.5, 276.5), (119.5, 276.5), (119.5, 280.5), (116.5, 280.5), (116.5, 282.5), (113.5, 283.5),
     (113.5, 285.5), (109.5, 286.5), (109.5, 292.5), (106.5, 292.5), (106.5, 289.5), (105.5, 289.5), (104.5, 290.5),
     (105.5, 294.5), (94.5, 295.5), (95.5, 299.5), (85.5, 300.5), (85.5, 301.5), (72.5, 301.5), (72.5, 302.5),
     (75.5, 302.5), (76.5, 304.5), (79.5, 304.5), (82.5, 310.5), (87.5, 310.5), (87.5, 314.5), (82.5, 314.5),
     (82.5, 318.5), (80.5, 319.5), (80.5, 324.5), (76.5, 324.5), (75.5, 326.5), (73.5, 326.5), (73.5, 329.5),
     (67.5, 329.5), (61.5, 336.5), (54.5, 337.5), (54.5, 338.5), (40.5, 338.5), (40.5, 337.5), (36.5, 337.5),
     (32.5, 335.5), (31.5, 338.5), (36.5, 338.5), (36.5, 341.5), (21.5, 343.5), (21.5, 344.5), (24.5, 344.5),
     (24.5, 348.5), (21.5, 348.5), (21.5, 350.5), (24.5, 350.5), (24.5, 353.5), (21.5, 353.5), (21.5, 354.5),
     (71.5, 352.5), (71.5, 359.5), (72.5, 359.5), (72.5, 355.5), (78.5, 355.5), (78.5, 350.5), (82.5, 350.5),
     (82.5, 345.5), (75.5, 345.5), (75.5, 342.5), (86.5, 342.5), (86.5, 345.5), (93.5, 345.5), (93.5, 339.5),
     (101.5, 339.5), (101.5, 341.5), (107.5, 340.5), (106.5, 333.5), (91.5, 334.5), (91.5, 330.5), (107.5, 329.5),
     (107.5, 332.5), (114.5, 332.5), (115.5, 330.5), (119.5, 330.5), (120.5, 335.5), (121.5, 335.5), (121.5, 332.5),
     (123.5, 332.5), (123.5, 327.5), (116.5, 327.5), (116.5, 323.5), (124.5, 323.5), (124.5, 326.5), (131.5, 326.5),
     (131.5, 321.5), (133.5, 321.5), (133.5, 317.5), (135.5, 317.5), (133.5, 313.5), (129.5, 313.5), (129.5, 316.5),
     (126.5, 316.5), (126.5, 313.5), (125.5, 313.5), (125.5, 310.5), (127.5, 307.5), (126.5, 301.5), (133.5, 301.5),
     (134.5, 299.5), (143.5, 300.5), (143.5, 298.5), (139.5, 296.5), (139.5, 292.5), (134.5, 292.5), (134.5, 289.5),
     (137.5, 289.5), (137.5, 288.5), (132.5, 288.5), (132.5, 285.5), (135.5, 285.5), (135.5, 283.5), (130.5, 282.5),
     (130.5, 279.5), (132.5, 279.5), (132.5, 275.5), (129.5, 274.5), (129.5, 266.5), (128.5, 266.5), (128.5, 263.5)],
    [(70.5, 305.5), (68.5, 306.5), (68.5, 310.5), (73.5, 310.5), (73.5, 320.5), (66.5, 320.5), (66.5, 325.5),
     (72.5, 323.5), (78.5, 316.5), (78.5, 310.5), (75.5, 307.5), (72.5, 307.5)],
    [(477.5, 315.5), (476.5, 315.5), (476.5, 320.5), (477.5, 319.5), (483.5, 320.5), (483.5, 323.5), (437.5, 323.5),
     (437.5, 319.5), (432.5, 319.5), (432.5, 321.5), (430.5, 321.5), (430.5, 324.5), (437.5, 324.5), (437.5, 328.5),
     (428.5, 328.5), (428.5, 337.5), (426.5, 337.5), (426.5, 342.5), (433.5, 342.5), (433.5, 345.5), (422.5, 345.5),
     (422.5, 342.5), (415.5, 342.5), (415.5, 359.5), (419.5, 359.5), (420.5, 353.5), (454.5, 353.5), (454.5, 352.5),
     (484.5, 353.5), (484.5, 359.5), (488.5, 359.5), (488.5, 354.5), (496.5, 354.5), (496.5, 353.5), (510.5, 354.5),
     (510.5, 359.5), (514.5, 359.5), (514.5, 354.5), (521.5, 354.5), (521.5, 355.5), (537.5, 354.5), (539.5, 355.5),
     (539.5, 359.5), (546.5, 359.5), (546.5, 355.5), (625.5, 356.5), (625.5, 354.5), (618.5, 354.5), (618.5, 352.5),
     (616.5, 352.5), (614.5, 349.5), (607.5, 349.5), (607.5, 345.5), (609.5, 344.5), (603.5, 343.5), (603.5, 339.5),
     (606.5, 339.5), (606.5, 333.5), (607.5, 333.5), (607.5, 327.5), (601.5, 326.5), (601.5, 323.5), (606.5, 323.5),
     (606.5, 321.5), (603.5, 321.5), (603.5, 320.5), (599.5, 320.5), (599.5, 321.5), (573.5, 320.5), (573.5, 321.5),
     (582.5, 321.5), (582.5, 324.5), (572.5, 325.5), (572.5, 323.5), (571.5, 324.5), (558.5, 324.5), (558.5, 321.5),
     (565.5, 321.5), (565.5, 320.5), (493.5, 319.5), (493.5, 318.5), (483.5, 319.5), (483.5, 315.5)],
]
# The plate's frame, at both sides.
I08_FRAME = [(0, 0, 21, 360), (896, 0, 900, 360)]
# Stars left in the open sky, off for the flood (they come back as line: I08_STARS_KEPT), and ruled strokes left
# under the horses.
I08_STARS = [(324, 0, 353, 13), (413, 5, 427, 16), (313, 24, 327, 36), (289, 50, 305, 64), (297, 100, 307, 109),
             (108, 331, 127, 350), (126, 298, 142, 315), (150, 334, 164, 348), (480, 314, 598, 322), (440, 354, 598, 360),
             (66, 104, 83, 109), (74, 115, 84, 119), (163, 76, 173, 80), (592, 322, 607, 327)]
# The ruled sky in front of the far horses' muzzles.
I08_MUZZLE_SKY = [(330, 20), (415, 20), (415, 26), (406, 30), (404, 36), (395, 37), (385, 35.5), (375, 36), (369, 39),
                  (366, 44), (366, 58), (345, 60), (330, 58)]
# Ruled sky shut in under the first Hora's arm, beside the third Hora's raised hand.
I08_HAND_GAP = [(172, 97), (185, 92), (193, 89), (197, 89), (197, 99), (194, 103), (188, 109), (184, 114), (172, 114)]
# Ruled sky inside the third Hora's bent arm, beside her face.
I08_ARM_GAP = [(207.5, 113), (209, 120), (209.5, 127), (208.5, 133), (195, 130.5)]
# The near wheel below its beam: the blank paper in its three openings. The far wheel seen through them (its
# rim, spoke and the ruled shading round them) stays solid with its strokes.
I08_WHEEL = [[(758, 312.5), (755, 316), (752, 319), (750, 322), (747, 325), (745, 328), (744, 331), (742, 334), (741, 337),
              (746, 340.5), (753.5, 340.5), (761.5, 337), (767.5, 334), (769.5, 331), (771.5, 328), (772.5, 325),
              (772.5, 322), (771.5, 319), (769.5, 316), (762.5, 312.5)],
             [(745, 300.5), (741, 303), (738, 305), (735, 307), (733, 309), (731, 311), (729, 313), (728, 315), (727, 317),
              (727, 319), (728, 320.5), (730.5, 320.5), (734.5, 319), (738.5, 317), (742.5, 315), (745.5, 313),
              (747.5, 311), (750.5, 309), (752.5, 307), (753.5, 305), (752.5, 303), (745.5, 300.5)],
             [(803, 301.5), (803, 305), (802, 308), (801, 311), (800, 314), (799, 317), (798, 320), (796, 323), (796, 325.5),
              (798.5, 325.5), (803.5, 323), (805.5, 320), (806.5, 317), (807.5, 314), (808.5, 311), (808.5, 308),
              (809.5, 305), (809.5, 301.5)],
             [(778, 301.5), (778, 305), (777, 306), (777, 307), (778, 308), (779, 309), (780, 310.5), (785.5, 310.5),
              (787.5, 309), (788.5, 308), (789.5, 307), (789.5, 306), (790.5, 305), (790.5, 304), (791.5, 303),
              (791.5, 301.5)]]
# The ruled ground between the hind hooves, and beyond the last hoof.
I08_HOOVES = [[(657, 310), (663, 312.5), (670, 316), (675, 320), (678, 325), (682, 331), (686, 340), (689, 348), (688, 352),
               (668, 352), (666, 345), (665, 333), (661, 322)],
              [(700, 345), (707, 346), (714, 345), (716, 356), (700, 356)]]
# The far wheel's crescent between the band and the near wheel, and the far hoof below it (open to the ground). The
# far hind leg (the ruled band from the horse's rump to the wheel), its hoof and the far wheel keep their ruling, as
# engraved: a shaded part keeps its hatching.
I08_FAR_WHEEL = [(698, 270), (705, 263), (712, 259), (713, 300), (715, 330), (714, 342), (706, 343), (701, 337),
                 (699, 325), (696, 310), (695, 290)]
# The ruled sky at the hooves' feet, which shuts the gaps between them.
I08_UNDER_HOOVES = [(596, 345), (708, 345), (708, 360), (596, 360)]
# The sky shut in between the far leg, the tail and the far wheel (unruled; the flood is held to this outline).
I08_UNDER_TAIL = [(630, 251), (650, 257), (670, 262), (690, 262), (699, 262), (699, 300), (690, 300)]
# Scraps of ruling beside the outlines: under and beside the near horse's hooves, left of the first Hora's skirt, and
# at the far and near horses' chins.
I08_SPECKS = [(630, 356, 635, 360), (651, 354, 657, 360), (662, 350, 671, 356), (651, 349, 653, 353), (103, 188, 107, 193),
              (114, 220, 120, 223), (310, 120, 317, 122), (322, 123, 329, 125), (362, 60, 368, 62), (364, 69, 369, 72)]
# The second Hora's outstretched arm and the third Hora's raised arm: their outlines are too broken to hold a body.
I08_ARM_2 = [(22.5, 146), (23.5, 144), (26, 142.5), (29, 141), (33, 140), (48, 140), (52, 140.5), (56, 141.5), (60, 142.8),
             (65, 144), (70, 145), (75, 146), (80, 147.5), (85, 149.5), (88, 150.3), (92, 150), (96, 149.3), (100, 148.5),
             (110, 147.5), (118, 147), (123, 146.5), (123, 163.5), (115, 164), (110, 163), (100, 162.5), (90, 162),
             (80, 161), (75, 160), (70, 158), (65, 156), (60, 153.5), (55, 151), (50, 148), (48, 146.5), (40, 146.3),
             (33, 146), (29, 147), (26, 149), (23, 150.5), (22, 149)]
# The first Hora's outstretched hand: its fingers are drawn open.
I08_HAND = [(198, 70), (203, 69), (209, 68.8), (214, 68), (222, 66.5), (230, 66.5), (231, 69), (228, 73), (224, 76), (219, 78),
            (210, 80), (204, 77), (199, 76)]
I08_ARM_3 = [(222, 88), (230, 89), (244, 94), (250, 103), (250, 115), (247, 128), (243, 139), (236, 138), (234, 125),
             (234, 110), (232, 100), (222, 93)]
# The clouds' outlines, which hold no one and come apart into loose scraps once the ruled sky round them is
# open: the cloud above the Horae, and the cloud at the left edge. Off for the flood; they come back as line
# (I08_CLOUDS_KEPT). Last, a ruled stub between the star and the first Hora's skirt, short of the skirt's line.
I08_CLOUDS = [[(125, 50), (170, 52), (185, 38), (230, 38), (245, 22), (290, 0), (320, 0), (250, 40), (236, 46), (198, 49),
               (192, 63), (160, 64), (125, 62)],
              [(20, 180), (100, 180), (104, 192), (108, 205), (114, 218), (121, 232), (124, 245), (124, 262), (119, 285),
               (128, 298), (138, 318), (146, 340), (148, 352), (20, 352)],
              (148, 82, 156, 85), (180, 59, 190, 62), (183, 67, 190, 70), (221, 79, 229, 82), (229, 86, 236, 90),
              (416, 26, 423, 31), (671, 352, 680, 355), (119, 221, 128, 262),
              [(142, 301.5), (145.5, 301.5), (146.6, 302.5), (146.3, 303.6), (142, 303.6)]]
# The stars, back as drawn ('keep'): each traced close round its points, so the ruled lines it sits on stay off. Their
# boxes stay in I08_STARS and the ruled sky stays open, so no star becomes a body.
I08_STARS_KEPT = [[(343, -1), (347, -1), (348, 1.5), (353, 1.5), (353, 5), (351, 6.5), (353, 8), (353, 10.5),
                   (348, 10.5), (347, 13), (344, 13), (342.5, 10), (339.5, 9), (338.5, 5), (340, 4), (342, 1.5)],
                  [(419, 6), (422, 8), (425, 9.5), (424, 12), (425, 14), (422, 14), (419, 13.5), (416, 13),
                   (414, 12.5), (414, 10.5), (415.5, 9), (417.5, 7)],
                  [(320, 22.5), (322, 24.5), (326, 24.5), (329.5, 25.5), (329.5, 27.5), (326.5, 29), (327, 31),
                   (328, 33), (328, 35.5), (325.5, 35.5), (323, 33.5), (321.5, 35.5), (318.5, 35.5), (317.5, 32),
                   (317.5, 30.5), (314.5, 30), (314.5, 28), (317, 27.5), (318, 25), (319.5, 23)],
                  [(385, 23.5), (386.5, 25.5), (390.5, 25.5), (390.5, 27.5), (388.5, 28.5), (388, 30.5), (385, 31),
                   (381.5, 31), (381.5, 28.5), (380.5, 27.5), (380.5, 26), (383, 24.5)],
                  [(359, 45.5), (361, 47.5), (362, 49), (363.5, 50.5), (362.5, 52.5), (361, 54), (357, 54),
                   (354.5, 52.5), (354.5, 48.5), (357, 47.5)],
                  [(294, 49.5), (296.5, 50), (298, 51.5), (302, 50.5), (304, 51), (304.6, 52.5), (304.5, 54),
                   (304, 57), (305, 59), (305.5, 60.5), (303, 61), (300, 61.5), (300, 63.5), (296, 64),
                   (295.5, 61.5), (294, 60.5), (292, 59), (290, 58.5), (289.5, 56.5), (292, 54.5), (293, 53.5),
                   (293.5, 51)],
                  [(335.5, 69.6), (339.5, 69), (339, 71.5), (340.5, 72.5), (340, 75), (339.5, 78.5), (335, 79),
                   (330, 79), (329.5, 76), (329.5, 73), (332.5, 71)],
                  [(271.5, 76.5), (274, 77.5), (274, 80.5), (276, 81.5), (277.5, 83.5), (276, 86), (274.5, 87.5),
                   (275, 89), (273.5, 91), (271, 91), (269.5, 88), (266, 87.6), (264.2, 88.2), (264.2, 86),
                   (263.5, 82), (263.5, 79.8), (266.5, 78.8), (269.5, 78.5)],
                  [(303, 100.5), (304.5, 102), (307, 102.5), (307.5, 104.5), (306.5, 106), (306, 108), (303.5, 108),
                   (302.5, 109), (300.5, 109), (299.5, 107), (298.5, 106), (299, 104.5), (299.5, 102.5), (302, 101.5)],
                  [(277.5, 125.5), (280.5, 125.5), (281, 127.5), (283, 128.5), (283.5, 131), (282.5, 133),
                   (282.5, 134.4), (281, 133.6), (277, 133.6), (276, 134.4), (274.5, 134.4), (273.5, 128), (276, 127.5)],
                  [(137.4, 299.8), (138.6, 300.4), (140, 304.2), (144.8, 306.8), (145, 309.4), (141.4, 311), (140.2, 313),
                   (139.6, 317.4), (137.6, 317.4), (134.8, 314), (130.5, 314.6), (127.8, 313.8), (128.6, 311.4), (130.4, 309.2),
                   (128.6, 306), (127.6, 304.6), (127.6, 302.6), (133, 303), (136, 301.6)],
                  [(116.5, 331.5), (119, 331.5), (120.5, 333.5), (120.5, 336), (123, 338), (126, 339.5), (126, 342),
                   (120.5, 342.5), (119.5, 344), (119.5, 349), (116, 349), (115.5, 346), (112, 345.5), (110, 346),
                   (106.5, 347), (107, 344), (107.5, 341), (107.5, 334), (113, 333.5)],
                  [(158.5, 335.5), (160.5, 336), (161, 338), (163, 339), (163.5, 341), (161.5, 342.5), (160, 343.5),
                   (160.5, 346), (158, 346), (157, 344.5), (155, 344), (152.5, 344), (152.5, 340.5), (152.5, 336.5),
                   (156, 336.5)]]
# The clouds' outlines, back as line ('keep'): narrow bands along each stroke, so the ends of the ruled sky that
# meet them stay off. The cloud above the Horae (three strokes), then the cloud at the left edge: its top, the small
# swell against the skirt, its right side above and below the stretch where it runs into the skirt's edge (there
# only the skirt's line is kept), and the two swells at its foot.
I08_CLOUDS_KEPT = [[(127, 59.6), (147.9, 59.6), (149.1, 60.8), (151.4, 62.1), (154.7, 63.1), (159.8, 63.8),
                    (166, 64.2), (171.4, 63.6), (174.6, 62.3), (177.7, 60.8), (180.6, 59.5), (183.6, 58.5),
                    (186, 57.1), (187.7, 55.4), (189, 54), (189.9, 52.7), (191.4, 50.8), (192.1, 49.2),
                    (193.2, 46.8), (193.2, 44.2), (192.8, 43.8), (195.4, 43.6), (198.3, 42.4), (200.1, 40.6),
                    (197.9, 38.4), (196.7, 39.6), (194.6, 40.4), (191.2, 41), (190, 43.8), (190, 46.2),
                    (189.1, 47.8), (188.6, 49.2), (187.3, 50.9), (186.6, 52), (185.5, 53.2), (184, 54.5),
                    (182.4, 55.5), (179.4, 56.5), (176.3, 58), (173.4, 59.3), (170.6, 60.4), (166, 61),
                    (160.2, 60.6), (155.3, 59.9), (152.6, 59.1), (150.9, 58.2), (148.1, 56.4), (127, 56.4)],
                   [(195.9, 44.5), (198.6, 45.5), (203.8, 46.6), (209.9, 47.1), (215.1, 47.2), (219.3, 46.6),
                    (223.4, 45.5), (226.7, 44.4), (228.3, 43.2), (230.7, 42), (232.8, 40.9), (235.3, 39.4),
                    (237.3, 38.4), (239.4, 37.1), (241.3, 35.8), (243.8, 34.4), (245.9, 33.3), (247.1, 32.1),
                    (248.1, 31.1), (249.2, 30.1), (250, 29), (250.8, 28), (251.8, 26.7), (252.3, 25), (253.1, 22.9),
                    (253.2, 21.1), (250, 20.9), (249.9, 22.1), (249.3, 24), (249, 25.3), (248.4, 26), (247.6, 27),
                    (246.8, 27.9), (245.9, 28.9), (244.9, 29.9), (244.1, 30.7), (242.2, 31.6), (239.7, 33),
                    (237.6, 34.5), (235.7, 35.6), (233.7, 36.6), (231.2, 38.1), (229.3, 39.2), (226.7, 40.4),
                    (225.3, 41.6), (222.6, 42.5), (218.7, 43.4), (214.9, 44), (210.1, 43.9), (204.2, 43.4),
                    (199.4, 42.5), (197.1, 41.5)],
                   [(252.9, 21.9), (254.2, 20), (255.6, 18.6), (256.8, 17.4), (258.2, 17.1), (262.1, 16.8),
                    (266.1, 16.6), (270.4, 16.2), (273.2, 14.9), (275.2, 13.9), (277.1, 13.1), (279.7, 12.1),
                    (281.2, 11.2), (283.2, 10.2), (284.8, 9.4), (286.5, 8.2), (287.7, 7.1), (288.6, 6.1),
                    (289.5, 5.1), (290.4, 4), (291.1, 3.2), (292.3, 2.2), (293.6, 1.2), (294.6, 0.1), (292.4, -2.1),
                    (291.4, -1.2), (290.3, -0.2), (288.9, 0.8), (288, 2), (287.1, 2.9), (286.2, 3.9), (285.3, 4.9),
                    (284.5, 5.8), (283.2, 6.6), (281.8, 7.4), (279.8, 8.4), (278.3, 9.1), (275.9, 10.1),
                    (273.8, 11.1), (271.8, 12.1), (269.6, 13), (265.9, 13.4), (261.9, 13.6), (257.8, 13.9),
                    (255.2, 14.6), (253.4, 16.4), (251.8, 18), (250.3, 20.1)],
                   [(50, 189.6), (60, 189.6), (65.8, 190.1), (69.6, 190.9), (73.6, 191.9), (77.6, 192.8),
                    (80.4, 193.8), (82.3, 194.7), (84.4, 195.8), (86.7, 196.7), (87.8, 197.6), (88.1, 198.2),
                    (90.9, 196.8), (90.2, 195.4), (88.3, 193.9), (85.6, 192.8), (83.7, 191.9), (81.6, 190.8),
                    (78.4, 189.8), (74.4, 188.7), (70.4, 187.7), (66.2, 186.9), (60, 186.4), (50, 186.4)],
                   [(91.1, 196.1), (91.2, 193.3), (91.7, 191.7), (92.5, 190.5), (93.8, 189.6), (95.2, 188.8),
                    (99.8, 188.8), (102.3, 189.6), (103.7, 190.8), (106.7, 192.4), (108.3, 189.6), (105.3, 188),
                    (103.7, 186.8), (100.2, 185.6), (94.8, 185.6), (92.2, 186.8), (90.1, 188.3), (88.9, 190.3),
                    (88, 192.7), (87.9, 195.9)],
                   [(95.8, 218.6), (99.7, 219.2), (103.5, 220.2), (106.8, 221.4), (110.1, 223.3), (112.5, 225.2),
                    (114.9, 227.2), (117.1, 229.3), (120.3, 231.1), (119.9, 232.4), (121.4, 235.1), (124.6, 237.3),
                    (126.4, 234.7), (123.6, 232.9), (123.1, 231.6), (122.7, 228.9), (118.9, 226.7), (117.1, 224.8),
                    (114.5, 222.8), (111.9, 220.7), (108.2, 218.6), (104.5, 217.2), (100.3, 216), (96.2, 215.4)],
                   [(124.8, 257), (122.9, 259.3), (122, 262.6), (121.4, 264.6), (120.8, 267.4), (119.4, 270.3),
                    (118.1, 272.7), (116.6, 275.2), (115.6, 277.2), (114.2, 279), (112.9, 280.9), (110.6, 282.7),
                    (107.7, 284.1), (105.2, 285.6), (102.6, 287.3), (100.6, 288.7), (98.2, 290.1), (95.3, 291.6),
                    (92.2, 293.1), (90, 294.8), (89.2, 295.6), (86.6, 296.8), (82.8, 297.4), (78, 297.6),
                    (73.2, 297.4), (70.9, 296.8), (70.1, 299.8), (72.8, 300.6), (78, 300.8), (83.2, 300.6),
                    (87.4, 299.8), (90.8, 298.4), (92, 297.2), (93.8, 295.9), (96.7, 294.4), (99.8, 292.9),
                    (102.4, 291.3), (104.4, 289.9), (106.8, 288.4), (109.3, 286.9), (112.4, 285.3), (115.1, 283.1),
                    (116.8, 281), (118.4, 278.8), (119.4, 276.8), (120.9, 274.3), (122.2, 271.7), (123.8, 268.6),
                    (124.6, 265.4), (125, 263.4), (125.7, 260.7), (127.2, 259)],
                   [(68.1, 298.2), (66.4, 299.4), (65, 301.4), (64.5, 303.6), (63.9, 305.3), (63.9, 307.5),
                    (67.1, 307.5), (67.1, 305.7), (67.5, 304.4), (68, 302.6), (68.6, 301.6), (69.9, 300.8)],
                   [(72.4, 306.5), (74.8, 307.4), (77, 308.8), (78.2, 309.9), (78.9, 311.3), (78.9, 314),
                    (78.9, 316.2), (78.1, 317.8), (77.2, 319.6), (75.9, 320.9), (74.4, 322.4), (73.2, 323.6),
                    (70.9, 324.5), (67.3, 325.8), (65.1, 327.2), (63.9, 328.4), (62.9, 329.4), (61.9, 330.4),
                    (60.9, 331.4), (59.7, 332.6), (57, 333.5), (52.7, 334.7), (48, 335), (42.1, 334.8),
                    (38.4, 334.2), (35.7, 333.1), (34.1, 332.1), (34, 331.4), (31, 332.6), (31.9, 334.3),
                    (34.3, 335.9), (37.6, 337.2), (41.9, 338), (48, 338.2), (53.3, 337.9), (58, 336.5),
                    (61.3, 335.4), (63.1, 333.6), (64.1, 332.6), (65.1, 331.6), (66.1, 330.6), (66.9, 329.8),
                    (68.7, 328.8), (72.1, 327.5), (74.8, 326.4), (76.6, 324.6), (78.1, 323.1), (79.8, 321.4),
                    (80.9, 319.2), (82.1, 316.8), (82.1, 314), (82.1, 310.7), (80.8, 308.1), (79, 306.2),
                    (76.2, 304.6), (73.6, 303.5)],
                   [(30.7, 331.6), (29.6, 333.3), (29, 334.9), (28.6, 335.8), (28, 336.6), (27.3, 337.4),
                    (26.5, 338.3), (25.3, 339), (23.2, 339.7), (20.8, 340), (21.2, 343.2), (23.8, 342.9),
                    (26.7, 342), (28.5, 340.7), (29.7, 339.6), (30.6, 338.6), (31.4, 337.4), (32, 336.1),
                    (32.4, 334.7), (33.3, 333.4)]]
# The field inside the rear rider's raised arm, between forearm, upper arm and her face.
I08_ARM_LOOP = [(677, 56), (691, 53), (696, 58), (697, 65), (702, 69), (706, 73), (709, 74), (678, 90), (676, 88)]
# The field under the front rider's arm: between it, the goad she holds, her skirt and the first of the two thin
# lines that run from the goad up to her skirt; and the corner between the second line, her skirt and the car.
# The wedge between the two lines is her other forearm, reaching down to the goad, and stays. Drawn inside the
# lines, so the goad and the two lines stay.
I08_UNDER_ARM = [[(673, 116), (694, 111.5), (709, 107), (721, 103), (728, 99.5), (729.5, 103), (729.5, 112), (726, 116),
                  (725, 117.5), (721, 123), (719, 125), (717, 129), (714, 133), (712, 137), (710, 139.5), (707, 141.5),
                  (694, 134), (680, 126.4), (673, 122.6)],
                 [(721, 147.5), (734.5, 133), (735.5, 148), (728, 149)]]
# The outer fold of the first Hora's trailing skirt where the star beside it is erased (the erase takes the
# skirt's outer line with it and the flood empties the fold).
I08_SKIRT_FOLD = [(145, 296), (147, 299), (148, 301), (149, 303), (151, 305), (152, 307), (153, 309), (155, 311),
                  (156, 313), (159, 313), (157, 309), (155, 305), (152, 299), (150, 296)]
# Ruling stubs and pale scraps left along the outside of that skirt, above the star.
I08_SKIRT_EDGE = [(112, 255), (128, 255), (129, 259), (130, 263), (131, 267), (131, 271), (133, 275), (134, 279),
                  (136, 283), (138, 287), (139, 289), (140, 291), (141, 293), (142, 295), (143, 297), (112, 297)]
# The end of the second Hora's streaming skirt, a narrow band that runs on from its folds to the horse's chest.
I08_SKIRT_END = [(341, 177.5), (351, 178), (356, 179), (365, 179.5), (366, 180), (366, 184), (361, 184.5), (355, 184),
                 (345, 183.5), (338, 182.5), (336, 181), (338, 179)]
# The top of that skirt's end, from its last fold along the upper line to the horse's chest.
I08_SKIRT_TOP = [(338, 170), (342, 171.5), (346, 173), (350, 174.2), (356, 174.2), (362, 174.5), (363, 178), (345, 178.5),
                 (339, 176), (336, 173)]
# The blank point of paper shut in between the second Hora's skirt folds, the trailing lines that run down to the
# far horse's hoof, and the hoof.
I08_HOOF_GAP = [(264, 225), (266, 226), (267, 227), (269, 228), (270, 229), (272, 230), (273, 231), (275, 232),
                (276, 233), (277, 234), (279, 235), (280, 236), (280, 243), (279, 244), (275, 243), (270, 242),
                (255, 241), (245, 240), (237, 239), (235, 238), (237, 237), (238, 236), (247, 235), (248, 234),
                (248, 233), (252, 232), (253, 231), (254, 230), (255, 229), (255, 228), (254, 227), (259, 227), (260, 226),
                (263, 225)]
# The point of ground between the middle hind leg and the long contour above it, from where they meet down to the
# third hoof (joins the hooves' opening).
I08_LEG_WEDGE = [(636, 294), (637, 296), (638, 298), (639, 300), (640, 302), (642, 305), (643, 307), (644, 309),
                 (645, 311), (646, 312), (647, 313.5), (648, 315), (649, 317), (649, 318), (651, 319), (653, 321),
                 (655, 322), (656, 323), (658, 324), (658, 333), (665, 333), (661, 322), (657, 310), (658, 309),
                 (656, 308), (654, 306), (651, 304), (647, 302), (644, 300), (641, 298), (638, 296), (637, 295)]
# The gap between the second and third hind hooves.
I08_HOOF_SPLIT = [(642, 336.5), (646, 336.5), (646, 343), (645, 345), (643, 345), (642, 343)]
# Inside the loop of the chariot's rail, the blank part between the ornament and the loop's inner line.
I08_RAIL_LOOP = [(852, 202), (849, 204), (846, 206), (845, 207), (847, 208), (849, 210), (849, 217), (851, 218),
                 (853, 220), (855, 222), (856, 224), (856, 226), (857, 227), (855, 230), (856, 231), (858, 232),
                 (859, 233), (859, 235), (871, 235), (876, 233), (880, 231), (882, 229), (884, 227), (885, 224),
                 (886, 218), (885, 216), (884, 215), (883, 214), (882, 212), (881, 211), (879, 210), (877, 209),
                 (875, 208), (873, 207), (870, 206), (867, 205), (863, 204), (857, 203), (853, 202)]
# The rail's band round the end of that loop, out to its outer line and in to its inner line: it comes apart into
# dashes once the loop is open.
I08_RAIL_BAND = [(840, 193.5), (851, 194), (857.8, 194), (861, 195), (866.2, 196), (870.4, 197.1), (873.5, 198.1),
                 (876.6, 199.2), (878.7, 200.3), (880.7, 201.3), (883.8, 203.4), (886.9, 205.6), (888.9, 207.6),
                 (891, 209.7), (892, 211.3), (893, 212.8), (894, 215.9), (894, 224.2), (893, 226.8), (891.9, 229.4),
                 (889.9, 231.4), (887.9, 233.5), (885.8, 235.6), (882.7, 237.7), (879.6, 239.8), (876.5, 240.8),
                 (873.4, 241.9), (868.2, 243), (852.7, 243.4), (853, 235.5), (871, 233.6), (874.2, 232.3),
                 (876.9, 230.6), (878.9, 229.6), (881.6, 228.5), (883.6, 226.6), (884.5, 225.2), (885.5, 223.3),
                 (885.5, 218), (884.5, 216.6), (883.5, 215.1), (881.5, 212.3), (879.6, 210.4), (877.6, 209.5),
                 (875.7, 208.6), (873.2, 208.2), (870.4, 207.3), (867.6, 206.4), (863.9, 205.5), (860.1, 204.5),
                 (855.4, 203.4), (848, 201.5), (840, 200.5)]
# The first Hora's raised arm: the paper it frames, between the forearm, the upper arm, her hair and her neck.
I08_ARM_FRAME = [(83, 56), (97, 56), (97, 58), (99, 60), (88, 61), (87, 62), (84, 64), (83, 66), (84, 67), (84, 69),
                 (83, 70), (80, 71), (82, 72), (84, 73), (84, 74), (82, 75), (80, 76), (81, 77), (89, 78), (91, 79),
                 (92, 80), (92, 84), (93, 85), (96, 86), (101, 87), (101, 95), (99, 96), (97, 95), (96, 94), (95, 93),
                 (93, 92), (91, 91), (88, 90), (84, 89), (83, 88), (81, 87), (80, 86), (78, 85), (77, 84), (75, 83),
                 (73, 82), (70, 81), (68, 80), (68, 79), (69, 78), (69, 77), (70, 76), (71, 75), (71, 73), (72, 72),
                 (72, 70), (73, 69), (73, 68), (74, 67), (74, 66), (75, 65), (76, 64), (76, 63), (77, 62), (78, 61),
                 (79, 60), (80, 59), (81, 58), (82, 57)]
# Her forearm up to the wrist: once the paper it frames is open, it is too narrow to hold its body.
I08_FOREARM = [(79, 49.5), (77, 51), (75, 53), (72, 55.5), (70, 57.5), (67, 60), (65, 62), (62, 65), (60, 67), (75, 67),
               (76, 65.5), (77, 64), (79, 61), (80, 60), (81, 59), (82, 58), (83, 57), (84, 56), (85, 55), (87, 54),
               (88, 52), (90, 51), (90, 49.5)]
# The car's round back end, ruled dark (above the axle beam).
I08_CAR_END = [(792, 242), (805, 236), (825, 236), (838, 245), (845, 260), (845, 279), (800, 279), (790, 262)]
# The shading at the near end of the chariot's rail.
I08_RAIL = [(795, 208), (804, 205), (808, 214), (808, 229), (803, 236), (797, 232), (794, 221)]

# Poseidon drives his sea-chariot (Iliad 13).
# The ruled sky behind Poseidon and the two right-hand horses.
I13_SKY = [(470, 55), (700, 55), (700, 245), (600, 245), (600, 215), (470, 215)]
# The sky between the third horse's chest and the fourth horse's mane, above and below the rein that runs to
# the chest; the chest's contour and the rein's end are kept.
I13_UNDER_REINS = [[(586, 213), (589, 212.5), (638, 207), (641, 216), (639, 229), (605, 232), (600, 232),
                    (596, 229.5), (590, 225), (587.5, 221)],
                   [(605, 239.5), (645, 236.5), (647, 242), (644, 249), (614, 266), (612.5, 258), (609.5, 249),
                    (606, 242)]]
# Between the second horse's mane and the trident's shaft, above the chariot's post.
I13_SHAFT = [(325, 90), (352, 90), (352, 168), (325, 168)]
# The sea creatures' heads, faintly drawn: the top one at the right (and three more below), one at the bottom left;
# the dolphin.
I13_FISH_TOP = [(788, 215), (797, 205), (812, 200), (825, 197), (840, 195), (850, 198), (853, 205), (846, 211), (832, 214),
                (815, 218), (800, 222), (790, 224)]
# The two heads below it, facing apart: the left one's mouth at 763, the right one's teeth at 860.
I13_FISH_B = [(764, 245), (770, 238), (780, 233), (790, 229), (798, 228), (803, 236), (803, 248), (790, 250), (776, 250),
              (766, 248)]
I13_FISH_C = [(812, 236), (816, 231), (825, 229), (835, 229), (845, 231), (852, 228), (858, 229), (860, 235), (852, 238),
              (856, 244), (850, 248), (840, 250), (828, 248), (815, 244)]
# The field between the heads: under the top one, between the two below, and under the right one's jaw.
I13_FISH_GAPS = [[(806, 220), (815, 222), (825, 221), (835, 219), (845, 216), (853, 213), (858, 214), (858, 225),
                  (850, 226), (840, 228), (830, 226), (820, 227), (812, 231), (806, 231)],
                 [(804, 231), (810, 233), (810, 246), (804, 249)],
                 [(828, 252), (840, 252), (850, 250), (857, 249), (855, 255), (850, 260), (845, 262), (838, 258)]]
I13_FISH_JAWS = [(852, 256), (862, 253), (878, 254), (888, 258), (892, 265), (888, 270), (875, 272), (862, 277), (855, 280),
                 (851, 270)]
I13_FISH_LEFT = [(54, 343), (57, 335), (64, 330), (75, 324), (88, 321), (98, 323), (100, 340), (100, 358), (80, 361),
                 (65, 358), (55, 352)]
I13_DOLPHIN = [(718, 410), (724, 406), (735, 403), (742, 398), (748, 391), (760, 388), (780, 385.5), (798, 385), (805, 390),
               (812, 396), (822, 401), (832, 405), (838, 410), (845, 418), (850, 429), (830, 431), (810, 431), (790, 430),
               (775, 428), (760, 427), (740, 426), (728, 421), (720, 415)]
# The fourth horse's fish tail, from its rump along the waves to its tip; past its shaded root its top follows the
# tail's own upper line, not the belly above it.
I13_TAIL = [(634, 369.5), (650, 368), (664, 366), (666, 375), (668, 386), (680, 391), (702, 379), (720, 374), (736, 371),
            (746, 368), (770, 362), (780, 360), (800, 360), (820, 362), (845, 365), (855, 367), (845, 366.5), (820, 364.5), (800, 363.5),
            (780, 366), (760, 372), (740, 378), (720, 386), (700, 393), (690, 400), (660, 410), (625, 417), (621, 415.5),
            (635, 410), (650, 405), (648, 397), (646.5, 386), (643, 376)]
# The ruling on the spray's flared foot under the chariot: the ruling goes, the foot stays solid with its outline.
# Its bottom stroke and its right-hand edge stay: they part it from the sea. (The fish tail's shaded root,
# 645-700 x 360-402, used to lose its ruling here too; it keeps it now.)
I13_FOOT = [(358, 431), (372, 421), (380, 419), (436, 419), (437, 424), (436, 431)]
# The field under the fourth horse's belly, down to the top of its tail, back to the shaded root of the tail.
I13_UNDER_BELLY = [(668, 363), (690, 355), (700, 353), (710, 349), (720, 345), (740, 336), (760, 328), (760, 360),
                   (735, 368), (720, 371.5), (702, 375), (684, 386), (670, 385), (668, 375)]
# Under the third horse's raised hooves, down to the fourth horse's belly.
I13_BETWEEN_HOOVES = [(661, 335), (657, 341), (660, 347), (674, 354), (651, 360.5), (652, 357), (652, 346), (653, 341)]
# The pocket left of it, between the fourth horse's hind thigh, the third horse's near raised hoof and the
# tail's top line: solid.
I13_POCKET = [(614.5, 333), (624, 336), (626.5, 347), (634.5, 354), (646, 358), (652, 356), (652, 361), (630, 366),
              (614.5, 369)]
# The fourth horse's forelegs: the point of the field between them, and the strip between the upper one and the
# sea creature's head above it.
I13_BETWEEN_FORELEGS = [[(791, 283), (800, 277), (806, 275.5), (816, 275.5), (816, 306), (810, 302.5), (800, 293.5)],
                        [(776, 252), (790, 252), (802, 251), (802, 252.5), (790, 258), (780, 262.5), (776, 262)]]
# The second horse's far hind leg, netted and ruled in shadow: the level ruling off, the net's curves kept.
I13_FAR_HIND = [(316, 352), (330, 352), (343, 378), (352, 396), (349, 404), (335, 408), (318, 412), (300, 412),
                (296, 404), (311, 399), (313, 375)]
# The second horse's near hind leg below the fetlock, slanting down to its hoof on the ground line: it had gone
# to the field.
I13_HIND_HOOF = [(356, 397), (374, 393), (374, 397), (372, 407), (364, 418), (352, 428), (343, 433), (323, 434),
                 (329, 428), (345, 414)]
# The spray the chariot rides on, down to the edges of its foot.
I13_SPRAY = [(398, 335), (420, 335), (438, 350), (443, 372), (440, 398), (440, 414), (452, 424), (466, 434), (464, 437),
             (348, 437), (346, 434), (362, 426), (376, 418), (385, 410), (378, 400), (368, 395), (366, 370), (378, 350)]
# The second horse's two near hind legs under its belly, each bending at the hock and running down-left to its
# hoof: the nearer from the belly at 224-279 to a hoof at (200-224, 412-418), the other from 290-318 to the wave's
# curl at (261, 415).
I13_LEG_A = [(222, 319), (280, 341), (278, 347), (270, 361.5), (266.5, 368), (267, 380), (270, 392), (265, 399),
             (258, 405), (240, 411.5), (224, 417), (214, 418.5), (204, 416), (202, 413), (210, 408), (238.5, 391),
             (244.5, 383), (244, 380.5), (229, 358), (225, 348), (222, 330), (222, 325)]
I13_LEG_B = [(290, 344), (330, 349), (324, 369), (316, 380), (314, 382), (312, 395), (310, 403.8), (297, 406), (288.7, 407),
             (275, 412), (266, 416), (262, 418), (261.5, 412), (263, 406), (266, 399), (270, 395), (277, 395.5),
             (287, 388), (289.5, 386), (290.5, 370), (291, 348)]
# The blank paper under the second horse's far hind leg, between the netted fin's lower edge, the line that runs
# from it down to the curl, and the ends of the leg's ruling.
I13_BELOW_FIN = [(329, 403), (336, 402.5), (345, 402.5), (351.5, 402.5), (350, 406), (346, 410), (341, 414.5),
                 (336, 418.5), (332, 421.5), (330.5, 421), (334, 416), (333, 410), (331, 406)]
# The field between the netted fin under the third horse and the fourth horse's hind leg.
I13_BESIDE_FIN = [(567, 376), (576, 383), (576.5, 390), (573.5, 403), (571, 411), (568, 414.5), (557.8, 410),
                  (545, 405.5), (543, 404), (547, 400), (555, 394), (559, 388), (565, 381.5)]
# The third horse's far raised foreleg below the knee, lying beside the near one: solid, not a gap.
I13_FAR_FORELEG = [(626, 294.5), (634, 293.5), (640, 290), (652, 298), (662, 307), (667, 314), (668, 326.5),
                   (667, 333), (660, 336), (652, 342), (648, 343), (644, 332), (640.5, 321.5), (636, 311),
                   (628.5, 305.5), (624.5, 297)]
# Between the spray's right edge and the third horse's near hind hoof, down to the foot's upper line: solid.
I13_BESIDE_SPRAY = [(441.5, 398), (452, 398), (457, 404), (459, 410), (466, 415), (474, 419.5), (480, 422.5),
                    (477, 429), (475, 435), (466, 434), (452, 428), (441, 422.5)]
# Between the second horse's mane, the reins above and below, and the chariot's post.
I13_BY_POST = [(307, 205), (313, 203), (318, 205.5), (324, 208.5), (330, 212), (333.5, 214), (333.5, 226),
               (329, 224.5), (322, 223.5), (316, 222.5), (311, 219.5), (308, 218.5), (304, 217), (303.5, 213),
               (305, 209)]
# The sky between Poseidon's left arm and his body (ruled), and the scrap under the forearm by the mane.
I13_ARM_GAPS = [[(472.5, 120), (485.5, 133.5), (482.5, 140), (477.5, 150), (473, 156.5), (471, 156.5), (471, 135)],
                [(486, 164.5), (495.5, 158.5), (496.5, 159), (496.5, 165), (490, 165.3)]]
# The sea, solid from the wave crests to the plate's foot, its wave lines cut into it. Its top: the faint crest
# at the left (carried on by hand from (30, 371) to the plate's edge), the crest under the sea creature's head,
# then through the hind legs and hooves (round the blank paper under the far hind leg, I13_BELOW_FIN), the spray's
# foot and the band beside it, under the opening beside the netted fin, through the third horse's hind leg and the
# blank paper behind it, up the tail's shaded root and along the tail's top (the faint line from the root to
# (702, 357), bridged by hand to the arch at (780, 361), the arch to the tip), carried level to the right edge.
# The tail's whole width between that top and its lower wave line is solid.
I13_SEA = [(0, 384), (10, 380), (20, 375.5), (30, 370.5), (40, 366.5), (45, 365.5), (60, 363.5), (70, 360.5), (80, 359), (90, 361),
           (100, 362), (110, 366.5), (120, 368), (130, 369.5), (140, 371.5), (150, 374.5), (160, 375), (170, 379),
           (190, 388), (210, 398), (230, 400), (250, 398), (268, 397), (285, 397), (300, 400), (320, 401), (331, 406), (333, 410),
           (334, 416), (330.5, 421), (332, 421.5), (336, 418.5), (341, 414.5), (346, 410), (350, 406), (351.5, 402.5), (360, 400), (380, 398), (400, 398), (440, 400), (470, 412), (480, 412), (500, 410), (520, 410), (543, 405),
           (545, 406.5), (557.8, 411), (568, 415.5), (572, 412), (576, 405), (590, 404), (603, 401.5), (609, 407.5),
           (620, 412.5), (632, 407.5), (645, 401.5), (647, 390), (646, 378), (650, 368), (666, 364), (672, 364.5),
           (684, 361.5), (696, 357.5), (702, 356.5), (720, 356.5), (740, 357), (760, 358.5), (780, 360), (804, 360),
           (816, 360.5), (828, 361.5), (840, 362.5), (852, 364.5), (856, 366), (870, 367), (900, 368), (900, 456),
           (0, 456)]
# The ribbed wedge of field between those two legs.
I13_BETWEEN_HIND = [(280, 347), (288, 348.5), (286.5, 385), (276, 393), (272, 391), (267.5, 380), (267, 369),
                    (270.5, 363)]

# Hector's chariot at the trench; the Achaean in his chariot beyond (Iliad 12).
# The plate's top rule and its numbers.
I12_FRAME = [(0, 0, 900, 21), (160, 19, 700, 25)]
# The far wheel of Hector's chariot, right of the near wheel, ruled dark: its rim and upper spoke stay solid
# with their contours and their ruled shading; the field shows between them.
I12_FAR_RIM = [(176, 366), (190, 370), (205, 376), (218, 379), (221, 375), (221, 368), (229, 368), (229, 385),
               (226, 395), (221, 403), (214, 412), (206, 419), (196, 425), (185, 429), (174, 432), (172, 427),
               (178, 423), (188, 419), (196, 413), (202, 405), (204, 396), (198, 388), (190, 381), (180, 375),
               (175, 373)]
# The far wheel's lower spoke, seen between the near wheel's spokes: solid, its ruling kept.
I12_LOW_SPOKE_FILL = [(116, 382), (124, 380), (131, 389), (139, 400), (148, 412), (146, 419), (139, 421), (132, 411),
                      (124, 398), (117, 388)]
# The ruled back row between the horses and the Achaean: two horses' heads and their bodies, less the gap between
# their necks under the rein, the strip under the reins, and the strip of field between the two heads (the right
# head is its own outline).
I12_BACK_ROW = [(572, 182), (580, 180), (586, 179), (597, 184), (601, 190), (603, 205), (605.5, 214), (605.5, 224),
                (608, 226.5), (608.5, 241), (608.5, 263.5), (630, 263.5), (631, 257.5), (657, 257.5), (657, 260),
                (652, 265), (655, 277), (650, 302), (642, 315), (640, 330), (640, 350), (633, 355), (620, 353),
                (605, 350), (600, 335), (592, 315), (585, 295), (580, 280), (575, 265), (568, 245), (567, 230),
                (569, 210), (570, 192)]
I12_BACK_ROW_R = [(609, 214), (609, 206), (612, 202), (615, 200), (622, 194), (630, 186), (637, 172), (645, 161),
                  (647, 157), (651, 159), (655, 162), (665, 167), (675, 180), (680, 192), (681, 200), (675, 215),
                  (665, 235), (661, 250), (661, 251.5), (631, 251.5), (631, 230), (628, 229.5), (625, 230),
                  (620, 229.5), (616, 228.5), (612.5, 227), (609.5, 223.5)]
# Ruled legs of the back row, low on the left, behind the white horse's foreleg: two legs, open between them.
I12_BACK_LEGS = [[(519, 310), (522, 314), (521, 330), (515, 338), (510, 351), (502, 350), (500, 344), (506, 330),
                  (513, 318)],
                 [(536, 291), (541, 291), (549, 305), (560, 320), (570, 335), (577, 350), (560, 353), (548, 349),
                  (537, 345), (522, 332), (521, 316), (534, 318), (535, 300)]]
# Under the floor, down to the bank's edge: round the far wheel's ruled spokes and rim; the edge-on wheels stay.
I12_CAR_GAPS = [[(683, 372), (692, 372), (692, 384), (683, 384)],
                [(716, 372), (734, 372), (733, 379), (732, 385), (716, 384)],
                [(762, 372), (779, 372), (766, 379), (761, 381)],
                [(787, 372), (822, 372), (822, 387), (800, 387), (780, 386), (762, 388), (772, 381), (781, 376)]]
# The Achaean chariot's far wheel under the floor, in faint line: its two ruled spokes and the arc of its rim.
I12_FAR_SPOKES = [[(694, 371), (714, 371), (714, 383), (696, 384)],
                  [(738, 371), (760, 371), (758, 385), (736, 386), (737, 378)],
                  [(754, 386), (763, 380), (772, 374), (782, 369), (786, 370), (777, 377), (767, 384), (758, 388)]]
# Between the Achaean and the man in scale armour, from under the scales down to the faint top rail of the car.
I12_BETWEEN = [[(774, 229), (790, 223), (808, 218), (811, 226), (813, 240), (816, 258), (812, 260), (791, 259.5),
                (788, 255.5), (777, 252.5), (771, 249), (772, 238)]]
# Below that rail, between the two men's legs down to the floor: the car's side, solid.
I12_CAR_SIDE = [(771, 251), (788, 256.5), (791, 261), (814, 262), (822, 270), (826, 290), (830, 310), (832, 344),
                (776, 344), (778, 300), (774, 270)]
# The front of the Achaean's crest, whose top the plate's rule had drawn.
I12_CREST = [(703, 30), (712, 24), (728, 21), (748, 21), (752, 30), (745, 48), (730, 50), (715, 45)]
# The crest between its last front strand and the spear, up to the plate's rule.
I12_CREST_2 = [(744, 21), (754.5, 21), (755, 30), (753, 40), (751.5, 47.5), (745, 47.5), (744, 35)]
# The faint helmeted head of the man behind the Achaean, right of the crest.
I12_BACK_HEAD = [(786, 64), (792, 61), (800, 63), (806, 68), (810, 75), (813, 84), (815, 95), (816, 105), (817, 114),
                 (818, 122), (783, 122), (783, 72)]
# The Achaean's raised arm and hand, drawn in a faint, broken line.
I12_ARM = [(623, 67), (627, 62), (631, 55), (634, 56), (634, 66), (637, 75), (645, 78), (656, 82), (670, 87), (682, 92),
           (697, 95), (708, 98), (715, 100), (716, 118), (708, 118), (697, 115), (682, 111), (667, 106), (652, 96),
           (642, 88), (635, 85), (631, 81), (627, 76), (622, 70)]
# Where that arm meets the neck under the beard, left open by Flaxman's line.
I12_ARM_ROOT = [(706, 99.5), (714, 99), (726, 99), (724.5, 103), (722.5, 106), (720.5, 109), (718.5, 112), (717, 115.5),
                (706, 115.5)]
# The raised finger of that hand, filled to its outer lines (thinner, it would not hold).
I12_FINGER = [(627, 52), (630, 49), (634, 51), (635, 60), (636, 68), (628, 70), (627, 60)]
# The long shaft from the charioteer's hand to the horses' manes, drawn in two faint lines.
I12_SHAFT = [(240, 117), (362, 122), (362, 129), (240, 125)]
# The little triangle of field under that shaft's left end, above the charioteer's arm.
I12_UNDER_SHAFT = [(221.5, 126), (240, 126), (240, 132.5), (236, 132.5), (232, 131), (228, 128.5), (224, 127)]
# Where Hector's spear runs into his hand: its last 2 px, which the cut left as a break.
I12_SPEAR_JOIN = [(60, 227.2), (66, 223.2), (67, 224.4), (61, 228.4)]
# The shape shut in by contours under the horses' bellies, between their legs: body, not field.
I12_UNDER_BELLY = [(363, 305.5), (380, 304), (406, 300.5), (408, 302.5), (412, 305), (415, 308), (418, 311), (420.5, 314),
                   (423, 317), (426, 320.5), (427, 322), (427, 340), (426.5, 359.5),
                   (410, 360), (390, 359.5), (376, 358), (373.5, 352), (373.5, 342), (372.5, 332), (370, 323), (367, 315)]
# The pole is too thin here to hold its fill: thickened a hair past its lines, or it shows a notch.
I12_POLE = [(38, 302.5), (56, 297.5), (56, 307.5), (38, 311)]
# Under the reins, above the kneeling horse's back, right of the hanging loop of rein (which stays).
I12_REINS = [(252, 160), (262, 150), (350, 168), (352, 200), (300, 242), (250, 258), (239, 242), (242, 225), (245, 200),
             (249, 175)]
# The curve of the Achaean's rail loop, too thin to hold its fill: thickened a hair past its outer line.
I12_LOOP = [(872, 263), (881, 265), (890, 270), (895, 277), (898, 287), (898, 295), (895, 304), (889, 311), (878, 316),
            (872, 317), (872, 309), (879, 307), (886, 301), (888, 292), (887, 284), (883, 277), (875, 272), (872, 271)]
# The charioteer's head and helmet, drawn faint.
I12_DRIVER_HEAD = [(156, 82), (157, 66), (162, 58), (167, 55), (175, 52), (181, 54), (182, 60), (187, 64), (193, 72),
                   (195, 80), (197, 88), (196, 94), (193, 98), (191, 104), (185, 106), (178, 104), (170, 98), (162, 94),
                   (157, 88)]
# The line of the rising ground, from the near wheel's rim to the plate's right edge: kept as a line in the field.
I12_GROUND_LINE = [(148, 436), (160, 433), (180, 432), (200, 429), (220, 425), (240, 423), (260, 422), (280, 416.5),
                   (300, 412), (320, 409.5), (340, 406), (360, 405), (380, 397.5), (400, 391), (410, 386.5),
                   (430, 381.5), (450, 379), (460, 376), (500, 375), (520, 373.5), (530, 370.5), (540, 365),
                   (560, 358), (580, 354), (600, 356), (620, 359.5), (640, 365), (660, 375), (675, 384), (700, 384),
                   (740, 387), (780, 391), (820, 391), (840, 393), (860, 397), (875, 403), (890, 409), (900, 413)]
I12_GROUND = [(x, y - 3) for x, y in I12_GROUND_LINE] + [(x, y + 3) for x, y in reversed(I12_GROUND_LINE)]
# The two reins from the charioteer's hand to the horse, with the field opened between them: kept as lines.
I12_REINS_KEPT = [(278, 144), (300, 148), (350, 162), (350, 191), (300, 168), (278, 159)]
# The far horses' faint rein across the gap between their necks.
I12_FAR_REIN = [(608, 247), (632, 242.5), (632, 248.5), (608, 252.5)]
# The top of the near horse's mane, whose faint hair tips the flood shaved off: filled to the tips, level along
# the crest where the tips run level (418-478, y 52), so the edge has no step.
I12_MANE = [(378, 83), (383, 74), (388, 68), (394, 63), (400, 59), (405, 56), (410, 54.5), (416, 52.5), (418, 52),
            (478, 52), (484, 50), (490, 48), (496, 49),
            (502, 51), (507, 54), (510, 58), (510, 70), (470, 66), (430, 64), (405, 68), (392, 80), (385, 90)]
# Between the far horses' reins and the ruled chest below them, right of the near neck's line.
I12_UNDER_REINS = [(631.5, 251.5), (664, 251.5), (664, 257.5), (631.5, 257.5)]
# The strip of field between the two back-row heads, from the notch above them down to the gap between the necks.
I12_BETWEEN_HEADS = [(606, 214), (609, 214), (609.5, 223.5), (612.5, 227), (616, 228.5), (620, 229.5), (625, 230),
                     (628, 229.5), (631, 230), (631, 235.5), (628, 235), (609, 241), (608.5, 241), (608.5, 226), (606, 224)]
# The bank below its top line: the trench's ruled slope (both sides) goes; one ground line stays.
I12_BANK = [(600, 362), (620, 362), (630, 364), (640, 367), (660, 378), (672, 386), (680, 392), (700, 392), (720, 393),
            (740, 395), (760, 397), (780, 398), (800, 398), (820, 400), (840, 401), (850, 401), (860, 402), (870, 404),
            (880, 407), (890, 411), (900, 415), (900, 440), (600, 440)]

I10_SKY = [[(0, 47), (221, 47), (221, 53), (218, 57), (214, 64), (211, 73), (209, 82), (208, 90), (207, 98),
            (205, 104), (205, 112), (207, 118), (207, 127), (209, 135), (209, 144), (210, 153), (211, 163),
            (211, 178), (0, 178)],
           (0, 24, 236, 36), (0, 38, 230, 46), (268, 39, 304, 45), (272, 48, 316, 54)]
# The white horse's near forehoof at the plate's foot: the triangle under the coronet line, between the hoof's
# heel line, its front wall and the ground, was field.
I10_WHITE_HOOF = [(505, 446.8), (507, 447.5), (509.5, 450), (511.5, 452), (512.5, 454), (513, 455.6), (511, 457.4), (508, 457.8), (504, 458.5), (499, 459.3),
                  (492, 459.3), (491, 458.3), (490, 456), (492, 453.5), (495, 451.5), (499, 449.5), (503, 447.5)]
# Flecks of the ground line and the hoof's front wall left loose in front of that hoof.
I10_HOOF_FLECKS = [(511, 455, 527, 458), (509, 458, 527, 461)]
# The spear-bearer's front foot under its ankle strap, from the instep line to the heel line and down to the plate's
# edge, toes and all: it was field, with its lines left loose.
I10_STRAP_FOOT = [(693, 451.7), (696, 451.8), (697.5, 453.5), (698.5, 455.5), (699.3, 457.5), (700, 459), (700.5, 460.5), (669, 460.5),
                  (672, 459.2), (676, 458.3), (681, 457.8), (684.5, 456.6), (686.5, 455), (688.5, 453.8), (690, 452.8)]
I10_DARK_HEAD = [(505, 104), (507, 97), (513, 89), (514, 84), (519, 78), (520, 73), (525, 69), (529, 63), (532, 58),
                 (538, 54), (544, 50), (549, 46), (557, 44), (564, 43), (570, 42), (578, 42), (584, 43), (592, 46),
                 (596, 51), (595, 57), (595, 62), (599, 69), (605, 75), (613, 83), (621, 91), (629, 101), (637, 111),
                 (641, 119), (644, 127), (644, 131), (641, 136), (634, 139), (628, 140), (620, 141), (612, 140),
                 (604, 138), (598, 136), (596, 128), (595, 122), (596, 112), (592, 106), (584, 103), (572, 100),
                 (560, 96), (549, 95), (540, 99), (533, 107), (527, 116), (523, 124), (518, 122), (510, 115),
                 (505, 111)]
I10_DARK_LEGS = [[(287, 377), (294, 365), (299, 357), (302, 361), (304, 370), (306, 380), (308, 392), (310, 405),
                  (312.5, 392), (312.5, 380), (313, 370), (316, 363), (322, 356), (328, 347), (331, 342), (338, 346),
                  (345, 353), (341, 362), (336, 371), (331, 380), (328.5, 390), (328.5, 402), (325.5, 418),
                  (326.5, 430), (331, 435), (335, 438.5), (339, 442.5), (340.5, 447), (343, 450.5), (345.5, 453),
                  (347, 456), (320, 457), (306, 452), (302, 440), (298, 425),
                  (292, 405), (288, 390)],
                 [(381, 396), (384, 401), (389, 410), (396, 420), (404, 430), (416, 440), (419, 447), (423, 451.5),
                  (425, 454.5), (402.5, 454.5), (401, 452), (400, 447), (399.5, 443), (394, 440.5), (389, 438.5), (387, 434), (386, 429),
                  (383.5, 424), (381, 420)]]
I10_SHADE = [(616, 352, 686, 385)]                                                     # right of the spear-bearer
I10_ELDER_LEGS = [[(837, 417), (854, 417), (853.5, 424), (852.5, 432), (851.5, 440), (851.5, 446), (853, 450),
                   (854, 456), (840, 458), (822, 459), (818, 456), (822, 451), (830, 446), (836, 442)],
                  [(873, 405), (883, 402), (884, 420), (885, 440), (886, 456), (874, 456), (873, 440), (873, 420)]]
I10_ELDER_HOLES = [((828, 428), [(819, 414), (838, 414), (836, 441), (826, 445), (818, 450)])]
I10_DARK_PAIR = [[(534, 362), (540, 358), (543, 372), (547, 395), (547.5, 410), (547.5, 425), (549, 432), (550, 438),
                  (552, 441.5), (556, 443), (560, 445.5), (562, 449), (563.5, 453), (564, 456), (538, 456), (533, 447),
                  (531, 440), (533, 425), (533, 400), (532, 382)],
                 [(543, 337), (557, 339), (560, 348), (562, 370), (560, 385), (565, 405), (572, 428), (578, 438),
                  (590, 446), (595, 454), (569, 455), (567.5, 447), (565, 442.5), (560, 438.5), (557.5, 434),
                  (556, 425), (555, 416), (554, 408), (551, 398), (549, 390), (544, 368), (541, 350)]]
# The field between the dark horse's two shaded forelegs, where they part above the hooves.
I10_PAIR_GAP = [(550.5, 404), (553.5, 404), (552.5, 410), (553.5, 416), (554.5, 420), (554.5, 432), (556.5, 436),
                (559.5, 438), (561.5, 440), (564.5, 442), (565.5, 444), (566.5, 448), (566.5, 451), (567.5, 453),
                (568.5, 455.5), (565.5, 455.5), (564.5, 452), (563.5, 450), (562.5, 448), (561, 446), (559, 444),
                (555.5, 442), (553.5, 439.5), (552.5, 434.5), (550.5, 430), (550, 420), (550, 410)]
# Above the white horse's raised hoof (ruled background between it and the standing foreleg), down to the
# hoof's top line; and the sliver between that leg's cannon and the dark horse's forearm.
I10_HOOF_GAP = [(462.5, 339.5), (480, 339.5), (480, 348), (467.5, 348), (467, 352.8), (462.5, 352.8)]
# That raised hoof: from its top line down to its toe against the standing foreleg, solid.
I10_RAISED_HOOF = [(468.5, 349.5), (478, 349.5), (481, 350), (485, 353), (487, 359.5), (485, 360.5), (483, 362), (481, 364),
                   (479, 366), (477, 368), (474.5, 369.2), (472, 370.5), (469.5, 372), (468, 369.5), (466.5, 367),
                   (465.5, 365), (464.5, 363), (463.5, 360), (463, 357), (463, 354.5), (468, 354), (468.5, 352)]
# The tip of the gap between the tail and the far left horse's hind leg, where the two lines part.
I10_TAIL_GAP = [(36, 242.8), (36.2, 244), (35.2, 246), (34.5, 248), (33.8, 250), (33.6, 252.5), (29, 252.5), (30, 250),
                (31.5, 248), (33, 246), (34.8, 244)]
# The tip of the gap between the two shaded legs left of the shield-bearer's front leg, where they meet.
I10_LEGS_TIP = [[(309, 393), (310, 393), (310, 397), (309, 397)], [(310, 398), (310.4, 398), (310.4, 404), (310, 404)]]
I10_CANNON_GAP = [(508, 343), (510, 344), (509.5, 349), (508, 354.5), (504, 356), (498, 356.5), (499, 352), (502, 348.5),
                  (505, 345)]
# The dark horse's near forearm above its shaded cannon, between the raised cannon and the cloak's edge: solid.
I10_DARK_ARM = [(535, 308), (539, 309), (539, 358.5), (531, 361.5), (520, 358.5), (511.5, 354.5), (511, 348),
                (512, 341), (516, 332), (525, 321)]
I10_DARK_HOOF = [(238, 425), (246, 421), (248, 431), (248, 446), (238, 446)]
I10_FRONT_FOOT = [(360, 430), (378, 430), (380, 445), (382, 458), (368, 459), (366, 450), (361, 440)]
I10_FOOT = [(216, 428), (237, 426), (241, 412), (247, 410), (245, 427), (249, 443), (258, 456), (222, 457), (208, 454),
            (206, 446), (211, 436)]
I10_SHADOW_GAPS = [[(252, 331), (262, 333), (259, 343), (253, 343)],
                   [(375, 328), (392, 328), (383, 349), (380, 349)]]
I10_SPEAR_LEG = [(604, 346), (611, 348), (612, 360), (611, 372), (609, 385), (609, 438), (618, 445), (632, 450), (645, 456),
                 (605, 457), (602, 440), (602, 400), (603, 375)]
I10_GROUND = [(384, 332), (440, 318), (452, 345), (460, 398), (384, 398)]
I10_LEG_RULING = [[(282, 338), (330, 334), (352, 340), (350, 400), (360, 450), (282, 450)],
                  [(376, 390), (396, 390), (428, 440), (428, 455), (401, 455), (401, 451), (376, 451)],
                  [(527, 336), (566, 336), (570, 360), (600, 360), (600, 451), (527, 451)]]
I10_UNDERFOOT = [(0, 458), (900, 458), (900, 461), (0, 461)]
I10_HEM = [(788, 402), (810, 413), (820, 415), (835, 416), (852, 415), (865, 411), (880, 405)]
I10_CHIN_GAP = [(598, 152), (602, 149), (609, 150), (610, 154), (610, 162), (607, 165), (601, 165), (598, 160)]
# Field round the wolf skin on the staff and the spear-bearer's arms: under the white horse's mouth, between its
# neck and the skin's dangling foreleg, under that paw, beside the bearded man's
# chin, and between his raised forearm and the hand on the reins.
I10_HEAD_HOLES = [((432, 120), [(414, 104), (440, 104), (443, 80), (462, 62), (470, 62), (462, 100), (447, 112),
                                (441, 128), (442, 162), (436, 162), (413, 127)]),
                  ((457, 177), [(445, 158), (464, 158), (463, 196), (453, 198)]),
                  ((466, 217), [(458, 207), (474, 207), (474, 228), (458, 228)]),
                  ((592, 155), [(586, 137), (606, 136), (612, 141), (612, 172), (601, 174), (590, 168), (577, 157),
                                (585, 150)]),
                  ((607, 200), [(596, 190), (614, 189), (614, 207), (604, 208), (597, 214), (592, 213)])]
# The ruled ground below the skin and between its hind legs, and the sliver between the bearded man's chest and
# his raised hand.
I10_SKIN_LADDER = [(484.8, 221), (487.8, 221), (487.8, 234), (490, 236.5), (493.3, 237), (493.3, 247.3), (484.8, 247.3)]
I10_RULED_GROUND = [(468, 249.6), (502.4, 249.6), (502.4, 255), (501.4, 260), (500.4, 263), (499.4, 266), (499.4, 271),
                    (497.4, 275), (497.4, 281.4), (494, 281.4), (494, 279.6), (485, 279.6), (485, 278.6), (481, 278.6),
                    (481, 277.6), (477, 277.6), (477, 276.6), (470, 276.6), (470, 275.6), (464, 274.6), (464, 267.6),
                    (468, 267.6)]
I10_ARM_LENS = [(586, 175), (587.5, 175), (586.5, 178), (587.5, 180), (587.5, 182), (588.5, 184), (589.5, 186),
                (588.5, 188), (587.5, 190), (586, 190), (585, 188), (585, 186), (584, 184), (583.5, 182), (584, 180),
                (585, 178)]
I10_RIGHT_MAN = [(878, 155), (900, 155), (900, 348), (882, 346), (877, 335), (876, 300), (876, 200), (877, 165)]
# Field between the horses' hind legs on the left: the wedge under the near horse's belly, and the sliver
# between its hind leg and the far horse's.
I10_LEG_HOLES = [((215, 380), None), ((140, 360), None), ((27, 290), None),
                 ((340, 412), [(344, 353), (352, 353), (352, 392), (358, 410), (360, 461), (336, 461), (324, 420),
                               (328, 385)]),
                 ((477, 378), [(470, 368), (492, 358), (486, 385), (478, 404), (470, 404)]),
                 ((745, 425), [(728, 385), (740, 380), (757, 394), (762, 398), (762, 446), (748, 458), (706, 458),
                               (712, 440), (722, 410), (727, 392)]),
                 ((575, 395), [(562, 352), (563, 370), (564, 390), (568, 400), (571, 410), (574, 418), (577, 428),
                               (579, 436), (582, 441), (590, 443), (594, 449), (597, 452), (600, 446), (598, 436),
                               (596, 426), (594, 416), (591, 408), (588, 400), (586.5, 390), (588, 380), (590, 370),
                               (592, 362), (586, 353), (578, 349), (568, 349)])]
# The shaded triangle under the shield-bearer's tunic, right of his front thigh: solid, its ruling off.
I10_TUNIC_SHADE = [(372, 327.5), (393.5, 328.5), (387, 339), (381, 348.5), (376, 338)]
I10_TUNIC_RULED = [(373.5, 330), (391.5, 330.5), (386, 339), (381, 346), (376.5, 338)]
# Field cut tight to the front shin's contour, under that triangle, and the field between his foot and the
# shaded leg in front of it, down to the ground.
I10_SHIN_EDGE = [(384, 349.5), (383.5, 353), (382.5, 358), (381.5, 360.5), (380, 363), (379.5, 366), (379.5, 387),
                 (380.5, 390), (383, 391.5), (400, 391.5), (400, 349.5)]
I10_INSTEP = [(380, 425), (382, 425.5), (384, 429), (385, 434), (386, 437.5), (389, 439.5), (393, 440.5), (396, 442.5),
              (397, 446.5), (395.5, 449.5), (396, 452.5), (399, 453.5), (401, 455.3), (393, 455.3), (390, 454),
              (387.5, 452.5), (384.5, 450.5), (382.5, 448.5), (380.5, 446), (380, 435)]
# The ruled bottom of the hoof under that shaded leg, packed too close for 'unrule': rubbed out.
I10_HOOF_RULED = [(402, 450.5), (419, 450.5), (422, 453.5), (423, 455.5), (403, 455.5)]
# Ruling packed too close for 'unrule': inside the shaded calf of the shield-bearer's front leg, and inside the
# lower end of the shaded leg left of the gap behind that leg.
I10_CALF = [(353.5, 362), (356.5, 362), (354.5, 369), (351.5, 375), (350, 380), (348.5, 384), (347.5, 382),
            (347.5, 377), (350.5, 371)]
I10_SHIN_RULED = [(321.5, 428), (328.5, 429), (332, 434), (336.5, 440), (339, 444.5), (341, 449.5), (339, 450.5), (334, 446),
                  (328, 440), (323, 433)]
# The ruled strip of ground in front of the shield-bearer's greaved shin, below the greave.
I10_SHIN_SHADOW = [(249, 345), (249, 348), (248.5, 350), (248, 352), (247.5, 355), (247.5, 358), (246.5, 360),
                   (245.5, 364), (244.5, 366), (244, 368), (243.5, 370), (243, 372), (242.5, 374), (243, 375),
                   (243.5, 374), (245.5, 372), (248.5, 370), (251.5, 368), (254.5, 366), (256.5, 364), (252.5, 360),
                   (250.5, 358), (250, 355), (250.5, 352), (251.5, 350), (252.5, 348), (253.5, 345)]
# The sliver of field between the two shaded legs left of the shield-bearer's front leg, under the wedge.
I10_LEG_SLIVER = [(304.5, 359), (310.5, 361), (311.5, 372), (311, 382), (310, 392), (309.5, 397), (308, 390),
                  (306.5, 378), (305.5, 368)]
# The right-hand group: the left man's far thigh, shaded under his tunic either side of his staff, is solid; the
# third man's leg between the elder's shaded leg and his own shaded one is a leg, not field.
I10_FAR_THIGH = [[(719, 356), (732, 358), (732, 363), (729, 368), (724, 367), (719, 364)],
                 [(738.5, 362), (748, 363), (756, 369), (758.5, 372), (758.5, 392), (755.5, 392), (747, 385),
                  (739.5, 378.5), (737.5, 375), (738, 366)]]
# Below that thigh, the field between his legs: a sliver left of the staff, and the gap right of it ('holes').
I10_LEG_STRIP = [(719.5, 371), (724, 370.5), (727.5, 373.5), (726.5, 377), (725.5, 381), (724.5, 385), (723.8, 387.5),
                 (723, 385), (721.8, 381), (720.8, 377.5), (719.8, 374)]
# Above the far leg, between the staff and the cloak's edge, down to the cloak's point.
I10_CLOAK_TIP = [(741, 344), (746, 338), (751, 341), (757, 336), (764, 336), (768, 341), (769, 350), (766, 360),
                 (758, 369), (750, 366), (742, 360)]
# The shaded top of that leg, either side of the staff: its ruling off, the staff and the outline kept.
I10_BACK_THIGH = [[(720, 356), (732, 358), (730, 367), (728, 370), (722, 367), (718, 362)],
                  [(741, 360), (748, 363), (755, 370), (756, 380), (755, 389), (748, 386), (736, 378), (737, 370)]]
# The elder's shaded back foot: its ruling off.
I10_ELDER_FOOT_RULED = [(818, 455), (826, 448), (836, 445), (851, 444), (852, 458), (816, 458)]
I10_ELDER_BACK_FOOT = [(814, 456), (826, 446), (836, 443), (853, 442), (855, 459), (814, 459)]
# The elder's front foot, below the line of its instep.
I10_ELDER_FOOT = [(772, 455), (780, 448), (788, 442), (800, 443), (803, 445), (804, 452), (803, 457), (772, 457)]
# Inside the dark horse's two shaded legs (middle of the plate): all the ruling, so no stubs line the contours.
I10_DARK_PAIR_RULED = [[(534, 370), (539, 366), (540, 375), (545, 383), (546, 403), (547, 432), (551, 440), (556, 447),
                        (560, 453), (544, 453), (541, 446), (537, 441), (533, 437), (534, 431), (536.5, 411),
                        (536.5, 386)],
                       [(544, 334), (557, 346), (557, 360), (561, 369), (562, 386), (566, 412), (574, 430), (575, 438),
                        (586, 445), (589, 452), (570, 452), (563, 446), (558, 438), (555.5, 420), (554, 404),
                        (553, 395), (551, 384), (545, 373), (544, 350)]]
# Inside the shaded legs between and beside the shield-bearer's legs: all the ruling.
I10_DARK_LEGS_RULED = [[(291, 368), (299, 359), (304, 374), (305, 391), (308, 405), (311, 414), (315, 424), (318, 431),
                        (304, 437), (301, 431), (298, 416), (294, 402), (290, 391), (287, 378)],
                       [(330, 338), (339, 347), (346, 356), (340.5, 364), (336, 370), (332.5, 376), (330, 382),
                        (328, 388), (326.5, 394), (326, 400), (325, 406), (324.5, 412), (323.5, 418), (323.5, 424),
                        (322, 428), (317, 420), (314, 410), (313.5, 391), (314, 366), (325, 350)],
                       [(303, 425), (312, 424), (316, 428), (320, 434), (326, 439), (318, 441), (310, 441), (304, 438)],
                       [(318, 449), (330, 446), (340, 447), (342, 453), (341, 457), (322, 457)],
                       [(380, 398), (386, 408), (398, 424), (407, 436), (417, 442), (420, 450), (406, 452), (401, 447),
                        (397, 442), (387, 439), (383, 425), (381, 415), (380, 405)]]
I10_THIRD_LEG = [(856, 415), (869, 409), (870, 425), (870, 442), (870, 457.5), (856, 457.5), (858, 455), (860.5, 450),
                 (860.5, 440), (859.5, 434), (858, 428), (856.5, 421)]
# The field in the right-hand group: between the elder's spear and his front leg; between that leg and the staff
# beside it; between his shaded back leg and the third man's leg.
# The third man's shaded leg at the right edge: solid to its outer outline, its ruling off.
I10_EDGE_LEG = [(872, 401), (881, 398), (880.5, 404), (880.5, 412), (881, 418), (881.5, 424), (882.5, 430), (883.5, 436),
                (884.5, 442), (885.5, 446), (887, 450), (887.5, 454), (887, 457.5), (872, 457.5)]
I10_EDGE_LEG_RULED = [(876.5, 404), (879, 403), (879, 412), (879.5, 418), (880, 424), (881, 430), (882, 436), (883, 442),
                      (884, 446), (885.5, 451), (885.5, 455), (877, 455), (876.5, 430)]
I10_SPEAR_STRIP = [(782, 417.5), (786.5, 422), (786.5, 439.5), (785, 441.5), (783, 443.5), (780.5, 445.5), (779.5, 440),
                   (779.5, 434), (780.5, 428), (781.5, 422)]
I10_STAFF_STRIP = [(811, 417.5), (815.5, 418.5), (814.5, 424), (813.5, 429), (812.5, 434), (811.5, 439), (810.5, 444),
                   (809.5, 449), (808, 452), (807, 457.5), (806.5, 457.5), (806.5, 453), (804.5, 450), (804.5, 446),
                   (805, 442), (806, 438), (807.5, 434), (808.5, 430), (809.5, 426), (810, 422)]
I10_ELDER_BACK_GAP = [(854.5, 424), (855, 424), (855.5, 428), (856.5, 432), (857.5, 436), (858, 440), (858, 446),
                      (857.5, 449), (854, 449.5), (852.5, 446), (852.5, 440), (852.5, 436), (853, 432), (854, 428)]
# The sliver between the far leg and the elder's spear: too narrow to hold the field cleanly; solid.
I10_SPEAR_GAP = [(761, 372), (766, 372), (767, 400), (767, 430), (767, 455), (762, 455), (761, 430), (760, 400)]
# The ruling inside the elder's shaded leg and the third man's shaded leg: all of it, so no stubs are left.
I10_ELDER_RULED = [[(837, 418), (851, 418), (852, 428), (852, 440), (838, 441), (837, 430)],
                   [(875, 406), (882, 404), (883, 420), (884, 440), (884, 456), (876, 456), (875, 440)]]

I09_RULED_WALL = [(0, 40), (335, 40), (335, 86), (316, 90), (316, 389), (0, 389)]
I09_FEET = [[(199, 389), (231, 389)], [(238, 389), (264, 389)]]
I09_STRIDE = [(225, 330), (229, 318), (232, 324), (236, 336), (238, 345), (238, 388), (232, 388), (226, 383), (221, 378), (222, 360), (223, 350)]
I09_LEGS = [[(94, 322), (111, 324), (110, 345), (111, 353), (104, 389), (93, 389)],
            [(111, 326), (115, 330), (124, 338), (134, 345), (134, 389), (122, 389), (113, 356), (110, 345)]]
I09_BETWEEN = [(112, 357), (115, 366), (118, 376), (120, 388), (105, 388), (107, 374), (110, 362)]
I09_DARK_WALL = [[(0, 296), (22, 296), (23, 330), (21, 345), (17, 358), (11, 372), (5, 389), (0, 389)],
                 [(152, 140), (192, 140), (192, 389), (152, 389)]]
# The sky between the lyre's arms, under its yoke and over the soundbox's rim, along the zigzag of the left arm.
I09_LYRE_GAP = [(41.3, 175.2), (58, 175.2), (62, 176), (76.3, 176.3), (75.5, 183), (74.3, 190), (73.8, 196), (73.2, 203.6),
                (43.5, 203.6), (37.8, 199.6), (37.8, 196.7), (43.5, 196.7), (43.5, 190), (42.8, 188.8), (39.8, 187.8),
                (39.7, 186.6), (45.6, 186.6), (45.6, 179.5), (43, 177.8), (41.5, 177)]
# The lyre's strings across that sky, kept as whole lines. Each string is a stair of 1 px steps, one step at each
# row of the ruling; each path follows its string pixel by pixel (a row of ruling takes the string's x above it),
# so the string comes back whole and the ruling between the strings stays off.
I09_STRING_PATHS = [[(61, 175), (61, 177), (60, 178), (60, 181), (59, 182), (59, 186), (58, 187), (58, 190), (57, 191),
                     (57, 195), (56, 196), (56, 199), (55, 200), (55, 202), (54, 203), (54, 204)],
                    [(64, 175), (63, 176), (63, 181), (62, 182), (62, 186), (61, 187), (61, 190), (60, 191), (60, 195),
                     (59, 196), (59, 197), (58, 198), (58, 202), (57, 203), (57, 204)],
                    [(67, 175), (67, 178), (66, 179), (66, 183), (65, 184), (65, 187), (64, 188), (64, 191), (63, 192),
                     (63, 197), (62, 198), (62, 200), (61, 201), (61, 204)],
                    [(71, 175), (71, 178), (70, 179), (70, 182), (69, 183), (69, 186), (68, 187), (68, 191), (67, 192),
                     (67, 195), (66, 196), (66, 199), (65, 200), (65, 202), (64, 203), (64, 204)],
                    [(74, 175), (74, 177), (73, 178), (73, 184), (72, 185), (72, 188), (71, 189), (71, 192), (70, 193),
                     (70, 196), (69, 197), (69, 201), (68, 202), (68, 204)]]
I09_STRINGS = [path + path[-2:0:-1] for path in I09_STRING_PATHS]
# The last two men's feet, where they meet the plate's foot, and the ground they stand on.
I09_TOES = [(594, 371), (607, 370), (610, 377), (611, 384), (611, 390), (566, 390), (566, 386), (572, 384.5), (578, 382.5),
            (585, 378)]
# Each foot from above the ankle band down: the band and its scallops are solid with their lines cut through, and
# the foot is joined to the leg (the band's flood leaked, which left it in pale scraps over a dark bar).
I09_FRONT_FOOT = [(625, 364), (637, 364), (637, 369.5), (636.5, 372), (636, 375.5), (633.5, 377.5), (634.5, 384.5), (637, 386),
                  (637, 390), (611, 390), (612, 384.8), (615, 383.5), (617, 382.3), (619.5, 381), (621.8, 379.5),
                  (622.8, 376.5), (622, 375), (621.5, 374), (620.5, 371.5), (624.5, 370)]
I09_BACK_FOOT = [(676, 360), (688, 360), (688, 366), (689.5, 369.5), (689, 371), (690, 373.5), (689.5, 374.5), (690.5, 385),
                 (691, 386), (660, 386), (661.5, 383.6), (666, 381.5), (669, 380), (671, 378.5), (674, 376.5), (675.5, 374.5),
                 (673.5, 372.5), (673, 370), (675, 367), (676, 366)]
# The chink of paper between the two men's toes where they meet.
I09_TOE_GAP = [(612, 380.5), (614.5, 380.5), (613.5, 382.5), (612, 383)]
# A pale seam left along the front foot's instep, under its ankle band.
I09_INSTEP_SEAM = [(620.5, 374.6), (621.4, 374.6), (621.4, 377.4), (620.5, 377.4)]
I09_GROUND = [(611, 385), (726, 385), (726, 390), (611, 390)]
# The floods between the last man's legs, held above the ground, whose ruling is gone.
I09_HEEL_GAP = [(604, 315), (628, 315), (628, 376), (621, 376), (611, 383.5), (604, 386)]
I09_STRIDE_R = [(626, 290), (680, 290), (676, 372), (668, 377), (661, 382), (645, 383.5), (626, 383.5)]
# Ends of the ruling left in the shaded triangle of cloak between the bearded man and the next figure, too short
# for UNRULE: each box sits between the triangle's contours and its fold line, clear of all three.
I09_TRIANGLE_STUBS = [(403, 240, 408, 243), (408, 246, 410, 250), (403, 248, 406, 250), (411, 248, 415, 251),
                      (409, 252, 411, 253), (393, 253, 404, 291), [(394, 291), (402, 291), (399, 307), (394, 307)],
                      (395, 308, 398, 314), (395, 314, 397, 319)]
# The wall outside the outer curve of the seat's leg, up to the pixel before its contour: the ends of the ruling
# against the curve left the leg a ragged pale fringe, 1-5 px wide, beyond its line.
I09_OUTSIDE_LEG = [(19, 299), (19, 308), (20, 309), (20, 317), (21, 318), (21, 327), (20, 328), (20, 342), (19, 343),
                   (19, 350), (18, 351), (17, 352), (17, 357), (16, 358), (16, 361), (15, 362), (14, 363), (14, 365),
                   (13, 366), (12, 367), (12, 372), (10, 373), (10, 374), (8, 375), (8, 377), (7, 378), (7, 379), (6, 380),
                   (5, 381), (4, 382), (4, 383), (3, 384), (2, 385), (1, 386), (0, 387), (0, 299)]
I09_LYRE_LEFT = [(12, 178), (29, 178), (29, 182), (27, 188), (12, 188)]
I09_BOXES = [[(41, 145), (48, 145), (48, 156), (41, 156)],
             [(4, 208), (21, 208), (21, 235), (4, 235)]]
I09_SEAT = [(20, 296), (95, 296), (93, 389), (0, 389), (4, 380), (10, 370), (15, 360), (19, 348), (21, 330)]
I09_SEAT_RULING = [[(25, 300), (36, 303), (36, 326), (34, 340), (31, 350), (28, 360), (23, 368), (19, 375), (15, 381),
                    (10, 388), (6, 388), (10, 380), (14, 373), (18, 365), (20, 355), (22, 345), (25, 330)],
                   [(42, 303), (90, 303), (89, 388), (16, 388), (20, 381), (24, 375), (29, 368), (33, 360), (36, 350),
                    (39, 340), (41, 332)]]
I09_AJAX = [[(374, 94), (380, 89), (388, 87), (396, 89), (402, 95), (404, 105), (404, 120), (405, 134), (388, 134),
             (380, 132), (374, 130), (374, 122), (372, 118), (370, 112), (372, 104)],
            [(386, 132), (404, 132), (403, 150), (403, 180), (406, 200), (408, 228), (408, 234), (400, 236), (396, 256),
             (393, 256), (391, 234), (389, 200), (388, 176), (387, 160), (386, 145)]]
I09_ODYSSEUS_FOOT = [(316, 389), (344, 389)]
I09_SHADOW = [[(390, 236), (416, 236), (418, 246), (414.5, 258), (409, 280), (402.5, 302), (398.5, 316), (392, 316), (390, 280)],
              [(403, 357), (420, 357), (420, 382), (403, 382)],
              [(543, 268), (572, 268), (572, 300), (570, 340), (562, 365), (558, 382), (543, 382)]]
I09_CLOAK_END = [(259, 210), (266, 210), (267, 230), (268, 250), (268, 270), (266, 286), (263, 286), (261, 270),
                 (260, 252), (258, 230)]
I09_NOSE = [(128, 107), (131, 110), (134, 115), (131, 118), (128, 118)]
# The curl over the second forehead of the middle group, which stood out as a loose ring; and the tip of the
# first one's curl, which stood off his brow as a pale tick.
I09_CURL = [(365, 93), (370, 92), (372, 99), (366, 98)]
I09_CURL_TIP = (319, 95, 323, 105)
I09_SPECK = (130, 85, 135, 91)
# Knots of ruling in the drapery strip, packed too close for 'unrule' (they stack into upright runs).
I09_STRIP_KNOTS = [(395, 263, 404, 272), (395, 276, 400, 281), (395, 299, 400, 307)]
I09_SPECKS = [(134, 357, 142, 362), (154, 313, 160, 318), (14, 262, 19, 267), (0, 202, 3, 205)]   # scraps of the wall's ruling
# The ends of the floor line left at the plate's foot: right of Achilles' heel (with the pale dot at 148-150, 384),
# left of the next man's hem, and between Achilles' feet;
# The ruling inside the shaded back of the bearded man's near heel, inside its two contours.
I09_HEEL_RULING = [(365, 366, 367, 370), (364, 370, 368, 382)]
# The ruling's ends left as specks on the bearded man's hatched near leg, between its contours, hem to instep.
I09_NEAR_LEG_RULING = (405, 357, 417, 382)
# The paper between the near leg of the man with the raised hand and the hatched heel behind it, down to the far
# foot; and that far heel and foot, hatched, made solid out to the heel's back and down to the sole.
I09_HEEL_GAP3 = [(355, 355), (363.6, 355), (363.6, 369.4), (362.6, 370), (362.6, 373.4), (361.6, 374),
                 (361.6, 376.4), (360.6, 377), (360.6, 378.4), (358.6, 379), (357.6, 380.4),
                 (355.6, 381), (354.6, 382.4), (351.6, 383), (349.6, 384.4), (346, 384.6),
                 (345.2, 384), (345.2, 381), (346.2, 380.4), (346.2, 378), (347.2, 377.6),
                 (347.2, 374), (349.2, 373.6), (349.2, 370), (350.2, 369.6), (350.2, 368),
                 (351.2, 367.6), (351.2, 364), (353.2, 363.6), (353.2, 360), (354.2, 359.6),
                 (354.2, 356), (355, 355.6)]
# The paper either side of the bearded man's hatched near leg, below his hem: between it and the hanging cloak end on
# its left, down to the instep of its foot; and between it and his strapped leg, down to the sandal.
I09_LEG_GAPS = [[(392.5, 355.7), (400.1, 355.7), (400.8, 358), (401.1, 362.5), (402, 366.5), (402, 376.5),
                 (401, 377), (400, 378), (399, 379), (398, 380), (397, 381), (395, 382),
                 (394, 383), (392, 384), (391, 385), (390, 386), (386, 386), (385.7, 384.5),
                 (385.1, 378.5), (386, 375.3), (387, 372.7), (388.1, 370), (388.7, 366.5),
                 (389.8, 363.5), (391, 360.5), (392.1, 358)],
                [(420.2, 356.3), (423.8, 356.3), (424.1, 357.5), (427.1, 357.5), (427.7, 358.5),
                 (432.5, 358.5), (433.5, 359.7), (446.3, 359.7), (446.7, 361.5), (447.5, 363),
                 (447.5, 376.5), (447, 377.7), (446, 378.1), (444, 378.7), (441.1, 380.5),
                 (438.9, 382.1), (437, 383.3), (435.1, 384.9), (432.5, 385.3), (429, 385.7),
                 (426.8, 386.7), (425, 387.9), (422.5, 388), (422, 386.3), (421.1, 383.7),
                 (420.8, 381.5), (420.2, 380)]]
# The paper between the bearded man's back and the staff-bearer's striped cloak (a slit, then a wedge where the
# cloak's edge swings out), and between the staff-bearer's legs, from his tunic's hem down to where they meet.
I09_BACK_GAPS = [[(516.3, 222.8), (521.1, 222.8), (520.5, 224.5), (520.3, 228.5), (519.3, 230.5),
                  (519.3, 238.5), (518.4, 241.5), (518.3, 247), (517.5, 249.5),
                  (517.4, 255.5), (517.1, 257), (516.7, 257), (516.7, 252.5), (515.9, 248.5),
                  (515.7, 242.5), (515.3, 240.5), (514.7, 238.5), (514.3, 236.5),
                  (513.7, 234.5), (512.7, 232.5), (511.7, 230.5), (511, 228.5),
                  (510.7, 226.5), (510.1, 225.1), (513.3, 224.1), (516.1, 223.5)],
                 [(517, 272), (518.9, 272), (518.9, 273.9), (519.9, 274), (519.9, 275.9), (520.9, 276),
                  (520.9, 276.9), (521.9, 277), (521.9, 278.9), (522.9, 279), (522.9, 280.9),
                  (523.9, 281), (523.9, 284.9), (524.9, 285), (525.9, 286), (525.9, 287.9),
                  (527.9, 288), (527.9, 293.9), (526.9, 294), (526.9, 310.9), (525.9, 311),
                  (525.9, 316.9), (524.2, 316.9), (523.2, 314), (522.2, 312), (521.2, 310),
                  (520.2, 306), (519.2, 302), (518.2, 301), (518, 300.5), (518, 281),
                  (517, 280.5)],
                 [(532.3, 300.5), (537.7, 300.5), (538.1, 301.7), (541.1, 301.7), (541.5, 300.5),
                  (544.9, 300.7), (545.5, 302), (545.7, 305), (546.5, 305.8), (546.5, 315.8),
                  (545.5, 317), (545.5, 351.4), (544.5, 353), (544.5, 360.4), (543.5, 362),
                  (543.5, 367.4), (542.5, 369), (541.5, 370.8), (541.1, 371.9),
                  (539.5, 372.8), (538.5, 373.7), (537, 374.5), (536.1, 373.5),
                  (535.5, 370.5), (535.4, 366), (534.5, 365), (534.4, 357), (533.4, 356.4),
                  (533.4, 349), (532.4, 348.4), (532.4, 343), (531.4, 341.8), (531.4, 333.5),
                  (530.5, 332.5), (530.1, 329.5), (529.4, 329), (529.4, 323.5),
                  (530.3, 322.8), (530.3, 319), (530.5, 318), (530.5, 314.5), (531.3, 313.8),
                  (531.3, 302.5), (532.3, 301.9)]]
# The paper between the staff-bearer's staff and his chin and throat.
I09_THROAT = [(550.3, 113.9), (552.5, 113.9), (552.7, 118.8), (557.9, 119.7), (556.9, 120.8), (555.7, 121.7),
              (553.9, 122.8), (552.7, 123.7), (551.5, 124.7), (550.1, 125.9), (549.9, 123.5),
              (550.3, 119.5)]
# The paper round the last man's staff: between it and his face, from his hair down to his fist; and below the
# fist, between the staff and his cloak's front edge, and between the staff and the staff-bearer's cloak.
I09_STAFF_GAPS = [[(636.7, 93.1), (639.9, 93.1), (640.7, 94.9), (642.5, 95.5), (648.5, 95.5), (648.7, 101.7),
                   (647.5, 101.9), (642.5, 101.9), (639.9, 102.3), (639.5, 103.5),
                   (639.5, 107.3), (638.5, 108.1), (638.5, 109.9), (637.5, 110.5),
                   (637.5, 114), (640.5, 114.5), (640.5, 120.9), (639.5, 121.5),
                   (639.5, 123.9), (640.5, 124.5), (642.5, 125.5), (643.5, 126.5),
                   (643.5, 128.5), (644.3, 129.5), (643.5, 130.5), (643.5, 132.1),
                   (640.9, 132.9), (639.1, 134), (637.5, 134.9), (633.9, 135.1),
                   (632.9, 134.1), (631.7, 133.3), (630.7, 131.9), (630.1, 130.8),
                   (629.8, 125.5), (630.8, 124.5), (630.8, 120.5), (631.7, 119.5),
                   (631.7, 115.5), (632.5, 114.5), (633.7, 113.5), (633.7, 105.5),
                   (634.7, 104.5), (634.7, 99.5), (635.7, 98.5), (635.7, 93.5)],
                  [(625.4, 155.4), (626.1, 157), (627.1, 158.3), (628.1, 160.6), (629.1, 162.2),
                   (629.1, 170.4), (628.1, 171.4), (628.1, 173.4), (627.1, 174.3),
                   (627.1, 177.5), (626.1, 178.4), (626.1, 181.5), (625.1, 182.3),
                   (625.1, 185.5), (624.1, 186.4), (624.1, 188.6), (623.1, 189.4),
                   (623.1, 192.6), (622.1, 193.4), (622.1, 197.6), (621.1, 198.4),
                   (621.1, 202.6), (620.1, 203.4), (620.1, 207), (619.1, 208), (619.1, 210.4), (618.1, 212), (617.9, 216.4), (617.2, 216.6), (617.4, 212.5),
                   (617.4, 206.5), (616.4, 205.4), (616.4, 200.5), (617.4, 199.9),
                   (617.4, 194.5), (618.4, 193.9), (618.4, 189.5), (619.4, 188.9),
                   (619.4, 181.5), (620.4, 180.9), (620.4, 176.5), (621.4, 175.9),
                   (621.4, 168.5), (622.4, 167.9), (622.4, 162.5), (623.4, 161.9),
                   (623.4, 156.5), (624.4, 155.9)],
                  [(612.4, 162), (616.1, 162), (616.1, 168.5), (615.1, 169.3), (615.1, 174.5), (614.4, 176.6),
                   (614.4, 174.1), (613.4, 173.7), (613.4, 168.4), (612.4, 167.6)]]
# The paper between the lower curve of the lyre's soundbox and the upright beside it.
# The two staffs, solid for their whole width wherever they cross the field ('thin'): the staff-bearer's from its
# finial down to the top of his fist (over his brow and profile only its outer line is covered, so the face keeps
# its lines); the last man's from its finial and swelling down to his fist, and below the fist down to where it
# goes behind the staff-bearer's cloak edge (x 615, y 193).
I09_STAFF_L = [(557, 38.6), (558.5, 38.6), (559.4, 40), (559.5, 41.5), (561.3, 42.5), (562.3, 44), (562.3, 46.3),
               (561.3, 46.3), (559.4, 47), (559.2, 50), (559, 53), (557.6, 61), (556, 67.5), (555, 79),
               (553.5, 84), (552.5, 89), (551, 95.5), (549.5, 101), (549, 104), (549, 121), (548.5, 129.3),
               (543.5, 129.3), (544, 127), (547.5, 104), (550, 80), (553, 51), (553.5, 50), (555, 48), (554.6, 45),
               (553, 44.3), (553, 42), (555.5, 41.5), (556, 39.5)]
I09_STAFF_R = [(640, 46.6), (643, 46.6), (643.6, 48.3), (646, 48.7), (647.3, 50), (647.2, 51.4), (644.4, 51.6),
               (644.2, 54), (643.2, 55), (643.2, 62), (642.2, 64.5), (640, 68), (636.5, 85.5), (633, 100.5),
               (628.2, 128), (628.2, 129.5), (623.8, 129.5), (624.2, 128), (636.6, 61), (639, 55.3), (642.4, 52.3),
               (639, 51.6), (638, 50), (638, 48)]
I09_STAFF_R_LOW = [(619, 148), (623.8, 148), (623.5, 150), (617, 192), (616, 193.6), (615, 192.5), (615, 175),
                   (619, 150)]
# The raised hand's thumb, solid from the arm's top line to its tip ('thin': too narrow to hold a fill).
I09_THUMB_RAISED = [(289, 171.2), (292, 169.4), (295, 167.8), (299, 166), (306, 162.6), (308.3, 162.6), (309.3, 164), (308.3, 166.3), (306.5, 167.4),
                    (302.5, 167.6), (300.6, 168.4), (300.6, 170.5), (299, 171.5), (290, 172.5)]
# The thumb of the clasping hand, pointing left over the other hand: its tip's curl and the strip above its crease
# line, which stays as a cut line ('thin').
I09_THUMB_CLASP = [(287.7, 190.6), (289, 189), (291, 188), (297, 187.8), (295.5, 188.6), (294.3, 189.6), (293.3, 190.6),
                   (292.3, 191.3), (291.5, 192.5), (289.5, 192.6), (288, 191.8)]
# The light-drawn man's shoulder under his nape, below its contour: the field had bitten into it.
I09_NAPE = [(402.5, 131), (403.6, 133.8), (409, 134.2), (411.5, 135.2), (413.5, 136.2), (415.5, 137.8), (416.6, 139.6),
            (417.6, 142.2), (417, 147), (412, 150), (404, 152), (401.5, 150), (401.5, 133)]
I09_LYRE_WEDGE = [(84, 267), (84, 272), (85, 273), (85, 277), (80, 277), (78, 276), (79, 275), (80, 274), (81, 273), (81, 272),
                  (82, 271), (83, 270), (83, 269), (84, 268)]
# The leg under the hem point: the hatched strip is its shaded front, the line at x 382-383 its back; the plate edge
# cuts off its foot.
I09_HEM_LEG = [(364, 356), (385, 356), (385, 390), (365, 390), (363, 381), (362, 375), (363, 370), (364, 365)]
I09_FAR_HEEL = [(366, 359.5), (367, 363.5), (368, 366.5), (368.5, 372.5), (368.5, 385), (366.5, 386.5),
                (362.5, 387), (360.5, 388.7), (352.5, 390), (344.5, 390), (344.5, 387.5),
                (347, 386.3), (350.5, 384.9), (353.5, 383.5), (356.5, 382.2), (359, 381),
                (361.5, 379.7), (362.5, 376.5), (363.5, 372.5), (364.5, 368.5), (365.3, 364.5),
                (365.5, 359.5)]
I09_FLOOR_STUBS = [(136, 384, 152, 390), (193, 383, 199, 390), (112, 389, 121, 390),
                   (190, 355, 193, 357)]   # and the tassel's tip below its body, which showed as a pale dot
I09_FAR_LEG = [(548, 300), (566, 300), (564, 340), (559, 360), (555, 375), (548, 375)]
# The ruling's ends left on that leg, between its contours, from the tunic's hem down to above the ankle.
I09_FAR_LEG_RULING = [(548, 303), (563, 303), (564, 310), (565, 316), (566, 326), (565, 330), (563, 336), (561, 344),
                      (560, 350), (558, 358), (556, 364), (547, 364), (547, 320), (548, 319)]
I09_LYRE_TOP = [(50, 145), (81, 145), (81, 150), (80, 156), (79, 161), (70, 161), (60, 161), (51, 159)]
I09_OVER_ARM = [(256.5, 150.5), (300.5, 150.5), (305.5, 155.5), (310.3, 160.5), (310.3, 162.8), (305.9, 162.8),
                (305.7, 165.8), (304, 166.5), (302, 166.8), (300, 167.3), (295.5, 167.1),
                (292.5, 167.7), (290, 169.1), (285.5, 170.9), (280, 172.1), (276.8, 172.6),
                (274.3, 173.6), (271.5, 174.3), (260.5, 174.3), (258.5, 170.5), (256.5, 160.5)]
# The raised hand over the handclasp: forearm, thumb and fingers, inside their contours.
I09_ARM = [(257.5, 176.5), (264.5, 176), (272.5, 175.8), (275.5, 175), (278.5, 174), (283.5, 172.8),
           (290.5, 170.9), (294.5, 169.5), (300, 169.1), (302.5, 168.5), (305.5, 167.1),
           (306.5, 165), (308, 164.1), (309.3, 164.8), (308.9, 166.9), (307, 168.1), (303.8, 169.9),
           (303.3, 171.5), (306.5, 172.8), (310.5, 173.9), (315.5, 174.9), (319.5, 175.8),
           (322.5, 176.8), (323.8, 178.5), (323, 179.8), (319.5, 180.3), (316.5, 181),
           (312.5, 181.9), (303.5, 182), (297.5, 181.5), (294, 180.1), (290.5, 180.8),
           (288.5, 181.8), (285.5, 183.5), (281.5, 185.3), (277.5, 187), (274.5, 188.5),
           (270.5, 190.3), (266.5, 191.5), (262.5, 192.5), (257.5, 190.5)]
# The paper round that hand: between thumb and fingers and on past the fingertips to the next man's cloak, under
# the fingertips between the two hands, and the wedge between the raised forearm and the arm below it.
# The last six: the sliver between the two hands, x 297-311, where they nearly meet.
I09_HAND_GAPS = [[(310.3, 160.5), (328, 160.5), (328, 176.5), (327.5, 178), (327.1, 179.5), (326.7, 181.5),
                  (326.3, 184), (326, 185.7), (321.5, 185.7), (316.5, 185.7), (313, 185.7),
                  (313, 183.9), (314.5, 183.1), (318, 182.6), (320, 181.5), (324, 180.8),
                  (325.1, 179.7), (325.1, 177.9), (323.1, 176.1), (321.7, 174.9),
                  (316.5, 174.2), (313, 173.6), (312.3, 172.9), (309.8, 172.4), (307, 171.7),
                  (304.8, 171.1), (304.2, 170.1), (305.5, 169.4), (308.8, 168.4),
                  (310.1, 167.1), (310.3, 165.7), (310.3, 163.5)],
                 [(274, 190.7), (278.5, 188.4), (282.5, 186.6), (286, 184.9), (289, 183.2), (291.5, 182.1),
                  (294, 181.9), (296.1, 182.9), (296.5, 186.5), (295.5, 188.5),
                  (293.8, 188.7), (291.5, 188.1), (290, 188.3), (287.5, 189.7),
                  (284.5, 191.3), (279.5, 191.5), (275.5, 191.5), (269.5, 191.7)],
                 [(297, 182), (299, 182), (299, 187), (297, 187)],
                 [(300, 182), (302, 182), (302, 183), (300, 183)],
                 [(303, 183), (304, 183), (304, 183), (303, 183)],
                 [(304, 182), (305, 182), (305, 184), (304, 184)],
                 [(306, 183), (308, 183), (308, 184), (306, 184)],
                 [(309, 183), (311, 183), (311, 186), (309, 186)]]

I01_WALL = [(95, 215), (600, 215), (600, 404), (95, 404)]   # the ruled wall (hatch: its strokes do not stop a hole)
# The armour stand's two tapering legs under the cuirass, ruled dark: solid, their ruling kept as drawn.
# The fill runs to the shin and knee in front of them.
I01_STAND_LEGS = [(100.5, 264), (140, 264), (140, 295), (147, 300), (142, 310), (137, 320), (131, 332), (125, 341),
                  (119.5, 349), (116, 353), (113.5, 350), (110.5, 340), (107, 330), (104.5, 320), (102.5, 310), (101, 300),
                  (99.5, 280)]
# The helmet's plume on the stand: a fan of fine feathers, too faint to stand as lines; kept as one solid fan
# out to the feather tips, its edge toothed where the feathers end.
I01_PLUME = [(112, 94), (104, 92), (96, 89), (89, 85), (87, 80), (94, 75.5), (94, 68), (100, 64.5), (101, 55), (106.5, 56),
             (111, 49), (117, 52), (121, 47.5), (125, 54), (128, 61), (134, 55), (141, 50.5), (147.5, 50), (149, 56),
             (155, 59), (153, 66), (158, 72), (164, 77), (166, 83), (160, 89), (152, 93), (143, 97), (130, 93), (120, 92)]
# The ruled wall seen under the chair and the stretched leg: either side of the stand's pole, between the
# hanging cloth and the far foot, behind the far foot to the chair's leg, and from the leg to the shield.
I01_UNDER = [[(111.5, 391.5), (119, 382.5), (122.5, 378), (122.5, 391.5)],
             [(132, 391.5), (132, 374), (145.5, 360.5), (146.3, 361.5), (146.3, 375.8), (141, 376.3), (140.7, 384.2),
              (138, 384.6), (138, 391.5)],
             [(178.5, 347.5), (180.5, 348), (186, 357), (191.5, 366), (192.5, 372), (191.5, 379), (188, 386), (183, 388.5),
              (178.5, 389)],
             [(219.5, 321.5), (225.5, 321.5), (226.5, 327), (227.3, 330), (227.3, 391.5), (198, 391.5), (201, 388.5),
              (210, 382), (217, 377.5), (219, 374), (219.5, 368)],
             [(239, 331), (243.5, 329), (245, 335), (246, 350), (247, 365), (248.5, 378), (250, 386), (250, 395.3),
              (238.8, 395.3)]]
# Achilles' footstool: solid, to its own contours, on past the chair's leg to the shield; the faint dotted edge
# across its top goes, the toes and the chair's foot stay drawn on it. Its two ends are ruled dark and stay solid:
# both are ruled too densely to unrule, so their ruling is rubbed out (the near end's edge line stays).
I01_STOOL = [(26, 392.5), (228, 392.5), (238, 396), (256, 397.5), (265, 401), (271, 405), (277, 410), (284, 415.5),
             (230, 415.5), (180, 418.5), (128, 420.5), (100, 423), (80, 423), (52, 418), (26, 412.5)]
I01_STOOL_END = (26, 393, 32, 412)
I01_STOOL_SHADE = [(249, 398), (256, 398.5), (264, 401.5), (270, 405.5), (276, 410.5), (282, 414.5), (249, 414.5)]
# The dark blocks behind the sword (part of the seat): ruled too densely to unrule; solid, their ruling rubbed out.
I01_BLOCK = [[(304, 241.5), (320.5, 241.5), (319.5, 252), (318, 264), (307, 264.5)],
             [(290.5, 267), (298, 267), (299.5, 289), (290, 289)]]
# The wall between the sword and shield and Patroclus.
I01_W1 = [(310.5, 212), (310, 222), (309.5, 228), (308.5, 233), (307, 238.5), (322, 238.5), (322.5, 242), (322.5, 262), (324.5, 266), (328, 278), (329, 288), (333, 294),
          (334.5, 300), (340.5, 306), (345.5, 312), (349.5, 318), (352.5, 324), (354.5, 330), (356.5, 336), (357.5, 342),
          (358.5, 348), (359.5, 354), (358.5, 360), (360.5, 366), (357.5, 372), (355.5, 378), (353.5, 384), (350.5, 390),
          (346.5, 396), (341.5, 404), (350.5, 404), (355.5, 396), (357.5, 390), (359.5, 384), (360.5, 378), (362.5, 372),
          (364.5, 366), (366.5, 360), (367.5, 354), (368.5, 348), (371.5, 342), (376.5, 336), (378.5, 330), (375.5, 324),
          (372.5, 318), (372.5, 312), (368.5, 306), (370.5, 300), (367.5, 294), (367.5, 288), (368.5, 282), (369.5, 276),
          (366.5, 270), (363.5, 264), (363.5, 258), (361.5, 252), (361.5, 240), (362.5, 234), (362.5, 222)]
# Between Patroclus' legs.
I01_LEGS_P = [(394, 363), (392.5, 366), (389.5, 371), (386, 376), (383.5, 381), (380, 386), (377.5, 391), (375.5, 398),
              (375, 404), (406, 404), (405, 398), (403, 391), (401.5, 386), (399.5, 381), (398.5, 376), (397.5, 371),
              (396.5, 366)]
# Between Patroclus' pointing forearm and Briseis, under his hand.
I01_ARM_GAP = [(459.5, 170.5), (457.5, 180), (460, 190), (459.5, 200), (460.5, 206), (467.5, 206), (468.5, 200), (469.5, 190),
               (471.5, 180), (473, 171), (470, 170.5)]
# The wall between Patroclus and Briseis, and the strip above it between his hanging cloak and her arm.
I01_W2_TOP = [(456.5, 232), (466, 232), (466.5, 245), (468.5, 256), (468, 266), (457, 266), (456.5, 245)]
I01_W2 = [(443.5, 264), (442.5, 270), (433.5, 276), (433.5, 288), (432.5, 294), (432.5, 300), (431.5, 306), (430.5, 312),
          (430.5, 324), (427.5, 330), (426.5, 336), (426.5, 366), (425.5, 372), (425.5, 396), (428.5, 404), (466.5, 404),
          (469.5, 396), (471.5, 390), (471.5, 384), (474.5, 378), (476.5, 372), (478.5, 366), (480.5, 360), (483.5, 354),
          (481.5, 348), (474.5, 342), (471.5, 336), (472.5, 330), (473.5, 324), (473.5, 318), (474.5, 312), (475.5, 306),
          (475.5, 288), (473.5, 282), (471.5, 276), (471.5, 270), (470.5, 264)]
# Between Briseis' skirt and the first herald's far leg.
I01_BH1 = [(554.5, 351), (554.5, 357), (553.5, 363), (552.5, 369), (550.5, 375), (550.5, 381), (549.5, 387), (548.5, 393),
           (548.5, 404), (568.5, 404), (568.5, 399), (574.5, 393), (575.5, 387), (577.5, 381), (578.5, 375), (575.5, 369),
           (575.5, 363), (567.5, 357), (563.5, 351)]
# The stippled shadow on the first herald's far leg.
I01_FAR_LEG = [(584, 380), (596, 384), (589, 396), (592, 406), (575, 406), (573, 398), (578, 388)]
# The second herald: between his legs; between his cloak, his front leg and the staff.
I01_LEGS_H2 = [(728, 350), (770, 330), (765, 404), (735, 404)]
I01_STAFF = [(785, 180), (816, 180), (817, 200), (828, 250), (840, 300), (852, 350), (859, 380), (864, 400), (864, 404),
             (794, 404), (786, 399.5), (778, 395), (773, 391), (772, 372), (769, 345), (768, 335), (772, 322), (785, 300)]
# The second herald's staff beside that hole, solid (the hole would thin it to two lines).
I01_STAFF_BAR = [(814.5, 185), (817.5, 200), (829, 250), (840.5, 300), (852.5, 350), (859.5, 380), (864.5, 400), (865, 404),
                 (872, 404), (872, 400), (867, 380), (860, 350), (848, 300), (837, 250), (825, 200), (822, 185)]
# The floor: its ruling goes, between and under the feet, so each foot stands clear of the field (no strip).
I01_FLOOR = [[(282, 416.5), (290, 421), (300, 421.5), (312, 421), (322, 418.5), (331, 414), (338, 408.5), (342, 404),
              (351, 404), (349.5, 408), (350, 413.8), (360, 414.2), (371, 414.8), (379, 419.5), (383, 423), (282, 423)],
             [(399, 417), (403, 410), (405.5, 416), (406, 423), (397, 423)],
             [(376.5, 402), (403.5, 403), (403.5, 409), (403, 413), (401.5, 415.5), (396, 413.5), (389.5, 410.5), (382.5, 406.5)],
             [(428.5, 404), (469, 404), (465, 409), (461, 414), (459, 419), (458, 423), (449.5, 423), (446.5, 419),
              (441.5, 415.5), (436.5, 412.5), (431.5, 410), (426.5, 407.5)],
             [(546, 404), (568.5, 404), (567.5, 408), (569, 412), (583.5, 412), (584.5, 414), (586.5, 415.6), (589.5, 417),
              (591, 417.6), (623.5, 417.6), (623.5, 423), (546, 423)],
             [(722.5, 423), (722.5, 418.5), (721.5, 416.5), (718.5, 415), (716.5, 414), (714, 412.5), (724, 412), (743.5, 412),
              (746, 404), (754.5, 404), (755.5, 409), (756.5, 415.5), (785, 415.8), (790, 416.6), (808.5, 416.6), (808.5, 410.5),
              (811, 406), (811, 404), (862, 404), (864.5, 423)]]
# Between the first herald's robe, his near foot and the second herald's cloak and back boot.
I01_FEET_GAP = [(643, 391.5), (647, 389.5), (652, 386.5), (656, 382), (659.5, 377), (662, 374.5), (664.5, 374.5),
                (664.5, 393), (669, 396.5), (676, 397.5), (679.5, 399), (677.5, 402), (675.5, 406), (674.5, 410.5),
                (662, 410.5), (656, 407.5), (651, 406), (644.5, 403.5), (642, 399)]
# Between the second herald's back boot, the shaded lining of his cloak and the rod beside it.
I01_BOOT_GAP = [(702.5, 399.5), (710, 392.5), (717, 388), (723.5, 389), (729, 400), (734, 409.5), (711, 409.5)]
# The first herald's stippled far foot runs on under his near foot: its toes reach down to the floor, (585-624, 410-417),
# the far end ruled dark. Solid, their stipple and ruling rubbed out (too dense to unrule); the floor opened round
# them follows the toes' contour.
I01_FAR_TOES = [(578, 409.5), (585, 410), (586.5, 412.5), (588.5, 414.3), (591, 415.5), (594, 416.6), (607, 416.6), (610.5, 416),
                (623.5, 416), (623.5, 411.5), (609, 411.5), (600, 410), (590, 409)]
I01_FAR_TOES_FOOT = [(587, 413), (593, 417), (624, 417)]   # their bottom contour, shut for the flood
I01_FAR_TOES_RUB = [(585, 410, 596, 411), (587, 411, 601, 412), (588, 412, 623, 413), (590, 413, 623, 414), (592, 414, 623, 415),
                    (594, 415, 623, 416)]
# The second herald's back boot: its toes, drawn as slanting strokes, run off the plate's foot at (704-721, 413-423).
I01_BOOT_TOE = [(706, 413), (711, 413), (714, 414.5), (717, 416), (719.5, 417.5), (721, 419), (721, 423), (704, 423)]
# The front boot's toe, down to its sole line and out to its tip at x 807; the two level strokes across it rubbed out.
I01_FRONT_TOE = [(786, 412.5), (795, 411.5), (803, 410.5), (806.4, 410.8), (806.4, 415.6), (797, 415.4), (790, 414.8)]
I01_FRONT_TOE_RUB = (790, 413, 807, 415)
# Scraps of the floor's ruling left along outlines: the top stroke between the back boot and the rod, a stub
# right of the rod, two specks at the front foot's toe and left of Briseis' skirt, ruling ends at the front shin,
# the ruling's ends against the staff's foot.
I01_SCRAPS = [(713, 410, 733, 412), (741, 410, 745, 412), (443, 418, 448, 423), (458, 417, 462, 423), (427, 400, 432, 410),
              (862, 410, 868, 423)]
# Briseis' toe, under her hem.
I01_TOE = [(518, 419), (521, 416), (525, 415), (530, 416), (534, 419), (535, 423), (517, 423)]
# Patroclus' back foot, heel to toes (the floor opened round it cuts into its contour).
I01_BACK_FOOT = [(357, 395), (373, 395), (374.5, 402.5), (379.5, 408), (387, 412.5), (394, 415.5), (399, 417.5), (398, 420.5),
                 (395, 421), (385, 419.5), (377, 416), (370, 413), (360, 412), (353, 411), (353.5, 405)]
# Patroclus' front foot, running off the plate's foot.
I01_FRONT_FOOT = [(406.5, 398), (423, 398), (423.5, 410), (429, 413), (434, 415.5), (439, 418.5), (443.5, 421.5),
                  (445.5, 423), (409.5, 423), (408, 412)]
# The second herald's staff, on down to the plate's foot; the floor's ruling across it rubbed out.
I01_STAFF_FOOT = [(866.4, 404), (869.4, 423), (875.4, 423), (872.6, 404)]
# The helmet's neck guard on the stand, under its back edge: solid to its faint left contour, its shading kept.
I01_NECK_GUARD = [(106.5, 109), (106, 115), (106, 120), (107, 125), (109, 129), (112, 131.5), (116, 131), (116, 109)]
# The cuirass's shoulders either side of the helmet, down to the top of its panels at y 150: solid.
I01_SHOULDER_L = [(97.5, 135), (101, 133.8), (105, 133), (109, 132.6), (114, 132.3), (114.5, 158), (100, 158), (97.5, 151)]
I01_SHOULDER_R = [(137, 136.5), (141, 135.5), (144, 134), (148, 133.5), (152, 133.5), (152.5, 151), (137, 151)]
# Background shut in by the hands: the triangle between Patroclus' raised thumb, his fingers and Briseis'
# shoulder; the triangle between his lower hand's top, its first finger and her arm; the strip above that hand.
I01_HAND_GAPS = [[(470, 150.6), (473.5, 150.6), (477, 153.4), (467.2, 153.4), (468.5, 151.6)],
                 [(466, 212.6), (468.4, 212.6), (468.4, 216.4), (469.3, 218.6), (469.3, 221.4), (468.6, 221.4),
                  (466.4, 216.8), (466, 214.6)],
                 [(458.8, 205.5), (468.4, 205.5), (468.4, 210.2), (466.6, 209.2), (462.4, 208.2), (458.8, 208.2)]]
# The top line of his lower hand, from where the forearm meets that background to her arm: it has background on
# both sides, so it stays a pale line.
# Patroclus' raised thumb on Briseis' shoulder, solid between its two lines from the hand to its tip ('thin': too
# narrow to hold a fill; it showed as field between its lines).
I01_THUMB = [(452.5, 159.6), (455.4, 157.2), (457, 155), (459, 153), (461.4, 150.8), (464, 149), (466.5, 147.8),
             (469.3, 146.6), (471.6, 144.8), (472.8, 145), (473.6, 146.5), (473.4, 148.4), (471.6, 149.6), (468.6, 150.8),
             (466, 152), (465.2, 153.6), (465.6, 156), (458, 157.5), (454, 160.5)]
# The paper between the first herald's legs, under his hem and above his far foot's toes.
I01_LEGS_GAP = [(600, 382.5), (609, 382.5), (610, 383.5), (617.4, 383.5), (619, 385.2), (619.2, 388.5), (620.2, 390.3),
                (621.2, 392.5), (622.2, 395), (623.2, 398), (624.2, 401), (625, 404.2), (625, 410.2), (605, 410.2),
                (600.4, 409), (599, 408), (597.5, 406.5), (596.4, 404.6), (594.5, 402.4), (592.5, 400.5), (592.3, 395),
                (593.6, 393.4), (594.6, 390.5), (595.8, 388), (596.8, 386), (597.8, 384), (599.6, 382.6)]
# The far foot's toes under the near heel, beside that opened gap: too thin to hold their fill on their own once the
# gap above them is field, so solid by 'thin', as they stood before.
I01_FAR_TOES_TIP = [(601, 411.2), (622, 411.2), (622, 415.2), (601, 415.2)]
I01_HAND_LINE = [(461, 208.6), (463, 209.4), (465.5, 210.2), (467.5, 211), (469.4, 211.6), (469.4, 213), (467, 212.6),
                 (465, 211.8), (462.5, 210.8), (461, 210.4)]
# The narrow wedge of background where the two heralds' cloaks meet, (661-665, 178-188).
I01_CLOAK_GAP = [(660.8, 178.4), (665.4, 178.4), (665.2, 180.4), (664.4, 182.6), (664.4, 188.4), (663.6, 188.4),
                 (662.6, 184.6), (661.6, 181.4)]
# The first herald's staff head above his hair, and the second herald's staff, its knob included, to his hand and from
# his hand down to the plate's foot: each solid for its whole width, its two engraved lines included.
I01_FINIAL = [(610.6, 50.6), (612.6, 50.6), (614, 54), (614.8, 50.6), (616.4, 50.6), (616.6, 55.6), (617.4, 57.2),
              (619.6, 59.6), (620.6, 61.4), (621.4, 63), (621.4, 66.4), (622.4, 68.4), (623.4, 69.2), (624.4, 70.4),
              (624.4, 72.6), (623.4, 73.6), (624.4, 75.6), (624.6, 78.4), (625.4, 80.4), (625.4, 82), (618.6, 82),
              (619.6, 78.4), (618.6, 75.4), (617.6, 74.4), (615.6, 73.2), (616.4, 70.6), (616.4, 69.6), (614.6, 67.4),
              (613.6, 65.4), (612.6, 63.4), (612.6, 56.4), (611.6, 55.2), (609.6, 54.4), (609.6, 52.2)]
I01_STAFF_SHAFT = [(780.6, 38), (782, 37.4), (783.6, 36.4), (786.6, 36.4), (790.4, 37.4), (790.6, 39.4), (789.6, 41),
                   (790.4, 43), (791.4, 45), (792.4, 47), (792.4, 51), (791.6, 52.6), (794.4, 54), (794.4, 56.6),
                   (793.4, 58.6), (793.4, 61), (794.4, 64), (813.4, 148), (813.4, 152), (807.6, 152), (806.6, 148),
                   (787.6, 64), (786.6, 59), (784.6, 55.6), (784.4, 52.6), (783.4, 50), (782.6, 47), (783.4, 44.6),
                   (783.4, 42), (782.4, 41), (780.6, 40.4)]
I01_STAFF_LOW = [(812.6, 171.6), (818.4, 171.6), (872.6, 404), (875.4, 423), (869.4, 423), (866.4, 404)]
# The rod beside the second herald's back boot, from the cloak's lining down to the floor: solid, full width.
I01_ROD = [(724.6, 385), (730.4, 385), (730.4, 387), (731.4, 390), (732.4, 393), (733.4, 396), (735.4, 400), (736.4, 404),
           (738.4, 407), (739.4, 410), (740.4, 413), (734.6, 413), (733.6, 410), (732.6, 407), (731.6, 404), (729.6, 400),
           (728.6, 396), (726.6, 393), (725.6, 390), (724.6, 387)]

I04_SKY = [[(0, 0), (130, 0), (130, 424), (0, 424), (0, 198), (0.5, 201), (1.5, 207), (3, 212), (4.5, 216), (5.5, 222),
            (6.5, 228), (8, 231), (9.5, 234), (11, 237), (12.5, 240), (14.5, 243), (16.5, 246), (18.5, 249), (20.5, 252),
            (22.5, 255), (25, 258.5), (27.5, 262), (29.5, 266), (32, 266), (30, 260), (25, 240), (20, 215), (17, 190),
            (0, 192)],
           [(130, 125), (345, 125), (345, 424), (227, 424), (227, 399.5), (239, 399.5), (240, 395), (232, 393),
            (226, 390), (222, 386), (219, 382), (219, 377), (222, 371), (225, 366), (229, 360), (232, 353), (235, 347),
            (233, 342), (214, 342), (214, 399.5), (227, 399.5), (227, 424), (130, 424)],
           [(396, 0), (560, 0), (560, 82), (345, 82), (345, 24), (396, 24)],   # (not the curl of the veil)
           # (not the sceptre where it passes the throne's edge, nor the knob on the throne's post: their
           # lines are faint, and they broke into dashes)
           [(345, 82), (502, 82), (502, 140), (345, 140)], [(502, 82), (530.5, 82), (529, 94), (502, 94)],
           [(519, 94), (529, 94), (526.7, 108), (519, 108)], [(502, 108), (526.7, 108), (525, 140), (502, 140)],
           [(535, 82), (560, 82), (560, 140), (529, 140)],
           [(345, 140), (560, 140), (560, 424), (345, 424)],
           # (not the top stroke of the ruled ground under Hebe's rear foot: it stays as the sole and ground line)
           [(560, 100), (668, 100), (668, 294), (664, 302), (658, 314), (653, 326), (648, 339), (640, 347), (629, 352),
            (629, 359.5), (666, 359.5), (668, 320), (668, 294), (668, 100), (720, 100), (720, 424), (560, 424),
            (560, 363.5), (663, 363.5), (663, 360.5), (560, 360.5)],
           # (not the right cloud's top under Hebe and the chair, now inside the solid ground: its line is faint)
           [(770, 0), (899, 0), (899, 424), (845, 424), (845, 395), (836, 386), (818, 381), (800, 381), (790, 386),
            (782, 395), (776, 401), (765, 401), (752, 406), (742, 411), (733, 419), (729, 424), (720, 424), (720, 230),
            (835, 230), (835, 165), (800, 150), (800, 85), (770, 85)],
           # (the specks inside that cloud, below its line)
           [(736, 424), (745, 416), (755, 412), (766, 408.5), (779, 409), (784, 403), (790, 396), (801, 390), (817, 389),
            (832, 391.5), (845, 397), (845, 424)]]
# The stars.
I04_STARS = [[(30, 0), (110, 0), (110, 30), (85, 50), (70, 65), (60, 80), (52, 112), (30, 112)],
             [(770, 0), (899, 0), (899, 140), (870, 140), (850, 135), (835, 128), (805, 128), (800, 110), (795, 85),
              (770, 85)],
             (148, 115, 168, 126)]   # a dark ruled stroke left between Poseidon and Athena
# The stars at the right, one by one: the lower ones stand in the ruled sky, which stays off.
I04_STARS_R = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in (
    (771, 0, 784, 10), (789, 11, 804, 26), (808, 30, 824, 44), (822, 48, 840, 65), (840, 69, 851, 80),
    (854, 85, 867, 98), (880, 115, 893, 128))]
# The rays round the head of the seated god at the right, above it and either side, clear of the sky's ruling.
I04_RAYS = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in (
    (843, 118, 873, 128), (829, 124, 852, 200), (874, 124, 899, 200))]
# Hebe's rear leg behind the robe, calf to sandal, ruled dark: solid between its line and the robe, down to the
# sole, its ruling kept (carved out of I04_SKY).
I04_REAR_LEG = [(667, 294), (664, 302), (661, 308), (658, 314), (655, 320), (653, 326), (651, 332), (648, 339),
                (645, 343), (640, 347), (634, 350), (628, 353), (620, 355), (612, 356), (611, 362), (640, 362.5),
                (664, 362.5), (666, 330), (668, 300)]
# Her rear sandal, hatched almost black: solid, its hatching taken off inside its upper line and sole.
I04_SANDAL_HATCH = (613, 358, 626, 361)
I04_SANDAL = [(612, 357), (618, 355.5), (625, 355), (629, 356), (630, 361), (612, 361.5)]
# The spout of the jug in Hebe's hand, drawn too faintly to hold a flood.
I04_SPOUT = [(649, 281), (652, 278.5), (658, 277.5), (664, 278), (666.5, 280), (666.5, 284), (660, 281), (654, 281.5),
             (650.5, 284)]
# Hebe's face and neck, between the profile and the back of the neck: the profile is too faint to hold a flood.
I04_FACE = [(654, 104), (653, 121), (652.5, 124), (656, 125.5), (658, 128), (659, 131), (661, 132), (667, 133), (668, 137),
            (669, 141), (684, 141), (686, 137), (685, 128), (686, 121), (688, 114), (675, 108), (660, 102)]
# Zeus' chest and raised arm, drawn too faintly to hold a flood.
I04_ZEUS = [(437, 93), (439, 86), (442, 81), (447, 80), (468, 80), (476, 79), (482, 78), (495, 72), (520, 67),
            (535, 61), (548, 57), (548, 63), (547, 68), (545, 73), (542, 77), (538, 81), (532, 83), (526, 86),
            (518, 88), (510, 90), (505, 95), (503, 100), (500, 115), (498, 135), (470, 138), (437, 138)]
# The sceptre where it passes the throne's edge: its left line stays, its right line goes, and the shaft is solid.
I04_SCEPTRE_LINE = [(534.5, 84), (538, 84), (533.5, 141), (530, 141)]
I04_SCEPTRE = [(533, 84), (538, 84), (533.5, 141), (528.5, 141)]
# The footstool under his feet.
I04_STOOL = [(397, 240), (483, 240), (483, 268), (397, 268)]
# The two flying figures at the top, with their veils.
I04_FLY_L = [(200, 40), (205, 25), (220, 12), (245, 3), (270, 0), (357, 0), (384, 1), (387, 4), (390, 7), (392, 10), (393, 14),
             (388, 18), (383, 20), (372, 20), (362, 19), (355, 19), (350, 20), (346, 24), (343, 28), (340, 33),
             (337, 37), (335, 42), (332, 47), (328, 50), (320, 52), (300, 55),
             (290, 70), (270, 95), (255, 105), (240, 115), (220, 122), (200, 120), (180, 112), (160, 105), (140, 100),
             (135, 92), (150, 70), (175, 55)]
I04_FLY_R = [(563, 8), (570, 0), (650, 0), (660, 15), (690, 15), (715, 20), (735, 28), (750, 42), (758, 58),
             (764, 75), (767, 92), (745, 92), (720, 88), (695, 92), (668, 96), (650, 95), (645, 110), (640, 112),
             (628, 95), (615, 85), (605, 82), (600, 70), (598, 55), (585, 45), (575, 30)]
# The clouds along the foot of the plate: their tops are where the ruling stops.
I04_CLOUD_L = [(0, 358), (15, 358), (28, 359), (36, 363), (50, 365), (60, 369), (66, 376), (68, 386), (74, 382),
               (84, 380), (96, 382), (104, 388), (108, 398), (120, 400), (135, 402), (144, 403), (147, 409), (147.5, 412.5),
               (155, 412.5), (156, 410), (155, 406), (153, 403), (189, 403), (186.5, 405), (183.5, 407), (180.5, 410),
               (179.5, 413), (182, 415.5), (186.5, 419), (188.5, 424), (0, 424)]
# The ground under Poseidon's feet, from the foot of Athena's throne leg to the cloud at the old man.
I04_CLOUD_LR = [(201, 403), (210, 403), (240, 403), (330, 403), (340, 400), (340, 424), (200.5, 424), (200.5, 408)]
# Ruled floor seen under Poseidon's throne: between the cloud's lobe and his hanging drapery; and between the
# drapery and Athena's throne leg, from under the seat down to the plate's edge (its curl stays).
I04_FLOOR_A = [(144.5, 403), (152, 403), (153, 406), (153.5, 409), (154.5, 412), (148.5, 412), (147.5, 409), (145.5, 406)]
I04_FLOOR_B = [(190.5, 376.5), (199.5, 376.5), (199.5, 382.5), (195, 383), (193, 385), (193, 390), (195.5, 392),
               (199.5, 393.5), (199.5, 401.5), (198, 403.5), (196, 405.5), (199.5, 407.5), (199.5, 424), (188.5, 424),
               (186.5, 419), (182, 415.5), (179.5, 413), (180.5, 410), (183.5, 407), (186.5, 405), (188.5, 403.5),
               (190.5, 401)]
# The ruled shadow under the ground line there: off the solid ground.
I04_SHADOW = (216, 404, 305, 412)
# The ruled shadow over the ground line between his feet: off, now that the space between his legs is solid.
I04_SHADOW_UP = (243, 394, 274, 400)
# Ruled sky inside Poseidon's throne, between its curved leg and its front post, down to the cloud;
# outside the curve, below Hermes' foot; under the seat; between Athena's throne leg and Poseidon's calf.
I04_THRONE = [(68, 294), (80, 294), (84, 304), (88, 324), (92, 340), (96, 358), (99, 380), (68, 388), (55, 370),
              (30, 362), (20, 358), (43, 350), (55, 337), (62, 320), (66, 304)]
I04_FOOT = [(0, 330), (20, 330), (30, 331), (34.5, 331.2), (31, 334.5), (27, 337.2), (23, 340.2), (19, 342.2),
            (15, 343.8), (12, 345), (8, 346.2), (4, 347.2), (0, 347.5)]   # its lower edge stops above the chair leg's line
# The ruled sky under the tip of that leg, between its inner line and the top of the cloud below: once the leg is
# shut it is shut in too.
I04_UNDER_LEG = [(11, 355.8), (12, 354.3), (16, 353.2), (20, 352.2), (24, 350.3), (27, 348.8), (30, 347.5), (33, 347.5),
                 (40, 350), (30, 354.5), (20, 356), (11, 356)]
# The tip of the throne's curved leg, sweeping off the plate's left edge: between its outer line and the inner one, solid
# ('thin'; it narrows past what a fill holds, and the plate edge lets the flood in). The inner line stays a cut line
# down to (31, 344), where the moulding beside it ends; past that the strip covers it to its lower edge.
I04_CHAIR_LEG = [(41, 326), (39, 328), (37.5, 330.5), (35, 333), (33, 334.6), (31, 336), (28, 337.6), (25.5, 339.6),
                 (22.5, 341.8), (19, 343), (15, 345), (12, 346.8), (8, 348), (3, 348.8), (-1, 349.6), (-1, 355.3),
                 (5, 355), (9, 354), (12, 353), (16, 352), (19.5, 351), (22, 350), (24, 349), (26, 348), (28, 347),
                 (30, 346), (31, 344.8), (32, 343), (34, 342), (35.5, 341), (37, 340), (39, 338), (41, 336), (43, 334),
                 (45, 332), (47, 330), (48, 328), (50, 326)]
I04_SEAT = [(111, 378), (147, 378), (147, 410), (110, 400)]
# The throne's front post below the seat, down to the cloud.
I04_POST = [(100, 350), (104, 350), (105, 368), (109, 374), (110, 394), (104, 394), (100, 376)]
# Poseidon's far leg, ruled dark all over: solid with its contours, knee to foot, its ruling kept.
I04_FAR_LEG = [(214, 342), (233, 342), (235, 347), (232, 353), (229, 360), (225, 366), (222, 371), (219, 377),
               (219, 382), (222, 386), (226, 390), (232, 393), (240, 395), (239, 399.5), (214, 399.5)]
# Between it and his near shin, under the thigh, out to Athena's throne leg: figure (the owner's ruling),
# solid down to the ground line, the shin's underside kept as a line.
I04_CALF = [(233, 349), (234.5, 351), (236, 355), (238.5, 360), (242, 365), (245, 367.5), (250, 370.5), (255, 372.5),
            (260, 375), (265, 380), (270, 383.5), (274, 388), (274, 402.5), (244, 402.5), (244, 397), (241, 394.5),
            (235, 392.5), (228, 391.5), (225.5, 389), (224, 385), (222.5, 380), (222.5, 375), (223.5, 370), (225, 367),
            (226.5, 364), (229.5, 360), (232, 356)]
# Blank paper between the old man's arms and the cloud's lobes either side of him: open. Each first outline
# bounds the flood; the second, just inside the lines, is left out of the cloud's fill (I04_CLOUD_C).
I04_LOBE_L = [(410, 366), (428, 364), (424, 382), (415, 392), (406, 401), (398, 389), (403, 376)]
I04_LOBE_R = [(546, 360), (555, 360), (566, 375), (576, 392), (565, 400), (548, 413)]
I04_LOBE_L_IN = [(406.5, 393.5), (408, 392.5), (410, 389.5), (413, 386), (417, 383.5), (422, 383), (422, 374),
                 (413, 374.5), (412.5, 377), (410.5, 381.5), (407, 384.5), (402.5, 387), (402.5, 389)]
I04_LOBE_R_IN = [(551.5, 400), (554, 397.5), (558, 395), (563, 393.5), (566, 391.5), (562, 388.5), (558.5, 385),
                 (556, 381), (553, 377), (553, 367), (545, 367), (546.5, 371), (549, 378), (550.5, 384), (550.5, 399)]
# The cloud under Zeus' footstool, on which the old man leans, and the clouds at the right.
I04_CLOUD_C = [(338, 318), (345, 313), (355, 307), (365, 304), (375, 303), (385, 303), (395, 297), (405, 291),
               (415, 288), (425, 285), (435, 284), (445, 285), (455, 282), (465, 277), (475, 276), (485, 276),
               (495, 277), (505, 281), (515, 286), (525, 284), (535, 282), (545, 283), (555, 284), (565, 289),
               (575, 296), (585, 301), (595, 302), (605, 304), (615, 308), (625, 314), (635, 321), (642, 332),
               (648, 339), (634, 351), (626, 354), (616, 356.5), (605, 360), (596, 364), (593, 376), (595, 388), (605, 396), (625, 401),
               (640, 405), (650, 413), (655, 424),
               # up a slit to the blank paper right of the old man, round it, and back down; the same left of him
               (551.5, 424)] + I04_LOBE_R_IN + [(551.5, 424), (406.5, 424)] + I04_LOBE_L_IN + [(406.5, 424),
               (330, 424), (330, 330)]
I04_CLOUD_R = [(735, 424), (742, 416), (752, 411), (765, 405.5), (778, 406), (782, 400), (788, 392.5), (800, 387.5),
               (817, 386), (832, 388.5), (838, 391), (842, 378), (853, 370.5), (867, 371), (874, 377), (882, 370.5),
               (899, 368), (899, 424)]
# The seated goddess at the right edge, and her cushion: her outlines are too faint to hold a flood.
I04_GODDESS_HEAD = [(842, 148), (848, 143), (856, 142), (872, 144), (879, 150), (883, 155), (888, 158), (885, 166),
                    (880, 171), (880, 181), (857, 182.5), (849, 181), (847, 179.5), (846.5, 177), (845.5, 175),
                    (845, 173), (842, 171.5), (840.5, 170), (841, 168), (841, 149)]
I04_GODDESS = [(857, 184), (870, 185), (882, 186), (888, 190), (891, 197), (892, 205), (893, 220),
               (894, 238), (899, 245), (899, 312), (830, 312), (820, 300), (830, 285), (836, 265), (836, 240),
               (842, 212), (848, 197), (851, 194), (856, 189)]
# Under her seat, between the sweeping line of the vase-shaped leg and the turned leg: blank paper seen
# between the chair's legs, so background. The turned leg's ring and foot stay.
I04_UNDER_SEAT = [(819, 325), (850, 325), (870, 325), (882, 326), (882, 332), (876, 333), (876, 341), (882, 342),
                  (882, 355), (876, 358), (875, 364), (868, 367.5), (853, 367.5), (848, 370), (842, 373), (838, 377),
                  (835, 382), (831, 383.5), (826, 378), (820.5, 369), (817.5, 360), (815.5, 350), (815.5, 340), (816, 330)]
# The seat cushion below her drapery: its lower line is too faint to hold a flood.
I04_CUSHION = [(818, 322), (819, 318), (824, 310), (830, 306), (899, 306), (899, 319), (893, 319), (886, 321),
               (870, 322.5), (850, 322.5), (830, 322.5)]
I04_CHAIR_SHADE = [(811, 328), (830, 328), (832, 350), (836, 372), (840, 388), (828, 384), (818, 368), (811, 348)]
# Athena's hanging arm, shoulder to the hand on her knee: its outer contour is too faint to hold a flood.
I04_ARM = [(238, 222), (244, 234), (247, 239), (250, 243), (253, 248), (256, 252), (259, 256), (263, 258.5),
           (270, 260), (277, 262), (283, 264), (289, 266), (295, 268), (301, 270), (306, 272), (310, 275), (312, 278),
           (309, 281), (298, 279), (285, 277), (270, 276), (255, 274), (246, 268), (238, 255), (232, 235), (232, 222)]
# Zeus' thunderbolt on the step, down to the step's line.
I04_BOLT = [(574, 258), (578, 257), (583, 255), (592, 255), (596, 256.5), (602, 257.5), (609, 260), (614, 262.5),
            (614, 265), (609, 266.5), (596, 267), (583, 267), (578, 266), (574, 264)]
# Shut-in sky, each outline a little outside the gap's own contours: between Poseidon's head and Athena's
# face, above her outstretched arm; above Hermes' shoulder; between Hebe's back and Ares' helmet.
I04_GAP_PA = [(130, 100), (160, 104), (180, 111), (200, 119), (222, 122), (225, 135), (215, 150), (205, 165),
              (198, 180), (196, 200), (194, 205), (186, 206), (172, 208), (162, 210.5), (156, 215), (152, 220),
              (149, 226), (148, 232), (146, 215), (147, 200),
              (150, 175), (140, 160), (130, 150)]
I04_SHOULDER = [(805, 195), (838, 195), (838, 240), (830, 232), (812, 212), (800, 212)]
I04_BACK = [(696, 140), (706, 134), (718, 133), (724, 141), (735, 146), (750, 145), (766, 142), (766, 147),
            (750, 151.5), (738, 155), (730, 158.5), (732, 160), (742, 163), (752, 166), (760, 168), (750, 185),
            (744, 199), (747, 203), (749, 212), (740, 218), (730, 216), (729.5, 206), (728.5, 201), (725.5, 195),
            (718, 182), (711, 168), (696.5, 149)]
# The ruled sky between the youth, Ares' crest, Hermes' hat and the goddess.
I04_HAT_GAP = [(785, 86), (842, 86), (842, 140), (838, 150), (837, 165), (840, 180), (843, 190), (840, 205),
               (836, 213), (823, 212), (821, 201), (825, 197), (822, 192), (815, 182), (814, 170), (806, 165), (800, 160),
               (797, 150), (797, 138), (792, 128), (785, 120)]

# The ruled sky outside the back of Hera's throne, down to the top of Hermes' cloak; the ruled back itself.
I04_THRONE_SKY = [(0, 128), (33, 128), (32.5, 130), (30.5, 135), (28.5, 140), (26.5, 143), (25.5, 147), (23.5, 150),
                  (23.5, 155), (22.5, 160), (21.5, 165), (21.5, 170), (20.5, 175), (17.5, 178), (15.5, 181),
                  (13.5, 185), (10, 188.5), (6, 190.5), (2, 193), (0, 194)]
I04_THRONE_BACK = [(26, 132), (36, 127), (43, 127), (43, 170), (20, 170), (22, 150)]
# The ruled sky left of Hermes' far leg behind Hera's throne, down to the foot: its ruling goes. (The leg itself,
# between its two contours, keeps its ruling: it is carved out of I04_SKY.)
I04_HERMES_SKY = [(0, 198), (0.5, 201), (1.5, 207), (3, 212), (4.5, 216), (5.5, 222), (6.5, 228), (8, 231), (9.5, 234),
                  (11, 237), (12.5, 240), (14.5, 243), (16.5, 246), (18.5, 249), (20.5, 252), (22.5, 255), (25, 258.5),
                  (27.5, 262), (29.5, 266), (32, 266), (33, 275), (30, 282), (0, 282)]
# Ruled ground by Poseidon's trident, between Hera's face and its left prong, down past her chin to her hand and
# Poseidon's hair: solid (the owner's ruling).
I04_POCKET = [(92.5, 123), (95.5, 123), (95.5, 129), (98.5, 131), (99.5, 135), (99, 140), (99.5, 145), (99.5, 148),
              (99.5, 150), (98.5, 152), (98.5, 155), (99, 158), (100.5, 161), (100, 165), (98.5, 168), (98, 172),
              (98, 176), (97.5, 180), (95, 180.5), (85, 180.5), (84.5, 176), (84.5, 172), (82.5, 168), (81.5, 164),
              (80.5, 160), (82, 159.5), (87.5, 159.5), (91.5, 157), (91.5, 151), (93.5, 148), (93.5, 137), (92.5, 135)]
# Ruled sky between the trident's left and middle prongs: solid (the owner's ruling).
I04_PRONGS_L = [(102, 121), (109, 121), (110, 126), (112.5, 130), (113, 135), (113, 140), (115.5, 144), (115.5, 147.5),
                (108.5, 147.5), (107.5, 141), (105, 136), (103.5, 131)]
# Blank sky between Zeus's raised arm, his sceptre and the right post of the throne, down to the lion's head.
I04_BY_POST = [(521.5, 90.5), (526, 88), (529.5, 87.5), (530, 95), (529.5, 100), (528.5, 110), (527.5, 120),
               (526.5, 130), (524.5, 137), (522, 141), (519, 145.5), (516.5, 145.5), (516.5, 127), (521.5, 126)]
# Ruled sky between the trident's middle and right prongs: solid (the owner's ruling).
I04_PRONGS_R = [(117.5, 121), (128.5, 119), (130, 146), (117.5, 148)]
I04_CLOAK = [(0, 138), (26, 138), (24, 150), (22, 160), (19, 168), (0, 170)]
# The ruled sky above Hermes' hat, between Ares' crest and the god's rays.
I04_HAT_SKY = [(798.5, 126), (836, 126), (836, 170), (831, 170.5), (826, 168.5), (819, 166.5), (815, 165.5),
               (802, 165.5), (801, 162),
               (801.5, 158), (800.5, 154), (798.5, 150)]
# The far side of the brim, above the crown: shaded, thin, its outline broken.
I04_FAR_BRIM = [(806, 168), (818, 168), (824, 169), (828, 170), (831, 172), (833, 174), (830, 176), (825, 176.5),
                (815, 176.5), (809, 176), (806, 174)]
# The ruled sky under the far side of his brim, right of the crown, down to the brim's point.
I04_UNDER_BRIM = [(816.5, 178.5), (831, 178.5), (836, 178), (836, 196), (829, 196), (827.5, 192.5), (825.5, 190),
                  (823, 188.5), (821.5, 186), (820.5, 184), (818.5, 182), (817, 180)]
# Dashed ruling under Hermes' hat brim, too broken to unrule.
I04_BRIM = [(822, 199), (830, 197), (837, 199), (838, 212), (824, 212), (820, 205)]
# Mark 7: the ruled ground behind the trident and the fan of lines from the veil to Athena's crest: solid (the
# owner's ruling), from the trident's right prong to where the ruling and the fan stop, down to Poseidon's hair.
I04_FAN = [(131, 118), (136, 104), (140, 99), (160, 103), (180, 110), (200, 118), (212, 121), (212, 126),
           (208, 135), (206, 142), (205, 150), (200, 156), (190, 160), (178, 162), (171, 165), (170, 172), (168, 180),
           (163, 186), (156, 187), (150, 181), (146, 172), (140, 168), (133, 166), (130, 150)]
# The space left of the throne post's shaft, under its block, beside Zeus' side: open.
I04_SHAFT_L = [(501, 126.5), (505, 126.5), (505, 137.5), (501, 134.5)]
# The ruled side of the seated goddess's chair, seen behind Hebe: between her robe, the streamer of her veil
# and the vase-shaped leg, down to the tassel. Solid (the owner's ruling).
I04_CHAIR_SIDE = [(762, 262), (775, 250), (786, 245), (806, 246), (808, 262), (810, 282), (813, 290), (811.5, 300),
                  (809, 320), (806, 340), (804, 370), (803, 386), (770, 392), (760, 330)]
# The ruled ground under Hebe's feet: solid, from the end of the ruling at the middle cloud to the right cloud,
# and up to the toe of her rear sandal (no dark spike of field left between toe and cloud).
I04_GROUND = [(588, 362), (598, 357), (605, 355.5), (611, 356), (612, 361.5), (630, 361.5), (664, 362.5), (700, 370), (760, 372), (806, 384), (780, 424),
              (640, 424), (588, 390)]
# Its ruling, off: left of the robe below the top stroke (which stays as the line she stands on); under the hem,
# above the right cloud's outline; and the ruled chair side behind her, below the cup's rim and Hermes' cloak.
I04_GROUND_RULED = [[(588, 364), (662, 364), (662, 424), (588, 424)],
                    [(662, 386), (681, 381), (697, 378), (714, 376), (727, 386), (747, 393), (764, 396), (790, 388),
                     (800, 386), (800, 390), (782, 397), (778, 403), (765, 402), (752, 408), (742, 413), (735, 421),
                     (735, 424), (662, 424)],
                    [(738, 255), (770, 254), (790, 252), (804, 253), (806, 262), (808, 283), (807, 300), (805, 320),
                     (803, 340), (801, 368), (797, 372), (790, 378), (775, 382), (764, 388), (748, 384), (738, 378)],
                    [(770, 382.5), (806, 382.5), (806, 385), (770, 386.5)]]

# Odysseus laid asleep on Ithaca (Odyssey 13).
# The plate's frame: a ruled line down the left edge, leaning.
O13_FRAME = [(8, 0), (14, 0), (4.5, 440), (4.3, 475), (4, 531), (0, 531), (0, 420)]
# Behind the first sailor, ruled all over, a second figure in his pose (head behind his head, arm beside his
# arm, legs beside his legs): solid, its ruling kept as drawn lines (the flood holds it once nothing opens it).
# Between the first sailor's forearm and the ruled figure's arm, down to the sleeper's hair: paper, open.
O13_FOREARM_GAP = [(205, 272), (224, 272), (238, 320), (262, 388), (240, 396), (205, 396), (203, 330)]
# Between the ruled figure's shin and foot and the first sailor's rear leg: paper, open.
O13_SHIN_GAP = [(69, 416), (35, 458), (58, 494), (69, 494)]
# Between the ruled figure's two thighs, under the first sailor's waist: paper, open.
O13_THIGH_GAP = [(126, 258), (145, 250), (166, 256), (151, 318), (148, 318)]
# The first sailor's rear calf and foot, behind his near leg.
# Its right edge follows its shin down to the top of its foot, and the foot out to the near heel.
O13_CALF = [(75, 333), (91, 349), (91, 364), (85, 375), (77, 391), (69.5, 405), (67.5, 422), (65.5, 444), (65.5, 464),
            (61, 484), (60, 490), (60.5, 501), (118, 501), (118, 494), (107.5, 491.3), (100, 489), (91, 485.5), (86, 481),
            (84, 471), (85.5, 459), (89, 450), (92.5, 441), (96.5, 432), (98.5, 425), (99, 404), (103, 364),
            (93, 349), (80, 335)]
# Between his two legs below the knees: the field between the rear shin, the near calf and the rear foot.
O13_CALVES = [(99, 423), (103, 423), (122, 494), (100, 492), (85, 486), (82, 470), (86, 452), (94, 435)]
# The ruled sea: above the sleeping man, left of the hanging robe; between the second sailor's arm and leg;
# between that leg and the stand of gifts.
O13_SEA_L = [(366, 392), (400, 384), (440, 366), (499, 366), (503, 377), (503.5, 384), (503.5, 430), (501.5, 434), (490, 434.5),
             (475, 433.5), (460, 432), (445, 431.5), (427, 429.5), (400, 429), (380, 431), (366, 433)]
# Up to the tunic's hem where the arm meets it, and out to the thigh's back contour.
O13_ARM_GAP = [(637.5, 298), (650, 298), (655, 297), (659, 294), (663, 291), (666, 288), (668.5, 284), (686, 283.5),
               (683, 288.5), (680, 292), (676, 295.5), (673, 298.5), (670, 301.5), (668, 304.5), (663, 310), (659, 316),
               (655.5, 322), (652.5, 328), (650.5, 334), (648.5, 338), (646.5, 342), (645.5, 346), (643.5, 350),
               (640, 357), (637.5, 365)]
# The narrow channel between the arm and the shin's back, where the two openings above and below it meet.
O13_ARM_NECK = [(635, 364), (638.5, 364), (638.5, 378), (635, 378)]
O13_ARM_LOW = [(634.5, 376), (638, 377), (640.5, 381), (642.5, 386), (643.5, 392), (643.5, 400), (643, 410), (643, 420),
               (644, 430), (645.5, 440), (647, 450), (648.5, 462), (623, 462.5), (622, 450), (622.5, 431),
               (628, 405), (632.5, 385)]
O13_SEA_R = [(729, 329), (749, 356), (761, 377), (724, 378), (724, 385), (723, 400), (722, 452), (678, 453.5),
             (678.5, 450), (680.5, 440), (683.5, 430), (686, 420), (685.5, 412), (682.5, 405), (681, 399), (679, 390),
             (677.5, 382), (679, 377), (684, 372), (693, 368), (703, 356), (715, 343), (724, 332)]
# Ruling stubs left on the second sailor's front shin, beside the sea opened right of it.
O13_SHIN_RULE = [(676, 372), (690, 372), (690, 455), (676, 455)]
# The ruled ground: under the feet at the left, and under the gifts at the right.
O13_GROUND = [[(17, 496), (58, 497), (60, 501.5), (113, 501.5), (113, 515), (17, 515)],
              [(188, 502), (212, 502), (240, 505), (262, 512.5), (272, 515), (272, 518), (188, 518)],
              (213, 499, 233, 502),
              [(732, 491), (860, 491), (860, 503), (856, 503), (850, 507), (850, 516), (730, 516), (730, 497)],
              (895, 465, 900, 512), (836, 487, 861, 493),
              [(897, 478), (900, 478), (900, 514), (878, 514), (882, 512), (884, 508.5), (885, 505.5), (885.5, 502),
               (886.5, 499), (887.5, 495), (889.5, 489), (892, 484), (895, 481)]]
# The gifts piled under the second sailor's leg (stand, mask, jug, vase): one solid object; the ground
# rule under them goes. Under the bowl's rim, left of its foot, the ruled sea opens.
O13_GIFTS = [(724, 452), (724, 381), (760, 380), (787, 404), (812, 426), (828, 440), (830, 455), (830, 475),
             (825, 488), (725, 488)]
O13_UNDER_BOWL = [(675.5, 468), (700, 467.5), (701, 470.5), (706, 473), (712, 473.5), (718.5, 474), (718.5, 486),
                  (708, 487.5), (700, 486.5), (684, 485), (676, 483)]
# The hanging lamp at the plate's right edge: one object, solid to its outline (its lower rim is dashed).
O13_LAMP = [(840, 337), (840, 330), (845, 327.5), (851, 325), (856, 323), (862, 322), (875, 322), (882, 323), (890, 325),
            (899, 327), (899, 340.5), (892, 341.5), (886, 342.5), (880, 343.5), (872, 345), (866, 344.5), (862, 343.5),
            (856, 342.5), (852, 341.5), (847, 340.5)]
# Above the scroll on the vessel by the sailor's knee: paper between the rim's end and the scroll's top.
O13_SCROLL_TOP = [(824.5, 345.5), (838, 345.5), (838, 352.6), (824.5, 352.6)]
# Between the vase and the second sailor's shin: the field above the vase's lip and down its right side to the
# floor, as far as the staff leaning there (flooded, so the staff stays as line).
O13_VASE_GAP = [(803, 410), (850, 450), (847, 453), (840, 491), (824, 491), (827, 470), (832, 452), (830, 445),
                (812, 440), (800, 428)]
# The staff leaning between them: line, though the field now lies on both sides of it.
O13_STAFF = [(830, 491), (838, 491), (848, 452), (841, 452)]
# The sailor's back foot: the ground rule runs into its outline.
O13_FOOT = [(867, 472), (878, 465), (884, 455), (887.5, 459.5), (891, 464), (893.5, 468), (893, 472), (891, 475),
            (889, 478), (887, 481), (886, 484), (885, 487), (884.5, 490), (883.5, 494), (882.5, 498), (881, 503),
            (879, 507), (876, 511), (872, 514), (858, 516), (855, 511),
            (863, 503), (865, 492)]
# Between the vase and the sailor's heel, above the one ground line kept.
O13_HEEL_GAP = [(832, 445), (850, 445), (866, 462), (868, 488), (830, 490)]
# The end of the sheet, by the gifts: the ground ruling erased there took its outline.
O13_CLOTH_TIP = [(726, 500), (736, 503.5), (740, 507), (744, 510), (747.5, 513), (751, 515.5), (754, 517), (750, 519.5),
                 (744, 521), (736, 523), (728, 525), (718, 527.5), (705, 529), (705, 505)]
# The sea ruled across the lower half of the hanging robe and the old man's skirt: the robe kept solid,
# its ruling off, its folds and border pattern kept.
O13_ROBE = [(507.5, 377), (516, 366), (540, 359), (555, 350), (560, 323), (586, 321), (586.5, 366), (586.5, 415),
            (583.5, 428), (581, 440), (578, 446), (560, 445.5), (540, 442), (507.5, 442)]
# The robe's right edge, out to its contour: the ruling's ends left there by the robe's unruling.
O13_ROBE_EDGE = [(584, 345), (594, 345), (594, 432), (584, 432)]
# The ruled sea between the old man's skirt and the second sailor's arm.
O13_SKIRT_GAP = [(596, 321), (599.5, 321), (600, 330), (601, 340), (602.5, 349), (605, 356), (602, 362), (600.5, 370),
                 (600, 380), (600.5, 395), (599.5, 428), (597.5, 436),
                 (595.5, 447), (586.5, 447), (587.5, 436), (590.5, 421), (594.5, 412), (594, 350), (593, 335)]

# The remains on the shore: the hairy head, whole; the long bone by the middle skull, out to the plate's foot.
O12_HEAD = [(153.5, 445), (153, 435), (154, 430), (155, 425), (158.5, 420), (162, 415), (164, 410), (166, 407),
            (169.5, 403), (175, 402), (180, 401.5), (185, 399), (190, 399), (195, 397.5), (200, 398), (205, 399.5),
            (208, 402), (210, 405), (215, 404.5), (220, 405.5), (225, 406.5), (228.5, 408.5), (231, 413), (233, 419),
            (230.5, 425), (231.5, 430), (232.5, 435), (232.5, 445), (200, 452), (160, 452)]
O12_BONE = [(64, 443), (68, 439.5), (75, 440), (80, 442), (85, 445), (90, 447.5), (95, 448.5), (100, 449.5),
            (105, 452), (110, 454), (115, 456), (120, 457.5), (125, 458.5), (130, 459.5), (135, 462), (140, 464),
            (144, 466.5), (146, 470.5), (124, 470.5), (120, 470), (115, 467), (110, 466), (105, 463), (100, 461),
            (95, 458), (90, 456), (85, 454), (80, 452), (75, 450.5), (70, 449), (65, 447.5), (62, 445.5)]
# The two streamers of the first Siren's drapery, one band from the upper one's top contour to the lower one's
# bottom contour, out to the plate's left edge.
O12_STREAMERS = [[(0, 265), (10, 262.4), (20, 260.1), (30, 258.3), (40, 255.8), (50, 253.3), (60, 251.4), (68, 250.3),
                  (64, 273.5), (60, 274.5), (50, 278), (40, 282), (30, 286), (20, 290.5), (10, 294.7), (0, 299)]]
# Inside the bony hand: field between its fingers.
O12_HAND = [(245.3, 428), (248.2, 428), (248.2, 439), (245.3, 439)]
# Sea below the ship's waterline, between the oars; and below the grass at the hem's end, between the wave lines.
# Opened, then kept: the wave lines and the oars come back as lines.
O12_SEA = [[(781, 408), (797, 408.5), (797, 410), (795, 413), (794, 415), (792.5, 417), (791.5, 419), (790, 421),
            (789, 423), (787.5, 426), (797, 426.5), (801, 424.5), (801, 420), (816, 419.5), (831, 420.5), (850, 420),
            (863, 420.5), (866, 422), (880, 421), (900, 418), (900, 436), (772, 436), (772, 414)],   # left of and under the oars
           [(807.5, 409), (818, 409), (815.5, 412), (814.5, 414), (813.5, 416), (812.5, 418), (806, 419.5),
            (802.5, 420), (803.5, 417), (805, 414), (806, 412)],
           [(826.5, 410.5), (835.5, 410.5), (834, 412), (833, 414), (832.5, 416), (832, 420), (820.5, 420),
            (821, 416), (821.5, 414.5), (823, 413.5), (824, 412.5)],
           [(844.5, 409.5), (851.5, 409.5), (850.5, 412), (849.5, 414), (849, 416), (849, 420), (840, 420),
            (841, 416), (842.5, 414), (843.5, 412)],
           [(861, 409.5), (870, 409.5), (869.5, 412), (868.5, 413), (868, 414), (866.5, 415.5), (865, 417),
            (864.5, 421), (862.5, 421), (862.5, 414), (860.5, 412)],
           [(881, 409), (891.5, 409), (891, 411), (889.5, 412.5), (887.5, 414), (886, 416), (883.5, 418),
            (878, 419), (877.5, 416), (878.5, 413), (880, 411)]]
# The dashed stay rising from behind Odysseus at the mast to the plate's top right: line, though it touches no body.
O12_STAY = [(861, 262), (871, 262), (904, 148), (894, 148)]
# The mast behind Odysseus, between that dashed line (its left edge) and the solid line to its right, from the
# men's heads to the plate's edge: solid.
O12_MAST = [(869.5, 255), (899.5, 153), (899.5, 222), (889.5, 261), (880, 259.5)]
# The ship's stern above the rail: from the stern posts under the disc, under the curved line to its end at the
# rail; the helmsman and the curved line stay as lines in it.
O12_STERN = [(759, 265), (771, 265), (793, 265), (806, 265), (813, 267), (817, 270.5), (818.5, 278), (820, 283),
             (821, 288), (822.5, 292), (824.5, 297), (826.5, 302), (829.5, 307), (831.5, 312), (832.5, 320), (833, 328),
             (833.5, 333), (760, 309.5), (755, 308), (755, 290), (755, 280), (756, 271)]
# The stern's foot between the steering oar and the stern post, down to the line at the water.
O12_STERN_FOOT = [(729, 366), (742, 366), (743.5, 370), (745, 376), (747, 382), (748.5, 386), (750, 389), (740, 385.5),
                  (734, 384.5), (722.5, 388), (723.5, 384), (725.5, 377), (727, 370)]
# The ornament on the stern: its right-hand plume, out to its outline.
O12_PLUME = [(752, 224), (756, 220.5), (761, 220.5), (764, 223.5), (765, 230), (765, 240), (764.5, 250), (763, 258),
             (758, 262), (752, 258), (750, 240)]
# The skull the plate's left edge cuts: inside its outline.
O12_SKULL = [(18, 423), (26, 415), (37, 407), (40.5, 409.5), (43, 413.5), (45, 418), (48, 421.5), (52, 423.5), (58, 425), (60, 430), (58, 437), (57, 445),
             (54, 452), (48, 458), (40, 462), (30, 458), (24, 452), (19, 444), (17, 433)]
# The second Siren's pipe, from her lips to the hand that holds it: solid.
O12_PIPE = [(311, 112), (316, 110.5), (318.5, 111), (333, 124.5), (324, 125)]
# Paper between the fingers of her upper hand (round the tips of the three fingers), and under the third.
O12_FINGERS = [[(367, 129), (368, 130), (367, 131), (365, 132), (364, 133), (363, 134), (362, 134), (363, 133), (364, 132),
                (366, 130)],
               [(367, 138), (368, 140), (369, 142), (367, 143), (365, 144), (363, 145), (362, 145), (362, 144), (364, 142.5),
                (365, 141), (366, 139)],
               [(371, 147), (372, 148), (372, 150), (369, 151), (366, 151), (368, 149), (370, 147.5)]]
# The first Siren's thumb, on her raised left hand: solid, along the middle of its outline (too narrow for a fill).
O12_THUMB = [(57, 165), (58.5, 163.5), (60, 164.5), (60.5, 167), (61.5, 169), (61.5, 175), (56.5, 175), (56.5, 167)]
# The third Siren's thumb, on her outstretched hand: the same.
O12_THUMB3 = [(600, 161), (603, 159.5), (606, 157.5), (610, 156.5), (612.5, 157.5), (613, 159), (611.5, 161), (609, 163),
              (606, 164), (602, 165), (599, 165.5)]
# The third Siren's outstretched hand: paper between thumb and first finger; and a small triangle where the
# lines of her arm cross below it.
O12_THUMB_GAP = [(611, 163), (612, 164), (613, 165), (614, 166), (614, 167), (606, 167), (602, 166), (607, 165), (609, 164)]
O12_ARM_NOTCH = [(576, 192), (577, 192), (577, 195), (575, 194), (575, 193)]
O12_SHORE = [(541, 356), (552, 356), (560, 356.5), (566, 358.5), (571, 361), (574, 364.5), (575.5, 367), (578, 372), (586, 372), (591, 373),
             (595, 376), (601, 377), (602, 370), (602, 360), (620, 358), (642, 368), (642, 388), (541, 388)]

# Odysseus offers wine to Polyphemus (Odyssey 9).
# The ruled rock above the Cyclops, out to his head, wreath and back.
O09_TOP = [(250, 0), (900, 0), (900, 150), (720, 150), (690, 128), (660, 113), (640, 103.5), (632, 100), (625, 98.5),
           (600, 98.5), (590, 98), (585, 99), (580, 100.5), (575, 102.5), (563, 104), (560, 92), (548, 75), (530, 62), (505, 56), (470, 55), (447, 57), (430, 50), (400, 46), (380, 44),
           (360, 45), (345, 51), (336, 62), (330, 40), (250, 40)]
# The ruled ground behind his back and under him, by hand, a little off his back and the ground line.
O09_RIGHT = [(846, 365), (900, 365), (900, 622), (600, 622), (600, 576), (670, 572), (700, 571), (740, 570), (770, 565),
             (785, 558), (795, 551), (805, 541), (816, 522), (826, 502), (833, 482), (838, 462), (841, 445), (843, 425),
             (845, 405), (846, 385)]
# TRIAL (owner, 2026-12-09: "let's try to make this part of cave wall and the tree(?) positive"): the cave wall
# behind Odysseus and his men is solid, its strands kept as cut lines. O09_WALL runs from the plate's left edge and
# the rock's outline over the ruled dark, along the strands' tops, down the outer edge of the wall's last strand
# (with the "tree" crown at 196-262, 133-172) to the Cyclops' arm, and down behind the figures to their contours.
# O09_CAVE_L and O09_CAVE_R erase only what lies outside it. To take the trial out: drop O09_WALL from 'fill',
# delete O09_WALL, O09_CAVE_L and O09_CAVE_R, and put O09_CAVE back to its value before the trial.
O09_WALL = [(0, 64), (13, 54), (40, 62), (56, 53), (89, 63), (110, 58), (133, 47.5), (136, 48), (142, 54), (149, 60),
            (156, 66), (163, 72), (168.5, 78), (170.5, 84.5), (173.5, 90), (177.5, 96), (180.5, 102.5),
            (186.5, 114.5), (191.5, 123.5), (194.5, 129.5), (196.5, 133.5), (213, 134), (218, 137.5), (219.5, 140),
            (231.5, 143), (234, 146.5), (237, 149.5), (240, 152.5), (244, 155.5), (246, 158.5), (248, 161.5),
            (252.5, 164), (259, 167.5), (261, 171.5), (267.5, 189.5), (270.5, 195), (274, 201), (278.5, 207.5),
            (289.5, 234.5), (292.5, 240.5), (298.5, 264.5), (302, 270), (306, 276), (308.5, 279.5), (311.5, 285.5),
            (313.5, 291.5), (315.5, 300.5), (318.5, 309.5), (325.5, 339.5), (329, 345), (332, 348), (337, 354),
            (340.5, 360.5), (343.5, 366.5), (345.5, 369.5), (347.5, 375.5), (350.5, 381), (354.5, 387.5),
            (356.5, 393.5), (359.5, 399.5), (361.5, 405.5), (362, 415), (358, 418), (349, 424), (340, 430),
            (332, 437.5), (326, 440), (300, 442), (283, 441), (280, 444.5), (263, 444.5), (262, 452), (236, 420),
            (226, 380), (200, 365), (165, 365), (150, 360), (140, 372), (98, 372), (92, 340), (80, 324), (62, 320),
            (59.5, 304), (56.5, 302.5), (55.5, 301), (54.5, 299), (52, 295), (48, 291), (46.5, 287.5), (44.5, 283.5),
            (43.5, 281), (41, 279), (38.5, 277.5), (31.5, 275.5), (27, 273), (25, 271), (23.5, 269), (21.5, 267),
            (18.5, 265), (17, 263), (15, 261), (13.5, 258), (13.5, 253.5), (16.5, 249.5), (18, 246), (21, 243),
            (23.5, 239.5), (24.5, 236), (23.5, 231.5), (22, 229), (17.5, 223), (14.5, 216.5), (11.5, 210.5),
            (9.5, 206.5), (7.5, 200.5), (5.5, 197), (2, 191), (0, 188)]
# The ruled dark beyond the rock's outline at the left, down to the heads: off, out to the outline.
O09_CAVE_L = [(0, 189), (0.5, 191.5), (4.5, 197.5), (6, 201), (8, 207), (10.5, 211.5), (13.5, 217.5), (16.5, 223.5),
              (20.5, 229.5), (22, 232), (23, 236), (22.5, 238.5), (19.5, 242), (16.5, 245.5), (15.5, 248.5),
              (12, 253), (12, 258.5), (13.5, 262), (15.5, 264), (17.5, 266), (20.5, 268.5), (22, 270), (23.5, 272),
              (26.5, 274.5), (31, 277), (38, 279), (40, 280.5), (42, 282), (43.5, 284.5), (45, 288), (46.5, 291.5),
              (50.5, 296), (53, 299.5), (54.5, 301.5), (55.5, 303.5), (48, 304), (44, 306), (40, 307), (30, 308),
              (20, 309), (0, 309)]
# The faint cave lines right of the wall's edge: above the Cyclops' arm, in the gap between Odysseus and him.
O09_CAVE_R = [(141, 0), (326, 0), (326, 140), (362, 140), (362, 180), (368, 200), (388, 225), (400, 255), (440, 262),
              (460, 263), (446, 285), (436, 310), (430, 330), (425, 350), (420, 366), (400, 378), (372, 396),
              (365, 410), (363.5, 405), (361, 398.5), (358, 392.5), (356, 386.5), (352, 380), (349, 374.5),
              (347, 368.5), (345, 365.5), (342, 359.5), (339, 353), (333.5, 346.5), (331, 344), (327.5, 339),
              (320.5, 309), (317.5, 300), (315.5, 291), (313, 284.5), (310, 278.5), (308, 275), (304, 269),
              (300.5, 264), (294.5, 240), (291, 233.5), (280, 206.5), (276, 200), (272, 194), (269.5, 188.5),
              (263, 171), (260.5, 166), (253.5, 162.5), (249.5, 160), (248, 157.5), (245.5, 154), (241.5, 151),
              (238.5, 148), (235.5, 145.5), (232.5, 141.5), (220.5, 138.5), (219.5, 136), (213.5, 132), (197, 131.5),
              (196, 128.5), (193, 122.5), (188, 113.5), (182, 101.5), (179, 95), (175, 89), (172, 83.5), (170, 77),
              (164.5, 70.5), (157.5, 64.5), (150.5, 58.5), (143.5, 52.5), (137.5, 46.5)]
# What lies outside the wall, and a stray piece of ruled ground under the Cyclops' far foot.
O09_CAVE = [O09_CAVE_L, (462, 561, 515, 576), O09_CAVE_R]
# The ruled and hatched ground under his raised knee, between his calf and his far heel, by hand along both.
O09_UNDER_KNEE = [(516, 449.5), (520, 447.5), (524, 446), (526, 447.5), (528.5, 452), (529, 456), (533.5, 460), (539.5, 468),
                  (545.5, 476), (549.5, 480), (555.5, 488), (561.5, 496), (568.5, 500), (572.5, 504), (582.5, 512),
                  (593.5, 520), (604.5, 528), (615.5, 536), (629.5, 544), (643.5, 552), (649.5, 556), (655.5, 560),
                  (660.5, 564), (666, 568), (670, 572.5), (670, 578), (505, 578), (505, 550.5), (518, 550), (523.5, 546),
                  (526.5, 537), (526, 528), (526.5, 524), (523.5, 520), (520.5, 512), (516.5, 508), (514.5, 504),
                  (508.5, 496), (506.5, 488), (502, 484), (499.5, 480), (499, 476), (500.5, 472), (502.5, 468), (505.5, 464),
                  (508.5, 460), (510.5, 456), (513, 452)]
# The ends of the ruled ground's strokes against his back and buttock, which the edge above leaves: off, out to
# his contour.
O09_BACK_ENDS = [[(838.5, 355), (837.8, 370), (838.5, 380), (840, 387), (842, 393), (845.5, 400), (850, 400), (850, 355)],
                 [(841, 470), (834, 474), (832.5, 478), (830.5, 482), (828.5, 486), (827.5, 490), (825.5, 494),
                  (823.5, 498), (821.5, 502), (819.5, 506), (816.5, 510), (814.5, 514), (811, 518), (809.5, 522),
                  (807.5, 526), (805.5, 530), (803.5, 534), (801.5, 538), (798.5, 542), (796.5, 546), (793, 550),
                  (789, 554), (786.5, 558), (800, 562), (850, 562), (850, 470)]]
# The hatched crevice between his foot and the hand resting beside it.
O09_CREVICE = [(407, 524.5), (398, 527), (391, 530.5), (384, 534.5), (380, 537.5), (372.5, 541), (370.5, 545), (369.5, 550),
               (370, 554), (373, 554), (379.5, 550), (382.5, 547), (388.5, 542), (394.5, 538), (400.5, 534), (403.5, 530),
               (406.5, 526.5)]
# The ruled rock between the ribbons of his wreath and his back, which the flood stops short of.
O09_KNOT = [(489, 48), (700, 48), (700, 132.5), (695, 129.5), (690, 126), (685, 123.5), (680, 120.5), (675, 118.5),
            (670, 117), (665, 115.5), (660, 114), (655, 112.5), (650, 108.5), (645, 105.5), (640, 102.5), (635, 101),
            (630, 98.5), (628, 98.5), (624, 98), (588, 98), (584, 99.5), (580, 100.5),
            (570, 101.5), (557, 101.5), (555, 99.5), (550.5, 96), (550, 84), (545.5, 81), (541, 79), (541, 68),
            (538, 62.5), (532, 62), (527.5, 64.5), (526.5, 71), (523, 74), (519, 72.5), (516, 69), (510, 66.5),
            (504, 62.5), (501, 60.5), (498, 57.5), (492, 54.5), (489, 53)]
# The ruled ground beside the wineskin's mouth, above its lowest stroke.
O09_BY_SKIN = (142, 590, 185, 612)
# The far shin, in shadow under his thigh: solid, its hatching kept.
O09_FAR_SHIN_BODY = [(490, 467), (497, 459), (505, 453), (512.5, 448.5), (512, 452), (509.5, 456), (507.5, 460),
                     (504.5, 464), (501.5, 468), (499, 472), (498, 475.5)]
# The ruled ground under Odysseus' bowl, between his leg, the bowl's foot and the Cyclops' foot.
O09_UNDER_BOWL = [(194.5, 517), (210, 515.8), (225, 515), (240, 514.8), (252, 515.5), (260, 517.3), (266, 520),
                  (268, 523), (262, 526.5), (250, 527.5), (240, 525.8), (235, 528.5), (230, 529.5), (225, 533.5),
                  (220, 537.5), (210, 540.5), (205, 543.5), (200, 547), (194.5, 547)]
# The companions and the rams cut by the plate's left edge: their outlines run off it, so they are filled by hand.
O09_EDGE = [[(0, 318), (24, 318), (26, 345), (28, 380), (25, 415), (15, 438), (0, 450)],
            [(0, 506), (10, 500), (18, 510), (15, 545), (0, 550)],
            # a companion's raised fist: its forearm, drawn on one side only, down to Odysseus' cloak
            [(126, 328), (137, 329), (140, 338), (143, 347), (147, 354), (141, 360), (134, 355), (130, 342)]]
# His arm in shadow, from under the beard down the side of his knee to his hand on the bowl, with the shaded
# knuckles behind the bowl's rim: solid (its upper contour is too faint to hold a flood), its ruling kept.
O09_ARM = [(478.5, 236), (518, 236), (518, 292), (490, 300), (470, 315), (455, 345), (440, 375), (415, 410), (395, 440),
           (360, 462), (263, 462), (263, 457.5), (273.5, 457.5), (275.5, 452.5), (278.5, 447), (282, 441.5),
           (286, 438), (294, 436.5), (306, 436), (314, 437.5),
           (322, 441), (326, 441), (332, 437.5), (340, 430), (349, 424), (358, 418), (368, 412), (376, 406), (383, 400),
           (390, 394), (397, 388), (404, 382), (413, 376), (425, 370), (432.5, 364), (434.5, 358), (435.5, 346),
           (439.5, 334), (443.5, 322), (447.5, 310), (451.5, 304), (457.5, 292), (463.5, 280), (467.5, 274),
           (471.5, 268), (475.5, 262), (477.5, 256), (478.5, 250)]
# The ruled ground between Odysseus' legs, below the strap, down to his left foot; the lowest stroke stays as
# the ground line.
O09_FLOOR_LEGS = [(146.5, 533), (160, 538.5), (168, 544), (166.5, 551), (177.5, 551.5), (179.5, 551), (179.5, 563.5),
                  (197, 564), (199, 566), (199.5, 574.5), (166, 574.5), (161, 572), (156, 569), (150, 566), (146.5, 562)]


# The ruled ground behind the bowl, between the wine's stream and the dome of the knuckles.
O09_BY_STREAM = [(263, 443), (281.5, 443), (280, 446), (278.5, 449), (276.5, 452), (274, 454.5), (273, 456.5), (263, 456.5)]
# The ruled ground between the ram's fleece and the wineskin's top; the top stroke stays under the fleece.
O09_UNDER_RAM = [(48, 550.5), (70, 550), (75, 548.5), (90, 548.5), (125.5, 548.5), (125.5, 555.5), (96, 555.5),
                 (64, 554.8), (57, 555.8), (52, 556.5), (48, 558), (45, 557.5), (44, 555.5), (45.5, 553)]
# The ruled sky over the leftmost companion's head, down to his crown.
O09_SKY_HEADS = [(0, 307), (30, 307), (28, 313.5), (24, 313.5), (21, 312.5), (18, 311.5), (15, 312), (12, 314.5),
                 (9, 315), (6, 316.5), (3, 322), (0, 324)]
# The sheep at the far left, behind the ram: the bands between their backs, one over the other, are fleece.
O09_FLOCK = [[(0, 490), (4, 486), (8, 483), (12, 480.5), (16, 478.5), (20, 476), (24, 475), (28, 474), (32, 473),
              (36, 471.5), (40, 471), (44, 470.5), (48, 470.5), (56, 472), (64, 474.5), (72, 476), (80, 477), (80, 481),
              (56, 487), (50, 495), (44, 505), (40, 515), (34, 520), (22, 520), (14, 512), (8, 506), (0, 506)]]

# The vault of heaven: a ruled arc (a circle, centre (456, 486.6), radius 493.4) that shuts the sky in; it goes
# except where it passes behind Hermes' hair, the sceptre's head and Athena's crest.
O01_ARC = [
    [(0, 289.2), (10, 267.5), (20, 248.2), (30, 230.8), (40, 214.8), (50, 200.1), (60, 186.4), (70, 173.7), (80, 161.7), (90, 150.5), (100, 139.9), (110, 130.0), (120, 120.5), (130, 111.6), (140, 103.1), (147, 97.5), (147, 106.4), (140, 112.2), (130, 120.9), (120, 130.1), (110, 139.8), (100, 150.0), (90, 161.0), (80, 172.6), (70, 184.9), (60, 198.2), (50, 212.4), (40, 227.9), (30, 244.7), (20, 263.2), (10, 283.9), (0, 307.5)],
    [(152, 93.5), (162, 86.0), (172, 78.9), (182, 72.1), (192, 65.6), (202, 59.5), (212, 53.7), (222, 48.2), (232, 43.1), (242, 38.1), (252, 33.5), (262, 29.1), (262, 36.7), (252, 41.2), (242, 45.9), (232, 50.9), (222, 56.2), (212, 61.8), (202, 67.7), (192, 73.9), (182, 80.5), (172, 87.4), (162, 94.7), (152, 102.4)],
    [(282, 21.2), (292, 17.5), (302, 14.2), (312, 11.0), (322, 8.1), (332, 5.4), (342, 3.0), (352, 0.7), (362, -1.3), (372, -3.1), (382, -4.8), (392, -6.2), (402, -7.4), (412, -8.3), (422, -9.1), (432, -9.7), (442, -10.1), (452, -10.3), (462, -10.3), (472, -10.0), (482, -9.6), (492, -9.0), (502, -8.2), (512, -7.1), (522, -5.9), (532, -4.5), (542, -2.8), (552, -0.9), (562, 1.1), (572, 3.4), (582, 5.9), (592, 8.7), (602, 11.6), (612, 14.8), (622, 18.2), (632, 21.9), (642, 25.8), (652, 30.0), (662, 34.4), (672, 39.1), (682, 44.1), (692, 49.3), (702, 54.9), (712, 60.7), (722, 66.9), (728, 70.8), (728, 79.1), (722, 75.2), (712, 68.9), (702, 62.9), (692, 57.3), (682, 51.9), (672, 46.9), (662, 42.1), (652, 37.6), (642, 33.4), (632, 29.4), (622, 25.7), (612, 22.2), (602, 19.0), (592, 16.0), (582, 13.2), (572, 10.6), (562, 8.3), (552, 6.2), (542, 4.3), (532, 2.6), (522, 1.2), (512, -0.1), (502, -1.1), (492, -2.0), (482, -2.6), (472, -3.0), (462, -3.3), (452, -3.3), (442, -3.1), (432, -2.7), (422, -2.1), (412, -1.3), (402, -0.3), (392, 0.9), (382, 2.3), (372, 4.0), (362, 5.8), (352, 7.9), (342, 10.1), (332, 12.7), (322, 15.4), (312, 18.3), (302, 21.5), (292, 25.0), (282, 28.6)],
    [(830, 159.4), (840, 171.2), (850, 183.8), (860, 197.3), (870, 211.8), (880, 227.5), (890, 244.6), (892, 248.2), (892, 263.2), (890, 259.3), (880, 241.2), (870, 224.7), (860, 209.5), (850, 195.5), (840, 182.4), (830, 170.2)],
]


# The rays of Zeus' glory either side of his hair.
O01_GLORY = [[(368, 85), (412, 85), (407, 100), (402, 112), (400, 130), (398, 150), (397, 166), (368, 166)],
             [(472, 85), (505, 85), (505, 166), (493, 166), (489, 150), (486, 130), (482, 110), (477, 97)]]
O01_GLORY_TOP = [(405, 62), (480, 62), (480, 92), (405, 92)]   # its rays over his head, never erased
# The two ends of the arc beside Athena's crest.
O01_ARC_ENDS = [[(728, 70.8), (743, 80.5), (743, 89), (728, 79.1)], [(816, 145), (830, 159.4), (830, 170.2), (816, 153)]]
# Stars whose outline is broken, or cut by the plate's edge: solid like the rest.
O01_STARS = [[(266.5, 0), (279.5, 0), (281, 5), (283, 9), (277, 9.5), (273, 12), (270.5, 13), (268, 9), (262, 6), (260, 5), (265, 1)],
             [(159.5, 49), (168, 51.5), (175.5, 45), (176, 55), (182.5, 59.5), (176, 61), (173.5, 69), (166, 62), (158, 62), (162.5, 56)],
             [(860.5, 177), (865.5, 171), (862.5, 163), (869.5, 166), (876, 160), (876.5, 169), (883.5, 174.5), (876, 175.5),
              (875.5, 184), (868.5, 177.5)],
             [(0, 243), (8, 242.5), (5.5, 248), (6, 252), (7, 256), (0, 256)]]
# Hermes: his face and neck below the eye (the profile has a break at the nose); his near leg, thigh to foot,
# which runs off the plate's bottom.
O01_FACE = [(149.5, 147), (170, 140), (186, 128), (204, 121), (204.5, 138), (204.5, 146), (200, 148.5), (200.5, 151.5),
            (198.5, 154), (197, 157), (195, 161), (190, 162.5), (181, 162.5), (176, 163.5), (160, 163.5), (145.5, 163.5)]
# His neck between the jaw and the brooch, to its front contour (x 181).
O01_NECK = [(158, 161), (180.5, 161), (180.5, 166), (179.5, 171), (178.5, 166), (176, 165.5), (168, 165.5), (158, 165)]
O01_LEG = [(127, 418), (160, 418), (162.5, 413), (163, 401), (170, 408), (176, 414.5), (176.5, 420), (175, 430), (172.5, 440),
           (169.5, 450), (168, 460), (166, 470), (162.5, 480), (161, 490), (157.5, 500), (154.5, 510), (154, 520), (153.5, 530),
           (153, 540), (152, 550), (151.5, 560), (151, 570), (151.5, 580), (152, 590), (154, 600), (164, 610.5), (187, 617.5),
           (195, 621.5), (126.5, 621.5), (128.5, 610), (130.5, 600), (128.5, 590), (126, 580), (124, 570), (121.5, 560),
           (119.5, 550), (117.5, 540), (117, 530), (118.5, 520), (120.5, 510), (123.5, 500), (125.5, 490), (127.5, 480),
           (127, 470), (126, 460), (124.5, 450), (123.5, 430)]
# The left end of the throne's seat rail and the sphinx's face under it.
O01_RAIL = [(255.5, 283.5), (270, 283.5), (270, 292), (255.5, 292)]
O01_SPHINX = [(260, 294), (257.5, 298), (255.5, 302.5), (257, 305.5), (257, 309.5), (260, 314.5), (261, 321), (268, 321), (268, 294)]
# The flying figure at upper left: her shoulder and arm under the head.
O01_FLYER = [(244, 60), (251, 62), (257, 61), (263, 64), (266, 75), (272, 85), (273, 87), (265, 84.5), (259, 79.5), (254, 76),
             (251, 70.5), (248, 65)]
# The dais's lowest step, run off the plate's bottom.
O01_STEP = [(199, 603.5), (689, 603.5), (689, 621.5), (199, 621.5)]
# Athena's near sandal, run off the plate's bottom: solid, its straps and toes kept as cut lines.
O01_SANDAL = [(717.5, 621.5), (717, 612), (719, 603), (724, 597), (732, 594.5), (740, 596), (745, 600), (747, 606),
              (746.5, 612), (745.5, 621.5)]
# The ruled shadow between the eagle's leg and its tail: background seen through, open to the field.
O01_SHADOW = [(602.5, 302.5), (612, 302), (618, 304.5), (620.5, 308), (620.5, 318), (623, 325), (626, 333), (626.5, 345),
              (627, 350), (622, 354), (618, 356.5), (615.5, 352), (612, 341), (609, 332), (605.5, 322), (603.5, 311),
              (600.5, 305)]
# The wall seen between the throne's right side and Athena's cloak, under the spear's butt.
O01_GAP = [(652.5, 375), (659.5, 371), (664, 371.5), (663, 375), (661.5, 381), (659.5, 390), (656.5, 400), (656.5, 405.5), (663, 412.5), (667.5, 416),
           (668, 422), (665.5, 431), (664.5, 440), (663, 450), (661, 460), (659, 470), (657, 480), (655, 490), (653.5, 500),
           (651.5, 510), (649.5, 519), (649, 519), (649, 386), (650.5, 380)]
# The ruled floor under Athena: all of it goes but one row (y 609-611), her ground line.
O01_FLOOR = [[(843.5, 586), (900, 586), (900, 608.4), (843.5, 608.4)],
             [(688, 611.6), (715.5, 611.6), (715.5, 622), (688, 622)],
             [(747.5, 611.6), (900, 611.6), (900, 622), (747.5, 622)]]

# The top of the cornice over the loom, run off the plate's top edge: solid down to its top line.
O02_CORNICE = [(285, 0), (793, 0), (792, 3.5), (740, 3.5), (680, 4.5), (620, 5.5), (560, 6.5), (500, 7.5), (470, 7.5),
               (410, 8.5), (350, 8.5), (290, 9), (288, 8), (287.5, 6), (286.5, 3)]
# The wall either side of the loom, between its uprights and the posts.
O02_SIDE_L = [(336, 27), (372, 27), (374.5, 301), (396, 303), (396, 365), (336, 365)]
O02_SIDE_R = [(716, 27), (756, 27), (756, 140), (716, 140)]
# The web on the loom, inside its edges; two notches where the cords with their weights hang from the top bar.
O02_WEB = [(382, 33), (390, 33), (390, 100), (418, 100), (418, 33), (668, 33), (668, 98), (700, 98), (700, 33),
           (703, 33), (703, 290), (382, 290)]
# Under Penelope's thread: the wedge between it and her outstretched arm, and the web below that arm, left of
# where the thread runs down from her hand. Open by hand, so the thread is kept.
O02_UNDER_THREAD = [[(603, 224.5), (615, 227), (625, 231), (635, 235), (644, 238.5), (646, 241), (646, 248), (640, 249),
                     (635, 248.5), (625, 246), (615, 242.5), (605, 240), (603, 238)],
                    [(609.5, 270), (630, 268), (645, 265.5), (652, 263.5), (657, 263), (665, 262), (670, 263), (672.5, 266),
                     (673.5, 270), (676.5, 280), (678.5, 287.5), (614, 287.5)]]
# Under Penelope's raised fingers, between her hand and the thread it lets fall.
O02_UNDER_FINGERS = [(665.5, 252), (667.5, 252), (668.5, 255), (669.5, 258), (670.5, 261), (671, 263), (656, 263), (656.5, 261),
                     (657.5, 260), (659.5, 258), (661, 257), (663.5, 256), (664.5, 254)]
# Round each cord and its weight: everything but the drawn lines.
O02_CORD_L = [(390, 33), (399.5, 33), (399.5, 47.5), (397, 50), (397, 57.5), (401.5, 60.5), (404.5, 68), (404.5, 87.5),
              (396, 87.5), (395.5, 93), (410, 93), (410, 66), (407.5, 57), (408, 51), (405, 47.5), (405, 33), (418, 33),
              (418, 100), (390, 100)]
O02_CORD_R = [(668, 33), (679.5, 33), (679.5, 47.5), (677.5, 50), (677, 56), (675, 60), (674.5, 89), (688, 89), (688, 84),
              (680, 84), (680, 62), (683, 58), (686.5, 56), (686.5, 50), (684, 47.5), (684, 33), (700, 33), (700, 98),
              (668, 98)]
# The loom's left upright and the bar under the web, solid.
O02_FRAME_L = [(372.5, 25), (380.5, 25), (382.5, 293.5), (460, 293.5), (458, 301), (376, 301)]
# The warp under the web, either side of Penelope: the wall shows between the threads. Each pair is a gap's
# first and last column; the gaps run from the bar under the web to the bar at the foot of the warp.
O02_WARP = ([[(x0, 303), (x1, 303), (x1, 365), (x0, 365)] for x0, x1 in
             ((400, 401), (405, 406), (409, 410), (413, 415), (418, 419), (422, 423), (427, 428), (431, 433),
              (436, 437), (441, 442), (445, 446), (449, 450))] +
            [[(x0, 300), (x1, 300), (x1, 362), (x0, 362)] for x0, x1 in
             ((624, 625), (629, 630), (633, 634), (638, 639), (643, 644), (648, 649), (652, 653), (657, 658),
              (662, 663), (666, 667), (671, 672), (676, 677), (681, 682))] +
            [[(620, 300), (621, 300), (621, 336), (620, 336)], [(685, 309), (686.5, 309), (686.5, 362), (685, 362)],
             # the wall beside the thread that runs down from Penelope's hand, to the old woman's arm
             [(686.5, 300), (710.5, 300), (706.5, 310), (703.5, 320), (700.5, 330), (699, 336), (694, 339),
              (690.5, 336), (690.5, 325), (689.5, 315), (688, 307)],
             # and below the old woman's hand, either side of the thread that hangs from it
             [(690.5, 326), (700, 326), (700, 335), (699, 338), (692.5, 339.5), (693.5, 345), (695.5, 352), (697.5, 361.5),
              (690.5, 361.5)],
             [(699.5, 352), (705.5, 351.5), (706, 357), (705.5, 361.5), (700.5, 361.5)]])
# The ruled wall between Penelope's veil and the right-hand column, with the hanks of wool hanging in front of it.
O02_WALL_MID = [(633, 374), (726, 374), (726, 406), (736, 408), (738, 470), (742, 478), (744, 509), (669, 509),
                (668, 504), (651, 437)]
# The basket of wool on the floor below them, its bands drawn on the ruling: kept whole, as a body. Under it, the
# floor between the hem of Penelope's robe and the post.
O02_BASKET = [(669, 510), (744, 510), (744.5, 536.5), (679, 536.5), (676, 530), (673, 522), (671, 516)]
O02_UNDER_BASKET = [(708, 537), (748, 537), (748, 557), (708, 557)]
# What the hole leaves round the foot of that thread: stray pieces of the wall, they go (the thread is kept).
O02_THREAD_END = [(698, 494), (714, 494), (714, 509), (698, 509)]
# The thread that rises from the basket to the foot of the post: the hole round it would swallow it, so it comes
# back as drawn ('keep'), traced close enough that none of the ruling it crosses comes with it.
O02_THREAD = [(720, 473), (719, 477), (715, 481), (715, 487), (711, 488), (708, 489), (708, 496), (709, 498),
              (703, 499), (703, 505), (693, 506), (693, 509), (706.9, 509), (706.9, 506), (705.9, 505), (705.9, 503),
              (714.9, 502), (714.9, 499), (711.9, 498), (711.9, 491), (716.9, 490), (719.9, 489), (718.9, 486),
              (717.9, 485), (717.9, 481), (722.9, 480), (720.9, 478), (722.9, 476), (723.9, 473)]
# The hanging threads by the right column: the wall seen in the narrow gaps between them, so each thread stands as
# its own wavy line (one strip down each gap, kept off the threads).
O02_SKEIN = [
    [(694, 380), (694.8, 451), (694.8, 452), (695.2, 452), (695.2, 451), (696, 380)],
    [(702, 383), (702.5, 419), (700.4, 422), (700.1, 451), (700.1, 452), (701.2, 452), (701.2, 451), (700.9, 423),
     (702.7, 421), (704, 383)],
    [(708, 380), (708.9, 407), (705.1, 426), (706.9, 442), (705.9, 459), (705.9, 460), (707.5, 460), (707.5, 459),
     (706.7, 454), (708.4, 451), (706.3, 435), (708.9, 412), (709.5, 380)],
    [(713.5, 380), (713.6, 385), (712.1, 387), (713.1, 391), (714.3, 404), (711.5, 436), (711.5, 437), (712.8, 437),
     (712.8, 436), (713.7, 413), (716, 411), (713.3, 390), (714.7, 380)],
    [(711.5, 446), (713.6, 451), (713.6, 452), (714.4, 452), (714.4, 451), (712.9, 446)],
    [(719.5, 383), (720.1, 404), (720.1, 405), (721, 405), (721, 404), (720.7, 383)],
]
O02_WALL_RIGHT = [(824, 360), (900, 360), (900, 545), (850, 545), (848, 538), (836, 531), (825, 513), (817, 480),
                  (815, 447), (816, 413), (820, 373)]
# The lampstand's stem below the bird, where both its lines fade out.
O02_STEM = [(280.5, 229), (287.5, 229), (287.5, 246), (280.5, 246)]
# The lampstand: its three legs, solid rods from the lyre down to the paws (the right one into its paw).
O02_LEGS = [[(266, 454), (277, 454), (273.5, 466), (268, 482), (261.5, 500), (255.5, 516), (254.5, 522), (243.5, 522),
             (244.5, 516), (250.5, 500), (257, 482), (262.5, 466)],
            [(282.5, 456), (289.5, 456), (289.5, 512), (282.5, 512)],
            [(292, 454), (302, 454), (306.5, 470), (312.5, 485), (316.5, 500), (321, 516), (326, 518.5), (332, 519),
             (332.5, 526), (332, 533), (327.5, 534.5), (323, 530), (319, 524.5), (313, 521), (311, 516), (306.5, 500),
             (302.5, 485), (296.5, 470)]]
# The wall between the lampstand and the column's capital and foot: a hole kept 9 px off the lyre, or it would
# swallow the lyre's thin right arm; the narrow strip between them, and between the ram's head and the capital,
# is opened by hand.
O02_BY_LAMP = [(309, 378), (313, 378), (316, 412), (320, 440), (323, 474), (328, 478), (331, 500), (333, 520), (321, 520),
               (319.5, 512), (315.5, 500), (310.5, 485), (305.5, 470), (302, 460), (299, 450), (298, 445), (309, 445)]
# The ruled floor between the lampstand's legs, a slab under its paws: opened, the paws stand on their own outlines.
O02_UNDER_LAMP = [(253.5, 518.5), (275, 518.5), (276, 523), (279, 527), (283, 530), (290, 531), (297, 530), (300, 526),
                  (302, 518.5), (315.5, 518.5), (315.5, 520), (318, 524), (321, 528.5),
                  (323, 532), (324, 537), (251, 537), (251, 530)]
O02_BY_LYRE = [(302, 375), (304, 377), (306, 408), (304, 420), (297, 445), (308.9, 445), (308.9, 375)]
# Between the curls of the flame over the brazier.
O02_FLAME = [(258, 91.5), (259, 92.5), (260.5, 93.5), (259.5, 96), (257.5, 98), (255.5, 98.5), (253.5, 99.5), (252.5, 98),
             (254, 96.5), (256.5, 94.5)]
# The back suitor: the plate's left rule and the ground between it and his heel; his heel and foot.
O02_BY_HEEL = [(17, 470), (30, 470), (31.5, 480), (32.5, 490), (35, 500), (38, 510), (39.5, 520), (38.5, 528), (17, 528)]
O02_FOOT = [(42.5, 512), (66, 512), (70, 520), (71, 530), (70, 540), (42.5, 540)]
# The toe half of the front suitor's sandal, crossed by the floor's ruling: the level strokes come off, the straps
# stay, and the toe is body out to its outline.
O02_SANDAL = [(104, 540), (128, 540.5), (132, 542.5), (134.5, 545), (135.5, 548), (135, 551), (133, 553.5), (128, 556),
              (104, 556.5)]
O02_TOE = [(104, 541.5), (127, 541.5), (131, 543.5), (133, 546), (133.5, 548.5), (133, 551), (131, 553), (127, 555),
           (104, 555.5)]
# Between the front suitor's legs: under his robe's hem, right of the fold that crosses his near shin and above the
# curved line that runs down to his far heel; and the sliver between the back suitor's ankle and his near calf.
O02_BETWEEN = [(117.5, 492), (125, 494), (130, 495.5), (135, 496.5), (140, 497.3), (148, 498.6), (148, 524),
               (141, 521), (135, 518.5), (129, 516.5), (123, 515.5), (120, 514.5), (116, 512.5), (112, 510.5),
               (108.5, 509), (106, 506), (105.5, 501), (106.5, 499.5), (109.5, 496.5), (111.5, 494.5), (114.5, 492.5)]
# The sliver of wall between the middle suitor's chin and the front suitor's neck.
O02_CHIN = [(88, 137.5), (90.4, 137.5), (90.4, 151.5), (88.5, 151.5), (87.3, 147), (87.3, 141)]
# The wall between the loom's right upright (x 716) and the old woman: under her chin left of her hand, and under
# the capital's volute down to her arm.
O02_BY_POST = [[(718, 190), (723, 190), (724.5, 191.5), (728, 192.5), (727.5, 197), (726.5, 200), (724.5, 202), (722, 203.5),
                (718, 204.5)],
               [(718, 219.5), (729.5, 220), (729.5, 224), (727.5, 228), (726.5, 232), (725.5, 236), (724.5, 240),
                (723.5, 244), (723.5, 252), (724.5, 256), (726.5, 260), (725.5, 264), (722.5, 268), (720.5, 272),
                (719.5, 276), (718, 278.5)]]
O02_ANKLE = [(61.5, 490), (62.5, 492.5), (64, 494.5), (64.5, 499), (65, 503), (65.5, 506), (66.5, 509), (66.5, 513),
             (67.5, 516.5), (64.5, 516.5), (61.5, 514)]
# The ruled floor between the front suitor's sandalled foot and his other foot.
O02_FLOOR = [[(108, 533), (130, 533), (147.5, 534), (148.5, 535.5), (148.5, 539.5), (127, 539.5), (120, 537.5), (112, 535)],
             [(136, 543), (148.5, 543), (148.5, 548), (136, 548)]]

# Hermes orders Calypso to release Odysseus (Odyssey 5).
# Inside the big loop of the caduceus' right-hand snake, out between its head and its tail.
O05_LOOP = [(303, 388.5), (320.5, 388.5), (321, 392), (321, 399), (319.5, 401), (316, 403.5), (314, 405), (313.2, 407),
            (312.5, 409), (311.5, 411), (311, 414), (309, 414), (309.5, 411), (312, 408.5), (312.5, 405.5),
            (311.5, 403.8), (308.5, 401), (303.5, 399.5), (302.5, 396), (302, 392)]
# Inside the lower coil of the caduceus' left-hand snake, between it and the staff's knob, out under the knob.
O05_COIL = [(292, 401.5), (293.5, 402.8), (294.5, 404.5), (295.5, 406.5), (296, 409.5), (296.3, 412), (298, 414), (301, 415),
            (304, 415.5), (304, 418.3), (293, 418.5), (290.5, 417), (288, 415), (287.5, 411), (287.5, 408), (288.5, 406),
            (289.8, 404), (291, 402.5)]
# The sliver between Hermes' thigh and that snake's outer coil.
O05_BY_THIGH = [(269.3, 380), (274, 380), (272.3, 384), (272.3, 392), (273.5, 395), (275, 398), (272.5, 398), (271.3, 394),
                (270.5, 391), (269.3, 387)]
# The lower curl of the scroll on the table's right leg, at Calypso's robe: solid, the wall's ruling off it.
O05_SCROLL = [(560.5, 366), (560.5, 381), (558.5, 384.5), (555, 387), (550, 387.8), (546, 386.5), (544.5, 382), (545.5, 377),
              (547.5, 373), (551, 370.5), (555, 369.5), (557, 367)]
# Between Hermes' legs: below the back shin, left of the front leg, round the heel's wing, down to the ground.
O05_LEGS = [(229, 424), (228, 435), (227.5, 445), (228, 455), (228.5, 462), (230.5, 470), (235, 478), (237.5, 485),
            (240.5, 492), (243.5, 500), (247, 508), (241, 509.5), (236, 511.5), (227, 513.5), (219, 514.5), (217.5, 518),
            (220, 522), (225, 525.5), (235, 527.5), (243, 530), (248.5, 533), (248.5, 540), (250.5, 549), (150, 549),
            (150, 546), (147, 541.5), (143, 537), (140.5, 532), (136, 528), (136, 494), (141, 490), (147, 482),
            (155, 474.5), (169, 464), (183, 454), (195, 444), (201, 439), (210, 433.5), (222, 428)]
# The ruled floor from Hermes' front foot to the table's left leg, and the strip under the table and Calypso's hem.
O05_FLOOR = [(280.5, 438), (487, 428), (490, 450), (489, 480), (488, 505), (486.5, 514), (480, 519), (476, 527),
             (476, 548.5), (566, 551), (566, 567), (326, 567), (326, 562), (324, 558), (320, 554), (313, 551.5),
             (308, 549), (302, 544), (294, 537), (287.5, 530), (284, 521), (281.5, 515), (280.5, 505)]
# The ruled floor under the table's two paws and on to Calypso's hem: the paws stand on their own outlines.
O05_UNDER_PAWS = [(476, 541.5), (504, 541.5), (506, 546.5), (548, 546.5), (551, 542), (553.5, 540), (562, 533.5),
                  (565, 537), (565.5, 551), (476, 551)]
# The round table: between its legs and paws; between its right leg and Calypso.
O05_TABLE_MID = [(507, 394), (529, 394), (529.5, 410), (531, 440), (532, 470), (533.5, 500), (534, 512), (530, 519),
                 (525, 522.5), (523, 530), (523, 547), (507, 547), (506, 535), (505, 524), (499, 518), (499.5, 500),
                 (502, 470), (504, 440), (506, 410)]
O05_TABLE_R = [(545.5, 392), (561.5, 392), (561.5, 400), (562, 408), (563.5, 412), (564.5, 416), (566.5, 424), (567.5, 432),
               (568.5, 440), (569.5, 448), (569.5, 468), (570.5, 476), (571.5, 488), (572.5, 500), (573.5, 516), (573.5, 525),
               (563, 532), (553, 540), (552.5, 530), (546, 521)]
# The wall between the middle leg and the scroll on the right leg, above and below the scroll's lower curl.
O05_TABLE_R2 = [(545.5, 338.5), (554, 338.5), (553.5, 349), (553, 352), (554, 355), (556, 358), (556, 364), (554.5, 366),
                (554.5, 368.5), (545.5, 369.5)]
O05_UNDER_SCROLL = [(545, 388.3), (560, 388.3), (560, 393), (545, 393)]
# The ruled wall right of Calypso: down her cloak and dress, round the throne's back-left post, along the
# seat's back edge and the slanted back panel, down the front-right leg, out to the plate's edge.
O05_WALL = [(683.5, 212), (685.5, 245), (689, 270), (693, 295), (697, 307), (695.5, 325), (692, 345), (688, 360),
            (683, 375), (682.5, 395), (681, 420), (680, 432), (679.5, 442), (679, 452), (677.5, 456.5), (667, 459.5),
            (667.5, 465), (670.5, 477), (674, 489), (679, 507), (681, 513), (682.5, 519), (690, 522.5), (698.5, 527), (700, 536), (717, 537), (712, 527), (705, 522), (703, 514), (705, 505),
            (703, 470), (701, 445), (700, 432), (698.5, 420), (697.5, 405), (696.5, 398), (694, 385), (698, 378),
            (700, 371), (712.5, 365), (712.5, 356), (716.5, 352), (719, 348), (724, 342), (838, 341.5),
            (839.5, 340), (843.5, 330), (848.5, 320), (850.5, 315), (853.5, 309), (855, 307.5), (870, 312.5),
            (886, 317.5), (888, 320), (885.5, 330), (880.5, 340), (879.5, 345), (877.5, 348), (876.5, 352),
            (876.5, 382), (878.5, 388), (880.5, 396), (880.5, 405), (878.5, 412), (877.5, 420), (877.5, 551),
            (900, 551), (900, 212)]
# Under the throne: between the two left legs; between the seat's front rail and the stretcher; below the
# stretcher, round the back-right leg and the footstool, down to the ground.
O05_LEFT_LEGS = [(715, 418), (718.5, 418), (720.5, 445), (722, 470), (724, 490), (725, 500), (715, 500)]
O05_UNDER_SEAT = [(738.5, 397.5), (829, 397.5), (829.5, 423.5), (738.5, 423.5)]
O05_UNDER_RAIL = [(738.5, 433), (831.5, 433), (832.5, 445), (834, 470), (836, 490), (837.5, 505), (838, 516), (839, 528),
                  (848, 528), (848, 433), (857.5, 433), (858.5, 445), (862, 470), (863, 490), (864, 500), (864.5, 512),
                  (864, 527), (865, 535), (866, 542), (820, 542), (820, 526), (814, 517.5), (804.5, 509.5),
                  (797.5, 503.5), (738.5, 503.5)]
O05_GROUND = [(738.5, 545.5), (866, 545.5), (866, 551), (900, 551), (900, 567), (680, 567), (680, 551), (738.5, 551)]
# The ruled wall seen under the throne's arm rail: between the rail, the sphinx armrest's curls, the back
# panel and the back edge of the seat.
O05_UNDER_ARM = [(771, 362.5), (841.5, 362.5), (841.5, 374), (771, 374)]
# The arm rail's lower face: pale ruling stubs between its lines.
O05_RAIL = [(723, 352.5), (842, 352.5), (842, 360), (723, 360)]
# Calypso's hair knot and the hair at the back of her head, engraved almost solid: the ink comes off inside
# their outline (O05_KNOT_IN) and the shape is filled to the outline, so it reads as solid hair ringed by
# its contour.
O05_KNOT = [(624, 46), (632, 44), (637, 45), (641, 47.5), (644, 50), (649, 52), (653, 50.5), (657, 49.5), (661, 47),
            (664, 48.5), (667, 51), (670, 52.5), (672, 57), (675, 59.5), (678, 62), (678.5, 66), (677.5, 70.5), (673, 72),
            (669, 72.5), (664, 74), (659, 75), (656, 76.5), (650, 77), (645, 76), (641, 76), (638, 78), (636, 81.5),
            (633, 83), (627, 83), (622, 82), (620, 78), (620, 70), (621, 62), (622, 54)]
O05_KNOT_IN = [(625, 49), (632, 47), (637, 48), (640, 50), (643, 53), (649, 54.5), (653, 53), (657, 52), (661, 50),
               (664, 51.5), (667, 54), (669.5, 56), (671, 59.5), (674.5, 62), (676, 64.5), (675.5, 68.5), (672, 69.5),
               (668, 70.5), (663, 71.5), (658, 73), (654, 74.5), (649, 74.8), (645, 73.5), (640, 73.5), (636, 75.5),
               (634, 79), (631, 80.5), (627, 80.5), (623.5, 79.5), (622.5, 76), (622.5, 70), (623.5, 62), (624.5, 54)]
# The throne's back-left leg, ruled inside: the ruling goes, the leg is solid.
O05_BACK_LEG = [(702.5, 401), (710, 401), (710.5, 490), (709.5, 490), (705, 440)]
# The throne's front-right leg below its collar, crossed by the floor's ruling, whose stubs fringe it: rubbed
# clean, and the leg and its foot filled solid.
O05_FRONT_LEG = [(864, 523.5), (879, 523.5), (879, 548), (864, 548)]
O05_FRONT_FOOT = [(868, 524), (875, 524), (875, 543), (873.5, 546), (869.5, 546), (868, 543)]
# The ground strokes under Calypso's hem, left of the throne's front-left foot.
O05_GROUND_L = [(699, 538), (717, 538.5), (724, 542), (726, 551), (655, 551), (660, 545), (672, 543), (690, 540)]

# Telemachus and Mentor (Odyssey 3).
# Telemachus' two spear blades from their points down to where the V between them closes: each blade is solid
# for its whole width, its edge lines included, so the V cut out between them leaves no hollow tips.
O03_BLADES = [[(645, 0), (647, 0), (647.5, 6), (648, 9), (648, 17.5), (642, 17.5), (643, 12), (644, 8), (645, 3)],
              [(655, 0), (656, 0), (656, 17.5), (650, 17.5), (650, 16), (651, 13), (652, 10), (653, 6), (654.5, 2)]]

# Odysseus among the shades (Odyssey 11).
# The huddled shade at the plate's left edge: its outer fold runs off the plate.
O11_SHADE = [(37, 104), (28, 110), (14, 117), (6, 124), (0, 130), (0, 211), (10, 208), (22, 203), (30, 200), (45, 200),
             (55, 199), (60, 190), (60, 110)]
# The lying shade's lower foot, pointed, its sole running from the heel off the plate's right edge.
O11_SHADE_FOOT = [(878, 356), (882, 357.5), (884, 360.5), (885.5, 363.5), (887.5, 366.5), (889.5, 369.5), (892, 372.5),
                  (894.5, 375.5), (896, 378.5), (898, 381.5), (900, 383.5), (900, 338), (885, 340), (878, 345)]
# The faint far end of the stream of shades.
O11_WISP = [(60, 237), (70, 233), (80, 230), (95, 230), (105, 232), (106, 262), (108, 266), (104, 269.5), (100.5, 274),
            (97.5, 277), (90, 273), (80, 268),
            (70, 263), (60, 264), (50, 263), (45, 258), (43, 253), (45, 247), (50, 241)]
# Scraps above the far end of the stream.
O11_SCRAPS = (48, 218, 67, 230)
# The shade lying at the right, behind the third warrior: his straight leg, out to the foot.
O11_LIER = [(729, 262), (736, 268), (740, 272), (744, 276), (748, 279), (752, 282), (755, 285), (762, 291), (765, 294),
            (768, 297), (771, 300), (774, 303), (779, 306), (785, 309), (790, 313), (800, 311), (814, 309), (826, 309),
            (832, 311), (838, 317.5), (844, 320.5), (850, 322.5), (856, 324), (862, 327), (868, 330), (874, 332.5),
            (880, 334.5), (886, 335.5), (892, 334), (900, 333.5), (900, 352), (886, 356), (880, 357.5), (873, 354),
            (865, 351), (850, 347.5), (825, 345), (800, 343), (787, 338.5), (770, 338.5), (756, 335.5), (735, 343), (712, 348), (696, 351),
            (688, 345), (690, 320), (700, 300), (715, 285), (724, 268)]
# The ruled sky under the third warrior's arm and beyond the shades at the right.
O11_SKY = [(722, 183), (730, 183.5), (740, 183), (750, 184.5), (760, 185.5), (765, 187.5), (775, 188.5), (780, 190),
           (785, 190.5), (790, 192.5), (800, 191), (803, 194),
           (803, 213), (808, 216), (843, 213), (856, 207), (872, 203.5),
           (878, 198), (886, 197), (891, 195), (891, 172.5), (900, 172.5), (900, 232), (805, 232), (800, 229), (790, 227),
           (731, 226.5), (732.5, 220), (732.5, 213), (731, 209), (727, 206), (720, 204.5), (714, 204), (710, 200),
           (708, 195), (711, 192), (712, 186.5), (716, 184.5)]
# The sky over the stream of shades, between Odysseus' cloak, the lower edge of the long cloud behind the warriors
# and the tops of the first heads in the stream.
O11_OVER_STREAM = [(367.5, 189), (369, 189.5), (372, 193), (376, 197.5), (380, 201.5), (384, 204.5), (388, 207.5),
                   (392, 210.5), (396, 213), (400, 215.5), (404, 218), (409.5, 220), (413, 222), (417, 223.5),
                   (421.5, 225), (425, 226.5), (429, 228.5), (434, 230.5), (438, 232.5), (441, 234), (444.5, 235),
                   (446, 236), (440, 236.5), (434, 236.5), (429, 236), (425, 231.5), (423, 229.5), (420, 228.5),
                   (417, 228.5), (413, 229), (410, 227.5), (406, 227.5), (403, 229), (400, 231), (397, 231.5),
                   (392, 231.5), (389, 233), (384, 233), (378, 233.5), (371, 233.5), (368.5, 234), (367.5, 234)]
# The lying shade's two legs, between his upper leg and his lower one, from behind the third warrior to the knee.
O11_BETWEEN_LEGS = [(751, 256.5), (756, 255.2), (760, 254.2), (764, 253.2), (768, 252.2), (773, 251.3), (780, 251.3),
                    (782, 252.2), (784, 253.2), (786, 254.2), (788, 255.2), (790, 256.2), (792, 257.2), (795, 258.2),
                    (799, 259.2), (800.5, 260.2), (800, 261), (794, 262), (791, 263), (784, 263), (776, 262), (767, 261),
                    (760, 260.3), (756, 260), (751, 259)]
# The ruled floor: left of the first warrior's foot; between the warriors' legs; right of the third warrior.
O11_FLOOR = [[(458, 444), (550.5, 444), (549, 448), (547.5, 452), (543.5, 456), (541.5, 460), (541.5, 487.5), (458, 487.5)],
             [(586, 436), (650.5, 436), (650.5, 460), (649.5, 464), (646.5, 468), (647.5, 472), (645.5, 480), (641.5, 484),
              (640.5, 488), (637.5, 492), (636.5, 496), (634.5, 500), (633.5, 504), (630.5, 508), (628.5, 512), (626.5, 516),
              (622.5, 520), (620, 524.5), (548, 524.5), (548, 486), (553, 482), (558, 476), (564.5, 470), (567, 464),
              (572, 456), (580, 448), (584, 446)],
             [(689, 418), (870, 418), (870, 512), (654.5, 512), (657.5, 508), (659.5, 504), (662.5, 500), (667.5, 496),
              (674.5, 492), (676.5, 488), (675.5, 484), (674.5, 480), (671.5, 476), (671.5, 472), (672.5, 468), (673.5, 464),
              (674.5, 460), (675.5, 456), (676.5, 452), (677.5, 448), (678.5, 444), (679.5, 440), (679.5, 436), (680.5, 432),
              (681.5, 428), (683.5, 424), (685.5, 420)]]
# The floor's ruling against the lifted foot's sole.
O11_SOLE = [(562, 452), (600, 452), (600, 490), (545, 490), (548, 480)]
# Between the legs: Odysseus'; Odysseus' front leg and the first warrior; the warriors'.
O11_MID = [(380, 330), (560, 330), (560, 488), (380, 488)]
O11_WAR = [(575, 340), (648.5, 330), (648.5, 356), (647, 360), (647, 364), (647.5, 370), (649, 374), (649.5, 378),
           (651, 382), (651.5, 386), (651, 390), (650.5, 398), (650, 402), (649.5, 410), (649.5, 426), (650.5, 430),
           (650.5, 462), (649, 466), (648.5, 470), (648.5, 476), (647, 480), (643, 484), (642, 488), (640, 492), (638, 496),
           (636, 500), (635, 504), (632, 508), (630, 512), (628, 516), (624, 520), (620, 526), (540, 526), (540, 486),
           (575, 440)]
# The third warrior's foot: with the floor gone its toes no longer close it.
O11_FOOT = [(651, 470), (668, 470), (670, 480), (671, 490), (664, 497), (658, 503), (654, 509), (649, 514), (645, 518),
            (641, 521), (634, 522), (628, 519), (630, 514), (633, 509), (636, 504), (638, 499), (640, 493), (643.5, 486),
            (647.5, 480), (649.5, 475)]

# Odysseus and Irus (Odyssey 18).
# The ruled shading round the group's legs, and right of the draped man's kilt (down to his back leg's contour).
O18_RULE_L = [(418, 300), (480, 300), (484, 318), (482, 326), (477, 331), (472, 337), (469, 345), (465, 353), (461, 361),
              (457, 369), (455, 377), (452, 385), (449, 393), (447, 400), (449, 406), (453, 412), (457.5, 418), (462, 424),
              (465, 430), (467.5, 436), (470, 443), (473, 449), (477, 456), (470, 500), (440, 512), (418, 512)]
O18_RULE_B = [(591, 334), (606, 320), (612, 300), (626, 300), (632, 322), (610, 340), (602, 347)]
O18_RULE_C = [(711, 438), (730, 446), (790, 474), (806, 492), (808, 512), (727, 512), (726, 504), (722, 492), (718, 482),
              (714, 473), (710, 466), (709, 450)]
O18_RULE_R = [(712, 298), (900, 292), (900, 426), (776, 426.6), (772, 424.6), (768, 422.6), (763, 420.6), (757, 418.6),
              (750, 416.6), (744, 414.6), (736, 412.6), (733, 409.5), (730.5, 404), (730.5, 398), (729.5, 392), (728, 389),
              (727.5, 386), (726, 383.5), (724.5, 381), (728.5, 377), (735.5, 372), (735.5, 362), (732, 348), (726, 332),
              (716, 316), (706, 302)]
# The cloaked man's far leg, ruled dark: thigh and shin left of the near man's front leg, calf right of it. Solid,
# with its ruling kept as shading (the RULE_ outlines go round it).
O18_CLOAK_LEGS = [(488, 318), (503, 326), (494, 352), (486, 378), (483, 400), (481, 445), (477, 440), (467, 427), (458, 413),
                  (452, 402), (452, 388), (457, 372), (463, 358), (471, 343), (480, 330)]
O18_CLOAK_FOOT = [(509, 460), (515, 458), (518, 466), (521, 476), (525, 486), (530, 495), (533, 503), (533, 509), (529, 512),
                  (520, 513), (505, 513), (505.5, 490), (507, 470)]
# The cloaked man's hip, between his drapery's hem and the shaded legs.
O18_CLOAK_HIP = [(466, 305), (510, 293), (518, 300), (503, 328), (488, 322), (472, 314)]
# The near man's far leg, ruled dark: the thigh under the buttock, then shin and foot beyond the draped man's leg.
O18_FAR_THIGH = [(517, 387), (530, 370), (545, 352), (560, 338), (583, 338), (602, 354), (596, 368), (591, 381), (585, 398), (572, 389),
                 (561, 380), (548, 382), (537, 385), (522, 388)]
# The shin runs from behind the draped man's front leg down to the heel: its upper edge is the thin line from the
# kilt's corner (628, 402) to the heel (703, 472), its lower edge the thin line from (648, 453) to (698, 492).
O18_FAR_SHIN = [(622, 405), (628, 403), (631.5, 404.5), (633.5, 406.5), (636, 408.5), (638.5, 410.5), (641.5, 412.5), (648, 414.5),
                (655, 416.5), (659, 418.5), (662, 420.5), (664, 422.5), (667, 424.5), (669, 426.5), (671.5, 428.5), (675, 432.5),
                (677.5, 436.5), (681, 440.5), (684, 444.5), (687.5, 448.5), (690.5, 452.5), (693, 456.5), (696, 460.5),
                (698, 464.5), (701, 468.5), (703, 471), (711, 472), (713, 474), (715, 478), (716, 482), (717, 484), (720.5, 492),
                (722, 498), (724, 502), (725, 506), (725, 512), (722, 525), (703, 526), (701, 512), (700, 500), (698.5, 494),
                (698, 492), (693, 486), (688, 480), (682, 474), (677.5, 470), (672.5, 466), (667, 462), (662, 458), (657, 456),
                (648, 452.5), (643, 450), (640, 440), (633, 428), (624, 416), (620, 410)]
# Ruled wall seen between the shin's upper edge, the kilt's corner, the hanging cloth and the draped man's back leg.
O18_SHIN_NEG = [(632, 399), (632, 396), (635.5, 392), (638, 388.5), (641, 386.5), (646.5, 386.5), (646.5, 400.5), (649.5, 403.5),
                (656, 405.8), (670, 406.2), (672.8, 405), (676.5, 401), (676.5, 398.5), (681.8, 398.5), (682, 402.5),
                (684.5, 406), (687, 409), (689.5, 412.5), (691.5, 415.5), (693.5, 418.5), (695, 421), (697.5, 423.5),
                (699.5, 426), (701.5, 428.5), (703.5, 431.5), (705.2, 434.5), (707, 437), (709, 440), (708, 447), (707.5, 456),
                (707.5, 465), (705, 468), (702.2, 466.5), (700, 463), (698.5, 460.5), (696, 456.5), (693, 452.5), (690, 448.5),
                (686.5, 444.5), (683, 440.5), (680, 436.5), (677.5, 432.5), (674, 428.5), (671, 425), (668, 422), (664.5, 419.5),
                (661, 416.5), (656, 414.2), (649, 412.3), (642.5, 410.3), (640, 408.2), (637.5, 406.2), (635, 404.2), (632.5, 401.5)]
# A dot of background shut in at the kilt's corner, filled.
O18_KILT_DOT = [(631, 380), (637, 380), (638, 386), (631, 387)]
# The draped man's front leg: its thigh under the kilt, shin and foot (the flood runs in once the shading is lifted).
O18_FRONT_LEG = [(602, 354), (636, 380), (629, 395), (622, 400), (618, 405), (615, 410), (619, 415), (626, 420), (632, 425),
                 (637, 430), (643, 440), (645, 450), (651, 460), (655, 470), (659, 480), (663, 490), (667, 500), (671, 505),
                 (673, 512), (673, 521), (650, 525), (615, 525), (608, 521), (612, 516), (625, 512), (634, 510), (638, 505),
                 (641, 497), (639, 490), (634, 480), (625, 470), (616, 460), (609, 450), (603, 440), (596, 430), (590, 425),
                 (584, 418), (580, 410), (582, 405), (586, 390), (590, 380), (596, 366)]
# The ruled wall seen between the near man's flank and the cloth hanging from the draped man's hand (round the
# bunched cloth at his hip, on its right contour down to its point at (605, 297)).
O18_FLANK_GAP = [(622, 262), (628, 261), (631, 270), (631, 290), (631, 305), (628, 316),
                 (619, 326), (610, 337), (602, 345), (596, 341), (591, 336), (594, 331), (601, 322), (604.5, 311), (605.5, 299),
                 (609.5, 296.5), (611.5, 294.5), (613.5, 292.5), (615.5, 290.8), (618.2, 288.5), (618.5, 281), (619.4, 276),
                 (619.5, 270), (620.5, 266)]
# Between the near man's front leg and the draped man's front leg, down through the floor; under the cloaked calf.
O18_GAP_B = [(518, 392), (537, 388), (549, 386), (562, 380.5), (572, 390), (580, 399), (578, 407), (578, 413), (586, 427),
             (594, 439), (603, 449), (614, 461), (624, 473), (633, 487), (639, 498), (639, 503), (636, 506), (629, 513),
             (619, 517), (612, 521), (608, 525), (606, 527.5), (606, 551), (510, 551),
             (510, 514.5), (521, 515), (531, 514), (535, 510), (536, 503), (533, 495), (528, 486), (524, 476), (521, 466),
             (518, 457), (518.5, 440), (518.5, 420)]
# Between the draped man's front heel and the shadow foot.
O18_HEEL_GAP = [(665, 490), (675, 491), (688, 495), (697, 499), (699, 506), (700, 515), (701, 527.5), (676, 527.5),
                (675, 520), (674, 513), (670, 503)]
# Right of the shadow leg, under the draped man's back leg, down through the floor.
O18_GAP_C = [(708, 440), (720, 442), (730, 443.5), (740, 449.5), (750, 456), (760, 461.5), (770, 465.5), (780, 471),
             (790, 476), (799, 483), (803, 488), (806, 492), (806.5, 500), (807.5, 508), (808.5, 514), (807, 518), (804, 520),
             (801, 523), (799.5, 526), (798, 529), (798, 551), (726, 551), (726, 515), (725, 505),
             (723, 495), (721, 483), (717, 478), (711, 473), (708, 466), (707, 455)]
# The floor's ruling beside and under each foot, round the one stroke kept as its ground line.
O18_FLOOR = [[(86, 527), (109, 527), (107.5, 530), (106.5, 536), (105.5, 540.6), (86, 540.6)],
             [(86, 544), (135, 544), (160, 546.5), (186, 546.5), (186, 551), (86, 551)],
             [(152, 527), (186, 527), (186, 543.5), (164.5, 543.5), (163.5, 537), (160, 534), (152, 531.5)],
             [(255, 524), (271, 524), (271, 540.6), (255, 540.6)],
             [(341, 528), (362, 528), (362, 541.5), (341, 541.5)]]
# Between the boxer's legs.
O18_STRIDE = [(200, 390), (204, 410), (160, 470), (133, 522), (140, 533), (272, 533), (250, 500), (237, 470), (234, 430),
              (222, 412)]
# The two gaps round the cloaked man's arm where it passes behind the near man's torso: above it, under the near
# man's arm (a triangle), and below it, down to the cloaked man's thumb.
O18_ARMPIT = [(541, 207), (571, 196), (563, 220)]
O18_UNDER_ARM = [(517, 226), (557, 232), (557, 244), (536, 280), (519, 262)]
# The left man: the paper between his chest and his raised fist.
O18_FIST_GAP = [(195, 178), (212, 178), (206.5, 180), (204.8, 183), (204.6, 188), (205.6, 191), (207, 193.5), (208.6, 196),
                (210, 198), (210, 203), (209.2, 206), (208.8, 209.5), (208.3, 210), (207.8, 208), (206.8, 205), (206, 202),
                (205.3, 199.5), (204.5, 197), (203.8, 195), (202.6, 192.5), (201.6, 190.5), (200.6, 188.5), (199.6, 186.5),
                (198.4, 184.5), (197.2, 182.5), (196, 180.5)]

# Odyssey 15: Apollo and Artemis over the town of Syrie.
# The town: wall, houses, temple, tower, quay, colonnade; and two ships at the quay.
O15_WALL = [(186.5, 450), (219, 450), (219, 452), (553, 452), (553, 470), (290, 470), (290, 475.5), (186.5, 475.5)]
# The mole's footing: the course under its foot line, down to the second line that runs parallel below it; then
# the sea under that line, down to the sea's outline.
O15_PLINTH = [(186.5, 470), (466, 466), (466, 476), (438, 476), (426, 475), (390, 475), (378, 476), (366, 476),
              (342, 477), (330, 477), (318, 478), (294, 477), (282, 478), (270, 479), (246, 479), (234, 480), (222, 483),
              (210, 481), (198, 483), (186.5, 483)]
O15_UNDER_MOLE = [(186.5, 485.5), (210, 483.5), (222, 486), (234, 482.5), (246, 481.5), (270, 481.5), (282, 480.5),
                  (294, 479.5), (318, 480.5), (342, 479.5), (366, 478.5), (390, 477.5), (426, 477.5), (466, 478.5),
                  (466, 488), (186.5, 489)]
# The lighthouse on its rock at the mole's left end.
O15_LIGHT = [(174, 401), (176.5, 401), (177, 408.5), (180.5, 409.5), (181.5, 413.5), (182, 420), (183.5, 440), (185, 449.5),
             (187, 450), (187, 475), (189.5, 480), (189, 485.5), (180, 486), (170, 486), (160, 485.5), (154, 483),
             (154, 477), (158, 474), (163, 472), (167, 469), (169, 455), (169.5, 440), (169.5, 418), (169, 413),
             (170, 410), (173.5, 408.5)]
O15_HOUSES = [(459, 437), (477, 437), (477, 423), (489, 423), (489, 437), (511, 437), (511, 452), (459, 452)]
O15_TEMPLE = [(551, 443), (576, 429), (602, 442), (602, 446), (609, 446), (609, 468), (551, 468)]
O15_TOWER = [(613, 414), (619, 413), (620, 410), (638, 410), (640, 414), (641, 430), (645, 467), (610, 467), (614, 432)]
O15_UPPER = [(649, 434), (649, 424), (671, 424), (672, 415), (688, 415), (690, 420), (700, 420), (700, 395), (707, 395),
             (707, 410), (718, 410), (718, 406), (736, 406), (737, 434)]
# The wall face of the building behind the courtyard, under its roof and round its gate; the terrace in front:
# its parapet, the long slab below it, the steps and the second slab at the plate's foot.
O15_FACE = [(641, 432), (738.5, 432), (738.5, 467), (645, 467)]
O15_TERRACE = [[(649.5, 467), (739, 467), (739, 478), (649.5, 478)],
               [(642.5, 478.5), (657.5, 478.5), (667.5, 487), (685.5, 496.5), (685.5, 507.5), (676, 507.5), (662, 500),
                (650, 493.5), (642.5, 488.5)],
               [(670, 509.5), (692.5, 521), (695, 527), (677.5, 527), (664, 516.5)],
               [(695.5, 510), (707.5, 509.5), (740, 527), (705, 527), (695.5, 522.5)]]
# The colonnade's footing, at the plate's foot, and the entablature over its end bay.
O15_PODIUM = [(756, 508.5), (859.5, 508.5), (859.5, 527), (756, 527)]
O15_CORNER = [(836, 439.5), (851, 441), (860, 441), (860, 458), (836, 458)]
# The cornice lines that run on past the colonnade's last column to the plate's edge, with no wall under them.
O15_RUN_ON = (861, 436, 900, 458)
O15_GATE = [(653, 463), (653, 446), (656, 440), (661, 437), (666, 440), (669, 446), (669, 463)]
O15_STOA = [(731, 408), (737, 405), (850, 446), (852, 452), (860, 453), (860, 510), (830, 509), (800, 507), (765, 512),
            (745, 512), (729, 509), (737, 490), (737, 418)]
O15_SHIPS = [(456, 502), (466, 497), (484, 500), (505, 503), (520, 500), (550, 497), (580, 494), (588, 498), (600, 502),
             (625, 503), (631, 506), (624, 512), (615, 522), (610, 527), (456, 527), (455, 512)]
O15_PLUMES = [[(472, 497), (473, 485), (477, 475), (482, 471), (487, 473), (486, 484), (482, 497)],
              [(518, 501), (519, 490), (522, 480), (527, 477), (533, 480), (531, 490), (528, 501)]]
# The shore under the mole and the wall, kept as ground (the orchestrator's reading of "keep shore as ground"): from
# the wall's foot down to the engraved shoreline, (384, 478) to (468, 484), on behind the first ship's plume to where
# the line meets the second ship's plume at (517, 491); it ends on that plume's left edge and tip. Its lower edge
# is the shoreline, in two straight runs (1 px below the line's centre: the cut sits about 1.5 px inside an outline).
O15_SHORE = [(360, 469), (521, 468), (524, 471), (526.5, 476), (522, 480), (519, 490), (517.5, 492), (488, 487.6), (468, 485.6),
             (384, 479.5), (360, 478.5)]
# The faint outline of the far hills, kept as line: left of the lighthouse (the hills' top and their foot on the
# sea), behind the mole, and between the houses and the temple.
O15_HILLS = [[(14, 443), (60, 443), (88, 441.5), (120, 445), (172, 446.5), (172, 460), (14, 460)],
             [(186, 442), (300, 442), (400, 440), (458, 441), (458, 448), (300, 448.5), (186, 451)],
             [(511, 434), (549, 434), (549, 448.5), (511, 448.5)]]
# The drop-shaped weights at the cloaks' corners, solid edge to edge (the one at the upper cloak's lower corner,
# (131-144, 133-142), holds as a body by itself): the upper cloak's top corner, and the lower cloak's left corner.
O15_TASSELS = [[(121.5, 88.5), (124, 90), (124, 96), (122.5, 98), (120, 99), (118, 97.5), (118, 93), (119.5, 90)],
               [(189, 189), (192.5, 189.5), (193, 192), (192.5, 194), (191, 195.5), (188.5, 197), (187, 196.5), (185.5, 195),
                (185.5, 193), (186.5, 191.5), (187.5, 190)]]
# Sky and hills above the town, sea below it: ruled, all of it goes (the hills' faint outline comes back as line,
# O15_HILLS).
O15_SKY = [(226, 448), (456, 448), (456, 434), (475, 434), (475, 420), (491, 420), (491, 433), (514, 433), (514, 448),
           (549, 448), (549, 440), (576, 426), (604, 439), (606, 443), (611, 430), (611, 411), (618, 411), (618, 407),
           (640, 407), (643, 412), (645, 433), (647, 433), (647, 421), (670, 421), (670, 412), (690, 412), (692, 417),
           (697, 417), (697, 392), (709, 392), (709, 407), (716, 407), (716, 403), (733, 402), (851, 440), (900, 440),
           (900, 330), (500, 330), (460, 380), (447, 425), (345, 441), (226, 441)]
O15_SEA = [[(0, 440), (165, 440), (166, 469), (158, 472.5), (152.5, 477), (152, 487.5), (190, 487.5), (240, 486.5),
            (300, 484), (469, 484), (471, 484), (465, 497), (457, 503), (455, 527), (0, 527)],
           [(489, 473), (640, 473), (642, 476), (636, 490), (628, 503), (600, 500), (588, 496), (580, 492), (550, 495),
            (534, 498), (534, 482), (528, 475), (522, 475), (517, 482), (516, 498), (505, 500), (486, 497), (488, 484)],
           # below the terrace: between the ship and the steps; the courtyard; and down to the colonnade's footing
           [(627, 527), (626, 512), (634, 497), (641.5, 490), (663, 503), (675, 509), (663.5, 516), (677, 527)],
           [(686.5, 479.5), (737, 479.5), (737, 483), (730, 486), (727, 495), (726, 507), (708, 508.5), (694, 508.5),
            (686.5, 505)],
           [(709, 511), (754, 511), (754.5, 527), (741.5, 527)],
           [(861, 458), (900, 458), (900, 527), (861, 527)]]
# The bows' limbs: rods along each limb, from the tip's curl to the hand (the drawn limb is too thin to cut as a
# solid, so the rod is drawn 8 px wide round the limb's own two contour lines, 11 px on the slanting lower limbs).
O15_LIMBS = [[(542, 53.5), (539.5, 59), (538.5, 68), (538.5, 76), (539, 84.5), (540.5, 92.5), (542, 100.5), (543.5, 109), (545.5, 116.5), (546.5, 124.5), (548, 132.5), (548, 140), (547.5, 147.5), (546.5, 152.5), (543.5, 158.5), (540, 166.5), (536.5, 174.5), (543.5, 177.5), (547, 169.5), (550.5, 161.5), (553.5, 155.5), (555.5, 148.5), (556, 140), (556, 131.5), (554.5, 123.5), (553.5, 115.5), (551.5, 107), (550, 99.5), (548.5, 91.5), (547, 83.5), (546.5, 76), (546.5, 68), (547.5, 61), (549, 56.5)],
             [(529.5, 187), (528, 196), (528.5, 209.5), (527, 218), (522.5, 227), (515, 236), (503.5, 245.5), (491, 256), (480.5, 266.5), (473, 277), (467.5, 287.5), (477.5, 292.5), (482, 283), (488.5, 273.5), (498, 264), (510.5, 254.5), (523, 244), (531.5, 233), (537, 222), (539.5, 210.5), (539, 196), (540.5, 189)],
             [(597, 138.5), (593, 148.5), (589, 159), (587.5, 169.5), (586, 179.5), (584.5, 189.5), (583, 199.5), (581, 209), (578, 218.5), (573.5, 226), (568.5, 234), (575.5, 238), (580.5, 230), (585, 221.5), (589, 211), (591, 200.5), (592.5, 190.5), (594, 180.5), (595.5, 170.5), (597, 161), (600, 151.5), (604, 141.5)],
             [(555.5, 248.5), (553, 252.5), (545, 260.5), (539, 268), (528, 275.5), (510.5, 285), (492.5, 295.5), (482, 306.5), (477.5, 313), (486.5, 319), (490, 313.5), (499.5, 304.5), (515.5, 295), (534, 284.5), (546, 276), (553, 267.5), (561, 259.5), (564.5, 255.5)]]

# The last of Artemis's upper limb, from the rod's end up to where it turns into its curl.
# Drawn round its two contour lines, as the rods are: a narrower shape is too thin to survive the cut.
O15_TIP = [(595.5, 141), (597, 136), (600, 131), (603.5, 127), (607, 124.5), (611, 123.5), (613.5, 126.5), (611, 130),
           (608, 134), (606, 138), (605, 142)]

# Inside the two bows: between string, limb, the arms and the other bow.
O15_BOWS = [[(539, 73), (540, 73), (540, 89.5), (535, 89.5), (536.5, 86), (538, 80)],
            [(537, 90), (541, 90), (544, 110), (546, 130), (546, 146), (543, 160), (531, 167), (528, 169), (513, 168),
             (518, 150), (524, 130), (530, 110)],
            [(499, 141), (516, 138), (514, 150), (509, 166), (500, 165), (497, 157)],
            [(516, 193), (527, 193), (527, 203)],
            [(500, 214), (506, 219), (512, 225), (518, 231), (511, 240), (505, 246), (498, 252), (491, 258), (485, 264),
             (482, 264), (484, 258), (487, 250), (490, 240), (493, 230), (496, 222)],
            [(586, 160), (589, 162), (586, 180), (583, 198), (580, 210), (576, 222), (573, 228), (556, 227), (548, 222),
             (555, 210), (563, 198), (574, 180), (585, 163)],
            [(559, 140), (592, 140), (588, 150), (569, 180), (558, 198), (549, 211), (543, 212), (541, 205), (541, 198),
             (551, 182), (553, 165), (558, 150)],
            [(531, 243), (542, 244), (552, 250), (553, 254), (549, 258), (543, 264), (536, 270), (528, 276), (519, 281),
             (511, 285), (506, 285), (509, 277), (513, 270), (517, 264), (521, 258), (525, 252), (529, 246)],
            [(519, 247), (523, 248), (516, 258), (512, 264), (508, 270), (504, 276), (500, 282), (496, 288), (493, 294),
             (488, 300), (479, 300), (480, 288), (482, 282), (486, 276), (491, 270), (497, 264), (504, 258), (511, 252)]]

# Hermes leads the shades of the suitors (Odyssey 24).
# Hermes' head under the hat, and his trailing leg down to the foot: both outlined too faintly to hold a flood.
# Hermes' wand from his hand to its knob: too thin for the flood, so its lines go and the stick is filled.
O24_WAND = [(74, 171), (85, 171), (51, 210), (40, 210)]
O24_KNOB = [(42, 208), (46, 210), (48, 214), (46, 218), (42, 220), (38, 218), (36, 214), (38, 210)]
O24_HEAD = [(80, 80), (98, 77), (106, 66), (114, 58), (119, 55), (121, 62), (117, 73), (140, 81), (137, 88), (135, 96),
            (136, 106), (134, 112), (124, 122), (112, 133), (108, 129), (100, 124), (96, 121), (93, 116), (90, 112),
            (89.5, 108), (90, 103), (92, 97), (90, 90), (85, 84)]
# His neck, under the jaw and either side of the wand's shaft.
O24_NECK = [(115, 112), (128, 108), (140, 108), (145, 113), (138, 118), (126, 126), (118, 134), (115, 128), (113, 120)]
O24_LEG = [(140, 272), (150, 290), (154, 305), (156, 328), (148.5, 339), (141, 346), (134.5, 352), (128.5, 360), (121, 371),
           (120, 380), (120, 405), (111, 420), (110, 424), (108.5, 427.5), (107, 432), (105, 436), (103.5, 439), (101.5, 442),
           (98, 452), (99.5, 460), (100.5, 465), (100.5, 469), (97, 470.5), (90, 471), (87.5, 472.5), (85, 474.5), (82.5, 476.5),
           (80.5, 478.5), (79, 481), (77.5, 484.5), (75.5, 486.5), (72.5, 488.5), (69.5, 490.5), (68, 493), (66.5, 495),
           (64.5, 495.8), (62, 496), (60.3, 495.8), (60.4, 494), (60.5, 486.5), (61, 485), (62.5, 483), (63.5, 481), (65, 478.5),
           (67, 474), (69.5, 471), (72, 467), (75.8, 463), (75.8, 459), (77, 457), (80.5, 455), (82, 450), (83.5, 446), (85, 440),
           (86.5, 430), (87, 423), (88.5, 413), (90.5, 404), (92, 396), (93.5, 390), (95, 385), (99, 368), (103, 352), (110, 332),
           (118, 315), (127, 295)]
# The hat's brim either side of the crown, and its wing between the feathers: outlined too faintly to hold a flood.
O24_BRIM_L = [(78.5, 78), (80, 76.8), (86, 75.6), (93, 74.6), (98, 73.4), (102, 72.4), (105, 72), (105, 81), (100, 82),
              (86, 82.5), (83, 81.3), (79.5, 79.5)]
O24_BRIM_R = [(119, 76), (123, 74.8), (129, 74.4), (133, 75.3), (137, 76.4), (140.5, 77.5), (143, 78.6), (141, 80), (137, 80.8),
              (131, 82), (125, 81), (119, 79)]
O24_WING = [(107, 71.5), (110, 67), (114, 62), (118, 56.5), (122, 52.5), (124.5, 56), (126.5, 59), (127.3, 63), (126.3, 67),
            (124.5, 70.5), (122.5, 73.5), (120, 75), (116, 75), (110, 74)]
# The tip of the wall, between the front shade's back and the crowd's faint lowest line, where one upright stroke of
# the ruling would stop the flood.
O24_WALL_TIP = [(602.5, 166.8), (607, 167.6), (610, 169), (613, 170.5), (616, 172.4), (619, 173.6), (619, 190), (616, 187.5),
                (613, 184.3), (610, 180.3), (607, 176.3), (604, 170.5)]
# The caduceus' two snakes, head and body solid: the left one rising on the staff's left, its head at the top; the
# right one's body looping out along the bottom and up the right side to its head. Their contours are too broken to
# hold a flood.
O24_SNAKE_L = [(153.5, 77), (153.5, 57), (154, 55), (154.5, 53), (155.5, 51), (156.5, 49.5), (158, 48.5), (160, 47.8), (163, 47.5),
               (166, 48), (168.5, 49), (170, 51), (171, 52.5), (172, 54), (172, 55.5), (170.5, 56.4), (166.5, 56.6), (160, 57),
               (158.8, 57.8), (158.6, 61), (159.6, 63.5), (160.6, 65.6), (161.5, 67.5), (162.5, 69.5), (164, 71.5), (164.6, 73.5),
               (165.5, 75), (165.5, 77)]
O24_SNAKE_R = [(180.5, 67), (182, 65.2), (184, 64.5), (186, 64), (189, 65), (191, 66.5), (192.5, 68), (193, 70), (193, 73),
               (189, 73), (187.5, 72), (185.5, 71), (184, 70.3), (183, 69), (180.5, 68.5)]
# The right one's body, from the staff along the bottom and up the right side to its head: a band too narrow to hold
# as a body, so solid edge to edge ('thin').
O24_SNAKE_R_BODY = [(167.5, 80), (168, 81.6), (172, 82.6), (175, 83.6), (178, 84.6), (187, 84.6), (190, 83.6), (191.6, 82.4),
                    (192.6, 81), (193.6, 79), (194.2, 76), (193.6, 72), (193.4, 69), (189, 71), (188.4, 73), (187.9, 74.5),
                    (187.6, 76.5), (186.2, 78.3), (184, 79.4), (181, 79.4), (178, 78.5), (175, 77.4), (172, 76.4), (168.5, 76)]
# The paper inside them: under the left one's head (open to the field at its top right and below the end of the line
# there), and inside the right one's loop.
O24_SNAKE_GAP_L = [(160.5, 57.6), (167.5, 57.6), (167.2, 59), (166.6, 60.3), (166.6, 62), (167.6, 63.6), (168.3, 65.3),
                   (167.4, 66.6), (166.5, 68), (168.6, 69), (170.3, 67.9), (172.8, 67.3), (171.6, 69.2), (170.6, 70.4),
                   (169.6, 71.3), (168.6, 72.3), (167.6, 73.3), (166.8, 74.2), (166.3, 73.2), (166.4, 71.5), (164.5, 70),
                   (163.5, 68.5), (162.5, 66.5), (161.5, 63.5), (160.5, 60)]
O24_SNAKE_GAP_R = [(171.5, 73.5), (173.5, 71.2), (175, 70.6), (176.3, 71.2), (178, 71.3), (180.3, 70.8), (181.2, 69.8), (182, 70.5),
                   (182.6, 71.6), (185, 72.8), (187.4, 73.6), (186.6, 76), (186.4, 77.2), (185.4, 78.2), (183.4, 78.8), (179.6, 78.7),
                   (177, 77.8), (175, 76.8), (173, 75.7), (171, 74.7), (170.8, 74)]

# The vertical ruling behind the hooded shade and under his ledge, below the crowd's hem.
O24_SHADE = [(543, 310), (560, 307), (580, 318), (600, 326), (620, 337), (640, 351), (652, 362), (672, 366), (672, 382),
             (645, 398), (616, 402), (616, 500), (470, 500), (470, 428), (543, 428)]
# The block the hooded shade sits on: its front face under the ledge (faintly ruled upright) and its top, where
# the drapery throws a ruled shadow. Solid, with the ledge's line kept across it; its foot and back edge are not
# drawn, so they end soft.
O24_BLOCK = [(500, 414), (512, 404), (522, 400), (535, 399.5), (550, 401), (559, 404), (563, 409), (564, 423),
             (564, 505), (562, 513), (556, 518), (540, 520), (500, 521), (462, 521), (443, 506), (444, 493),
             (445.5, 465), (450, 440), (452.5, 424), (480, 421)]
O24_BLOCK_FACE = [(459, 426), (562, 426), (562, 507), (552, 518), (462, 518), (459, 507)]
O24_SEAT_SHADOW = [(492, 397), (552, 397), (552, 419), (492, 419)]
# The ruled ledge strip beyond the reclining shade's thigh, up to the thigh's slanting contour; its lowest line stays.
O24_LEDGE = [(860.5, 444), (900, 444), (900, 458), (849, 458)]
# The ends of the reclining shade's drapery, fanned out on the ground by his knee.
O24_HEM_FAN = [(628, 529.5), (640, 527.5), (646, 528.5), (652, 532), (659, 536), (663, 539), (663, 540), (628, 540)]
# Behind the last of the crowd, left of the upright line (the gate's edge): beside the last shade's back, and below
# the crowd's hem, above the reclining shade.
# Above: between the last shade's raised arm and back and the upright line, a little inside both. Below: the
# outline the flood may not leave; the robe's end against the upright line is not drawn, so it ends on a curve
# from where his back meets the line down to the fold's tip.
O24_WEDGE = [(757, 79.5), (762.5, 79.5), (762.5, 243), (758.5, 240), (753.5, 234.5), (747.5, 222.5), (740, 210),
             (735.5, 198), (731, 186), (726, 174), (723.5, 162), (720, 150), (722, 138), (725, 126), (729, 114),
             (737, 104.5), (741.5, 101.5), (746.5, 99), (749.5, 95), (747.5, 91.5), (748.5, 88), (751, 85), (754, 82)]

# The lightly ruled wall behind the crowd, between the front shade's back and hem below and the crowd's lowest line
# above (faint at first, then dark down to the gate): the outline the flood may not leave runs on those lines.
O24_WALL = [(603, 168.5), (607, 167.6), (610, 169), (613, 170.4), (616, 172.4), (619, 173.4), (622, 175.2), (625, 176.8),
            (631, 178.5), (637, 179.7), (643, 181.2), (649, 181.8), (655, 182.2), (661, 182), (667, 183.8), (673, 185.8),
            (679, 187.8), (685, 189.8), (691, 191), (694, 193.5), (697, 197),
            (700, 200), (703, 203.5), (706, 205.5), (709, 208), (712, 211), (715, 213.5), (718, 216.5), (721, 219), (724, 221.5),
            (727, 222.5), (730, 226), (733, 228.5), (744, 240), (755, 250), (762, 256.5), (762.5, 330), (742, 330), (743, 325), (743.5, 320), (743, 315), (742, 310), (741, 305), (739.5, 300), (738, 297),
            (736, 294), (734, 290), (732, 288), (730, 286), (728, 283), (727, 279), (726, 276), (724.5, 274), (721.5, 272),
            (718.5, 270), (716, 268), (713.5, 266), (710.5, 264), (707, 263), (704, 261.5), (700, 260), (697, 258.5), (694, 257),
            (691, 256), (688, 253.5), (685, 251.5), (679, 250.5), (670, 249.5), (664, 248), (658, 246), (655, 245), (652, 241),
            (649, 236.5), (646, 231.5), (643, 227), (640, 222.5), (637, 218), (634, 214), (631, 209.5), (628, 205.5), (625, 201.5),
            (622, 197.5), (619, 194), (616, 190.5), (613, 187), (610, 183.5), (607, 179.5), (604, 174)]
O24_GATE = [(762.5, 259), (762.5, 384), (700, 392), (696, 370), (700, 345), (720, 345), (735, 342), (745, 325),
            (746.5, 300), (752, 282), (758, 268)]

# Penelope and Odysseus (Odyssey 23).
# The ruled wall between the couple and the women, and over the maid's skirt.
O23_WALL = [(455, 318), (641, 318), (641, 336), (683, 336), (683, 380), (700, 382), (700, 400), (679, 404), (676, 446),
            (705, 452), (705, 548), (478, 548), (468, 524), (456, 500), (445, 470), (438, 462), (438, 402), (456, 398)]
# The ruled wall right of the old woman's elbow, above the basin's rim.
O23_WALL_R = [(812, 262), (900, 236), (900, 287), (812, 293)]
# The maid's skirt, down between the stand's legs to the floor's far edge: its left edge is dashed and faint.
O23_MAID = [(644, 300), (700, 300), (706, 340), (707, 450), (707, 522), (702, 522), (700, 530), (697, 536), (692, 541),
            (687, 546), (682, 550), (677, 554), (671, 558), (664, 562), (620, 562), (625, 558), (631, 555), (637, 552),
            (642, 548), (641, 450), (641, 400), (642, 350)]
# The basin, from its rim (running off the plate) round its bowl down to the stand's cushion; the cushion's
# rounded right end.
O23_BASIN = [(811, 293), (830, 291), (860, 290.5), (899, 291.5), (899, 320), (897.5, 324), (895, 332), (892.5, 340),
             (889, 348), (884, 360), (877.5, 372), (872.5, 381), (867.5, 390), (861.5, 399), (857.5, 405), (851.5, 411),
             (845.5, 417), (839, 423), (835, 429), (830, 433), (811, 433)]
O23_CUSHION_END = [(851, 408), (857, 407), (861, 409), (863.5, 413), (864, 421), (863.5, 428), (861, 431.5), (845, 432)]
# The couch: between the arm rail and the cushion; between the legs, under the seat, between the rails, below them.
O23_ARMGAP = [(32, 388), (146, 388), (150, 393), (152, 402), (146, 407), (125, 402), (100, 401), (75, 403), (50, 406), (32, 411)]
O23_COUCH = [[(46, 459), (178, 459), (182, 472), (182, 515), (46, 515)],
             [(46, 526), (182, 526), (182, 537), (46, 537)],
             [(46, 549), (182, 549), (182, 561), (98, 561), (96, 584), (46, 584)]]
# Between Odysseus' legs, under the hanging fold, down to his foot.
O23_LEGGAP = [(311.5, 428), (316, 428), (318, 438), (319, 448), (320.5, 460), (322.5, 470), (323.5, 480), (325.5, 486),
              (328, 491), (329.5, 497), (330, 503), (331, 510), (336, 514), (344.5, 514), (344.5, 586), (336, 586), (333, 582), (326, 578), (318, 573), (310, 568), (303, 563),
              (296, 558), (292, 553), (291, 547), (292, 535), (293, 525), (295, 515), (296, 505), (298, 495), (300, 485),
              (302, 475), (305, 463), (308, 452)]
# Odysseus' rear leg, plain between the ruled gap and Penelope's skirt, behind the cloak's tasselled ends.
O23_REAR_LEG = [(320, 428), (339, 426), (357, 426), (358, 440), (358, 476), (361, 482), (362, 500), (363, 520),
                (363, 568), (348, 568), (347.5, 545), (347, 525), (345.5, 513), (344, 512), (336, 511), (332.5, 508),
                (331, 500), (330, 493), (327, 487), (325, 481), (324, 470), (322, 460), (320.5, 448), (319.5, 438)]
# The ruled floor: its strokes do not stop a flood inside this outline (the feet and the stand's legs do).
O23_FLOOR_M = [(474, 547), (596, 547), (597, 565), (612, 566.5), (625, 574), (633, 575.5), (648, 578.5), (662, 576),
               (675, 573), (688, 574), (690, 575), (686, 589), (452, 589), (450, 581), (468, 556)]
# The ruled floor between the couch's step and Odysseus' foot.
O23_FLOOR_L = [(211, 527), (234.5, 527), (235.5, 541), (252, 541.5), (255, 546), (257, 556), (258, 589), (226, 589),
               (226, 555), (223.5, 550.5), (211, 550.5)]
# The couch's far right leg, seen past the near one down to the footstool; the footstool's end, its top and its
# side face, the side shaded with ruling.
O23_FAR_LEG = [(196, 456), (209, 456), (209, 552), (196, 552)]
O23_STOOL_END = [(196, 551.5), (223.5, 551.5), (225.5, 555), (225.5, 589), (212, 589), (212, 566), (196, 566)]
O23_STOOL_SIDE = [(213, 567), (215, 563.5), (219, 558.5), (223, 554), (225.5, 555), (225.5, 589), (213, 589)]
# The wall's ruling above the couch's arm rail; the rail itself, a flat bar whose top edge is drawn faint.
O23_ABOVE_RAIL = [(37, 352), (150, 352), (150, 371.3), (100, 372.3), (47, 373)]
O23_RAIL = [(44, 373), (100, 372.3), (148, 371.3), (148, 383.5), (100, 384.5), (44, 385.5)]
# The ruled wall right of Penelope's drapery, where its strokes ran into her edge.
O23_BESIDE_HER = [(451.5, 340), (480, 340), (480, 482), (450, 482), (448.5, 479), (446.5, 475), (444, 471), (441.5, 467), (438.5, 463), (435, 458.5),
                  (434, 455), (434, 420), (434.5, 401),
                  (441.5, 393), (449, 385), (451.5, 373)]
# The ruled floor beside Penelope's hem, and under the basin stand's right legs.
# Against the outer edge of Odysseus' leg, above the sandal: a sliver of solid and the ends of the floor's ruling left
# outside his contour, and the line's pale outer fringe. Open from just outside the line's dark core.
O23_LEG_EDGE = [(297.6, 468), (294.6, 488), (290.6, 511), (287.4, 527), (287.8, 533), (287.6, 540), (286.8, 549), (296, 549), (300, 527),
                (303, 488), (306, 468)]
# The paper under the old woman's chin, above her shoulder: a pocket shut in by her jaw, her hood and the shoulder line.
O23_CHIN_GAP = [(716.5, 183.5), (720.5, 183.6), (721.3, 184.5), (720.5, 185.5), (718, 185.6), (716.8, 185)]
O23_HEM = [(477, 550), (495, 550), (495, 584), (455, 584), (454, 577), (461, 566), (469, 557)]
O23_BEHIND_HEM = [(793, 546), (803, 546), (803, 585), (752, 585), (752, 581), (775, 580), (784, 576), (789, 568), (791, 558)]
O23_UNDER_R = [(802, 522), (806, 527), (811, 532), (816, 537), (823, 542), (833, 547), (846, 552), (860, 555), (880, 557),
               (900, 560), (900, 589), (802, 589)]
# The stand's left legs: the ruled floor between the first and second, under the maid's skirt; and between the
# second and the old woman's skirt.
O23_LEGS_L = [[(596, 564), (660, 564.5), (656, 567.5), (647, 570.5), (638, 573), (635, 576.5), (596, 576.5)],
              [(708, 551), (708, 577), (660, 578), (666, 574.5), (672, 572.5), (678, 570), (683.5, 567.5), (688, 564.5),
               (692, 561.5), (696, 558.5), (700, 555), (703, 552)]]
# The first leg's end, and the whole second leg: their lines lie too flat to hold against the floor's flood.
O23_LEG_FEET = [[(632, 547), (649, 547), (645, 551), (633, 555), (622, 559), (614, 561), (600, 560), (598, 557), (606, 555),
                 (616, 553), (625, 550)],
                [(706, 516), (708, 520), (705, 530), (707, 540), (707, 548), (703, 551), (698, 555), (693, 559), (688, 562), (683, 565),
                 (677, 567.5), (671, 570), (665, 572), (655, 574), (647, 575.5), (636, 574), (636, 572), (648, 568),
                 (658, 565), (663, 562), (669, 559), (675, 555), (679, 552), (684, 549), (689, 544), (695, 539), (699, 534),
                 (701, 528)]]

# Odyssey 16: Athena touches Odysseus with her wand; a man sits at the left.
# The seated man: his cloaked body runs off the plate's edge, so the flood empties it; his knee; his boots. The cloak
# is solid out to the plate's edge down to its lower hem (y 533 at the edge, where the floor starts).
O16_SEATED = [(0, 292), (6, 284), (17, 278), (44, 277), (65, 277), (85, 278), (89, 289), (92, 302), (95, 318), (100, 327),
           (105, 336), (108, 345), (109, 354), (105, 362), (99, 369), (95, 376), (92, 381), (96, 389), (103, 393),
           (108, 396.5), (113, 396), (130, 396), (134, 410), (135, 440), (135, 455), (134, 466), (132.5, 471), (129, 478), (124, 494), (118, 505), (111, 516),
           (102, 527), (99, 529.5), (96, 531.5), (92.5, 534), (90, 535.3), (86, 536.3), (81, 537.2), (75, 538.2), (69, 539),
           (66.5, 549), (63, 552.5), (62, 555), (58, 556), (54, 557), (50, 558.5),
           (46, 559), (43, 558), (40.5, 555), (38, 552), (36.5, 550), (33, 547), (29, 544), (26, 541), (22.5, 538.5), (19.5, 535.5),
           (17, 532.5), (15.5, 530.5), (8, 532), (0, 533.5)]
O16_KNEE = [(131, 396), (146, 396), (150, 399), (176, 402), (185, 411), (189, 420), (187, 432), (181, 440), (174, 439), (160, 439),
            (149, 443), (131, 447), (131, 420)]
O16_BOOTS = [(150, 513), (165, 514), (182, 513), (185, 520), (187, 535), (188, 550), (192, 559), (200, 565), (205, 578),
             (203, 588), (170, 588), (168, 580), (168, 570), (167, 560), (164, 550), (161, 542), (158, 535), (155, 527),
             (152, 518)]
# The cloud Athena stands on: the long lower cloud and the upper one at the right, out to their outline; between
# her foot and her hem it runs up under them, so she stands on it. Its lower side follows the two clouds' own
# outlines: the long cloud's lobe, then the upper cloud's.
O16_CLOUD = [(549, 575), (553, 569), (563, 565), (580, 562), (598, 559), (605, 553), (700, 553), (700, 543), (720, 542),
             (760, 541), (784, 540), (810, 540), (830, 541), (851, 543), (865, 546), (875, 550), (878, 556), (877, 561),
             (874, 565), (869, 568), (840, 568.5), (800, 568), (775, 569), (760, 570), (746, 570.5), (730, 571), (715, 569.5),
             (700, 569), (697, 572), (692, 576), (684, 577.5), (676, 580.5), (660, 581), (650, 584.5), (641, 585),
             (623, 587), (575, 587), (563, 586), (556, 584), (552, 582)]
# Odysseus' front foot: its sole runs nearly to the plate's bottom edge, so the flood empties it.
O16_FOOT = [(346.5, 586), (355, 584.5), (366, 582.5), (372, 585), (380, 589.5), (390, 595.5), (400, 597.5), (410, 599.5),
            (414.5, 602), (413, 605), (405, 606.5), (392, 607.5), (370, 608), (355, 608.5), (346.5, 608.5)]
# Athena's wand: two lines with the field between; a thin solid (wide enough to survive the cut's erosion).
O16_WAND = [(387, 0), (392, -1), (508, 51), (508, 62), (396, 10), (387, 7)]
O16_WAND_INK = [(389, 1), (392, 0), (502, 49), (502, 59), (396, 8), (389, 4)]
# The seated man's calf, below his knee, down to his boot (the ruled wall behind it is not a boot).
O16_CALF = [(134, 446), (150, 443), (163, 439), (174, 438), (180, 445), (181, 460), (182, 480), (182, 500), (182, 512),
            (170, 515), (160, 517.5), (153, 518), (152, 505), (151, 490), (151, 471), (136, 471), (134, 460)]
# The ruled wall seen under the hem of his cloak, behind his calf.
O16_UNDER_HEM = [(131, 470), (149, 469), (150, 490), (151, 510), (152, 521), (113, 521), (118, 506), (123, 491),
                 (128, 478)]
# The ruled wall between his boot and Odysseus' leg.
O16_SHIN_GAP = [(187, 514), (199, 515), (199, 548), (203, 556), (204, 566), (201, 568), (196, 561), (191, 553),
                (189, 543), (188, 530)]
# The ruled wall behind the seated man.
O16_WALL = [(99, 300), (210, 300), (206, 320), (202, 340), (199, 360), (196, 380), (194, 393), (160, 393), (158, 394.5), (113, 394.5), (107, 389),
            (101, 377), (107, 366), (114, 352), (112, 340), (107, 330), (100, 316)]
# The ruled floor: under the seated man; between Odysseus' legs and under his cloak's points; Odysseus to Athena;
# under and right of Athena's cloud, up to its outline; the scrap between his boot and Odysseus' back leg.
O16_FLOOR = [[(0, 536), (11, 533), (17, 540), (28, 549), (42, 559), (65, 559), (70, 550), (71, 541), (97, 534), (104, 529),
              (110, 523), (115, 518), (119, 513), (122, 508), (125, 502), (128, 496), (129, 514), (148, 516), (151, 525),
              (155, 535), (158, 542), (162, 550), (165, 560), (166, 570), (166, 580), (166, 586),
              (167, 591), (195, 592), (199, 597), (199, 601), (0, 601)],
             [(231, 578), (231, 566), (233, 554), (235, 546), (238, 538), (242, 528), (248, 514), (251, 506), (252, 494),
              (252, 486), (257, 479), (263, 474), (264, 500), (266, 504), (268, 508), (270, 512), (274, 517), (277, 521),
              (280, 526), (282, 531), (284, 538), (287, 543), (292, 543), (294, 536), (295, 526), (297, 520), (301, 514),
              (305, 508), (307, 502), (310, 498), (312, 494), (314, 490), (316, 486), (317, 482), (318, 490), (317, 500),
              (316, 510), (316, 518), (317, 524), (320, 530), (323, 536), (326, 542), (329, 548), (332, 555), (334, 562),
              (336, 568), (338, 574), (339.5, 580), (341, 590), (341, 603.5), (266, 603.5), (265, 601),
              (264, 598), (255, 594), (245, 589), (236, 583)],
             [(353, 428), (610, 428), (610, 543), (603, 545), (596, 551), (594, 557), (589, 560), (582, 564), (568, 566),
              (556, 568), (547, 571), (546.5, 575), (547, 579), (549, 583), (553, 586.5), (560, 588.7), (570, 588.7), (600, 588.7), (600, 603.5),
              (420, 603.5), (419.5, 600), (416, 598), (408, 596.5), (400, 594.3), (391, 593), (382, 588), (374, 583),
              (370, 578), (369, 574), (366, 563), (364, 547), (362, 531), (360, 519), (358, 500), (357, 480),
              (358, 472), (359.5, 462), (359, 454), (354, 445), (352, 436)],
             [(600, 588.7), (630, 588.7), (640, 587.5), (650, 587), (660, 583.5), (676, 582.5), (684, 580.5),
              (690, 578.5), (697, 579), (701, 574), (705, 573), (720, 574), (740, 573.5), (760, 572.5), (780, 571.5),
              (820, 570.5), (860, 570.5), (876, 570), (880, 566), (882, 558), (899, 556), (899, 613), (600, 613)],
             [(190, 540), (200, 538), (203, 552), (205, 556), (205, 563), (200, 563), (194, 558), (191, 552)]]
# The ruling's ends along the front of Odysseus' shin, whose contour is as faint as they are.
O16_SHIN = [(346, 428), (348, 445), (353, 454), (353.5, 462), (352, 472), (351, 479), (352, 499), (354, 519), (356, 531),
            (358, 547), (360, 563), (362, 572), (371, 574), (368, 563), (366, 547), (364, 531), (362, 519), (360, 500),
            (359, 480), (360, 472), (361.5, 462), (361, 454), (356, 445), (354, 428)]
# The looped end of the fold at Athena's hip, out to its outline.
O16_LOOP = [(689, 339), (697, 339.5), (701, 341), (702.5, 344), (702.5, 348), (701, 352), (698, 353.5), (694.5, 353),
            (691.5, 351), (689, 350.5)]
# The ruling's ends along the left of Athena's robe.
O16_ROBE_L = [(600, 455), (616, 455), (616, 541), (600, 541)]

# Odysseus slays the suitors (Odyssey 22).
# Inside the bow, above the arrow: right of the string and of Odysseus' face, left of the bow's inner line.
O22_BOW_TOP = [(190, 13), (194, 20), (205, 30), (214, 40), (221, 50), (228, 60), (233, 70), (238, 80), (242, 90),
           (245, 100), (248, 110), (250, 120), (252, 135), (252, 147), (118, 147), (115, 136), (111, 132),
           (109, 128), (109, 118), (113, 114), (116, 110), (114, 106), (114, 98), (120, 90)]
# Below the bow arm: right of the lower string, left of the bow's lower limb.
O22_BOW_LOW = [(138, 185), (170, 183), (200, 181), (210, 179), (220, 175), (230, 171), (240, 169), (249, 169),
           (251, 190), (248, 200), (245, 210), (241, 220), (236, 230), (231, 240), (225, 250), (218, 260),
           (210, 270), (200, 280), (188, 290), (183, 292), (178, 285), (174, 276), (168, 266), (161, 256),
           (155, 246), (148, 236), (141, 228), (138, 215)]
# Between the lower string and Odysseus' kilt, down to the kilt's hem (162 to 262).
O22_BOW_SIDE = [(141, 231), (144, 235), (151, 245), (157, 255), (158.5, 259), (158, 260.5), (146, 260.5), (142.5, 259),
            (142, 255), (143, 245), (139, 236)]
# The top of his front thigh, below the hem and left of its faint front contour (which runs beside the string).
O22_WEDGE = [(138, 265), (146, 263.5), (155, 263.5), (158, 266), (162, 270), (167, 275.5), (172, 282), (177, 288.5),
         (179, 293), (180, 298), (136, 298), (136, 285), (137, 275)]
# The bow is a pair of loose lines: open the hairline between them where it meets the hand.
O22_BOW_SEAM = [[(246, 92), (249, 100), (250, 105), (252, 115), (254, 125), (255, 135), (256, 141), (257, 141),
             (256.5, 135), (256, 125), (254, 115), (252, 105), (250.5, 100), (248, 92)],
            [(255, 172), (254, 180), (252.5, 190), (249.5, 200), (248, 205), (249, 205), (251, 200), (254, 190),
             (255.5, 180), (256.5, 172)]]
# The drawing arm: forearm (elbow up to the hand at the cheek) and upper arm (elbow to shoulder).
O22_FOREARM = [(3, 160), (10, 149), (15, 143.5), (20, 139.5), (25, 137), (30, 134.5), (35, 132.5), (40, 130.5),
           (45, 128), (50, 126.5), (55, 125), (60, 124.5), (70, 125.5), (80, 127), (80, 141), (60, 140), (58, 137),
           (55, 137.5), (50, 140), (45, 144), (40, 150.5), (35, 155), (30, 159), (25, 160.5), (20, 163), (14, 165),
           (8, 164)]
O22_UPPER_ARM = [(4, 164), (10, 168.5), (15, 171.5), (20, 173), (25, 174.5), (30, 175.5), (35, 176.5), (40, 177.5),
             (45, 177.5), (50, 177), (58, 175), (63, 173), (63, 157), (55, 155), (50, 156.5), (45, 157.5), (40, 154),
             (35, 155), (30, 159), (25, 160.5), (20, 163)]
# Between forearm and upper arm, in the crook of the drawn arm.
O22_CROOK = [(43, 150.5), (50, 143.5), (55, 140.5), (58, 140), (58, 150.5), (50, 153), (45, 153.5)]
# Between Odysseus' legs, above the crouching suitor: on the contours, for the flood.
O22_LEGS = [(89, 314), (100, 318), (113, 319), (118, 310), (125, 304), (131, 304), (136, 310), (145, 315), (153, 320),
        (161, 325), (167, 330), (178, 340), (189, 350), (193, 360), (197, 370), (200, 375), (205, 381), (195, 385),
        (190, 380), (180, 375), (176, 369), (150, 369), (139, 374), (128, 378), (118, 384), (113, 390), (108, 395),
        (101, 400), (97, 406), (92, 410), (72, 410), (71, 400), (70, 370), (61, 351), (70, 340), (80, 327)]
# The same, a little inside: the ghostly lines and the wall's ruling there go.
O22_LEGS_FAINT = [(90, 320), (112, 322), (120, 313), (131, 310), (160, 330), (188, 356), (194, 374), (178, 366),
              (150, 366), (138, 371), (126, 376), (117, 381), (112, 386), (105, 392), (99, 397), (94, 404),
              (75, 406), (74, 368), (65, 350)]
# Behind Odysseus at the left: the faint figure (its head at 38-68, 249-295) and the ruled wall go, right up to
# his back and leg. The low platform at the foot of the plate stays: its scrolled end (GHOST_FOOT), the back line
# running from it to the plate's edge (y 432-436), and its plain face down to the floor (STEP).
O22_GHOST_FOOT = [(18, 436), (23, 430), (30, 423), (38, 416), (45, 410), (49, 406), (54, 418), (57, 430), (52, 436),
              (40, 437), (25, 437)]
O22_GHOST_BG = [(0, 236), (60, 236), (61, 238), (62, 240), (63, 242), (64.5, 244), (65.5, 246), (66.5, 248), (67, 250),
            (66.5, 254), (65.5, 256), (65, 258), (64.5, 260), (65, 262), (65.5, 265), (65, 268), (63.5, 270),
            (62, 272), (61, 274), (59, 276), (58, 278), (56.5, 280), (54.5, 282), (53, 284), (51.5, 286), (50, 288),
            (50, 292), (48.5, 294), (47.5, 296), (46.5, 298), (45.5, 300), (41.5, 310), (38.5, 320), (36.5, 330),
            (33.5, 340), (34.5, 350), (36.5, 360), (37.5, 370), (38.5, 380), (41.5, 390), (44.5, 400), (43, 405),
            (39, 410), (29.5, 419.5), (25, 424), (20.5, 428), (18.5, 430), (14, 432), (7, 430.5), (0, 430.5)]
O22_STEP = [(0, 433.5), (6, 433.5), (12, 436), (16, 439), (30, 439.5), (40, 439.5), (43, 440.5), (42, 444), (41, 447),
        (40, 450), (39.5, 455), (40, 459.5), (0, 459.5)]
# Below the first shield-bearer's thigh: the strip under his hanging tunic, down to the table's top. (The ruled
# shape left of it, 394-426 x 340-394, is a shaded far leg: solid, with its hatching.)
O22_UNDER_B = [(472, 333), (479, 344), (483, 353), (473, 353), (470, 355), (469, 354), (456, 354), (455, 355), (449, 354),
           (448, 355), (432, 355), (431, 356), (427, 356), (426, 353), (427, 337), (432, 338), (452, 352), (457, 353),
           (462, 348), (465, 342), (471, 336)]
# The ruled floor seen between the fallen men, the feet and the cushion.
# Its top runs under the sandal's sole and the fallen man's hand; its right side follows his fingertips, then the
# ruled patch between them and the next hand (503-519 x 415-431, kept) down to the line under both.
O22_FL_A = [(434, 445.5), (437, 444), (440, 443.3), (443, 442.5), (446, 441.5), (450, 440.9), (462, 440.9), (468, 440.5), (485, 440.5),
        (492.5, 440.5), (492.5, 438), (492, 436), (491.5, 434), (491, 432), (490.5, 430), (489.5, 428), (490.5, 426),
        (490.5, 424), (491, 425), (500, 425), (501, 427), (501.5, 429.5), (504, 432.5), (511, 433), (514.5, 433.5), (515.5, 435.5),
               (515, 438), (511, 440), (504, 439), (500, 440), (494, 440),
        (494, 441), (489, 442), (489, 451.5), (434, 451.5)]
O22_FLOOR_MID = [(491, 462.5), (520, 462.5), (545, 461), (550, 460.5), (555, 457), (560, 455), (565, 447.5), (570, 446.5),
             (580, 442.5), (590, 442.5), (600, 441.5), (606, 445.5), (612, 447.5), (620, 448.5), (630, 453),
             (640, 461.5), (645, 462.5), (655, 463.5), (650, 466.5), (642, 467), (637, 468), (635, 472), (635, 482),
             (491, 482)]
# The suitor lying under the centre: his faint outline will not hold a flood once the floor is open.
O22_MAN4 = [(521, 380), (537, 377), (545, 379), (563, 374), (581, 372), (594, 371), (603, 372), (608, 376), (612, 390),
        (612, 410), (609, 425), (604, 436), (590, 441), (570, 446), (560, 450), (550, 459), (520, 461), (497, 460),
        (491, 455), (491, 444), (495, 435), (505, 432), (521, 430), (521, 410), (521, 395)]
# The ruled sliver between the centre suitor's leg and the lying man's head.
O22_BY_ARROW = [(518, 355), (520, 355), (526, 367), (526, 375), (522, 376), (519, 379), (513, 378), (509, 381), (509, 383),
            (512, 385), (515, 385), (513, 390), (517, 393), (517, 396), (519, 398), (521, 396), (520, 394), (521, 392),
            (521, 398), (517, 402), (518, 407), (512, 396), (506, 380), (506, 375), (511, 360)]
# The overturned table: open between its post, its rail and the first shield-bearer's shin, and above the rail.
O22_TABLE_IN = [(350, 328), (359, 328), (365, 331), (370, 339), (371, 346), (359, 363), (344, 393), (342, 395), (340, 394),
            (344, 389), (344, 385), (341, 381), (339, 381), (335, 378), (330, 379), (327, 381), (332, 362), (333, 353),
            (331, 351), (330, 350), (327, 353), (328, 356), (326, 359), (322, 379), (320, 383), (315, 387), (314, 392),
            (313, 392), (314, 379), (322, 338), (323, 337), (325, 339), (329, 340), (331, 345), (333, 344), (337, 346),
            (341, 345), (346, 340), (346, 336), (344, 334), (344, 332)]
O22_ABOVE_RAIL = [(330, 286), (382, 286), (384, 291), (384, 296), (383, 297), (384, 304), (391, 308), (400, 308),
              (400, 309), (390, 317), (384, 320), (378, 328), (370, 320), (357, 315), (347, 316), (339, 320),
              (333, 316), (330, 313)]
# The fleeing suitor's arm, raised across his face: its outline is too faint to hold a flood.
O22_ARM_F = [(397, 170), (404, 165), (410, 162), (422, 160), (432, 159.5), (440, 160), (446, 163), (446, 178), (441, 200),
         (431, 200), (422, 196), (410, 192), (400, 187), (394, 181), (392, 176), (393, 172)]
# Between the raised bar and the cloak of the suitor at the right.
O22_CUP_GAP = [(807, 163), (811, 163), (819, 168), (820, 176), (818, 180), (818, 187), (804, 180), (802, 180), (799, 178),
           (781, 173), (781, 172), (783, 170), (790, 169)]
# Between the legs of the suitor with the sword, from his kilt down to the floor, up to the front of his rear foot.
O22_E_GAP = [(723.5, 383), (727, 376.5), (731, 372.5), (740, 368.5), (750, 368.5), (760, 375.5), (770, 371.5),
         (780, 384.5), (790, 380.5), (800, 386.5), (806, 387.5), (811, 392), (830, 407), (842, 418.5), (844.5, 421),
         (847.5, 425), (849.5, 430), (851, 432.5), (856.5, 433.5), (859, 435.5), (862, 439), (863.5, 441),
         (864.5, 443), (864.5, 449), (863.5, 451.5), (862.5, 453.5), (862, 457), (861, 461), (859.5, 462.5),
         (855, 463.5), (852, 465.5), (850, 467.5), (848, 470), (846.5, 472.5), (846.5, 477), (846, 482),
         (694, 482), (694, 460), (696, 448), (703.5, 440), (710.5, 430), (726, 420), (721.5, 410), (723.5, 400)]
# Behind his back heel, out to the plate's edge, down to the floor lines.
O22_RIGHT_EDGE = [(870, 395), (900, 395), (900, 469.5), (876, 469.5), (877.5, 467.5), (879, 465.5), (881, 463.5),
              (884, 461.5), (888, 459.5), (891, 457.5), (894, 455.5), (896.5, 453), (897, 449.5), (895.5, 447),
              (894.5, 445), (892.5, 443), (890.5, 441), (889, 439), (886, 437), (883, 435), (881.5, 433), (880, 431),
              (878.5, 429), (877.5, 427), (876.5, 425), (875, 423), (874.5, 419), (871.5, 415), (870, 412)]
# His rear foot below the ankle band, heel to toes: its outline is too broken to hold a flood.
O22_HEEL = [(860, 432), (876.5, 431), (877.5, 432.5), (879.5, 435), (884.5, 438.5), (887.5, 442), (890.5, 445),
        (892, 448), (892, 450.5), (890, 453), (886.5, 455.5), (879.5, 459), (875.5, 462.5), (873, 465.5),
        (870, 468.5), (868, 471), (866.5, 474), (851, 474.5), (850, 473), (851.5, 471), (854, 468.5), (857.5, 466.5),
        (860, 465), (864.5, 462.5), (866, 459), (866.5, 455), (867.5, 451), (867.5, 443), (866.5, 441), (865, 438.5),
        (862, 435)]
# Between the centre suitor's thighs, under his kilt: the background round the drapery that hangs there
# (545-597 x 316-372, kept), down to the lying man's back and the arrow's upper side.
O22_UNDER_KILT = [(544.5, 336.5), (544, 344), (544, 353), (545, 355.5), (546.5, 357.5), (547.5, 359.5), (548.5, 361.5),
              (549.5, 363.5), (550.5, 365.5), (551.5, 367.5), (553, 369.5), (556, 373), (560, 372.5), (564, 370),
              (567.5, 368), (570.5, 366), (573, 364), (575, 362.5), (578, 362.5), (582, 362), (584, 359.5),
              (585, 357.5), (586.5, 355), (588, 352.5), (590, 350), (592.5, 347.5), (594.5, 345), (596, 343),
              (597.5, 340), (597.5, 334), (600, 332.5), (604, 334.5), (607, 336.5), (608.5, 338), (609.5, 340),
              (610.5, 342), (611.5, 344.5), (614, 347.5), (616.5, 350), (618, 353), (620, 354.5), (624.5, 354.5),
              (628, 355.5), (628, 358), (626.5, 360), (625, 362), (624, 364), (623, 366), (622, 368), (621, 369.5),
              (618.5, 372.5), (612, 372.5), (607.5, 372.5), (603.5, 371.5), (600, 370), (596, 369.5), (591, 370.5),
              (588.5, 371.5), (586.5, 373), (584.5, 374.5), (582.5, 376), (580, 377), (577.5, 378.5), (575, 380.5),
              (573.5, 382.5), (570, 386.5), (568.5, 388.5), (565.5, 389), (561, 385), (556, 380), (551, 375),
              (546, 370), (541, 365), (539.5, 361), (538.5, 358), (536, 355.5), (533.5, 353), (531, 350.5),
              (529.5, 348), (531, 344.5), (534.5, 342.5), (538, 340.5), (541, 338.5)]
# Below the arrow's feathers, between the arrow and the faint line left of it, down to the lying man's back.
O22_BY_FLETCH = [(531, 367.5), (536, 367.5), (543.5, 374.5), (531, 374.5)]
# The arrow from the centre suitor's thigh to the lying man's head, and its upper feathers: solid ('thin').
O22_ARROW = [(524, 351), (569, 394), (565.5, 394.5), (522, 353)]
O22_VANE = [(527, 348.5), (537.5, 358.5), (536.5, 362), (526, 351)]
# Between the centre suitor's front thigh and a faint line under the first shield-bearer's tunic: blank paper.
O22_THIGH_GAP = [(490, 310.5), (500, 309.5), (507, 309), (514.5, 309.5), (513, 312), (511, 315.5), (509, 318.5),
             (507.5, 321.5), (506, 324), (504.5, 327), (503, 329.5), (500, 331.5), (497.5, 333.5), (495.5, 335),
             (494.5, 333), (493.5, 330), (492.5, 326.5), (491, 322), (490, 318), (489.5, 313)]
# The ruled wall between the centre suitor's calf (left), a shaded far leg (656-678, kept with its hatching) and
# the sword-bearer's front leg (right); and the three loose lines from the centre suitor's sandal (kept as lines).
O22_CALF_GAP = [(651, 377), (651.5, 380), (653, 384), (654, 388), (654.5, 392), (654.5, 396), (653, 398.5),
            (650.5, 400), (648, 402.5), (645, 406), (642.5, 410), (641, 413.5), (639, 417), (636, 420.5), (635, 419),
            (635.5, 416), (637.5, 412), (639.5, 408), (641.5, 404), (643, 400), (644.5, 396), (646, 392), (647.5, 388),
            (648.5, 384), (650, 380)]
O22_CALF_S3 = [(653, 403), (655.5, 403), (656, 405.5), (652.5, 408.5), (651, 410.5), (650, 412), (646, 412),
           (646.5, 410), (647.5, 408), (649.5, 406), (651, 404.5)]
O22_CALF_S2 = [(644.5, 415.5), (649.5, 417), (647.5, 419), (645.5, 421), (643.5, 423), (642, 424.5), (640.5, 426.5),
           (638, 427.5), (636.5, 426.5), (637.5, 424.5), (639, 422.5), (640.5, 420.5), (642, 418.5), (643.5, 416.5)]
O22_CALF_S1 = [(655, 419), (654, 421.5), (652, 423.5), (650.5, 425.5), (649, 427.5), (647.5, 429.5), (646, 431.5),
           (644.5, 432.5), (640, 432.5), (641, 431), (642, 429.5), (643.5, 428), (645, 426.5), (646, 425),
           (647, 423.5), (648.5, 422), (650, 420.5), (652, 419), (653.5, 418)]
O22_ANKLE_GAP = [(651.5, 428.5), (655, 428.5), (655, 433), (655.5, 436), (658, 438.5), (663, 440), (664, 443),
             (666.5, 445.5), (669.5, 448), (671, 450.5), (669.5, 453), (667.5, 456), (664.5, 458.5), (660.5, 461),
             (656.5, 462.5), (656.5, 459.5), (654.5, 456), (652.5, 453), (650.5, 450.5), (647.5, 447.5), (644, 445),
             (643, 442), (644.5, 439), (646, 436.5), (647.5, 434), (649, 431)]
O22_SHIN_GAP = [(680, 383), (686, 381.5), (692, 381.5), (696, 382.5), (695.5, 386), (693.5, 390), (692, 393),
            (691, 396), (689.5, 400), (688, 404), (687, 408), (686, 412), (685, 416), (684, 420), (683, 424),
            (682.5, 428), (681, 430), (678.5, 430), (678, 426), (676.5, 420), (675.5, 414), (676, 408), (677, 402),
            (677.5, 398), (678, 394), (678.5, 388), (679, 384)]
# Between the curly-haired suitor's head and back, the great shield's rim and the sword across it.
O22_RIM_GAP = [(556.5, 157), (559, 158.5), (561, 161), (563, 163.5), (565, 166.5), (567, 168.5), (568.5, 170.5),
           (568, 172.5), (566.5, 175), (565, 177), (564.5, 177.5), (563.5, 175.5), (562.5, 173), (561.5, 170.5),
           (560.5, 168), (559.5, 165), (558, 162), (557, 159.5)]
O22_RIM_SLIVER = [(559.5, 177), (561.5, 177.5), (562.5, 180), (561.5, 183), (560.5, 185), (559.5, 187), (558.5, 189),
              (557.5, 191), (556.5, 193), (556, 194.5), (554.5, 193.5), (553, 192), (552.5, 190.5), (554.5, 189),
              (555.5, 187), (555.5, 185.5), (557, 183.5), (559, 182), (559, 179.5)]

# Odysseus and Eumaeus (Odyssey 14).
# The stone Odysseus sits on: an object, solid. Its right face is ruled in upright lines, which go; the body's
# edge is its right side. It has no lower outline: its left contour flares out at the foot, and its base runs
# from there down to the ground line, which it meets at the right face.
O14_SEAT = [(91, 388), (112, 380.5), (165, 380.5), (200, 392), (215, 398), (225, 410), (240, 428), (262, 432),
            (262, 551), (260, 554.5), (256, 556.5), (243, 556.5), (200, 555), (150, 553), (100, 551), (60, 549.5), (40, 548.5), (45, 545.5),
            (52, 542), (57, 538), (68, 532), (72, 515), (78, 500), (81, 480), (84, 450), (86, 430), (87, 400)]
O14_SEAT_RULING = [(236, 434, 264, 553)]
# The ruled ground: all of it goes but its lowest stroke, the one ground line, which runs from the stone's foot
# under both men's feet. Under Odysseus' feet the lines are the soles' own and stay; the first box stops short
# of his back heel's outline (x 368), so the heel stays solid.
O14_GROUND = [(264, 541, 367, 557), (446, 540, 461, 552), (461, 547, 478, 552), (478, 544, 560, 552),
              (560, 542, 600, 551), (600, 542, 648, 551), (600, 554, 648, 560),
              (590, 554, 602, 560)]   # and a dot below it
# The ruled sea: left of the swineherd's staff, and right of his front leg.
O14_SEA = [[(380, 398), (497, 398), (484, 450), (476, 480), (380, 480)],
           [(708, 404), (885, 404), (885, 505), (710, 505), (712, 496), (714, 484), (716, 472), (719, 460), (721, 451),
            (720.5, 442), (716.5, 430), (713, 424), (711, 418)]]
# Between the swineherd's legs, up to the hem of his cloak (ruled sea in its upper half).
O14_LEGS = [(642, 362), (653, 372), (659.5, 378), (662, 388), (663, 400), (666.5, 406), (669.5, 412), (673, 418),
            (675.5, 424), (676, 436), (676.5, 448), (678, 460), (679.5, 472), (681.5, 484), (682, 496), (682, 510),
            (678.5, 520), (672, 525), (664, 531), (658, 536), (603, 536), (601.5, 530), (600.5, 520), (602, 510),
            (606.5, 500), (610.5, 490), (614, 478), (621, 466), (624.5, 454), (624.5, 442), (622.5, 430), (620.5, 418),
            (623.5, 406), (627.5, 394), (633.5, 382), (640, 368)]
# Between his staff and the edge of his cloak, from the hand down (ruled sea across its middle).
O14_WEDGE = [(563.5, 246), (571.5, 246), (569, 262), (566, 276), (564, 288), (562.5, 300), (557, 320), (553, 340),
             (551, 360), (548.5, 380), (547.5, 400), (543.5, 420), (535.5, 440), (529, 460), (523.5, 480),
             (517.5, 500), (507.5, 520), (496, 534), (482, 536), (484, 520), (490.5, 500), (493.5, 480), (498, 460),
             (504.5, 440), (509.5, 420), (515, 400), (521.5, 380), (528, 360), (534, 340), (540.5, 320), (549.5, 300),
             (551.5, 288), (555, 276), (558, 262)]
# The cloak's hanging edge, a narrow fold between the wedge and the cloak, open at its foot.
O14_FOLD = [(545, 421), (550, 430), (551, 450), (551, 470), (545, 480), (545, 500), (536, 510), (514, 512), (518, 500),
            (525, 480), (530, 460), (536, 440), (540, 430)]
# The cloak's lower corner, down to the ground line: its hem lies on the ruled ground.
O14_CORNER = [(509, 522), (517, 511), (536, 510), (545, 500), (560, 500), (564, 520), (566, 538), (560, 541),
              (556, 546), (552, 550), (500, 550), (494, 546), (491, 539), (500, 532), (505, 527)]
# The field the ground line shuts in: between the staff and the hem; under the swineherd's back heel.
O14_ABOVE_GROUND = [[(478.5, 537), (487.5, 537), (488, 545), (491, 549.5), (477, 549.5), (477.5, 543)],
                    [(561, 540.5), (606, 539.5), (644, 539), (646, 546), (645, 550.5), (553, 550.5),
                     (556.5, 546)]]
# The sole of his back foot: with the ruling under it gone, the flood finds a way into the leg.
O14_SOLE = [(558, 539), (570, 537.5), (590, 537), (602, 536)]
# ... and the back of that leg, which the opening between his legs grazes.
O14_CALF = [(602, 536), (602.5, 534), (600.5, 522), (602.5, 508), (608.5, 490), (615, 472), (621.5, 458), (622.5, 445),
            (621, 430), (617, 414), (622, 400)]
# The foot of Odysseus' staff, below his leg: solid down to its tip.
O14_STAFF_TIP = [(336, 515), (344, 519), (349, 545), (345, 545)]
# Between the staff's foot and the back of his leg: the corner the flood missed.
O14_BY_STAFF = [(347.5, 520.5), (349, 521.5), (351, 523), (353, 524.5), (355, 526), (357.5, 527.5), (359.5, 529.5),
                (361.5, 531), (364, 533), (365.5, 535), (366.5, 537), (366.5, 541.5), (351.5, 541.5), (351, 539),
                (350.5, 535), (349.5, 531), (348.5, 527), (348, 523.5)]
# A fold in his cloak, shut in by fold lines that the flood got through.
O14_PLEAT = [(542, 486), (558, 482), (561, 506), (545, 507)]
# His staff: a thick knotted stick, ruled across like the sea behind it. Solid out to its outline (it is too
# narrow to survive the cut otherwise), its ruling off inside the outline.
O14_STICK = [(540, 280), (534, 300), (527, 320), (522, 340), (515, 360), (507, 380), (500, 400), (494, 420), (489, 440),
             (485, 460), (479, 480), (472, 500), (467, 520), (462, 540), (464, 547), (469, 549.5), (473, 548),
             (476, 543), (477, 540), (482, 520), (489, 500), (492, 480),
             (496, 460), (503, 440), (508, 420), (513, 400), (520, 380), (526, 360), (532, 340), (539, 320), (548, 300),
             (552, 280), (553, 272), (557, 258), (561.5, 244), (551, 243), (547, 258), (543, 272)]
O14_STICK_IN = [(541, 285), (549, 285), (545.5, 300), (536.5, 320), (530, 340), (524, 360), (517.5, 380), (511, 400),
                (505.5, 420), (500, 440), (494, 460), (489.5, 480), (486.5, 500), (480, 520), (475, 538), (464.5, 538),
                (469.5, 520), (474.5, 500), (481.5, 480), (487.5, 460), (491, 440), (497, 420), (502.5, 400), (509.5, 380),
                (518, 360), (524.5, 340), (530, 320), (536.5, 300)]

PLATES = {
    'odyssey-book-17': {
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
    # The plate file is the whole engraving again (1455 wide): the first one stopped at x 814 and sliced Penelope
    # at her bow. Left of x 587 it is the old file pixel for pixel, so the outlines above still fit. The cut keeps
    # the three women; the door and the suitors' feast beyond it (x 1060 on) are not cut yet.
    'odyssey-book-21': {
        'src': 'app/public/art/flaxman/odyssey-book-21.png',
        'crop': (0, 0, 880, 900),
        'faint': [O21_FLOOR_L, O21_FLOOR_M],
        'unrule': [O21_BACK_RULE, O21_GAP_RULE],
        'erase': [O21_GROUND, (262, 858, 269, 866)],   # and the end of a floor line at her hem
        'open': [O21_UNDER_FOOT],
        'close': [[(482, 808), (524, 808), (599, 808)]],   # that top stroke shuts her robe for the flood
        'fill': [O21_BACK, O21_BACK_LOW, O21_TRAIN, O21_NECK, O21_FACE, O21_CASKET_FOOT],
    },
    'iliad-book-18': {
        'src': 'app/public/art/flaxman/iliad-book-18.png',
        'open': [I18_SEA_LEFT, I18_SEA_FACE, I18_SEA_BELLY, I18_SEA_LOW, I18_SEA_BOTTOM],
        'unrule': [I18_HAIR_RULE, I18_LEGS_RULING],
        'erase': I18_LEGS_IN,
        'close': [[(188, 584), (258, 584)]],   # the legs run off the plate's foot
        'fill': [I18_LEGS],
    },
    'odyssey-book-04': {
        'src': 'app/public/art/flaxman/odyssey-book-04.png',
        'open': [O04_FLOOR_W, O04_FLOOR_E, O04_UNDER_L, O04_UNDER_L_LOW, O04_UNDER_R, O04_UNDER_R_LOW, O04_LEGS, O04_FRINGE_GAP],
        'fill': [O04_DRAPE_END],
    },
    'odyssey-book-19': {
        'src': 'app/public/art/flaxman/odyssey-book-19.png',
        'faint': [O19_WALL, O19_FLOOR_L, O19_UNDER_SEAT, O19_FLOOR_M, O19_UNDER_SHIN],
        'holes': [((450, 410), O19_UNDER_SEAT), ((575, 425), O19_UNDER_SHIN)],
        'open': [O19_CHAIR_1, O19_CHAIR_2, O19_BY_STOOL, O19_LAMP_L, O19_LAMP_R, O19_ARMS, O19_BY_FOOT, O19_ABOVE_RIM],
        'unrule': [O19_LAMP_STEM, O19_LEG_TIP],
        'fill': [O19_FAR_SHIN, O19_BASIN, O19_FRONT_LEG, O19_BACK_LEG, O19_FOOT],
        'close': [[(509, 482), (866, 482)],   # the plate's lower edge under the basin and Eurycleia, once the floor is lifted
                  [(276, 482), (345, 482)],   # ... and under the chair's back leg, Penelope's hem and her footstool's end
                  [(578, 294), (600, 298), (620, 300), (640, 297), (655, 297), (665, 291)]],   # her forearm's faint upper edge
        'erase': [[(0, 468), (34, 468), (27, 477), (23, 483), (0, 483)],   # the ruled floor left of the chair
                  [(818, 465), (846, 465), (848, 478), (818, 478)],   # the shadow on Eurycleia's sole
                  (865, 440, 900, 483),   # ruled floor beyond her toes
                  O19_FAR_FOOT, O19_BACK_RULE, (838, 130, 900, 200), (838, 375, 900, 428)],   # and scraps of the wall's ruling
        'loose': 0,   # the wisp of smoke from the lamp, which touches nothing
    },
    'odyssey-book-20': {
        'src': 'app/public/art/flaxman/odyssey-book-20.png',
        'faint': [O20_SKY_RIGHT],
        'erase': [(50, 0, 58, 513), (896, 90, 900, 513),   # the frame at both sides
                  O20_SKY_TOP,
                  (135, 112, 143, 121), (194, 56, 214, 62),   # ruling ends at a feather tip and past the wing
                  (292, 426, 297, 430), (724, 493, 731, 497)],   # a ruling stub past the end of the line between the clouds
        'unrule': [O20_WING_RULE, O20_RULE_R, O20_SHADE, O20_BAND, O20_BANK_RULE],
        'open': [O20_SKY_LEFT, O20_WEDGE, O20_BANK_SHADE],
        'fill': [O20_WING_L, O20_WING_R, O20_HARPY, O20_CLOUD_UP, O20_CLOUD_LOW, O20_BANK, O20_FLAP],
    },
    'odyssey-bard': {
        'src': 'app/public/art/flaxman/odyssey-book-08.png',
        # the Phaeacians; the next footstool's corner; a ruling stub by the cloth; the footstool's shading
        'erase': [(309, 0, 900, 607), O08B_NEXT_STOOL, (230, 224, 238, 227)] + O08B_STOOL_SHADE,
        'hatch': [O08B_WALL],
        'holes': [((x, y), O08B_WALL) for x, y in ((280, 200), (280, 420), (40, 110), (270, 480))],
        'close': [O08B_FOOTSTOOL_FOOT, O08B_STOOL_END],
        'unrule': [O08B_LYRE_IN, O08B_CLOTH_EDGE],
        'open': O08B_STRING_GAPS + [O08B_BETWEEN_SKIRTS, O08B_HEEL, O08B_INSTEP],
        'fill': [O08B_YOKE, O08B_ARM, O08B_HAND],
        'crop': (0, 124, 309, 582),
    },
    'iliad-book-05': {
        'src': 'app/public/art/flaxman/iliad-book-05.png',
        'erase': [I05_EDGE, I05_CLOUD_INK, I05_BATTLE] + I05_SPECK + I05_ARCS_LEG,
        'unrule': [I05_UNDER_DRAPE],
        'open': I05_SKY + [I05_WING_TIP],
        'fill': [I05_SHIN, I05_CREST, I05_STRIPS, I05_CLOUDS],
        'loose': 0,
        # the rainbow's far end, drawn in dashes too short to count as marks
        'keep': [[(560, 60), (900, 60), (900, 330), (800, 330), (700, 250), (560, 200)]],
    },
    'odyssey-book-06': {
        'src': 'app/public/art/flaxman/odyssey-book-06.png',
        'erase': [(0, 0, 222, 9), (476, 92, 760, 140), O06_WEDGE, O06_WEDGE2] + O06_FLOOR + O06_STUBS,   # the frame's arc at the top; the ruled sky; the floor
        'fill': [O06_GIRL1, O06_FOREARM, O06_SUN, O06_FOOT_N, O06_HEM_N, O06_HEM_N2, O06_HEM_L] + O06_FEET,
        'open': [O06_W_LEFT, O06_ARM_LOOP, O06_KNEEL_GAP, O06_CLOTH_GAP, O06_W34, O06_FEET_GAP, O06_MID_FLOOR],
    },
    'odyssey-book-07': {
        'src': 'app/public/art/flaxman/odyssey-book-07.png',
        'hatch': [O07_G_OD, O07_RAIL],
        'erase': [O07_WALL_L, O07_PANEL],
        'holes': [((135, 400), O07_G_OD), ((45, 428), O07_OD_LEGS), ((450, 230), O07_REINS), ((465, 380), O07_POLE), ((303, 320), O07_RAIL),
                  ((278, 420), O07_BEHIND_WHEEL),
                  ((522, 425), O07_HIND1), ((585, 420), O07_HIND2), ((640, 380), O07_BELLY)],
        'open': O07_SPOKES + [O07_ABOVE_WHIP, O07_FLOOR, O07_LEG_GAP, O07_JAR_WEDGE, O07_TAIL_GAP, O07_MANTLE_GAP],
        'close': [[(553, 445.5), (620, 445.5)]],   # the hind hooves stand on the ground line
        'fill': [O07_HEADS, O07_EAR, O07_FORELEGS, O07_FAR_BACK],
    },
    'odyssey-book-08': {
        'src': 'app/public/art/flaxman/odyssey-book-08.png',
        'hatch': [O08_WALL, O08_WALL_R, O08_STOOLS],
        'holes': [((x, y), O08_WALL) for x, y in ((280, 200), (280, 420), (40, 110), (270, 480))]
                 + [((370, 200), O08_WALL_R), ((330, 420), O08_WALL_R)] + O08_POCKETS,
        'erase': [O08_STOOL_TOP] + O08_STOOL_SHADE + [
                  # stray dots: on the youth's leg, on Odysseus's lap, under the king's footstool
                  (230, 224, 238, 227), (424, 468, 430, 474), (451, 479, 456, 484), (733, 463, 746, 469),
                  (647, 592, 653, 597),
                  (721, 583, 730, 587)],   # two dots above the ground line under Odysseus's chair
        'close': O08_FOOTSTOOL_FOOT,
        'unrule': [O08_LYRE_IN, O08_CLOTH_EDGE, O08_POCKET_L, O08_POCKET_M, O08_POCKET_R, O08_UNDER_SEAT]
                  + O08_LEG_SIDES + [O08_FAR_FOOT_RULED, O08_BARD_STOOL_TOP],
        'open': O08_STRING_GAPS + [O08_BETWEEN_SKIRTS, O08_HEEL, O08_INSTEP, O08_TOES, O08_BETWEEN_LEGS] + O08_FLOOR
                + O08_UNDER_STOOL + [O08_STOOL_END_GAP],
        'fill': [O08_YOKE, O08_ARM, O08_HAND, O08_SLIM_LEG, O08_UNDER_CLOAK] + O08_FEET,
    },
    'odyssey-book-10': {
        'src': 'app/public/art/flaxman/odyssey-book-10.png',
        'erase': [O10_FLOOR_L, O10_JAW],
        # the table's front is one solid object: its ruling goes, the drawing over it stays
        'unrule': O10_LEG_RULING + [O10_PAW, O10_BAND, O10_FRONT_R, O10_LION, O10_LEG_R, O10_G1, O10_STRIP, O10_SEAT, O10_SEAT_R],
        'fill': [O10_LEG, O10_RIGHT_END, O10_G1, O10_STRIP, O10_SEAT, O10_SEAT_R, O10_CUP, O10_LEG_C, O10_HEM, O10_CLOAK,
                 O10_LOOP],
        'close': [[(229, 446), (420, 446)]],   # the table's foot, where the floor's ruling begins
        'open': [O10_FLOOR_SEAT, O10_FLOOR_SEAT_R, O10_C1, O10_C2, O10_C3],
    },
    'iliad-book-02': {
        'src': 'app/public/art/flaxman/iliad-book-02.png',
        'close': [[(126, 627), (806, 627)]],   # the clouds and the Dream run off the plate's foot
        'erase': [I02_SKY_A, I02_SKY_B, I02_DOTS, I02_STAR, I02_TOE_CAP_RULING] + I02_THRONE + I02_KNOB,
        'keep': [I02_SKY_A, I02_SKY_B],        # the stars and the arcs of heaven, off for the flood, back as line
        'fill': [I02_SPEAR, I02_KNOB_BODY, I02_TOE_CAP, I02_BAR_END, I02_SPEAR_LOW],
        'holes': [((493, 240), I02_UNDER_BAR)],
        'open': [I02_ARM_GAP],
    },
    'iliad-book-06': {
        'src': 'app/public/art/flaxman/iliad-book-06.png',
        'erase': [(313, 379, 316, 382),   # a ruling stub against the corslet's inner line
                  (455, 176, 459, 180), (587, 406, 593, 412),   # stray marks: right of Paris' face, left of Hector's spear,
                  (370, 497, 373, 500)],   # and on Paris' far leg
        'unrule': [I06_CORSLET, I06_CORSLET_FOOT, I06_BETWEEN, I06_BASE] + I06_SHIELD,
        'fill': [I06_CHAIR_LEG, I06_BRACKET, I06_JOINT, I06_POST, I06_HEM, I06_CORSLET, I06_CORSLET_EDGE, I06_CORSLET_FOOT,
                 I06_HELMET, I06_FAR_LEG, I06_NEAR_LEG, I06_BETWEEN, I06_NEAR_FOOT, I06_BASE, I06_BOX_CORNER] + I06_SHIELD,
        'open': [I06_STRIDE, I06_SPEAR_GAP, I06_HAND_WEDGE, I06_SHAFT, I06_UNDER_SEAT, I06_FRONT_LEG_GAP, I06_SHIELD_TIP],
        'close': [[(612, 576), (684, 576)], [(722, 576), (816, 576)]],   # Hector's feet run off the plate: its bottom edge shuts them
    },
    'iliad-book-24': {
        'src': 'app/public/art/flaxman/iliad-book-24.png',
        'erase': [(0, 0, 900, 50)],   # the plate's frame rule and page numbers
        'open': [I24_BEYOND_SHIN, I24_PRIAM_GAP, I24_BEARD_GAP, I24_HEEL_GAP, I24_SOLE_GAP, I24_TOE_GAP],
        'holes': [((226, 225), I24_UNDER_KNEE), ((489, 275), I24_SHROUD_GAP), ((557, 225), I24_UNDER_ARMS),
                  ((374, 338), I24_ARMS_L), ((472, 339), I24_ARMS_R)],
        # the end of her cloak: its upper contour, and the plate's edge
        'close': [[(868, 404), (879, 405), (887, 406.5), (899, 411.5), (899, 452)]],
        # the bottom row of logs, cut by the plate's edge; the shaded parts, solid under their ruling; Priam's cap
        'fill': [I24_LOGS, I24_SOLE, I24_CAP, I24_FAR_LEG, I24_FAR_LEG_RULE, I24_FLAP, I24_CHIN, I24_FAR_ARM, I24_CLOAK,
                 I24_WEDGE, I24_UNDER],
    },
    'iliad-achilles': {
        'src': 'app/public/art/flaxman/iliad-book-01.png',
        # the plate's frame and margin; a dot on the footstool's top; ruling ends outside the shield's rim
        'erase': [(0, 0, 40, 423), I01A_STOOL_DOT, I01A_RIM_STUBS],
        'faint': [I01A_STOOL_TOP],
        'open': I01A_UNDER + [I01A_RIGHT, I01A_FLOOR, I01A_BEHIND_FOOT],
        'fill': I01A_BLOCK + [I01A_STAND_LEGS, I01A_PLUME, I01A_STOOL, I01A_HELMET_BACK, I01A_SHOULDER_L,
                              I01A_SHOULDER_R, I01A_RIM],
        'crop': (40, 40, 362, 416),
    },
    'iliad-book-11': {
        'src': 'app/public/art/flaxman/iliad-book-11.png',
        'erase': [(0, 0, 28, 590), (0, 590, 24, 617),   # the plate's frame
                  (250, 474, 348, 502),    # cloud strokes the floods do not reach
                  I11_VEIL_RIM_OUT,
                  (248, 418, 253, 423), (282, 419, 290, 423)],   # two specks of cloud ruling under the shin
        'close': [[(24, 598), (24, 616), (899, 616), (899, 520)]],   # the ships stand on the plate's bottom edge
        'faint': [I11_CLOUD_LEFT, I11_CLOUD_BELOW],
        'fill': [I11_VEIL_EDGE, I11_VEIL_RIM, I11_VEIL_POCKET, I11_FLAME_LEFT, I11_TORCH_FLAME, I11_LENS, I11_BAND, I11_HULL_A, I11_HULL_A_BEHIND, I11_HORN_F, I11_STEM_G],
        'open': [I11_CLOUD_RIGHT, I11_THIGH_WEDGE, I11_STERN_SEA, I11_NOTCH, I11_FLAME_INDENT, I11_FLAME_INDENT_LOW, I11_FLAME_CRUMB],
        'crop': (25, 0, 900, 617),
        'hatch': [I11_SEA],
        'unrule': [I11_SEA_STUBS],
        'holes': [((x, 470), I11_SEA) for x in (60, 200, 400, 560)],
    },
    'iliad-book-14': {
        'src': 'app/public/art/flaxman/iliad-book-14.png',
        'erase': I14_DIRT + I14_STARS + [(0, 0, 3, 17),   # and a scratch on the plate's left edge
                  (193, 157, 199, 162),   # two dots of ruling left in the seat's shadow
                  (392, 435, 396, 439), (481, 423, 485, 428), (446, 492, 449, 495),   # three specks of plate dirt on Night
                  [(565, 448), (595, 448), (595, 452.5), (575, 452), (565, 450.8)]],   # a ruled stroke on the right wing's edge
        'fill': [I14_LEFT_WING, I14_RIGHT_WING, I14_BELOW_L, I14_BELOW_R, I14_HOOD] + I14_STARS,
        'open': [I14_WEDGE],
        'close': [[(0, 198), (0, 214)]],   # the left cherub's arm, where it runs off the plate
    },
    'iliad-book-16': {
        'src': 'app/public/art/flaxman/iliad-book-16.png',
        'erase': [I16_FRAME, I16_WING_SKY] + I16_SKY + I16_SPECKS,
        'open': [I16_TRIANGLE],
        'fill': [I16_LEG, I16_HILL, I16_FEATHER_TIP],
    },
    'iliad-book-22': {
        'src': 'app/public/art/flaxman/iliad-book-22.png',
        'fill': [I22_FLYER, I22_DUST, I22_VEIL_TOP, I22_CLOAK_EDGE, I22_INSTEP, I22_UNDER_HEAD, I22_RAIL_FOOT, I22_CAR_SIDE,
                 I22_BACK_RIM, I22_HOOF_A, I22_HOOF_B],
        'holes': [((415, 240), I22_RAIL_OUT), ((456, 235), I22_RAIL_IN), ((507, 233), I22_RAIL_OUT),
                  ((572, 127), I22_UNDER_ARM), ((549, 160), I22_BY_CHEST), ((527, 206), I22_UNDER_KILT),
                  ((686, 175), I22_NECK_GAP), ((619, 360), I22_LEG_GAP)],
        'open': I22_WHEELS + [I22_HIP_GAP, I22_BY_SHIN, I22_SPOKE_GAP, I22_RIM_GAP, I22_TAIL_GAP],
        'thin': [I22_RAIL_BEND],
    },
    'iliad-book-03': {
        'src': 'app/public/art/flaxman/iliad-book-03.png',
        'open': [I03_CHAIR_FLOOR, I03_UNDER_HEM, I03_UNDER_COUCH, I03_GAP],
        'erase': [I03_LEG_RULING, I03_LEG_STUBS, I03_JOIN_LINE] + I03_SHADOW + I03_STUBS,
        'fill': [I03_LEG, I03_CLOUD, I03_DRAPE_TIP, I03_JOIN],
        'close': [I03_JOIN_SHUT],
        # no ground line: the engraving's floor strokes survive only as three short pieces, which read as scraps
    },
    'iliad-book-15': {
        'src': 'app/public/art/flaxman/iliad-book-15.png',
        # gaps in Ajax's group (under his spear arm, between the legs, behind his front leg, by the stern), between
        # the first two torch-bearers' heads, and between the legs above the man bent double at the right
        'holes': [((142, 77), None), ((120, 140), None), ((84, 220), I15_LEG_GAP), ((150, 245), None),
                  ((214, 212), None), ((283, 222), None), ((320, 130), None), ((548, 110), None),
                  ((775, 330), [(754, 316), (786, 309), (801, 329), (817, 347), (757, 348)])] + I15_HOLES,
        'unrule': [I15_GROUND, I15_FLOOR_L],
        'open': I15_SKY[:5] + I15_GAPS[1:] + [I15_UNDER_FOOT, I15_UNDER_CHIN, I15_WEDGE, I15_RIM_GAP, I15_SLIT, I15_MAIL_TRI]
                + I15_UNDER_HAND + I15_BETWEEN + [I15_FIST_GAP],
        'erase': [I15_UNDER_FINGERS, I15_CLOAK_TIP, I15_KNEE_STROKE, I15_SHIP_DIRT] + I15_DECK_DIRT,
        'keep': I15_SPEAR,
        'fill': [I15_DECK, I15_HULL, I15_DRAPE, I15_FOREARM, I15_ARM, I15_SHIP, I15_CORNER,
                 I15_BACK_LEG, I15_HIND_LEGS, I15_LOW_ARM, I15_CROUCH_LIMB] + I15_FAR_SHADE + I15_CLOAK + I15_SKY[5:]
                + I15_GAPS[:1],
        'thin': I15_THIN,
    },
    'iliad-book-21': {
        'src': 'app/public/art/flaxman/iliad-book-21.png',
        'holes': [((425, 95), I21_SWORD_ARM), ((470, 390), I21_LEGS), ((615, 400), I21_RIGHT_LEG)],
        'unrule': [I21_SKY, I21_UNDER_ARM, I21_RIM_RULING],
        'close': [[(335, 486), (341, 494), (347, 499)]],   # the tip of Achilles' left shin, against the shaded leg beside it
        'erase': [I21_CREST_SHADE,
                  (882, 334, 886, 338)] + I21_SEA_SPECKS,   # a scrap of the cloud's outline by the hand
        'open': [I21_RIM_GAP, I21_SKY_OPEN, I21_CLOUD, I21_WEDGE_FOOT],
        'fill': [I21_DRAPE, I21_BAND, I21_SHADE_B, I21_BLADE, I21_SEA_L, I21_SEA_R],
        'thin': [I21_BLADE_POINT],
    },
    'iliad-book-19': {
        'src': 'app/public/art/flaxman/iliad-book-19.png',
        'close': [[(296, 279), (284, 281)],      # the end of Achilles' arm, behind Patroclus' head
                  [(720, 505), (868, 505)],      # the kneeling woman's dress, off the plate's foot
                  [(30, 505), (91, 505)]],       # Thetis' hem, off the plate's foot
        'open': [I19_UNDER_CHIN, I19_BY_NOSE, I19_BIER_END_GAP, I19_UNDER_ELBOW, I19_ARM_CROOK, I19_DRESS_GAP]
                + I19_UNDER_SHEET,
        'fill': [I19_BIER, I19_SHEET, I19_BIER_GAP, I19_STOOL, I19_THETIS, I19_BIER_FOOT, I19_BOX, I19_HAND],
    },
    'iliad-book-07': {
        'src': 'app/public/art/flaxman/iliad-book-07.png',
        # the last ruled lines, too close together to pick out; the ruled strip beside Hector's rear foot, and the line that edges it
        'erase': [(188, 497, 320, 515), [(173, 483), (179, 483), (182, 497), (184, 505), (184, 515), (168, 515), (170, 500), (171, 490)],
                  I07_CREST_BACK, I07_BLADE_LINES,
                  # stubs of ruling left on contours: by Hector's calf, the left herald's back leg, Ajax's rear leg
                  (202, 405, 214, 407), (35, 490, 44, 495), (41, 500, 48, 505), (326, 497, 330, 500), (329, 472, 335, 481),
                  # the heavy lines inside the toes at the bottom edge, and a speck off the tip of Ajax's front toe
                  I07_AJAX_TOE_LINE, (599, 513, 608, 516), I07_TOE_LINE, I07_BACK_TOE_LINES],
        'open': I07_STAFFS + [I07_POINT, I07_RIMS, I07_ROBE_EDGE] + I07_NOOKS + I07_EDGE,
        'thin': I07_THIN,
        'keep': I07_STAFFS,
        'hatch': [GAP, STEP, HEM, UNDER_AJAX],
        'unrule': I07_RULED,
        'holes': [((225, 330), GAP),         # between the herald and Hector
                  ((290, 400), STEP),
                  ((780, 500), I07_BETWEEN),   # between the right-hand herald's feet
                  ((90, 497), HEM),
                  ((460, 440), UNDER_AJAX),
                  ((510, 130), CROOK),       # inside Ajax's raised arm
                  ((400, 340), UNDER_SHIELDS),
                  ((320, 505), I07_NOOKS[0]),   # behind Ajax's rear heel
                  ((369, 503), I07_NOOKS[1]),   # under its instep
                  ((319, 511), I07_NOOKS[2])],  # beside its heel, at the edge
        # the feet run off the plate: its bottom edge shuts each one, and the floor between them stays open
        'close': [[(24, 514), (43, 514)], [(148, 514), (166, 514)], [(179, 514), (240, 514)], [(320, 514), (371, 514)],
                  [(542, 514), (604, 514)], [(676, 514), (735, 514)], [(822, 514), (853, 514)]],
        'fill': [I07_FOOT, I07_TOES, I07_CREST_BACK, I07_BLADE, I07_AJAX_TOES, I07_BACK_TOE],
    },
    'iliad-book-23': {
        'src': 'app/public/art/flaxman/iliad-book-23.png',
        'erase': I23_SKY_LINES + [I23_FRAME] + I23_CLOUD_DIRT + I23_DIRT + I23_EDGE_DIRT,
        'close': I23_SLOPE_EDGE + [I23_BACK, I23_ARM],
        'open': I23_SKY_R + [I23_UNDER_CLOUD],
        # the sky shut in under Boreas's knee, under his chest left of the breath, beside the north wind's mouth,
        # and between the pile and the right-hand cloud
        'holes': [((98, 92), None), ((189, 117), None), ((624, 79), None), ((776, 236), None)],
        'fill': [I23_PATROCLUS, I23_CLOUD_W, I23_CLOUD_NW, I23_CLOUD_SW, I23_SMOKE, I23_LOGS_BR, I23_SLOPE, I23_HEAD, I23_PUFF, I23_CLOUD_TOP,
                 I23_PILE_L, I23_PILE_R, I23_PILE_FOOT, I23_UNDER_R, I23_SHIN, I23_PUFFS, I23_POCKET, I23_CLOUD_FOOT,
                 I23_CLOUD_SEAM, I23_MANTLE, I23_HAIR_FILL, I23_LOG_CORNER, I23_CURL] + I23_SEAMS + I23_CLOUD_R + I23_JAR_GAPS,
    },
    'iliad-book-17': {
        'src': 'app/public/art/flaxman/iliad-book-17.png',
        'erase': [I17_FAR_GROUND, I17_TOE_RULING] + I17_HEAD_CORES,
        'fill': [I17_SHIELD, I17_REAR_FOOT, I17_SHADED_TOES] + I17_HEADS,
        'open': [I17_STRIDE, I17_V_LOW, I17_HEAD_RIGHT, I17_SHIN_GAP, I17_SKIRT_GAP, I17_HEEL_GAP, I17_ARM_WEDGE, I17_HAND_GAP,
                 I17_CALF_GAP, I17_ELBOW_GAP, I17_SCALE_GAP],
        'holes': [((60, 168), I17_SPEAR_ARM), ((210, 111), I17_RAISED_ARM), ((195, 166), I17_SHOULDERS), ((220, 235), I17_UNDER_ARM),
                  ((170, 320), I17_KILT), ((225, 380), I17_FEET), ((290, 385), I17_FEET2), ((385, 300), I17_OVER_LEGS),
                  ((416, 105), I17_AJAX_ARM), ((500, 321), I17_AJAX_LEGS), ((740, 78), I17_SNAKE_ARM),
                  ((830, 245), I17_BEHIND)],
        'thin': I17_SPEAR_A + I17_SPEAR_B + I17_SPEAR_C + I17_SPEAR_D + I17_SPEAR_E,
    },
    'iliad-book-20': {
        'src': 'app/public/art/flaxman/iliad-book-20.png',
        'holes': [((55, 110), I20_VEIL), ((740, 60), I20_BOW_TOP), ((750, 150), I20_BOW_LOW),
                  ((86, 60), I20_VEIL_TOP), ((226, 128), I20_NAPE), ((199, 176), I20_STRANDS), ((287, 203), I20_RIM_GAP),
                  ((302, 254), I20_UNDER_SHIELD), ((342, 279), I20_UNDER_SHIELD), ((690, 128), I20_UNDER_ARM),
                  ((842, 372), I20_LEG_GAP), ((452, 248), I20_THIGH_GAP)],
        'open': [I20_CLOUD, I20_ARMGAP, I20_SHADE, I20_UNDER_LEG, I20_CHIN, I20_ARCHER_CHIN, I20_STRING_L, I20_STRING_R,
                 I20_UNDER_SPEAR, I20_BEARD_GAP, I20_TASSEL_GAP, I20_THROAT, I20_RIM_SCRAPS],
        'fill': [I20_CLOUD_R, I20_RUN_LEG, I20_BACK_LEG, I20_TOES, I20_FAR_LEG, I20_CLOTH, I20_RHOMB_FILL, I20_STRING, I20_SPEAR_END],
        'erase': [I20_PUFF, I20_GROUND_L, I20_GROUND_M, I20_GROUND_C, I20_SHIN_L, I20_SHIN_R, I20_SANDAL_L, I20_SANDAL_R, (368, 433, 384, 443), (376, 368, 389, 398),
                  [(488, 402), (498, 388), (503, 378), (530, 378), (530, 402)]] + I20_STRING_INK,
        'close': [I20_SHIPS_EDGE],
        'keep': [I20_SPEAR_KEEP],
        'faint': I20_FAINT,
        'unrule': [I20_STAFF_SKY],
        'thin': I20_SPEAR_THIN + I20_STAFF_THIN + I20_ARROW_THIN,
    },
    'iliad-book-08': {
        'src': 'app/public/art/flaxman/iliad-book-08.png',
        'open': I08_SKY + [I08_MUZZLE_SKY, I08_HAND_GAP, I08_ARM_GAP, I08_SKIRT_EDGE, I08_HOOF_GAP, I08_LEG_WEDGE, I08_HOOF_SPLIT, I08_RAIL_LOOP, I08_ARM_FRAME] + I08_WHEEL + I08_HOOVES + I08_UNDER_ARM,
        'holes': [((588, 164), None), ((675, 274), I08_UNDER_TAIL),   # between the reins and the horse's back; under the tail
                  ((686, 72), I08_ARM_LOOP)],   # inside the rear rider's raised arm
        'unrule': [I08_UNDER_HOOVES, I08_CAR_END, I08_RAIL],
        'close': [[(80, 101), (89, 109)]],   # the first Hora's armpit, once the stroke that shut it is lifted
        'fill': [I08_ARM_2, I08_ARM_3, I08_FAR_WHEEL, I08_HAND, I08_SKIRT_FOLD, I08_SKIRT_END, I08_SKIRT_TOP, I08_RAIL_BAND, I08_FOREARM],
        'erase': I08_FRAME + I08_STARS + I08_CLOUDS + I08_SPECKS,
        'keep': I08_STARS_KEPT + I08_CLOUDS_KEPT,   # the stars and the clouds' outlines, as line
    },
    'iliad-book-13': {
        'src': 'app/public/art/flaxman/iliad-book-13.png',
        'erase': [(0, 442, 900, 456),   # the plate's border rule and caption
                  (29, 389, 33, 394)],   # a speck of dirt on the sea
        'faint': [I13_SKY],
        'unrule': [I13_FOOT, I13_FAR_HIND],   # not the fish tail's shaded root: its hatching stays (owner's mark, 2026-12-09)
        'open': I13_UNDER_REINS + I13_ARM_GAPS + [I13_BY_POST, I13_UNDER_BELLY, I13_BETWEEN_HOOVES, I13_BETWEEN_HIND, I13_BELOW_FIN,
                 I13_BESIDE_FIN] + I13_FISH_GAPS
                + I13_BETWEEN_FORELEGS,
        'holes': [((338, 135), I13_SHAFT),
                  ((328, 205), [(318, 174), (341, 174), (341, 216), (318, 230)]),   # between the mane and the post
                  ((320, 240), [(297, 226), (337, 232), (338, 258), (297, 234)])],   # under the reins, by the post
        'fill': [I13_FISH_TOP, I13_FISH_B, I13_FISH_C, I13_FISH_JAWS, I13_FISH_LEFT, I13_DOLPHIN, I13_TAIL, I13_SPRAY,
                 I13_HIND_HOOF, I13_LEG_A, I13_LEG_B, I13_FAR_FORELEG,
                 I13_BESIDE_SPRAY, I13_POCKET, I13_SEA],
        'close': [[(436, 412), (457, 398)],   # the third horse's hind leg, open at the hoof
                  [(343, 437), (371, 409)]],   # the foot's left edge, which its ruling held
    },
    'iliad-book-12': {
        'src': 'app/public/art/flaxman/iliad-book-12.png',
        'erase': I12_FRAME + [I12_BANK],
        'keep': [I12_GROUND, I12_REINS_KEPT, I12_FAR_REIN],
        'thin': [I12_SPEAR_JOIN],
        'open': I12_CAR_GAPS + I12_BETWEEN + [I12_UNDER_REINS, I12_UNDER_SHAFT, I12_BETWEEN_HEADS],
        'close': [[(674, 370), (850, 370)]],   # the faint underside of the Achaean's chariot
        'fill': I12_FAR_SPOKES + I12_BACK_LEGS + [I12_FAR_RIM, I12_LOW_SPOKE_FILL, I12_BACK_ROW, I12_BACK_ROW_R, I12_CREST, I12_BACK_HEAD, I12_ARM,
                 I12_FINGER, I12_DRIVER_HEAD, I12_SHAFT, I12_POLE, I12_LOOP, I12_MANE, I12_CAR_SIDE, I12_CREST_2, I12_ARM_ROOT, I12_UNDER_BELLY],
        'holes': [((40, 292), None),          # inside the rail's loop
                  ((872, 288), None),         # inside the loop of the Achaean's rail
                  ((290, 185), I12_REINS),   # under the reins, above the kneeling horse's back
                  ((320, 167), [(282, 154), (350, 172), (350, 184), (282, 156)]),   # between the two reins
                  ((464, 175), [(457, 166), (463, 163), (474, 166), (470, 180), (465, 197), (460, 197), (458, 182)]),   # under the horse's chin
                  ((80, 385), None), ((140, 396), None), ((143, 372), None),   # between the spokes
                  ((110, 400), [(98, 372), (124, 372), (152, 414), (140, 421), (130, 425), (120, 427.5), (110, 428.5), (100, 428),
                                 (90, 425), (82, 418), (82, 410)]),
                  ((256, 395), None),         # between the far wheel and the kneeling horse
                  ((188, 397), None), ((205, 371), None),   # inside the far wheel
                  ((318, 430), [(170, 405), (330, 395), (600, 345), (600, 440), (170, 440)]),   # under the trench's edge
                  ((232, 175), [(212, 150), (250, 150), (252, 195), (240, 203), (215, 203), (212, 175)]),   # in the rein's loop
                  ((395, 330), [(353, 302), (428, 296), (428, 320), (429, 361), (398, 360), (372, 353), (362, 330)]),   # under the belly, between the far hind leg and the far foreleg
                  ((468, 343), [(452, 308), (462, 318), (480, 333), (492, 352), (490, 362), (465, 360), (457, 352), (454, 330)]),   # between the far foreleg and the near one
                  ((476, 371), [(450, 363), (505, 367), (510, 372), (510, 378), (460, 380)]),   # under the far foreleg's cannon
                  ((388, 388), [(352, 384), (410, 377), (412, 386), (400, 396), (370, 403), (352, 397)]),   # under the far hind leg's cannon
                  ((316, 350), [(310, 326), (313, 327), (338, 338), (324, 352), (314, 362), (310, 372), (308, 385), (298, 386), (303, 370), (308, 350)]),   # between the near hind leg and the tail
                  ((352, 372), [(349, 351), (352, 348), (358, 368), (363, 383), (345, 388), (335, 386), (340, 377), (346, 366), (349, 358)]),   # between the tail and the far hind leg
                  ((495, 330), [(474, 314), (505, 298), (532, 284), (538, 290), (522, 318), (512, 315), (500, 348),
                                (492, 350), (476, 320)]),   # under its belly, right of the near horse's foreleg
                  ((527, 352), [(512, 345), (522, 335), (540, 340), (548, 363), (515, 365)]),   # between the ruled legs
                  ((688, 180), [(683.5, 166), (690, 171), (697, 181), (692, 188), (686, 193), (683.5, 192)]),   # between the far horse's head and the shield
                  ((618, 250), [(609, 241), (628, 235), (630, 236), (630, 263), (618, 264), (609, 263)])],   # between the far horses' necks, under the rein
    },
    'iliad-book-10': {
        'src': 'app/public/art/flaxman/iliad-book-10.png',
        'erase': I10_HOOF_FLECKS + I10_SKY + I10_SHADE + [(0, 0, 900, 4)] + I10_ELDER_RULED + I10_BACK_THIGH
                 + [I10_ELDER_FOOT_RULED] + I10_DARK_PAIR_RULED
                 + I10_DARK_LEGS_RULED + [I10_HOOF_RULED, I10_CALF, I10_SHIN_RULED, I10_EDGE_LEG_RULED],
        'unrule': [I10_DARK_HEAD, I10_DARK_HOOF, I10_GROUND, I10_TUNIC_RULED] + I10_LEG_RULING + I10_ELDER_LEGS + [I10_UNDERFOOT],
        'fill': [I10_DARK_HEAD, I10_RIGHT_MAN, I10_FOOT, I10_FRONT_FOOT, I10_SPEAR_LEG, I10_THIRD_LEG,
                 I10_CLOAK_TIP, I10_ELDER_FOOT, I10_ELDER_BACK_FOOT, I10_SPEAR_GAP, I10_TUNIC_SHADE, I10_CALF,
                 I10_DARK_ARM, I10_EDGE_LEG, I10_WHITE_HOOF, I10_STRAP_FOOT, I10_RAISED_HOOF]
                + I10_DARK_LEGS + I10_DARK_PAIR + I10_ELDER_LEGS + I10_FAR_THIGH,
        'open': I10_SHADOW_GAPS + [I10_CHIN_GAP, I10_LEG_SLIVER, I10_SHIN_SHADOW, I10_LEG_STRIP, I10_SPEAR_STRIP, I10_STAFF_STRIP, I10_ELDER_BACK_GAP, I10_SHIN_EDGE, I10_INSTEP, I10_PAIR_GAP,
                                                                   I10_HOOF_GAP, I10_CANNON_GAP, I10_RULED_GROUND, I10_SKIN_LADDER, I10_ARM_LENS,
                                                                   I10_TAIL_GAP] + I10_LEGS_TIP,
        'close': [I10_HEM],
        'holes': [((475, 320), [(456, 302), (500, 298), (500, 338), (456, 345)]),     # under the white horse's belly
                  ((503, 419), [(518, 366), (534, 366), (534, 452), (483, 452), (490, 425)]),
                  ((437, 422), [(383, 318), (452, 318), (462, 455), (383, 455)]),     # right of the man's front leg
                  ((318, 340), [(300, 322), (345, 322), (345, 350), (312, 372), (300, 372)])]   # between his legs
                 + I10_ELDER_HOLES + I10_LEG_HOLES + I10_HEAD_HOLES,
    },
    'iliad-book-09': {
        'src': 'app/public/art/flaxman/iliad-book-09.png',
        'faint': [I09_RULED_WALL],
        'unrule': I09_DARK_WALL + I09_SHADOW + I09_SEAT_RULING,
        'open': [I09_TOE_GAP, I09_INSTEP_SEAM, I09_STRIDE, I09_BETWEEN, I09_LYRE_TOP, I09_OVER_ARM, I09_LYRE_GAP, I09_LYRE_LEFT, I09_OUTSIDE_LEG]
                + I09_HAND_GAPS + [I09_HEEL_GAP3] + I09_LEG_GAPS + I09_BACK_GAPS + [I09_THROAT] + I09_STAFF_GAPS
                + [I09_LYRE_WEDGE],
        'holes': [((580, 350), None), ((616, 360), I09_HEEL_GAP), ((657, 350), I09_STRIDE_R)],   # between the heralds' legs
        'close': I09_FEET + [I09_ODYSSEUS_FOOT],
        'fill': I09_LEGS + [I09_SEAT, I09_ARM] + I09_AJAX + I09_BOXES + [I09_CURL, I09_FAR_LEG, I09_CLOAK_END, I09_NOSE,
                 I09_TOES, I09_FRONT_FOOT, I09_BACK_FOOT, I09_GROUND, I09_FAR_HEEL, I09_HEM_LEG, I09_NAPE],
        'erase': [I09_SPECK, I09_GROUND, I09_CURL_TIP] + I09_SPECKS + I09_STRIP_KNOTS + I09_TRIANGLE_STUBS + I09_FLOOR_STUBS
                 + [I09_FAR_LEG_RULING, I09_NEAR_LEG_RULING] + I09_HEEL_RULING,
        'keep': I09_STRINGS,
        'thin': [I09_STAFF_L, I09_STAFF_R, I09_STAFF_R_LOW, I09_THUMB_RAISED, I09_THUMB_CLASP],
    },
    'iliad-book-01': {
        'src': 'app/public/art/flaxman/iliad-book-01.png',
        # the plate's frame; the stool's ends, the staff's foot, the seat's blocks (the floor goes by 'open')
        'erase': [(0, 0, 900, 3), (14, 0, 30, 392), (14, 392, 27, 423), (870, 0, 878, 385), (873, 385, 880, 423),
                  I01_STOOL_END, I01_STOOL_SHADE, I01_STAFF_FOOT, I01_FRONT_TOE_RUB] + I01_BLOCK + I01_FAR_TOES_RUB + I01_SCRAPS,
        'close': [I01_FAR_TOES_FOOT],
        'faint': [I01_FAR_LEG, I01_STOOL],
        'hatch': [I01_WALL],
        'holes': [((750, 380), I01_LEGS_H2), ((825, 300), I01_STAFF)],
        'open': I01_UNDER + I01_FLOOR + I01_HAND_GAPS + [I01_W1, I01_LEGS_P, I01_ARM_GAP, I01_W2_TOP, I01_W2, I01_BH1,
                 I01_FEET_GAP, I01_BOOT_GAP, I01_CLOAK_GAP, I01_LEGS_GAP],
        'fill': I01_BLOCK + [I01_STAND_LEGS, I01_PLUME, I01_STAFF_BAR, I01_STOOL, I01_STAFF_FOOT, I01_BACK_FOOT, I01_FRONT_FOOT, I01_TOE,
                 I01_FAR_TOES, I01_BOOT_TOE, I01_FRONT_TOE, I01_NECK_GUARD, I01_SHOULDER_L, I01_SHOULDER_R],
        'thin': [I01_FINIAL, I01_STAFF_SHAFT, I01_STAFF_LOW, I01_ROD, I01_HAND_LINE, I01_THUMB, I01_FAR_TOES_TIP],
    },
    'iliad-book-04': {
        'src': 'app/public/art/flaxman/iliad-book-04.png',
        'faint': I04_SKY,
        'erase': I04_STARS + [I04_SCEPTRE_LINE, (536, 107, 543, 115), I04_SANDAL_HATCH, I04_SHADOW, I04_SHADOW_UP,
                  (768, 399, 776, 402)],   # a ruling end beside Hebe's hem, in the solid ground
        'keep': I04_STARS[:1] + I04_STARS_R + I04_RAYS,
        'holes': [((175, 160), I04_GAP_PA), ((820, 205), I04_SHOULDER), ((722, 175), I04_BACK),
                  ((417, 380), I04_LOBE_L), ((557, 389), I04_LOBE_R)],
        'open': [I04_THRONE, I04_FOOT, I04_SEAT, I04_CLOAK, I04_BRIM, I04_THRONE_SKY, I04_HAT_SKY, I04_UNDER_BRIM,
                 I04_UNDER_SEAT, I04_BY_POST, I04_FLOOR_A, I04_FLOOR_B, I04_SHAFT_L, I04_UNDER_LEG],
        'unrule': [I04_HAT_GAP, I04_CHAIR_SHADE, I04_THRONE_BACK, I04_HERMES_SKY] + I04_GROUND_RULED,
        'fill': [I04_ZEUS, I04_STOOL, I04_FLY_L, I04_FLY_R, I04_CLOUD_L, I04_CLOUD_LR, I04_CLOUD_C, I04_CLOUD_R, I04_GODDESS_HEAD,
                 I04_GODDESS, I04_REAR_LEG, I04_FACE, I04_POST, I04_CUSHION, I04_ARM, I04_BOLT, I04_FAR_LEG, I04_FAR_BRIM, I04_SPOUT, I04_SANDAL,
                 I04_SCEPTRE, I04_CALF, I04_POCKET, I04_PRONGS_L, I04_PRONGS_R, I04_FAN, I04_CHAIR_SIDE, I04_GROUND],
        'thin': [I04_CHAIR_LEG],
    },
    'odyssey-book-13': {
        'src': 'app/public/art/flaxman/odyssey-book-13.png',
        'erase': [O13_FRAME] + O13_GROUND,
        'unrule': [O13_ROBE, O13_SHIN_RULE, O13_ROBE_EDGE],
        'fill': [O13_CALF, O13_ROBE, O13_GIFTS, O13_FOOT, O13_CLOTH_TIP, O13_LAMP],
        'open': [O13_SEA_L, O13_ARM_GAP, O13_ARM_NECK, O13_ARM_LOW,
                 O13_SEA_R, O13_SKIRT_GAP, O13_UNDER_BOWL, O13_SCROLL_TOP],
        'keep': [O13_STAFF],
        'holes': [((147, 275), O13_THIGH_GAP), ((222, 360), O13_FOREARM_GAP), ((58, 468), O13_SHIN_GAP), ((852, 478), O13_HEEL_GAP), ((100, 465), O13_CALVES), ((835, 470), O13_VASE_GAP),
                  ((812, 419), O13_VASE_GAP), ((831, 438), O13_VASE_GAP)],
    },
    'odyssey-book-12': {
        'src': 'app/public/art/flaxman/odyssey-book-12.png',
        'hatch': [],
        'holes': [((232, 200), BETWEEN), ((325, 150), PIPER), ((370, 215), LAP)],
        # the far shore, a ruled line out to the ship
        'erase': [(602, 349, 709, 358)],
        # the last shield on the ship's side, open where the plate's edge cuts it
        'fill': [[(868, 331), (877, 326), (889, 325), (899, 329), (899, 362), (889, 366), (877, 364), (869, 357), (866, 344)],
                 O12_HEAD, O12_BONE,
                 [(632, 198), (634, 193), (637, 190), (640, 189), (642, 191), (642, 195), (640, 199), (637, 201), (634, 201)],   # the third Siren's thumb, out to its outline
                 O12_STERN, O12_STERN_FOOT, O12_PLUME, O12_SKULL]
                + O12_STREAMERS,
        'open': [O12_HAND, O12_SHORE, O12_THUMB_GAP, O12_ARM_NOTCH] + O12_SEA + O12_FINGERS,
        'thin': [O12_MAST, O12_PIPE, O12_THUMB, O12_THUMB3],
        'keep': [O12_SHORE, O12_STAY] + O12_SEA,   # the wave lines and the oar ends, as lines
        'loose': 150,
        'fade': (30, 20),
    },
    'odyssey-book-09': {
        'src': 'app/public/art/flaxman/odyssey-book-09.png',
        'hatch': [O09_TOP],
        'holes': [((x, y), O09_TOP) for x, y in ((600, 60), (300, 15), (800, 100), (450, 35))],
        'erase': O09_CAVE + O09_BACK_ENDS + [O09_BY_SKIN],
        'open': [O09_RIGHT, O09_UNDER_KNEE, O09_UNDER_BOWL, O09_FLOOR_LEGS, O09_CREVICE, O09_KNOT, O09_BY_STREAM,
                 O09_UNDER_RAM, O09_SKY_HEADS],
        'fill': O09_EDGE + O09_FLOCK + [O09_ARM, O09_FAR_SHIN_BODY, O09_WALL],
    },
    'odyssey-book-01': {
        'src': 'app/public/art/flaxman/odyssey-book-01.png',
        'erase': O01_ARC + O01_ARC_ENDS + [(892, 0, 900, 622),   # the arc and the plate's frame
                            # the rays of Zeus' glory either side of his hair (off for the flood, kept as line)
                            ] + O01_GLORY,
        'keep': O01_GLORY + [O01_GLORY_TOP],
        'open': O01_FLOOR + [O01_SHADOW, O01_GAP],
        'fill': [O01_LEG, O01_FACE, O01_NECK, O01_RAIL, O01_SPHINX, O01_FLYER, O01_STEP, O01_SANDAL] + O01_STARS + [
                 # the foot of Athena's skirt and her far foot, open at the ground once the ruling goes
                 [(748, 535), (816, 535), (818, 585), (812, 595), (800, 604), (749, 606)],
                 [(800, 597), (812, 591), (830, 589), (840, 594), (842.5, 599), (840, 603.5), (800, 605)],
                 # the flying figure over the eagle: her drapery joined to her legs
                 [(548, 96), (572, 84), (598, 76), (604, 88), (596, 104), (588, 118), (580, 126), (560, 127), (545, 128)]],
        'holes': [((180, 530), [(160, 412), (200, 412), (203, 470), (200, 600), (196, 621), (150, 621), (148, 500)]),   # between his legs
                  ((290, 368), [(282, 348), (300, 348), (300, 379), (282, 379)])],   # under the sphinx's belly
    },
    'odyssey-book-02': {
        'src': 'app/public/art/flaxman/odyssey-book-02.png',
        # the plate's frame: the right rule, and the left rule above the suitors' heads and below their feet
        'erase': [(890, 0, 900, 410), (17, 0, 31, 109), (17, 548, 33, 564),
                  # ruled ground by the back suitor's heel and under his foot, and the ends of the ground line
                  # left either side of the suitors' feet: no ground line here
                  (17, 528, 41, 540), (17, 543, 71, 553), (27, 538, 40, 544), (133, 537, 148, 546),
                  # ruled shadow between the lampstand's feet, all but the line they stand on, and below it
                  (254, 519, 276, 531), (299, 519, 316, 531), (246, 533, 330, 537),
                  # the floor's ruling right of the column's foot, and its three lines on to Penelope's train
                  (350, 520, 362, 534), (349, 539, 414, 554)],
        'unrule': [O02_WALL_MID, O02_SANDAL],
        'loose': 75,   # the flame's curls over the brazier stand free of it
        'keep': [O02_THREAD],
        'open': [O02_CORD_L, O02_CORD_R, O02_WALL_RIGHT, O02_FLAME, O02_BY_HEEL, O02_THREAD_END, O02_BETWEEN, O02_ANKLE,
                 O02_CHIN] + O02_BY_POST
                + O02_UNDER_THREAD
                + O02_WARP + O02_FLOOR + O02_SKEIN + [O02_BY_LYRE, O02_UNDER_LAMP, O02_UNDER_FINGERS,
                 # between the old woman's arm and the post
                 [(733, 305), (733, 362), (704, 362), (706, 354), (721.5, 351.5), (722.5, 340), (722.5, 326), (723.5, 318), (729, 311)]],
        'fill': [O02_FRAME_L, O02_FOOT, O02_BASKET, O02_TOE, O02_STEM, O02_CORNICE] + O02_LEGS,
        'holes': [((450, 150), O02_WEB), ((620, 120), O02_WEB), ((698, 280), O02_WEB),
                  ((362, 100), O02_SIDE_L), ((735, 80), O02_SIDE_R),
                  ((660, 420), O02_WALL_MID), ((728, 440), O02_WALL_MID), ((700, 480), O02_WALL_MID),
                  ((730, 546), O02_UNDER_BASKET),
                  ((400, 450), [(330, 370), (480, 370), (480, 538), (330, 538)]),   # held above the erased floor
                  ((272, 420), [(262, 395), (282, 395), (282, 450), (262, 450)]),   # inside the lampstand's lyre
                  ((298, 420), [(288, 395), (300, 395), (300, 450), (288, 450)]),
                  ((312, 440), O02_BY_LAMP),
                  # between the lampstand's legs
                  ((272, 505), [(273, 455), (282, 457), (282, 521), (253, 521)]),
                  ((299, 505), [(290, 457), (297, 455), (318, 521), (290, 521)])],
    },
    'odyssey-book-05': {
        'src': 'app/public/art/flaxman/odyssey-book-05.png',
        'open': [O05_LEGS, O05_FLOOR, O05_TABLE_MID, O05_TABLE_R, O05_TABLE_R2, O05_WALL, O05_LEFT_LEGS,
                 O05_UNDER_SEAT, O05_UNDER_RAIL, O05_GROUND, O05_GROUND_L, O05_UNDER_ARM, O05_UNDER_PAWS, O05_LOOP,
                 O05_COIL, O05_BY_THIGH, O05_UNDER_SCROLL],
        'faint': [O05_RAIL],
        'erase': [O05_BACK_LEG, O05_KNOT_IN,
                  # stubs of the floor's ruling left either side of the table's paws
                  (475, 524, 479, 529), (475, 538, 479, 542), (523, 524, 527, 528), (522, 543, 526, 547),
                  (561, 531, 566, 535),
                  # a stray floor stroke from the footstool to the throne's front-right leg; ruling stubs at the
                  # footstool's end; that leg's foot (filled again below)
                  (820, 542, 865, 547), (818, 526, 826, 548), O05_FRONT_LEG],
        'fill': [O05_BACK_LEG, O05_KNOT, O05_FRONT_FOOT, O05_SCROLL],
        'unrule': [O05_SCROLL],
    },
    'odyssey-book-03': {
        'src': 'app/public/art/flaxman/odyssey-book-03.png',
        'holes': [((395, 420), [(372, 300), (425, 300), (430, 440), (445, 446), (430, 460), (366, 460)]),    # between Mentor's staff and his cloak
                  ((500, 450), None),    # between Mentor's legs
                  ((612, 420), None),    # between Telemachus' spear and his back leg
                  ((700, 440), None)],   # between Telemachus' legs
        'fill': [[(465.5, 30), (473, 30), (464, 73), (456.5, 73)]],   # Mentor's staff below the knob
        'open': [[(641.5, 123.5), (643.5, 123), (653.5, 135.5), (647.5, 146.5), (639.5, 146.5)],   # under Telemachus' chin
                 [(617, 320), (618.5, 320), (618.5, 346), (616.5, 346)],   # his spear and the drapery
                 # his two spears: the V between their two blades; the sliver between them and the top of his cap;
                 # between them and his lips and chin; under the chin down to his fist; and under his fist, between
                 # the spears and the edge of his cloak
                 [(648, 6), (653, 6), (652.5, 8), (651.5, 10.5), (650.8, 13), (650, 17.5), (649.2, 17.5), (648.6, 13),
                  (648.4, 10), (648, 8)],
                 [(648, 70.5), (651.5, 71.5), (648.5, 75.5), (647.8, 75)],
                 [(641.2, 115), (642, 114.5), (643, 117), (643.5, 121), (644.5, 123.5), (641.2, 124)],
                 [(638.5, 146.5), (649, 146.5), (646, 151), (643.5, 155), (641.5, 153), (639, 151.5)],
                 [(631.5, 176.5), (633, 177.5), (635, 178.5), (634.2, 181), (633.5, 184), (632.6, 187), (632, 191.5),
                  (630.6, 191.5), (630.8, 184), (630.8, 179)]],
        'thin': O03_BLADES,
        'crop': (342, 0, 860, 485),   # the town and the empty left half go
    },
    'odyssey-book-11': {
        'src': 'app/public/art/flaxman/odyssey-book-11.png',
        'erase': [(0, 526, 494, 536), (705, 526, 900, 536), (0, 500, 10, 526), (74, 207, 90, 219), O11_SCRAPS],
        # the border rule, except where it is the ground under the warriors' toes; signature; stray marks
        'fill': [O11_SHADE, O11_WISP, O11_LIER, O11_FOOT, O11_SHADE_FOOT],
        'open': [O11_SKY, O11_OVER_STREAM, O11_BETWEEN_LEGS] + O11_FLOOR,
        'unrule': [O11_SOLE],
        'holes': [((260, 420), None), ((450, 400), O11_MID), ((592, 400), O11_WAR), ((636, 400), O11_WAR),
                  ((520, 518), None)],   # the field shut in between Odysseus' ground line and the kept rule
    },
    'odyssey-book-18': {
        'src': 'app/public/art/flaxman/odyssey-book-18.png',
        'erase': [(0, 0, 420, 85),   # the ruled sky
                  (860, 340, 872, 352),   # a dot
                  # the floor's ruling: between the feet, and below each foot's one ground stroke
                  (0, 505, 97, 551), (172, 518, 262, 551), (352, 515, 423, 551), (881, 500, 900, 551),
                  (86, 547, 186, 551), (262, 547, 352, 551), (423, 538, 522, 551), (606, 531, 737, 551), (799, 532, 881, 551),
                  (830, 505, 881, 530)] + O18_FLOOR,
        'faint': [O18_RULE_L, O18_RULE_B, O18_RULE_C, O18_RULE_R],
        'holes': [((205, 470), O18_STRIDE), ((560, 206), O18_ARMPIT), ((540, 252), O18_UNDER_ARM)],
        'close': [[(613, 259), (607, 263), (603.5, 268), (603, 276)],   # the near man's flank, dashed under the hand
                  [(510, 462), (506, 480), (505, 500), (506, 514)]],   # the cloaked calf's left line, under its ruling
        'open': [O18_FLANK_GAP, O18_GAP_B, O18_HEEL_GAP, O18_GAP_C, O18_SHIN_NEG, O18_FIST_GAP],
        'fill': [O18_CLOAK_LEGS, O18_CLOAK_FOOT, O18_CLOAK_HIP, O18_FAR_THIGH, O18_FAR_SHIN, O18_FRONT_LEG, O18_KILT_DOT],
    },
    'odyssey-book-15': {
        'src': 'app/public/art/flaxman/odyssey-book-15.png',
        'erase': [O15_RUN_ON],
        'open': O15_BOWS + [O15_SKY, O15_UNDER_MOLE] + O15_SEA,
        'fill': ([O15_WALL, O15_LIGHT, O15_HOUSES, O15_TEMPLE, O15_TOWER, O15_UPPER, O15_FACE, O15_GATE, O15_STOA,
                  O15_PODIUM, O15_CORNER, O15_SHIPS, O15_TIP, O15_PLINTH, O15_SHORE] + O15_TERRACE + O15_PLUMES + O15_LIMBS),
        'keep': O15_HILLS,
        'thin': O15_TASSELS,
    },
    'odyssey-book-24': {
        'src': 'app/public/art/flaxman/odyssey-book-24.png',
        'fill': [O24_HEAD, O24_NECK, O24_LEG, O24_BLOCK, O24_HEM_FAN,
                 O24_WAND, O24_KNOB, O24_BRIM_L, O24_BRIM_R, O24_WING, O24_SNAKE_L, O24_SNAKE_R],
        'unrule': [O24_SEAT_SHADOW],
        'faint': [O24_SHADE],
        'erase': [(368, 504, 409, 516),       # ruled ground left of his foot
                  (60, 498, 67, 499),         # a fleck of the toes' lower line, below the cut line
                  O24_BLOCK_FACE,             # the block's faint upright ruling
                  O24_LEDGE,
                  (592, 36, 598, 53),         # a dash of the wall's ruling on a shade's hair
                  O24_WAND, O24_KNOB],        # the wand's two thin lines, for one solid stick
        'open': [O24_WEDGE, O24_WALL_TIP, O24_SNAKE_GAP_L, O24_SNAKE_GAP_R],
        'thin': [O24_SNAKE_R_BODY],
        'holes': [((752, 320), O24_GATE), ((670, 220), O24_WALL)],
    },
    'odyssey-book-23': {
        'src': 'app/public/art/flaxman/odyssey-book-23.png',
        'faint': [O23_WALL, O23_WALL_R, [(878, 536), (900, 536), (900, 546), (878, 542)]],   # and ruling above the stand's foot
        'unrule': [O23_FAR_LEG, O23_STOOL_SIDE],
        'fill': [O23_MAID, O23_BASIN, O23_CUSHION_END, O23_REAR_LEG, O23_RAIL, O23_FAR_LEG, O23_STOOL_END] + O23_LEG_FEET,
        'close': [[(898, 547.5), (898, 558.5)]],   # the stand's right leg, where it runs off the plate
        'open': [O23_ARMGAP, O23_LEGGAP, O23_HEM, O23_UNDER_R, O23_FLOOR_L, O23_BEHIND_HEM, O23_ABOVE_RAIL, O23_BESIDE_HER,
                 O23_LEG_EDGE, O23_CHIN_GAP] + O23_COUCH + O23_LEGS_L,
        'hatch': [O23_FLOOR_M],
        'holes': [((520, 575), O23_FLOOR_M)],
        'erase': [(505, 550, 525, 562),   # a scrap of the floor's ruling
                  (860, 276, 900, 288),   # the wall's ruling just above the basin's rim
                  [(628, 380), (639.5, 380), (639.5, 500), (628, 500)],   # crumbs of the maid's dashed edge, outside her
                  # ruling stubs against the old woman's left edge
                  [(703.5, 497), (708.5, 497), (708.5, 500), (703.5, 500)], [(698, 506), (708.5, 506), (708.5, 508.5), (698, 508.5)],
                  [(694, 513), (708.5, 513), (708.5, 515.5), (694, 515.5)], [(699, 520), (706, 520), (706, 522.5), (699, 522.5)],
                  [(899, 325), (899, 395), (878, 395), (884, 378), (890, 360), (896, 342)]],   # specks right of the bowl
    },
    'odyssey-book-16': {
        'src': 'app/public/art/flaxman/odyssey-book-16.png',
        'erase': [(350, 414, 366, 418), (351, 425, 360, 428),   # ruled stubs at Odysseus' knee
                  O16_WAND_INK, (420, 607, 600, 613),   # the floor's rows below its ground line
                  (593, 545, 601, 557)],   # ruling ends at Athena's toes
        'unrule': [O16_SHIN, O16_ROBE_L],
        'open': [O16_WALL, O16_UNDER_HEM, O16_SHIN_GAP] + O16_FLOOR,
        'fill': [O16_SEATED, O16_KNEE, O16_CALF, O16_BOOTS, O16_FOOT, O16_LOOP, O16_CLOUD, O16_WAND],
    },
    'odyssey-book-22': {
        'src': 'app/public/art/flaxman/odyssey-book-22.png',
        'hatch': [O22_BOW_LOW, O22_LEGS_FAINT],
        'holes': [((200, 80), O22_BOW_TOP), ((200, 220), O22_BOW_LOW), ((110, 345), O22_LEGS)],
        'faint': [O22_BOW_LOW, O22_LEGS_FAINT],
        'open': [O22_BOW_SIDE, O22_CROOK, O22_GHOST_BG, O22_UNDER_B, O22_FL_A, O22_FLOOR_MID, O22_E_GAP, O22_RIGHT_EDGE,
                 O22_BY_ARROW, O22_TABLE_IN, O22_ABOVE_RAIL, O22_CUP_GAP, O22_UNDER_KILT, O22_BY_FLETCH, O22_THIGH_GAP,
                 O22_CALF_GAP, O22_CALF_S1, O22_CALF_S2, O22_CALF_S3, O22_ANKLE_GAP, O22_SHIN_GAP, O22_RIM_GAP,
                 O22_RIM_SLIVER] + O22_BOW_SEAM,
        'erase': [(897, 355, 900, 482), (0, 452, 37, 460)],   # the plate's frame; floor ruling across the platform's face
        'fill': [O22_FOREARM, O22_UPPER_ARM, O22_GHOST_FOOT, O22_STEP, O22_WEDGE, O22_HEEL, O22_MAN4, O22_ARM_F],
        'thin': [O22_ARROW, O22_VANE],
    },
    'odyssey-book-14': {
        'src': 'app/public/art/flaxman/odyssey-book-14.png',
        'erase': O14_SEAT_RULING + O14_GROUND + O14_SEA + [O14_STICK_IN],
        'fill': [O14_SEAT, O14_STICK, O14_FOLD, O14_CORNER, O14_PLEAT, O14_STAFF_TIP],
        'close': [O14_SOLE, O14_CALF],
        'open': [O14_LEGS, O14_WEDGE, O14_BY_STAFF] + O14_ABOVE_GROUND,
    },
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


def slant(mask: np.ndarray, length: int, way: int) -> np.ndarray:
    """Pixels of `mask` that lie in a diagonal run of at least `length`; `way` 1 falls to the right, -1 to the left."""
    h, w = mask.shape
    pad = np.zeros((h + 2 * length, w + 2 * length), dtype=bool)
    pad[length:length + h, length:length + w] = mask
    out = np.zeros_like(mask)
    for start in range(length):
        whole = np.ones_like(mask)
        for i in range(length):
            d = i - start
            whole &= pad[length + d:length + d + h, length + way * d:length + way * d + w]
        out |= whole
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


def cut(alpha: np.ndarray, hatch=(), holes=(), erase=(), faint=(), unrule=(), close=(), open=(), fill=()):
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
    # UNRULE outlines: ruling as dark as the contours, on a shape that stays (a
    # horse in shadow, a far leg, a cloud's dark side). The ruled strokes go;
    # the drawing they cross stays.
    drawn = alpha > 40
    steep = runs(drawn, 5, axis=0) | slant(drawn, 5, 1) | slant(drawn, 5, -1)
    for poly in unrule:
        rubbed |= grow(strokes(drawn, outline(alpha.shape, poly), 9), 1) & ~steep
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
    line, body = cut(alpha, **{k: cfg[k] for k in ('hatch', 'holes', 'erase', 'faint', 'unrule', 'close', 'open', 'fill') if k in cfg})
    # KEEP outlines: loose ink that is picture (a starry sky, the rays of a glory). It comes back as line once
    # the bodies are found, whatever an erase outline took for the flood's sake, and stays though it touches no body.
    picture = np.zeros(alpha.shape, dtype=bool)
    for poly in cfg.get('keep', ()):
        picture |= outline(alpha.shape, poly)
    picture[[0, 1, -2, -1]] = picture[:, [0, 1, -2, -1]] = False   # not the scan's frame along the plate's edge
    picture &= ~grow(body, 2)                    # nor ink taken off a body
    line = np.where(picture, alpha, line)
    ink = line > 40
    solid = shrink(body, 3)                      # the bodies without the loose lines
    keep = attached(ink | body, solid) | (ink & picture)
    if 'loose' in cfg:
        below = np.zeros_like(ink)
        below[cfg['loose']:] = True
        keep |= marks(ink & below, SPECK)
    near = grow(solid, 4)                        # a body and the contour round it
    flesh = np.array(as_img(shrink(body, 1)).filter(ImageFilter.GaussianBlur(0.8)), dtype=float)
    figure = np.maximum(flesh * (1 - line / 255.0) * near, line * ~near) * grow(keep, 1)
    # THIN outlines: a spear shaft or a sword's point where it crosses the field, too narrow to hold as a body
    # (nothing under 7 px wide does). Solid for its whole width, the two engraved edges included. Drawn at four
    # times the size and brought down, so a slanting edge comes out straight and not in steps.
    if 'thin' in cfg:
        shaft = Image.new('L', (alpha.shape[1] * 4, alpha.shape[0] * 4), 0)
        for poly in cfg['thin']:
            big = [(x * 4 + 2, y * 4 + 2) for x, y in poly]
            ImageDraw.Draw(shaft).polygon(big, fill=255)
            ImageDraw.Draw(shaft).line(big + big[:1], fill=255, width=4, joint='curve')   # half a pixel out, each side
        figure = np.maximum(figure, np.array(shaft.resize((alpha.shape[1], alpha.shape[0]), Image.BOX), dtype=float))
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
    save(figure, name, quality=74)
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
