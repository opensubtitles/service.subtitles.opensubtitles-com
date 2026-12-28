"""[SETTINGS] row: last in every listing, opens settings only from the dialog."""
from unittest.mock import MagicMock, patch

import xbmcplugin

from resources.lib import subtitle_downloader as sdmod
from resources.lib.subtitle_downloader import SubtitleDownloader


def _sd():
    sd = SubtitleDownloader.__new__(SubtitleDownloader)
    sd.params = {"languages": "en"}
    sd.handle = 1
    return sd


def test_settings_row_added_with_settings_action():
    with patch.object(xbmcplugin, "addDirectoryItem") as add:
        _sd()._inject_settings_row()
    assert "action=settings" in add.call_args[1]["url"]


def test_settings_row_is_last_even_with_zero_results():
    sd = _sd()
    order = []
    with patch.object(sd, "_inject_transcribe_row", side_effect=lambda: order.append("ai")), \
         patch.object(sd, "_inject_sync_row", side_effect=lambda: order.append("sync")), \
         patch.object(sd, "_inject_settings_row", side_effect=lambda: order.append("settings")), \
         patch.object(xbmcplugin, "endOfDirectory"):
        sd.subtitles = []
        sd.list_subtitles()
    assert order[-1] == "settings"


def test_open_settings_from_dialog():
    calls = []
    with patch.object(sdmod.xbmc, "getCondVisibility", return_value=True), \
         patch.object(sdmod.xbmc, "executebuiltin", side_effect=calls.append), \
         patch.object(xbmcplugin, "endOfDirectory") as end:
        _sd().open_settings()
    assert calls[0] == "Dialog.Close(subtitlesearch)"
    assert calls[1].startswith("Addon.OpenSettings(")
    end.assert_called_once()


def test_auto_download_pick_does_not_open_settings():
    """Kodi's silent download-first can pick this row when it is the only one."""
    with patch.object(sdmod.xbmc, "getCondVisibility", return_value=False), \
         patch.object(sdmod.xbmc, "executebuiltin") as run, \
         patch.object(xbmcplugin, "endOfDirectory") as end:
        _sd().open_settings()
    assert not run.called
    end.assert_called_once()
