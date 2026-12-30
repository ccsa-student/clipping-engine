import json
import os
import shutil
import sys
import threading
import time

import pytest

import clip
import preview
import stand_in
import studio
from clipper import media

asked_for = pytest.importorskip("playwright.sync_api", reason="these need: pip install playwright")
TITLE = ".moment.open input[placeholder=None]"
AGAIN = '.editor button:text-is("Make it again")'
COLOUR = """async () => {
  const film = document.querySelector(".clip video, .stage video:not([hidden])")
  if (!film) return document.querySelector(".phone")?.innerText
  const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true })
  film.muted = true
  film.play().catch(() => {})
  for (let i = 0; i < 80; i++) {
    await new Promise(done => setTimeout(done, 50))
    pen.drawImage(film, 0, 0, 4, 4)
    const [r, , b, a] = pen.getImageData(1, 1, 1, 1).data
    if (a && r + b > 100) return r > b ? "red" : "blue"
  }
  return "nothing drawn"
}"""


@pytest.fixture(scope="module")
def browser():
    with asked_for.sync_playwright() as p:
        own = os.environ.get("STUDIO_BROWSER")
        for way in [{"executable_path": own}] if own else [{}, {"channel": "chrome"}, {"channel": "msedge"}]:
            try:
                found = p.chromium.launch(**way)
                break
            except asked_for.Error as no:
                why = str(no).splitlines()[0]
        else:
            if os.environ.get("CI"):
                pytest.fail(f"No browser to test the studio in. {why}")
            pytest.skip("no Chrome, Edge or Chromium here")
        yield found
        found.close()


@pytest.fixture(scope="session")
def filmed(tmp_path_factory):
    home = tmp_path_factory.mktemp("filmed")
    small = "-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8", "-b:v", "200k", "-f", "webm"
    try:
        media.ffmpeg("-f", "lavfi", "-i", "color=red:s=64x64:d=0.1", *small, home / "trial")
    except RuntimeError:
        small = "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-movflags", "+faststart", "-f", "mp4"
    media.ffmpeg("-f", "lavfi", "-i", f"color=red:s=320x180:r=30:d={stand_in.TURNS_BLUE}", "-f", "lavfi", "-i", f"color=blue:s=320x180:r=30:d={24 - stand_in.TURNS_BLUE}", "-filter_complex", "concat=n=2", *small, home / "talk.webm")
    for colour in ("red", "blue"):
        media.ffmpeg("-f", "lavfi", "-i", f"color={colour}:s=90x160:r=30:d=2", *small, home / f"{colour}.mp4")
    media.ffmpeg("-f", "lavfi", "-i", "color=red:s=90x160", "-frames:v", "1", home / "cover.jpg")
    return home


class Desk:
    def __init__(self, home, browser, port):
        self.home, self.browser, self.address, self.wrong = home, browser, f"http://localhost:{port}", []
        self.window = self.fresh()

    def fresh(self, **asked):
        return self.browser.new_context(**{"viewport": {"width": 1440, "height": 900}} | asked)

    def open(self, place="clips", window=None):
        page = (window or self.window).new_page()
        page.set_default_timeout(8000)
        page.on("pageerror", lambda e: self.wrong.append(str(e)))
        page.on("dialog", lambda d: (self.wrong.append(d.message), d.accept()))
        self.go(page, place)
        return page

    def go(self, page, place):
        page.goto(f"{self.address}/#/{place}")
        page.wait_for_selector("#page > *")

    def run(self, name="talk"):
        return studio.told(studio.RUNS / name)

    def change(self, name, picks):
        studio.change(name, {"picks": picks, "runners_up": []})
        self.idle()

    def idle(self):
        until(lambda: not studio.job.now()["running"])

    def records(self):
        return json.loads(studio.RECORDS.read_text("utf-8"))


def until(act, seconds=8):
    end = time.monotonic() + seconds
    while not (found := act()):
        assert time.monotonic() < end, "that never happened"
        time.sleep(0.03)
    return found


