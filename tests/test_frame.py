import cv2
import numpy as np
import pytest

from clipper import frame, media

HD = (0, 0, 1920, 1080)


def noise(n=16, h=540, w=960, seed=1):
    world = np.random.default_rng(seed).integers(40, 200, (h // 24, (w + 40 * n) // 24, 3)).astype(np.uint8)
    world = cv2.resize(world, (w + 40 * n, h), interpolation=cv2.INTER_CUBIC)
    return np.stack([world[:, 40 * i:40 * i + w] for i in range(n)])


def camera(h, w, n=16):
    room = cv2.resize(np.random.default_rng(2).uniform(50, 120, (5, 5)), (w, h), interpolation=cv2.INTER_CUBIC)
    grain = np.random.default_rng(3).normal(0, 2.5, (n, h, w, 3))
    return (room[None, ..., None] + grain).clip(0, 255).astype(np.uint8)


def inside(crop, area, slack=1.5):
    x, y, w, h = crop
    return x >= area[0] - slack and y >= area[1] - slack and x + w <= area[0] + area[2] + slack and y + h <= area[1] + area[3] + slack


def overlap(a, b):
    return max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))


@pytest.mark.parametrize("cam", [(640, 330, 288, 176), (0, 0, 256, 144), (30, 380, 170, 150)])
def test_a_square_cornered_facecam_is_found_without_any_gameplay(cam):
    x, y, w, h = cam
    stills = noise()
    stills[:, y:y + h, x:x + w] = camera(h, w)
    stills[:, y:y + 3, x:x + w] = stills[:, y + h - 3:y + h, x:x + w] = 235
    stills[:, y:y + h, x:x + 3] = stills[:, y:y + h, x + w - 3:x + w] = 235
    face = (x + w * 0.4, y + h * 0.25, h * 0.32, h * 0.42)
    found = frame.facecam(stills, face).box
    assert inside(found, cam) and np.abs(np.subtract(found, cam)).max() <= 8


def ringed(stills, x=150, y=150, r=120):
    for s in stills:
        cv2.circle(s, (x, y), r, (90, 80, 80), -1)
        cv2.circle(s, (x, y), r, (240, 240, 240), 4)
    return stills


def test_a_round_facecam_gives_a_box_that_stays_inside_the_circle():
    cam = frame.facecam(ringed(noise()), (110, 100, 80, 100))
    x, y, w, h = cam.box
    corners = np.array([(x, y), (x + w, y), (x, y + h), (x + w, y + h)])
    assert np.hypot(*(corners - 150).T).max() <= 124
    assert w > 150 and inside((34, 34, 232, 232), cam.covers, slack=6)


def test_a_round_camera_floats_over_the_whole_height_of_the_game():
    seen = frame.view(ringed(noise()), sitting(110, 100, 80, 100))
    game, disc = seen["crops"]
    assert seen["layout"] == "cam_float" and frame.height(game) == pytest.approx(1920, abs=4) and overlap(game, (30, 30, 240, 240)) == 0
    assert disc[2] == disc[3] and 210 < disc[2] <= 240 and abs(disc[0] + disc[2] / 2 - 150) < 6
    assert min(seen["title"], seen["text"]) - 90 > frame.DISC[1] + frame.DISC[2]


def test_a_round_camera_over_slides_gets_a_panel_of_its_own():
    seen = frame.view(ringed(slide(), 130, 400, 110), sitting(95, 350, 70, 90, 12))
    assert seen["layout"] in ("cam_top", "cam_under")
    assert sum(map(frame.height, seen["crops"])) == pytest.approx(1920, abs=6)


def test_a_line_of_text_under_the_camera_is_not_taken_for_its_edge():
    stills = np.zeros((16, 540, 960, 3), np.uint8)
    stills[:, 0:124, 796:] = camera(124, 164)
    stills[:, 60:124, 870:] = stills[:, 60:124, 870:] * np.linspace(1, 0.03, 64)[None, :, None, None]
    for y in (145, 160):
        cv2.putText(stills[0], "@someone@mastodon.social", (800, y), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1)
    stills[:, 124:] = stills[0, 124:]
    x, y, w, h = frame.facecam(stills, (860, 45, 32, 42)).box
    assert abs(y + h - 124) <= 6 and abs(x - 796) <= 6


