import sys
import numpy as np

class VolumeController:
    """
    Cross-platform system volume controller.
      - Windows : pycaw  (requires pycaw + comtypes)
      - macOS   : osascript
      - Linux   : amixer (ALSA)
    """

    def __init__(self):
        self._platform = sys.platform
        self._volume_pct = 50

        if self._platform == "win32":
            self._init_windows()

    def _init_windows(self):
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            devices   = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self._vol_obj = cast(interface, POINTER(IAudioEndpointVolume))
            self._min, self._max = self._vol_obj.GetVolumeRange()[:2]
        except Exception as e:
            print(f"[VolumeController] Windows audio init failed: {e}")
            self._vol_obj = None

    def set_volume(self, ratio: float):
        ratio = float(np.clip(ratio, 0.0, 1.0))
        if self._platform == "win32":
            self._set_windows(ratio)
        elif self._platform == "darwin":
            self._set_macos(ratio)
        else:
            self._set_linux(ratio)

    def _set_windows(self, ratio):
        if not hasattr(self, "_vol_obj") or self._vol_obj is None:
            return
        vol = float(np.interp(ratio, [0.0, 1.0], [self._min, self._max]))
        self._vol_obj.SetMasterVolumeLevel(vol, None)
        self._volume_pct = int(ratio * 100)

    def _set_macos(self, ratio):
        import subprocess
        pct = int(ratio * 100)
        subprocess.run(["osascript", "-e", f"set volume output volume {pct}"],
                       capture_output=True)
        self._volume_pct = pct

    def _set_linux(self, ratio):
        import subprocess
        pct = int(ratio * 100)
        subprocess.run(["amixer", "-q", "sset", "Master", f"{pct}%"],
                       capture_output=True)
        self._volume_pct = pct

    def get_volume_percentage(self) -> int:
        if self._platform == "win32" and hasattr(self, "_vol_obj") and self._vol_obj:
            current = self._vol_obj.GetMasterVolumeLevel()
            return int(np.interp(current, [self._min, self._max], [0, 100]))
        return int(self._volume_pct)