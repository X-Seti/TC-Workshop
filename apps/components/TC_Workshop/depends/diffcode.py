#!/usr/bin/env python3
# apps/components/TC_Workshop/depends/diffcode.py - Version: 1
# X-Seti - November 2026 - TC Workshop
# TC_Workshop differences from the shared apps/methods/gui_workshop.py base.
# Keep changes here so the shared file stays identical in every app.

from apps.methods.gui_workshop import GUIWorkshop as _BaseGUIWorkshop


class GUIWorkshop(_BaseGUIWorkshop):
    pass    # TCWorkshop builds its own layout in setup_ui