def test_a_dark_jumper_beside_a_window_does_not_hide_where_the_camera_ends():
    stills = np.zeros((16, 540, 960, 3), np.uint8)
    stills[:, 0:124, 796:] = camera(124, 164)
    stills[:, 60:124, 846:] = stills[:, 60:124, 846:] * np.linspace(1, 0.02, 64)[None, :, None, None]
    stills[:, :, 740:777], stills[:, 6:34, 740:796] = 34, 215
    for y in (146, 160, 174):
        cv2.putText(stills[0], "@someone@mastodon.social", (800, y), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1)
    stills[:, 124:] = stills[0, 124:]
    x, y, w, h = frame.facecam(stills, (858, 45, 32, 42), False).box
    assert abs(x - 796) <= 6 and abs(y + h - 124) <= 6


def test_a_plain_wall_behind_somebody_still_belongs_to_the_camera():
    stills = noise()
    stills[:, 60:194, 700:940] = camera(134, 240)
    stills[:, 60:194, 700:770] = np.linspace(74, 78, 134)[None, :, None, None]
    found = frame.facecam(stills, (800, 95, 60, 80), False).box
    assert np.abs(np.subtract(found, (700, 60, 240, 134))).max() <= 6


def test_a_camera_that_fades_into_a_dark_game_is_found():
    stills = noise() // 8
    fade = np.zeros((540, 960))
    fade[12:138, 710:944] = 1
    fade = cv2.blur(fade, (9, 9))[8:142, 706:948, None]
    stills[:, 8:142, 706:948] = stills[:, 8:142, 706:948] * (1 - fade) + camera(134, 242) * fade
    found = frame.facecam(stills, (786, 42, 72, 95), False).box
    assert inside((706, 8, 242, 134), found, slack=16) and inside(found, (706, 8, 242, 134), slack=8)


def test_a_camera_without_any_outline_is_still_told_from_the_game():
    stills = noise()
    stills[:, 380:540, 760:900] = camera(160, 140)
    seen = np.tile([800.0, 410.0, 46.0, 60.0], (16, 1))
    x, y, w, h = frame.cutout(stills, seen).box
    assert inside((800, 410, 46, 60), (x, y, w, h)) and x > 700 and y > 340


def test_a_busy_wall_behind_somebody_is_not_a_round_camera():
    wall = np.random.default_rng(5).integers(40, 200, (540, 960, 3)).astype(np.uint8)
    assert frame.facecam(np.stack([wall] * 16), (430, 200, 80, 100)) is None


def test_a_ring_that_does_not_go_round_the_face_is_not_its_camera():
    assert frame.facecam(ringed(noise(), 200, 240, 100), (160, 80, 80, 100)) is None


def test_no_facecam_is_invented_around_a_person_in_a_room():
    assert frame.facecam(noise(), (430, 200, 80, 100)) is None


@pytest.mark.parametrize("face", [(1300, 300, 260, 360), (40, 80, 200, 280), (900, 500, 90, 120)])
def test_one_speaker_fills_the_frame_with_the_face_in_view(face):
    crop = frame.portrait(HD, face, 9 / 16, 0.3)
    assert inside(crop, HD) and crop[2] / crop[3] == pytest.approx(9 / 16, abs=0.01)
    assert inside(face, crop, slack=2)


def test_the_eyes_sit_above_the_middle_when_there_is_room():
    face = (900, 420, 150, 200)
    x, y, w, h = frame.portrait(HD, face, 9 / 16, 0.3)
    assert 0.33 < (420 + 0.45 * 200 - y) / h < 0.47


@pytest.mark.parametrize("cam", [(0, 0, 480, 270), (1440, 810, 480, 270), (0, 700, 640, 380), (700, 0, 520, 300)])
def test_gameplay_never_shows_the_camera_a_second_time(cam):
    crop = frame.beside(HD, cam, 1080 / 1312)
    assert overlap(crop, cam) == 0 and inside(crop, HD)
    assert crop[2] / crop[3] == pytest.approx(1080 / 1312, abs=0.01)


def test_gameplay_stays_centred_when_the_camera_is_out_of_the_way():
    x, y, w, h = frame.beside(HD, (0, 0, 480, 270), 1080 / 1312)
    assert x + w / 2 == pytest.approx(960, abs=2) and h == 1080


def test_panels_fill_the_whole_tall_frame():
    crops = frame.over_under(HD, frame.Cam((0, 0, 480, 270), (0, 0, 480, 270), None), (190, 60, 90, 120))
    assert sum(frame.height(c) for c in crops) == pytest.approx(1920, abs=4)
    assert 540 <= frame.height(crops[0]) <= 700


