from pathlib import Path

import FreeCADGui as Gui
from PySide import QtCore

from .task_watcher import start


_ICON_PATH = str(Path(__file__).parent / "Resources" / "icons" / "VarSetTaskPanel.svg")


class VarSetTaskPanelWorkbench(Gui.Workbench):
    MenuText = "VarSet Task Panel"
    ToolTip = "Shows VarSet properties in the Tasks panel"
    Icon = _ICON_PATH

    def Initialize(self):
        pass

    def GetClassName(self):
        return "Gui::PythonWorkbench"

    @classmethod
    def Install(cls):
        Gui.addWorkbench(cls())


VarSetTaskPanelWorkbench.Install()
QtCore.QTimer.singleShot(0, start)