@pytest.fixture(scope="session")
def ready(tmp_path_factory, filmed):
    home = tmp_path_factory.mktemp("ready")
    for name in ("talk", "other"):
        clip.write(home / "runs" / name / "run.yaml", {"shape": "clips", "clips": [str(filmed / "talk.webm")]})
    shutil.copytree(filmed, home, dirs_exist_ok=True)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(stand_in, "HOME", home)
        for name in ("talk", "other"):
            stand_in.make(home / "runs" / name)
    return home


@pytest.fixture
def desk(tmp_path, monkeypatch, browser, ready):
    home = tmp_path / "home"
    shutil.copytree(ready, home)
    monkeypatch.setenv("STUDIO_HOME", str(home))
    for name, value in {"RUNS": home / "runs", "UPLOADS": home / "uploads", "RECORDS": home / "records.json", "ENGINE": [sys.executable, stand_in.__file__], "job": studio.Job()}.items():
        monkeypatch.setattr(studio, name, value)
    monkeypatch.setattr(clip, "PARTS", home / "parts")
    monkeypatch.setattr(preview, "FRAMED", {})
    server = studio.serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    made = Desk(home, browser, server.server_port)
    yield made
    for window in browser.contexts:
        window.close()
    studio.job.stop()
    server.shutdown()
    assert not made.wrong


def choose(page, name):
    page.click(f'.runs button:has-text("{name}")')
    page.wait_for_selector(f'.editor h2:text-is("{name}")')


def unfold(page):
    page.wait_for_selector(".moment")
    if not page.locator(".moment.open").count():
        page.locator(".opener").first.click()


def said(page, text):
    page.wait_for_function("text => document.querySelector('#notice').innerText.includes(text)", arg=text)


def test_edits_are_there_after_leaving_the_page_and_after_loading_it_again(desk):
    page = desk.open()
    choose(page, "Talk")
    unfold(page)
    page.fill(TITLE, "My edit")
    page.keyboard.press("Tab")
    page.click('#bars a:has-text("Plan")')
    page.click('#bars a:has-text("Clip")')
    choose(page, "Talk")
    unfold(page)
    assert page.input_value(TITLE) == "My edit"
    choose(page, "Other")
    unfold(page)
    assert page.input_value(TITLE) == ""
    choose(page, "Talk")
    unfold(page)
    page.fill(TITLE, "Typed, not left")
    page.reload()
    choose(page, "Talk")
    unfold(page)
    assert page.input_value(TITLE) == "Typed, not left"


def test_an_edit_is_made_and_the_page_says_when_it_is_ready(desk):
    page = desk.open()
    choose(page, "Talk")
    unfold(page)
    page.fill(TITLE, "My title")
    page.keyboard.press("Tab")
    page.click(AGAIN)
    said(page, "ready")
    assert desk.run()["picks"][0]["title"] == "My title"
    assert not page.locator('button:text-is("Undo my changes")').is_visible()


def test_changes_by_an_agent_are_shown_next_to_mine_and_nothing_is_written_over(desk):
    page = desk.open()
    choose(page, "Talk")
    unfold(page)
    page.fill(TITLE, "My edit")
    page.keyboard.press("Tab")
    picks = desk.run()["picks"]
    desk.change("talk", [picks[0] | {"title": "By the agent"}, picks[1]])
    page.wait_for_selector('h2:has-text("This changed somewhere else")')
    unfold(page)
    assert page.input_value(TITLE) == "My edit" and page.locator(AGAIN).is_disabled()
    page.click("text=Use the other ones")
    unfold(page)
    assert page.input_value(TITLE) == "By the agent"


def test_a_sentence_from_the_recording_becomes_a_clip(desk):
    page = desk.open()
    choose(page, "Talk")
    page.click('.editor button:text-is("Everything said")')
    page.click('button:has-text("You always write the ending first")')
    page.click('button:text-is("Make this a clip")')
    page.click(AGAIN)
    said(page, "ready")
    assert desk.run()["videos"][2]["picks"][0]["says"] == "You always write the ending first."