def test_two_people_are_stacked_in_the_order_they_sit():
    right, left = (1500, 300, 200, 260), (300, 280, 200, 260)
    top, bottom = frame.stack(HD, [right, left])
    assert inside(left, top) and inside(right, bottom)
    assert frame.height(top) + frame.height(bottom) == pytest.approx(1920, abs=4)
    assert overlap(top, right) == 0 and overlap(bottom, left) == 0


def test_the_crop_holds_still_while_the_speaker_only_sways():
    t = np.arange(0, 10, 0.25)
    start, moves = frame.follow(t, 900 + 110 * np.sin(t), 120)
    assert moves == [] and abs(start - 900) < 30


def test_the_crop_moves_once_when_the_speaker_changes_place():
    t = np.arange(0, 10, 0.25)
    start, moves = frame.follow(t, np.where(t < 5, 500.0, 1200.0), 120)
    assert abs(start - 500) < 5 and len(moves) == 1
    assert abs(moves[0][0] - 4.65) < 0.4 and abs(moves[0][1] - 1200) < 5


def test_the_face_never_leaves_the_crop_however_the_speaker_moves():
    t = np.arange(0, 20, 0.25)
    walk = 960 + 500 * np.sin(t / 3)
    start, moves = frame.follow(t, walk, 120)
    held = np.array([([start] + [x for at, x in moves if at + 0.35 <= s])[-1] for s in t])
    assert np.abs(held - walk).max() < 260 and len(moves) < 14


def sitting(x, y, w, h, n=16):
    return [np.array([[x, y, w, h]], np.float32) for _ in range(n)]


def both(*seen):
    return [np.concatenate(s) for s in zip(*seen)]


def test_a_quick_lean_to_one_side_is_not_chased():
    t = np.arange(48) / 4
    assert frame.follow(t, np.where((t > 5) & (t < 6.1), 900.0, 500.0), 120)[1] == []


def test_the_crop_does_not_shuffle_by_a_few_pixels():
    t = np.arange(80) / 4
    assert frame.follow(t, np.where(t < 10, 500 + 100 * np.sin(t), 535 + 90 * np.sin(t)), 110)[1] == []


def test_people_are_told_apart_and_passers_by_are_ignored():
    a, b = sitting(100, 100, 80, 100), sitting(700, 120, 80, 100)
    walker = [np.array([[20 * i, 300, 30, 38]], np.float32) if i < 4 else np.zeros((0, 4), np.float32) for i in range(16)]
    assert len(frame.people(both(a, b, walker))) == 2


def test_somebody_who_changes_seats_is_still_one_person():
    before, after = sitting(100, 100, 80, 100, 8), sitting(640, 110, 84, 104, 8)
    (index, boxes), = frame.people(before + after)
    assert index == list(range(16)) and boxes[0][0] == 100 and boxes[-1][0] == 640
    seen = frame.view(np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16), before + after)
    assert seen["layout"] == "full" and len(seen["crops"]) == 1 and len(seen["moves"]) == 1


def test_a_person_who_walks_across_is_one_person():
    walk = [np.array([[100 + 40 * i, 200, 80, 100]], np.float32) for i in range(16)]
    assert len(frame.people(walk)) == 1


@pytest.mark.parametrize("faces, layout, panels", [
    (sitting(420, 150, 120, 160), "full", 1),
    (both(sitting(150, 150, 110, 150), sitting(720, 150, 110, 150)), "stack", 2),
    (both(sitting(380, 150, 90, 120), sitting(500, 160, 90, 120)), "full", 1),
])
def test_the_layout_follows_who_is_in_the_picture(faces, layout, panels):
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16)
    seen = frame.view(room, faces)
    assert seen["layout"] == layout and len(seen["crops"]) == panels


def test_a_tiny_portrait_in_a_game_is_not_somebody_to_frame():
    stills = noise()
    stills[:, 8:42, 253:310] = camera(34, 57)
    seen = frame.view(stills, sitting(274, 15, 12, 15))
    x, y, w, h = seen["crops"][0]
    assert seen["layout"] == "full" and seen["faces"] == 0 and x + w / 2 == pytest.approx(480, abs=4)


def test_two_people_in_one_camera_share_its_panel():
    seen = frame.view(filmed(noise()), both(sitting(680, 380, 60, 76), sitting(830, 375, 60, 76)))
    x, y, w, h = seen["crops"][0]
    assert seen["layout"] == "cam_top" and x <= 680 and x + w >= 890


def test_two_small_cameras_over_a_game_leave_room_for_the_game():
    stills = filmed(noise())
    stills[:, 330:506, 40:328] = stills[:, 330:506, 640:928]
    seen = frame.view(stills, both(sitting(740, 370, 60, 76), sitting(140, 370, 58, 72)))
    assert seen["layout"] == "cam_top" and overlap(seen["crops"][1], KNOWN.box) < 0.03 * 288 * 176


