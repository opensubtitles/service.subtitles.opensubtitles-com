"""[SYNC] must find a local sidecar subtitle the add-on did not load itself
(Kodi shows it as "(External)" and never exposes its path)."""
from unittest.mock import MagicMock, patch

import pytest

from resources.lib.utilities import find_sidecar_subtitles


def _tree(tmp_path):
    vid = tmp_path / "Movie.2020.1080p.mkv"
    vid.write_bytes(b"")
    (tmp_path / "Movie.2020.1080p.en.srt").write_text("1")
    (tmp_path / "Other.Film.srt").write_text("1")          # different video
    (tmp_path / "notes.txt").write_text("1")
    subs = tmp_path / "Subs"
    subs.mkdir()
    (subs / "English.srt").write_text("1")
    return str(vid)


def test_finds_matching_sidecars_and_subs_folder(tmp_path):
    names = [p.split("/")[-1] for p in find_sidecar_subtitles(_tree(tmp_path))]
    assert sorted(names) == ["English.srt", "Movie.2020.1080p.en.srt"]
    assert "Other.Film.srt" not in names


@pytest.mark.parametrize("path", ["", None, "smb://nas/Movie.mkv", "https://x/y.mkv"])
def test_network_or_empty_sources_give_nothing(path):
    assert find_sidecar_subtitles(path) == []


def _downloader():
    from resources.lib.subtitle_downloader import SubtitleDownloader
    sd = SubtitleDownloader.__new__(SubtitleDownloader)
    return sd


def test_recalled_subtitle_wins(tmp_path):
    sd = _downloader()
    with patch("resources.lib.subtitle_downloader.recall_loaded_subtitle", return_value="/x/ours.srt"):
        assert sd._active_subtitle_path() == "/x/ours.srt"


def test_single_sidecar_used_without_asking(tmp_path):
    vid = tmp_path / "A.mkv"; vid.write_bytes(b"")
    (tmp_path / "A.srt").write_text("1")
    sd = _downloader()
    with patch("resources.lib.subtitle_downloader.recall_loaded_subtitle", return_value=""), \
         patch("resources.lib.subtitle_downloader.get_file_path", return_value=str(vid)), \
         patch("resources.lib.subtitle_downloader.xbmcgui.Dialog") as dlg:
        assert sd._active_subtitle_path() == str(tmp_path / "A.srt")
    assert not dlg.return_value.select.called


def test_several_sidecars_user_picks_or_cancels(tmp_path):
    vid = _tree(tmp_path)
    sd = _downloader()
    dialog = MagicMock()
    from resources.lib import syncer
    with patch("resources.lib.subtitle_downloader.recall_loaded_subtitle", return_value=""), \
         patch("resources.lib.subtitle_downloader.get_file_path", return_value=vid), \
         patch("resources.lib.subtitle_downloader.xbmcgui.Dialog", return_value=dialog):
        dialog.select.return_value = 1
        assert sd._active_subtitle_path() == find_sidecar_subtitles(vid)[1]
        dialog.select.return_value = -1
        with pytest.raises(syncer.UserCancelled):
            sd._active_subtitle_path()