def test_a_draft_keeps_its_video_when_two_clips_change_places(desk):
    page = desk.open()
    choose(page, "Talk")
    assert page.evaluate(COLOUR) == "red"
    page.click('.editor button:text-is("Make drafts")')
    page.wait_for_selector(".clip video")
    text = page.locator(".clip [aria-label=Text]")
    assert "camera" in text.inner_text() and page.evaluate(COLOUR) == "red"
    draft = page.url
    page.click('#bars a:has-text("Clip")')
    choose(page, "Talk")
    page.locator('.moment [aria-label="Move later"]').first.click()
    page.click(AGAIN)
    said(page, "ready")
    page.goto(draft)
    page.wait_for_selector(".clip video")
    assert "camera" in text.inner_text() and page.evaluate(COLOUR) == "red"
    picks = desk.run()["picks"]
    assert "secret" in picks[0]["says"]
    desk.change("talk", picks[:1])
    page.reload()
    page.wait_for_selector("text=The moment this was written for is not in the video any more.")


def test_ideas_from_two_windows_are_both_kept_in_the_file(desk):
    one, two = desk.open("plan"), desk.open("plan")
    two.fill(".capture input", "Idea from two")
    two.click(".capture button")
    one.wait_for_selector('.records b:has-text("Idea from two")')
    one.fill(".capture input", "Idea from one")
    one.click(".capture button")
    two.wait_for_selector('.records b:has-text("Idea from one")')
    until(lambda: {"Idea from one", "Idea from two"} <= {v["title"] for v in desk.records()["videos"]})


def test_records_are_there_in_a_browser_that_has_never_been_here(desk):
    page = desk.open("plan")
    page.fill(".capture input", "Mine")
    page.click(".capture button")
    until(lambda: studio.RECORDS.exists() and desk.records()["videos"][0]["title"] == "Mine")
    other = desk.open("plan", desk.fresh())
    other.wait_for_selector('.records b:has-text("Mine")')
    assert not other.locator("text=These are examples").count()


def test_what_the_browser_kept_from_before_moves_into_the_file(desk):
    old = {"area": "plan", "name": "Ada", "videos": [{"id": "old", "title": "From before", "status": "Idea", "series": "", "date": "", "asks": 0, "hours": 0, "why": [], "titles": ["From before"], "hook": "", "thumb": "", "edited": 5, "moved": 5}]}
    window = desk.fresh()
    window.add_init_script(f"localStorage.getItem('studio-1-moved') ?? localStorage.setItem('studio-1', {json.dumps(json.dumps(old))})")
    page = desk.open("plan", window)
    page.wait_for_selector('.records b:has-text("From before")')
    until(studio.RECORDS.exists)
    assert desk.records()["name"] == "Ada" and desk.records()["videos"][0]["title"] == "From before"
    assert page.evaluate("[localStorage.getItem('studio-1'), !!localStorage.getItem('studio-1-moved')]") == [None, True]


def test_a_records_file_that_cannot_be_read_is_said_and_clip_still_works(desk):
    studio.RECORDS.write_text('{"videos": [', "utf-8")
    page = desk.open("plan")
    page.wait_for_selector('h2:has-text("Your records cannot be read")')
    page.click('#bars a:has-text("Clip")')
    page.wait_for_selector(".editor")
    page.click('#bars a:has-text("Publish")')
    page.wait_for_selector("text=records.json cannot be read")
    assert studio.RECORDS.read_text("utf-8") == '{"videos": ['
    studio.RECORDS.unlink()
    page.click('button:text-is("Try again")')
    page.wait_for_selector(".records")