def test_a_dark_game_still_counts_as_moving_and_a_change_of_slide_does_not():
    assert frame.restless((noise() * 0.06).astype(np.uint8))
    assert not frame.restless(np.concatenate([page([330]), 255 - slide()]))


def test_a_decorated_border_round_a_game_is_cropped_away():
    stills = noise()
    border = np.ones((540, 960), bool)
    border[17:522, 31:929] = False
    stills[:, border] = (60, 40, 10)
    seen = frame.view(stills, NOBODY, always=lambda: frame.Fixed(border, border))
    assert inside(seen["crops"][0], (31, 17, 898, 505)) and seen["crops"][0][3] > 495


def test_a_tall_clip_is_left_alone():
    tall = noise(8, 960, 540)
    seen = frame.view(tall, [np.zeros((0, 4), np.float32)] * 8)
    assert seen["layout"] == "as_is" and seen["crops"][0] == pytest.approx([0, 0, 540, 960], abs=2)


def test_black_bars_are_never_part_of_the_picture():
    boxed = noise(8)
    boxed[:, :, :200] = boxed[:, :, 760:] = 0
    for crop in frame.view(boxed, [np.zeros((0, 4), np.float32)] * 8)["crops"]:
        assert inside(crop, (200, 0, 560, 540))


def page(columns, size=0.42, words="let value = read();"):
    img = np.full((540, 960, 3), 24, np.uint8)
    for y in range(40, 520, round(52 * size)):
        for x in columns:
            cv2.putText(img, words, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, (220, 220, 220), 1)
    return np.stack([img] * 12)


def slide(columns=(30, 340, 640)):
    return page(columns, 1.1, "Growth 40%")


def test_a_narrow_column_of_text_fills_the_frame():
    seen = frame.view(page([330]), [np.zeros((0, 4), np.float32)] * 12)
    x, y, w, h = seen["crops"][0]
    assert seen["layout"] == "full" and x <= 330 and x + w >= 470


def test_wide_text_is_kept_whole_instead_of_cut():
    seen = frame.view(slide(), [np.zeros((0, 4), np.float32)] * 12)
    x, y, w, h = seen["crops"][0]
    assert seen["layout"] == "fit" and w > 0.75 * 960


def test_words_on_screen_keep_clear_of_the_face():
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16)
    seen = frame.view(room, sitting(420, 150, 120, 160))
    x, y, w, h = seen["crops"][0]
    face_bottom = (150 + 160 - y) * 1080 / w
    assert seen["text"] - 90 > face_bottom - 40 and 288 <= seen["title"] <= 1248


def test_a_low_face_is_lifted_by_going_a_little_closer():
    low = (900, 560, 230, 330)
    x, y, w, h = frame.portrait(HD, low, 9 / 16, 0.3)
    assert inside((x, y, w, h), HD) and h < 1000 and y + h == pytest.approx(1080, abs=1)


def test_captions_go_under_a_low_chin_and_the_title_stays_on_top():
    places = frame.words_at([(600, 220, 484, 860)], [(780, 400, 260, 350)])
    chin = (750 - 220) * 1080 / 484
    assert chin + 90 < places["text"] <= 1350 and places["title"] < 400


def test_a_title_moves_down_when_the_face_fills_the_top():
    assert frame.words_at([(600, 0, 608, 1080)], [(700, 60, 420, 560)])["title"] > 1100


def test_captions_over_a_speaker_under_a_screen_sit_on_the_camera_not_on_the_text():
    crops = [(0, 0, 640, 640), (800, 0, 218, 170)]
    seam = frame.height(crops[0])
    places = frame.words_at(crops, [(880, 60, 45, 58)], "cam_under")
    assert seam + 80 <= places["text"] < seam + 200


def test_captions_stay_between_the_panels_when_they_only_brush_the_chin():
    crops, face = [(0, 0, 400, 225), (380, 236, 380, 461)], (150, 90, 90, 106)
    assert frame.words_at(crops, [face])["text"] == frame.height(crops[0])


def test_code_beside_a_camera_fills_the_rest_of_the_frame():
    stills = page([330])
    stills[:, 0:124, 796:] = camera(124, 164, 12)
    seen = frame.view(stills, sitting(860, 45, 32, 42, 12))
    assert seen["layout"] == "cam_top" and sum(map(frame.height, seen["crops"])) == pytest.approx(1920, abs=6)
    x, y, w, h = seen["crops"][1]
    assert x <= 330 and x + w >= 470 and overlap(seen["crops"][1], (796, 0, 164, 124)) == 0


