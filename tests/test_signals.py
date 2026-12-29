import pytest

from clipper import signals


def read(folder, text, coding="utf-8", **more):
    (folder / "talk.signals.csv").write_text(text, coding)
    return signals.beside(folder / "talk.mp4", **more)


def test_a_clip_without_a_list_beside_it_has_no_signals(tmp_path):
    assert signals.beside(tmp_path / "talk.mp4") == []


def test_only_the_time_is_needed_and_it_stands_for_what_came_just_before(tmp_path):
    assert read(tmp_path, "time\n1:00:05\n12\n") == [
        {"from": 3575, "to": 3605, "strength": 1, "source": "marker"}, {"from": 0, "to": 12, "strength": 1, "source": "marker"}]


def test_strength_is_the_rank_within_its_own_source(tmp_path):
    found = read(tmp_path, "time,end,weight,source,note\n10,40,14,twitch,the fall\n50,80,2,twitch,\n0,30,0.4,youtube,\n")
    assert [(s["from"], s["to"], s["strength"], s["source"]) for s in found] == [(10, 40, 1, "twitch"), (50, 80, 0.5, "twitch"), (0, 30, 1, "youtube")]


def test_a_list_saved_by_a_german_or_french_excel_is_read(tmp_path):
    found = read(tmp_path, "\ufeffTime;End;Weight\n0:10,5;0:20;1,5\n30;40;2,5\n")
    assert [(s["from"], s["to"], s["strength"]) for s in found] == [(10.5, 20, 0.5), (30, 40, 1)]


@pytest.mark.parametrize("text, views", [('time,end,weight\n0,5,"1,234"\n5,9,14\n', 1234), ("time;end;weight\n0;5;1.234\n5;9;14\n", 1234), ("time,end,weight\n0,5,0.985\n5,9,0.2\n", 0.985)])
def test_a_large_number_written_with_its_separator_is_the_largest(text, views, tmp_path):
    assert [s["strength"] for s in read(tmp_path, text)] == [1, 0.5]


def test_rows_a_spreadsheet_left_blank_are_skipped(tmp_path):
    assert len(read(tmp_path, "time , end\n10,20\n,\n\n30,40\n")) == 2


def test_a_list_saved_as_unicode_text_is_read(tmp_path):
    assert [s["from"] for s in read(tmp_path, "time\tend\n1:10\t1:20\n", "utf-16")] == [70]


def test_a_mark_after_the_end_of_the_clip_is_left_out_and_said(tmp_path, capsys):
    assert [s["from"] for s in read(tmp_path, "time,end\n10,20\n35:20:00,35:30:00\n", duration=3600)] == [10]
    assert "talk.signals.csv, line 3: 35:20:00 is after the end of the video" in capsys.readouterr().out


@pytest.mark.parametrize("text, told", [("start,end\n1,2\n", "time"), ("time,end\nsoon,20\n", "line 2.*soon"), ("time,end\n5,6\n30,20\n", "line 3"), ("time,weight\n5,many\n", "line 2.*many")])
def test_a_list_that_cannot_be_read_is_named_with_the_line(text, told, tmp_path):
    with pytest.raises(SystemExit, match=f"talk.signals.csv.*{told}"):
        read(tmp_path, text)