def test_a_change_made_while_the_studio_is_stopped_is_saved_later(desk):
    page = desk.open("plan")
    page.route("**/api/records", lambda route: route.abort())
    page.fill(".capture input", "Waiting")
    page.click(".capture button")
    said(page, "The studio is not running")
    page.close()
    assert not studio.RECORDS.exists()
    desk.open("plan").wait_for_selector('.records b:has-text("Waiting")')
    until(lambda: studio.RECORDS.exists() and desk.records()["videos"][0]["title"] == "Waiting")


def test_a_recording_that_is_dropped_in_becomes_a_video(desk):
    page = desk.open()
    page.set_input_files(".drop input[type=file]", desk.home / "talk.webm")
    said(page, "ready")
    assert page.locator(".editor").is_visible()
    assert next(r for r in studio.runs() if "talk-" in r["name"])["shape"] == "reel"


def test_a_job_that_stopped_halfway_shows_no_wrong_video_and_can_be_finished(desk):
    (desk.home / "die").touch()
    desk.change("talk", desk.run()["picks"][::-1])
    (desk.home / "die").unlink()
    page = desk.open()
    choose(page, "Talk")
    page.wait_for_selector("text=This one stopped halfway")
    page.click("text=Finish it")
    said(page, "ready")
    assert not page.locator("text=This one stopped halfway").count()


def test_one_damaged_run_does_not_hide_the_others(desk):
    picks = desk.home / "runs" / "other" / "02_pick" / "picks.yaml"
    right = picks.read_text("utf-8")
    picks.write_text("picks:\n- clip: a.mp4\n   start: 1\n", "utf-8")
    page = desk.open()
    page.click('.runs button:has-text("Cannot be read")')
    page.wait_for_selector('h2:has-text("This one cannot be read")')
    choose(page, "Talk")
    page.click('.runs button:has-text("Cannot be read")')
    picks.write_text(right, "utf-8")
    page.wait_for_selector('.editor h2:text-is("Other")')


@pytest.mark.parametrize("wide", [390, 1440])
def test_no_page_is_wider_than_the_window(desk, wide):
    page = desk.open("clips", desk.fresh(viewport={"width": wide, "height": 800}))
    page.wait_for_selector(".editor")
    for place in ("clips", "plan", "publish", "payment"):
        desk.go(page, place)
        page.wait_for_timeout(150)
        assert page.evaluate("document.documentElement.scrollWidth") <= wide, place


def out(app, views, day, **about):
    return {"id": f"{app}-{day}", "kind": app, "run": "gone", "moment": f"m{day}", "from": "Talk", "status": "Published", "date": f"2026-01-{day:02}", "moved": 1767225600000 + day * 86400000, "edited": 5,
            "video": "", "title": "", "text": f"Clip of day {day}", "views": views, "counted": "2026-01-31", "about": {"seconds": 20, "score": 80, "title": "", "says": "It works."} | about}


def test_views_are_added_to_a_clip_that_went_out_and_held_against_the_others(desk):
    kept = [out("tiktok", 300, day) for day in range(1, 7)] + [out("tiktok", 100, day, score=0) for day in range(7, 12)]
    studio.record({"version": "", "records": {"videos": [], "posts": kept, "deals": [], "companies": [], "campaigns": []}})
    page = desk.open()
    choose(page, "Talk")
    page.click('.editor button:text-is("Make drafts")')
    page.wait_for_selector(".clip video")
    page.fill("input[aria-label='Goes out']", "2026-02-01")
    page.click('button:text-is("Move to Ready")')
    page.click('button:text-is("Move to Published")')
    page.wait_for_selector("label:has-text('Views') input")
    page.click('a:text-is("All posts")')
    page.wait_for_selector("text=Add its views")
    page.click('.ways button:text-is("Results")')
    row = page.locator('tr:has-text("camera")')
    row.locator("input").fill("600")
    row.locator("input").press("Tab")
    page.wait_for_selector('tr:has-text("camera") >> text=2×')
    until(lambda: desk.records()["posts"][0].get("views") == 600)
    assert desk.records()["posts"][0]["about"]["score"] == 80
    found = page.locator('.trait:has-text("Who found the moment")')
    assert "The program, so far" in found.inner_text() and "0.3× the usual" in found.inner_text()


