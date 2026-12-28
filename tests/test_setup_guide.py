"""First-run setup guide: consent defaults, one-time trigger, playback guard."""
import os
import re
import xml.etree.ElementTree as ET
from unittest.mock import MagicMock, patch

import xbmcaddon
import xbmcgui

from resources.lib import setup_guide

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _reset(addon, **values):
    for k in ("setup_guide_done", "auto_download", "prompt_rating",
              "sync_fingerprint_contrib", "OSuser", "OSpass"):
        addon.setSetting(k, "")
    for k, v in values.items():
        addon.setSetting(k, v)


def _dialog(yesno_answers, inputs=()):
    d = MagicMock()
    d.yesno.side_effect = list(yesno_answers)
    d.input.side_effect = list(inputs)
    return d


def test_all_yes_sets_settings_and_logs_in():
    addon = xbmcaddon.Addon()
    _reset(addon)
    d = _dialog([True, True, True, True, True], inputs=["alice", "secret"])
    with patch.object(xbmcgui, "Dialog", return_value=d), \
         patch("resources.lib.setup_guide.xbmc.executebuiltin") as run:
        assert setup_guide.run_guide() is True
    assert addon.getSetting("OSuser") == "alice"
    assert addon.getSetting("OSpass") == "secret"
    assert addon.getSetting("auto_download") == "true"
    assert addon.getSetting("prompt_rating") == "true"
    assert addon.getSetting("sync_fingerprint_contrib") == "true"
    assert "test_connection.py" in run.call_args[0][0]


def test_declining_consent_keeps_fingerprints_off():
    addon = xbmcaddon.Addon()
    _reset(addon, OSuser="bob")            # already logged in: no login question
    d = _dialog([True, True, False, False])
    with patch.object(xbmcgui, "Dialog", return_value=d), \
         patch("resources.lib.setup_guide.xbmc.executebuiltin") as run:
        assert setup_guide.run_guide() is True
    assert addon.getSetting("auto_download") == "true"
    assert addon.getSetting("prompt_rating") == "false"
    assert addon.getSetting("sync_fingerprint_contrib") == "false"
    assert not run.called
    assert d.yesno.call_count == 4


def test_declining_intro_changes_nothing():
    addon = xbmcaddon.Addon()
    _reset(addon)
    d = _dialog([False])
    with patch.object(xbmcgui, "Dialog", return_value=d):
        assert setup_guide.run_guide() is False
    assert addon.getSetting("sync_fingerprint_contrib") == ""
    assert d.yesno.call_count == 1


def test_first_run_hook_runs_once():
    addon = xbmcaddon.Addon()
    _reset(addon)
    monitor = MagicMock(); monitor.waitForAbort.return_value = False
    monitor.abortRequested.return_value = False
    player = MagicMock(); player.isPlayingVideo.return_value = False
    with patch.object(setup_guide, "run_guide") as guide, \
         patch("resources.lib.setup_guide.xbmc.getCondVisibility", return_value=False):
        setup_guide.maybe_run_first_time(monitor, player)
        setup_guide.maybe_run_first_time(monitor, player)
    assert guide.call_count == 1
    assert addon.getSetting("setup_guide_done") == "true"


def test_first_run_hook_waits_out_playback_and_respects_abort():
    addon = xbmcaddon.Addon()
    _reset(addon)
    monitor = MagicMock()
    monitor.waitForAbort.side_effect = [False, True]   # startup delay, then Kodi quits
    player = MagicMock(); player.isPlayingVideo.return_value = True
    with patch.object(setup_guide, "run_guide") as guide, \
         patch("resources.lib.setup_guide.xbmc.getCondVisibility", return_value=False):
        setup_guide.maybe_run_first_time(monitor, player)
    assert not guide.called
    assert addon.getSetting("setup_guide_done") == ""   # still pending for next start


def test_settings_consent_default_off_and_no_sync_login():
    root = ET.parse(os.path.join(REPO_ROOT, "resources", "settings.xml")).getroot()
    ids = {s.get("id"): s for s in root.iter("setting")}
    assert ids["sync_fingerprint_contrib"].findtext("default") == "false"
    assert ids["sync_fingerprint_contrib"].findtext("level") == "0"
    assert "sync_service_user" not in ids and "sync_service_pass" not in ids
    assert "setup_guide" in ids and "setup_guide_done" in ids
    assert "setup_guide.py" in ids["setup_guide"].find(".//data").text


def test_guide_strings_exist():
    po = open(os.path.join(REPO_ROOT, "resources", "language",
                           "resource.language.en_GB", "strings.po")).read()
    for i in range(32285, 32296):
        assert re.search(r'msgctxt "#%d"\nmsgid "[^"]+"' % i, po), i
