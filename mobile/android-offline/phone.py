"""The project's Device, with app launch through the package's launcher activity (`monkey`, which adbutils uses,
aborts on emulators without physical keys: "SYS_KEYS has no physical keys")."""
import time
from mobile_use.agents.dma.device_ext import Device

class Phone(Device):
    def act(self, kind, **p):
        if kind != "open_app":
            return super().act(kind, **p)
        pkg = self.packages.get(p["app"].lower(), p["app"])
        c = self.d.shell("cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER %s | tail -1" % pkg).strip()
        self.d.shell("am start -n '%s'" % c); time.sleep(2.5)