def test_a_video_is_deleted_from_the_page_after_saying_what_goes(desk):
    page = desk.open()
    page.set_input_files(".drop input[type=file]", desk.home / "talk.webm")
    said(page, "ready")
    name = next(r["name"] for r in studio.runs() if "talk-" in r["name"])
    page.click('button:text-is("Make drafts")')
    page.wait_for_selector(".clip video")
    page.click('#bars a:has-text("Clip")')
    unfold(page)
    page.fill(TITLE, "An edit that goes too")
    page.click('button:text-is("Clean up")')
    page.locator(".sizes > div", has_text="Talk ").first.locator('button:text-is("Delete")').click()
    told = page.locator('dialog:has-text("cannot be undone")')
    assert "2 drafts" in told.inner_text() and "recordings you dropped in" in told.inner_text()
    told.locator('button:text-is("Keep it")').click()
    assert (studio.RUNS / name).exists()
    page.locator(".sizes > div", has_text="Talk ").first.locator('button:text-is("Delete")').click()
    page.locator('dialog:has-text("cannot be undone")').locator('button:text-is("Delete it")').click()
    said(page, "Deleted")
    assert not (studio.RUNS / name).exists() and not list(studio.UPLOADS.iterdir()) and (desk.home / "talk.webm").exists()
    page.keyboard.press("Escape")
    page.wait_for_function("document.querySelectorAll('.runs button').length === 2")
    assert page.evaluate("Object.keys(localStorage).filter(k => k.startsWith('studio-edits/'))") == []


def test_working_files_are_removed_from_the_page(desk):
    page = desk.open()
    page.click('button:text-is("Clean up")')
    page.locator(".sizes > div", has_text="Working files").locator('button:text-is("Remove")').click()
    said(page, "6 MB freed")
    assert not list(clip.PARTS.rglob("*.mp4")) and list(clip.PARTS.rglob("made.json"))


def test_clean_up_knows_what_it_shows_even_before_the_page_behind_it_does(desk):
    page = desk.open("plan")
    page.route("**/api/runs", lambda route: (time.sleep(0.4), route.continue_()))
    page.click('#bars a:has-text("Clip")')
    page.click('button:text-is("Clean up")')
    page.wait_for_selector(".sizes")
    assert page.locator(".sizes > div", has_text="Talk").inner_text().count("2 videos") == 1


def test_a_recording_no_video_uses_is_only_deleted_after_asking(desk):
    lost = studio.UPLOADS / "lost-1" / "holiday.mp4"
    lost.parent.mkdir(parents=True)
    lost.write_bytes(bytes(100))
    for each in (lost, lost.parent):
        os.utime(each, (1, 1))
    page = desk.open()
    page.click('button:text-is("Clean up")')
    page.locator(".sizes > div", has_text="holiday.mp4").locator("button").click()
    asked = page.locator('dialog:has-text("cannot be undone")')
    assert "holiday.mp4" in asked.inner_text() and lost.exists()
    asked.locator('button:text-is("Delete it")').click()
    until(lambda: not lost.exists())
    page.wait_for_function("!document.querySelector('dialog').innerText.includes('holiday')")


def test_a_damaged_video_can_be_deleted_where_it_says_so(desk):
    (desk.home / "runs" / "other" / "02_pick" / "picks.yaml").write_text("picks:\n- clip: a.mp4\n   start: 1\n", "utf-8")
    page = desk.open()
    page.click('.runs button:has-text("Cannot be read")')
    page.click('.panel button:text-is("Delete it")')
    page.locator('dialog:has-text("cannot be undone")').locator('button:text-is("Delete it")').click()
    page.wait_for_selector('.editor h2:text-is("Talk")')
    assert [r["name"] for r in studio.runs()] == ["talk"]
