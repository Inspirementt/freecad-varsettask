from PySide import QtCore

from varsettask import start


class VarSetTaskPanelWorkbench(Workbench):
    MenuText = "VarSet Task Panel"
    ToolTip = "Shows VarSet properties in the Tasks panel"
    Icon = ""

    def Initialize(self):
        pass

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(VarSetTaskPanelWorkbench())
QtCore.QTimer.singleShot(0, start)