def test_a_wide_slide_is_kept_whole_above_the_speaker():
    stills = slide((30, 340))
    stills[:, 360:540, 760:960] = camera(180, 200, 12)
    seen = frame.view(stills, sitting(830, 410, 55, 72, 12))
    x, y, w, h = seen["crops"][0]
    assert seen["layout"] == "cam_under" and x <= 30 and x + w >= 540
    assert sum(map(frame.height, seen["crops"])) == pytest.approx(1920, abs=6)


def test_small_print_is_enlarged_until_it_can_be_read_even_if_some_is_lost():
    x, y, w, h = frame.view(page([20, 200, 400, 600, 780]), [np.zeros((0, 4), np.float32)] * 12)["crops"][0]
    assert 8 * 1080 / w > 16


def test_what_never_changes_in_the_whole_clip_does_not_steer_the_crop():
    now, always = page([330, 640, 800]), page([640, 800])[0]
    x, y, w, h = frame.view(now, [np.zeros((0, 4), np.float32)] * 12, always=lambda: frame.Fixed(frame.edges(always), None))["crops"][0]
    assert x <= 330 and x + w >= 470 and w < 420


def test_the_edges_of_a_screen_crop_fall_beside_the_words_and_not_through_them():
    still = page([12], 0.42, "let value = read(); let next = parse(value); let last = send(next);")[0]
    cv2.putText(still, "Somebody codes a bot. Say hi!", (40, 470), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    still[420:440] = still[480:500] = 24
    x, y, w, h = frame.tidy(still, [24, 8, 460, 460], [0, 0, 960, 540], None)
    assert x <= 11 and w == h and w > 380
    assert (still[y + h - 1, x:x + w] == 24).all() and (y == 0 or (still[y, x:x + w] == 24).all())


def test_a_tidier_crop_never_takes_in_the_camera():
    still = page([12, 300])[0]
    x, y, w, h = frame.tidy(still, [100, 40, 400, 400], [0, 0, 960, 540], (505, 40, 200, 150))
    assert overlap((x, y, w, h), (505, 40, 200, 150)) < 0.03 * 30000


def test_the_outline_drawn_round_a_camera_stays_out_of_its_panel():
    x, y, w, h = KNOWN.box
    for seen in (frame.view(filmed(noise()), sitting(740, 370, 60, 76)), frame.view(filmed(slide()[:1].repeat(16, 0)), sitting(740, 370, 60, 76))):
        panel = min(seen["crops"], key=lambda c: c[2])
        assert seen["layout"] in ("cam_top", "cam_under") and inside(panel, (x + 3, y + 3, w - 6, h - 6), slack=0)


def test_a_border_round_the_camera_is_not_left_in_the_corner_of_the_game():
    x, y, w, h = KNOWN.box
    for stills in (noise(12), page([20, 200, 400, 600, 780])):
        stills[:, y - 5:y + h + 5, x - 5:x + w + 5] = 0
        seen = frame.view(filmed(stills), sitting(740, 370, 60, 76, 12), known=[KNOWN])
        assert overlap(max(seen["crops"], key=lambda c: c[2]), (x - 5, y - 5, w + 10, h + 10)) < 0.01 * w * h


@pytest.mark.parametrize("stills", [noise(12), noise(1).repeat(12, 0)])
def test_the_black_space_round_a_game_window_is_left_out(stills):
    stills = stills.copy()
    stills[:, :70] = stills[:, :, 850:] = 0
    stills[:, 4:177, 700:958] = camera(173, 258, 12)
    seen = frame.view(stills, sitting(800, 35, 58, 80, 12))
    assert seen["layout"].startswith("cam") and inside(max(seen["crops"], key=lambda c: c[2]), (0, 70, 850, 470))


def test_a_camera_in_the_very_corner_stays_out_of_the_screen_panel():
    stills, corner = page([20, 200, 400, 600, 780]), (0, 0, 240, 180)
    stills[:, 0:180, 0:240] = camera(180, 240, 12)
    seen = frame.view(stills, sitting(90, 50, 60, 80, 12), known=[frame.Cam(corner, corner, (90, 50, 60, 80))])
    assert overlap(max(seen["crops"], key=lambda c: c[2]), corner) < 0.01 * 240 * 180


def test_the_empty_part_of_a_black_terminal_is_not_a_bar():
    stills = np.zeros((8, 540, 960, 3), np.uint8)
    stills[:, 20:120, 30:500] = 200
    assert frame.picture(stills) == [0, 0, 960, 540]


def test_a_screen_too_wide_to_miss_the_camera_uses_the_best_crop_that_does():
    stills = page([20, 200, 400, 600, 780])
    stills[:, 200:380, 380:580] = camera(180, 200, 12)
    seen = frame.view(stills, sitting(450, 250, 55, 72, 12))
    assert all(overlap(c, (380, 200, 200, 180)) < 0.05 * 36000 for c in seen["crops"] if c[2] > 200)


def test_words_go_where_the_face_is_least_of_the_time():
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16)
    high, low = (400, 120, 125, 170), (400, 260, 125, 170)
    assert frame.view(room, sitting(*low, 13) + sitting(*high, 3))["text"] < 600
    assert frame.view(room, sitting(*high, 13) + sitting(*low, 3))["text"] > 1000


