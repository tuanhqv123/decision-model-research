"""Everyday phone tasks. Every task has a setup that makes it NOT done, and a check that reads the real device state."""
import re

def sh(d, c): return d.shell(c).strip()
def contacts(d): return sh(d, "content query --uri content://com.android.contacts/data --projection display_name:data1")
def sms(d): return sh(d, "content query --uri content://sms --projection address:body:type")
def clock_dump(d):
    return sh(d, "dumpsys alarm | grep -A3 -i deskclock")

CLR = "pm clear com.android.providers.contacts"
T = {
 "battery_saver": dict(goal="Turn on Battery Saver in Settings.", app="com.android.settings",
    setup=["settings put secure low_power_warning_acknowledged 1", "dumpsys battery unplug", "dumpsys battery set status 3", "dumpsys battery set level 18", "cmd power set-mode 0"],
    check=lambda d: sh(d, "settings get global low_power") == "1"),
 "location_off": dict(goal="Turn off location in Settings.", app="com.android.settings",
    setup=["cmd location set-location-enabled true"], check=lambda d: sh(d, "cmd location is-location-enabled") == "false"),
 "font_larger": dict(goal="Make the font size larger in Settings.", app="com.android.settings",
    setup=["settings put system font_scale 1.0"], check=lambda d: float(sh(d, "settings get system font_scale")) > 1.0,
    teardown=["settings put system font_scale 1.0"]),
 "contact_add": dict(goal='Add a new contact with first name "Mom" and phone number "0912345678", then save it.', app="com.google.android.contacts",
    setup=[CLR], check=lambda d: any("Mom" in r and "0912345678" in re.sub(r"[ -]", "", r) for r in contacts(d).splitlines())),
 "sms_family": dict(goal='In Messages, start a chat with "0912345678", type the message "I will be home at 8 pm", then tap the send button.', app="com.google.android.apps.messaging",
    setup=["content delete --uri content://sms"], check=lambda d: "I will be home at 8 pm" in sms(d)),
 "alarm": dict(goal="In the Clock app, set an alarm for 6:30 AM.", app="com.google.android.deskclock", setup=["pm clear com.google.android.deskclock"],
    check=lambda d: "6:30" in sh(d, "dumpsys alarm | grep -i -A8 deskclock; settings get system next_alarm_formatted")),
}
