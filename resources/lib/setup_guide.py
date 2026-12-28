"""First-run setup guide.

A few yes/no questions shown once after install (or upgrade to 2.x), and on
demand from Settings > General > "Run setup guide":

  1. log in (only when no username is stored yet)
  2. auto-download on playback
  3. rating prompt after playback
  4. consent to share speech fingerprints (sync_fingerprint_contrib)

Item 4 is the reason this exists: fingerprint sharing sends data off the
machine, so it is opt-in - default OFF in settings.xml, switched on only by an
explicit "Yes" here or by the user in settings. Escape / closing a dialog
counts as "No".

Account state stays single-writer: the guide only stores the typed
credentials and then runs test_connection.py, which verifies them and writes
every account_* setting.
"""
import xbmc
import xbmcgui
import xbmcaddon

from resources.lib.utilities import log

ADDON_ID = "service.subtitles.opensubtitles-com"

# Let Kodi finish starting (skin, library scan, other services) first.
STARTUP_DELAY_S = 10
POLL_S = 5


def _is_true(value):
    return (value or "").lower() in ("true", "1")


def run_guide():
    """Interactive guide. Returns True when the user went through it."""
    addon = xbmcaddon.Addon(ADDON_ID)
    tr = addon.getLocalizedString
    name = addon.getAddonInfo("name")
    dialog = xbmcgui.Dialog()

    if not dialog.yesno(name, tr(32286)):
        log(__name__, "setup guide declined")
        return False

    login_pending = False
    if not (addon.getSetting("OSuser") or "").strip():
        if dialog.yesno(name, tr(32291)):
            user = (dialog.input(tr(32201)) or "").strip()
            if user:
                password = dialog.input(tr(32202), option=xbmcgui.ALPHANUM_HIDE_INPUT) or ""
                addon.setSetting("OSuser", user)
                addon.setSetting("OSpass", password)
                login_pending = True

    for setting_id, question_id in (("auto_download", 32292),
                                     ("prompt_rating", 32293),
                                     ("sync_fingerprint_contrib", 32294)):
        addon.setSetting(setting_id, "true" if dialog.yesno(name, tr(question_id)) else "false")

    dialog.notification(name, tr(32295), xbmcgui.NOTIFICATION_INFO, 4000)
    log(__name__, "setup guide completed")

    if login_pending:
        # verifies the credentials and writes the account state (single writer)
        xbmc.executebuiltin(f"RunScript(special://home/addons/{ADDON_ID}/test_connection.py)")
    return True


def maybe_run_first_time(monitor, player):
    """Background-service hook: show the guide once, never over playback.

    Marked done BEFORE the first dialog, so a Kodi crash or quit mid-guide
    cannot turn it into a prompt on every start; the settings button re-runs
    it any time."""
    try:
        addon = xbmcaddon.Addon(ADDON_ID)
        if _is_true(addon.getSetting("setup_guide_done")):
            return
        if monitor.waitForAbort(STARTUP_DELAY_S):
            return
        while player.isPlayingVideo() or xbmc.getCondVisibility("System.ScreenSaverActive"):
            if monitor.waitForAbort(POLL_S):
                return
        if monitor.abortRequested():
            return
        addon.setSetting("setup_guide_done", "true")
        run_guide()
    except Exception as e:
        log(__name__, f"setup guide failed: {type(e).__name__}")