def test_a_face_that_stays_near_one_side_keeps_some_room():
    face = (400, 120, 125, 170)
    seen = sitting(*face, 20) + sitting(500, 120, 125, 170, 6)
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 26)
    shot = frame.view(room, seen)
    (x, _, w, _), moves = shot["crops"][0], shot["moves"]
    for at, box in enumerate(seen):
        left = [x, *(to for t, to in moves if t + 0.35 <= at / 4)][-1]
        assert min(box[0, 0] - left, left + w - box[0, 0] - box[0, 2]) > 0.07 * w


def test_a_small_recording_is_not_enlarged_further(tmp_path):
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=3", tmp_path / "small.mp4")
    small = media.probe(tmp_path / "small.mp4")
    assert frame.closest(small) == 1 and frame.closest(small | {"width": 1280, "height": 720}) < 1.3 and frame.closest(small | {"width": 1920, "height": 1080}) == 1.5
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16)
    assert frame.view(room, sitting(420, 150, 60, 80), zoom=1)["crops"][0][3] > 535


KNOWN = frame.Cam((640, 330, 288, 176), (640, 330, 288, 176), (740, 370, 60, 76))
NOBODY = [np.zeros((0, 4), np.float32)] * 16


def filmed(stills):
    x, y, w, h = KNOWN.box
    stills[:, y:y + h, x:x + w] = camera(h, w, len(stills))
    stills[:, y:y + 3, x:x + w] = stills[:, y + h - 3:y + h, x:x + w] = 235
    stills[:, y:y + h, x:x + 3] = stills[:, y:y + h, x + w - 3:x + w] = 235
    return stills


def test_a_camera_found_elsewhere_in_the_clip_is_used_when_its_edges_are_unclear():
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16)
    face = sitting(740, 370, 60, 76)
    assert frame.view(room, face)["layout"] == "full"
    seen = frame.view(room, face, known=[KNOWN])
    assert seen["layout"].startswith("cam") and len(seen["crops"]) == 2


def test_the_camera_stays_a_panel_while_its_face_looks_away():
    seen = frame.view(filmed(noise()), NOBODY, known=[KNOWN])
    assert seen["layout"] == "cam_top" and overlap(seen["crops"][1], KNOWN.box) < 0.03 * 288 * 176


def test_the_streamer_stays_while_looking_away_even_if_the_game_shows_a_face():
    seen = frame.view(filmed(noise()), sitting(*BOOTH.face), known=[KNOWN, BOOTH])
    assert seen["layout"] == "cam_top" and inside(seen["crops"][0], KNOWN.box)


def test_a_call_keeps_both_people_when_one_looks_away():
    stills, people = np.full((16, 540, 960, 3), 30, np.uint8), []
    for x in (20, 500):
        stills[:, 140:400, x:x + 440] = camera(260, 440)
        people.append(frame.Cam((x, 140, 440, 260), (x, 140, 440, 260), (x + 180, 200, 70, 90)))
    seen = frame.view(stills, sitting(*people[0].face), known=people)
    assert seen["layout"] == "stack" and all(inside(c, k.box) for c, k in zip(seen["crops"], people))


def test_a_call_with_many_people_shows_three_at_most():
    stills, people = np.full((16, 540, 960, 3), 30, np.uint8), []
    for x, y in ((20, 10), (490, 10), (20, 275), (490, 275)):
        stills[:, y:y + 250, x:x + 450] = camera(250, 450)
        people.append(frame.Cam((x, y, 450, 250), (x, y, 450, 250), (x + 190, y + 60, 70, 90)))
    assert len(frame.view(stills, sitting(*people[0].face), known=people)["crops"]) == 3


def test_a_camera_that_was_switched_off_is_forgotten():
    assert frame.view(noise(), NOBODY, known=[KNOWN])["layout"] == "full"


def test_another_box_in_the_same_spot_is_not_the_camera():
    wider = frame.Cam((560, 280, 400, 260), (560, 280, 400, 260), KNOWN.face)
    assert frame.view(filmed(noise()), NOBODY, known=[wider])["layout"] == "full"


def test_a_clip_shown_in_between_is_told_apart_from_the_camera():
    pictures = np.concatenate([filmed(noise()), noise(seed=9), filmed(noise(seed=4))])
    assert frame.appears(pictures, sitting(740, 370, 60, 76) + NOBODY + NOBODY, KNOWN).tolist() == [True] * 16 + [False] * 16 + [True] * 16


def test_a_flash_across_the_screen_does_not_count_as_the_camera_leaving():
    pictures = filmed(noise())
    pictures[7:9] = 255
    assert frame.appears(pictures, sitting(740, 370, 60, 76), KNOWN).all()


def test_a_shot_changes_exactly_where_an_inserted_clip_starts_and_ends():
    there = np.array([True] * 20 + [False] * 20 + [True] * 20)
    assert frame.scenes(10, 25, [12.0, 15.1, 19.9, 22.0], there) == [15.1, 19.9]
    assert frame.scenes(10, 25, [], there) == [15, 20]


def test_cuts_too_quick_to_follow_are_skipped():
    assert frame.scenes(10, 20, [10.3, 12.0, 12.4, 13.0, 19.7], np.zeros(40, bool)) == [12.0, 13.0]


@pytest.mark.parametrize("stills", [noise(), page([330]).repeat(2, 0)[:16]])
def test_the_camera_goes_where_the_pick_asks_for_it(stills):
    face, cam = sitting(740, 370, 60, 76), KNOWN.box
    top, under = (frame.view(filmed(stills.copy()), face, want, known=[KNOWN]) for want in ("cam_top", "cam_under"))
    assert top["layout"] == "cam_top" and inside(top["crops"][0], cam) and overlap(top["crops"][1], cam) < 0.03 * cam[2] * cam[3]
    assert under["layout"] == "cam_under" and inside(under["crops"][1], cam) and overlap(under["crops"][0], cam) < 0.03 * cam[2] * cam[3]


def test_a_layout_that_needs_a_camera_falls_back_when_there_is_none():
    for stills, seen in ((noise(), NOBODY), (page([330]), NOBODY[:12]), (page([330]), sitting(420, 150, 120, 160, 12))):
        made = frame.view(stills, seen, "cam_float", known=[])
        assert made["layout"] in ("full", "fit") and len(made["crops"]) == 1


def test_a_wide_slide_fills_the_frame_when_the_pick_asks_for_that():
    assert frame.view(slide(), NOBODY[:12], "full")["layout"] == "full"


def test_fit_keeps_the_whole_picture_between_the_words():
    made = frame.view(noise(), sitting(420, 150, 120, 160), "fit")
    assert made["layout"] == "fit" and made["crops"] == [[0, 0, 960, 540]]
    assert made["title"] < 960 - 304 < 960 + 304 < made["text"]


def test_one_clip_keeps_its_camera_in_one_place():
    top, under, full = ([{"layout": name}] for name in ("cam_top", "cam_under", "full"))
    assert frame.usual_place([under, top, full, under]) == "cam_under"
    assert frame.usual_place([top, under]) == "cam_top"
    assert frame.usual_place([full, full]) is None and frame.usual_place([top, top, full]) is None


def shot(lively, *cams, seen=None):
    return [{"lively": lively, "cams": list(cams), "seen": seen or [c.face for c in cams]}]


def moved(cam, by):
    return cam._replace(box=tuple(v + by for v in cam.box), covers=tuple(v + by for v in cam.covers))


RING = frame.Cam((50, 50, 120, 90), (30, 30, 180, 180), (80, 70, 60, 76))


def test_a_quiet_stretch_of_a_game_is_framed_like_the_rest_of_it():
    assert frame.agree([shot(True, KNOWN), shot(False, KNOWN), shot(True, KNOWN), shot(True)]) == ([KNOWN], True)


def test_the_whole_clip_votes_on_where_its_camera_is():
    wrong = frame.Cam((620, 330, 308, 205), (620, 330, 308, 205), KNOWN.face)
    assert frame.agree([shot(False, wrong), shot(False, KNOWN), shot(False, moved(KNOWN, 2)), shot(False)])[0] == [KNOWN]


BOOTH = frame.Cam((20, 220, 270, 160), (20, 220, 270, 160), (100, 250, 80, 100))


def test_the_person_filming_themselves_comes_before_a_face_in_the_game():
    assert frame.agree([shot(False, BOOTH, KNOWN), shot(False, KNOWN), shot(False, KNOWN, BOOTH)])[0] == [KNOWN, BOOTH]
    both = [np.array([KNOWN.face, BOOTH.face], np.float32)] * 16
    panel = frame.view(filmed(noise()), both, known=[KNOWN, BOOTH])["crops"][0]
    assert inside(panel, KNOWN.box)


def test_of_several_similar_finds_the_most_typical_one_is_used():
    odd = frame.Cam((640, 330, 300, 200), (640, 330, 300, 200), (740, 370, 70, 90))
    assert frame.agree([shot(False, odd), shot(False, KNOWN), shot(False, moved(KNOWN, 1)), shot(False, KNOWN)])[0] == [KNOWN]


def test_a_ring_seen_only_once_in_a_long_clip_was_somebodys_head():
    assert frame.agree([shot(False, RING), shot(False), shot(False), shot(False)])[0] == []
    assert frame.agree([shot(True, RING)])[0] == [RING]


def test_a_portrait_the_size_of_a_stamp_is_never_the_camera():
    stamp = frame.Cam((459, 230, 78, 78), (459, 230, 78, 78), (470, 240, 40, 50))
    assert frame.agree([shot(False, KNOWN, stamp)] * 4)[0] == [KNOWN]


def test_a_box_that_most_looks_at_the_same_face_miss_is_not_a_camera():
    plain = shot(False, seen=[KNOWN.face])
    assert frame.agree([shot(False, KNOWN), plain, plain])[0] == []
    assert frame.agree([shot(False, KNOWN), shot(False, KNOWN), plain])[0] == [KNOWN]


def test_the_same_box_found_twice_counts_even_when_more_looks_miss_it():
    plain = [shot(False, seen=[KNOWN.face])]
    assert frame.agree([shot(False, KNOWN)] * 2 + plain * 3)[0] == [KNOWN]
    assert frame.agree([shot(False, KNOWN)] * 2 + plain * 5)[0] == []


def test_lines_on_a_wall_that_almost_make_a_box_are_not_a_camera():
    room = np.stack([cv2.GaussianBlur(noise(1)[0], (0, 0), 30)] * 16)
    for spot in ((200, 6, 400, 9), (200, 236, 308, 239), (200, 6, 203, 162), (514, 6, 517, 185)):
        cv2.rectangle(room[0], spot[:2], spot[2:], (20, 20, 20), -1)
    assert frame.facecam(np.stack([room[0]] * 16), (286, 82, 110, 130), False) is None


def test_a_rejected_camera_is_not_found_again():
    seen = frame.view(ringed(noise()), sitting(110, 100, 80, 100), known=[])
    assert seen["layout"] == "full" and seen["cams"] == []


def test_a_long_clip_is_looked_at_in_places_nobody_picked():
    looks = frame.scouts({"duration": 300})
    assert len(looks) == 6 and all(0 <= a < b <= 300 and b - a == 6 for a, b in looks) and looks[-1][0] > 200
    assert len(frame.scouts({"duration": 40})) == 3 and frame.scouts({"duration": 9}) == []


def test_faces_are_found_from_a_folder_with_an_accent_in_its_name(tmp_path, monkeypatch):
    (tmp_path / "José" / "models").mkdir(parents=True)
    for model in (frame.SHARED / "models").glob("*.onnx"):
        (tmp_path / "José" / "models" / model.name).write_bytes(model.read_bytes())
    monkeypatch.setattr(frame, "SHARED", tmp_path / "José")
    assert len(frame.detect(noise(2))) == 2


def test_a_speaker_in_a_large_box_over_a_moving_background_is_not_a_webcam():
    stills = noise()
    stills[:, 60:480, 170:790] = camera(420, 620)
    seen = frame.view(stills, sitting(430, 180, 90, 120))
    assert seen["cams"] == [] and seen["layout"] == "full"


def test_a_recording_of_one_unchanging_page_can_be_framed(tmp_path):
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=30", "-f", "lavfi", "-i", "sine=440:d=30", "-vf", "select='eq(n,0)'", "-fps_mode", "vfr", tmp_path / "page.mp4")
    page = media.probe(tmp_path / "page.mp4")
    assert len(frame.frames(page, [{"start": 6, "end": 11, "layout": "auto"}])[0]) == 1
