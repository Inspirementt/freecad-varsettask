import re
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui

try:
    from PySide import QtCore, QtGui, QtWidgets
except ImportError:
    from PySide import QtCore, QtGui

    QtWidgets = QtGui


_task_panel_monitor = None
_TASK_PANEL_DOCK_NAME = "Std_TaskView"
_EDITOR_OBJECT_NAME = "varsetTaskPanelEditor"
_EDITOR_HEADER_OBJECT_NAME = "varsetTaskPanelHeader"
_EDITOR_ARROW_OBJECT_NAME = "varsetTaskPanelArrow"
_EDITOR_CONTENT_OBJECT_NAME = "varsetTaskPanelContent"
_taskbox_stylesheet_source = None
_taskbox_stylesheet_cache = ""


def _native_taskbox_stylesheet():
    global _taskbox_stylesheet_source, _taskbox_stylesheet_cache

    application = QtWidgets.QApplication.instance()
    stylesheet = application.styleSheet() if application is not None else ""
    if stylesheet == _taskbox_stylesheet_source:
        return _taskbox_stylesheet_cache

    _taskbox_stylesheet_source = stylesheet
    _taskbox_stylesheet_cache = ""
    clean_stylesheet = re.sub(r"/\*.*?\*/", "", stylesheet, flags=re.DOTALL)
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", clean_stylesheet)
    native_rules = []
    for selector, declarations in rules:
        if "QSint--ActionGroup" in selector:
            selector = selector.replace(
                "QSint--ActionGroup", "#" + _EDITOR_OBJECT_NAME
            )
            native_rules.append("{} {{{}}}".format(selector.strip(), declarations))
    _taskbox_stylesheet_cache = "\n".join(native_rules)
    return _taskbox_stylesheet_cache


class _TaskPanelHeader(QtWidgets.QFrame):
    clicked = QtCore.Signal()

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class VarSetTaskPanel:
    def __init__(self, widget=None):
        self.widget = widget if widget is not None else QtWidgets.QWidget()
        if widget is None:
            self._create_layout()
        else:
            self.header = self.widget.findChild(
                _TaskPanelHeader, _EDITOR_HEADER_OBJECT_NAME
            )
            self.arrow_label = self.widget.findChild(
                QtWidgets.QLabel, _EDITOR_ARROW_OBJECT_NAME
            )
            self.content_widget = self.widget.findChild(
                QtWidgets.QWidget, _EDITOR_CONTENT_OBJECT_NAME
            )
            self.layout = self.content_widget.layout()
        self._expanded = bool(self.arrow_label.property("fold"))
        self._apply_theme()
        self._refresh_arrow()
        self.current_key = self.widget.property("varsetTaskPanelCurrentKey") or ""

    def _create_layout(self):
        self.widget.setObjectName(_EDITOR_OBJECT_NAME)
        self.widget.setBackgroundRole(QtGui.QPalette.Button)
        self.widget.setAutoFillBackground(True)
        panel_layout = QtWidgets.QVBoxLayout(self.widget)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.setSpacing(0)

        self.header = _TaskPanelHeader(self.widget)
        self.header.setObjectName(_EDITOR_HEADER_OBJECT_NAME)
        self.header.setProperty("class", "header")
        self.header.setSizePolicy(
            QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Maximum
        )
        header_layout = QtWidgets.QHBoxLayout(self.header)
        header_layout.setContentsMargins(4, 2, 8, 2)

        icon_size = self.widget.fontMetrics().height()
        self.header.setFixedHeight(icon_size + 10)
        icon = QtGui.QIcon(
            str(Path(__file__).parent / "Resources" / "icons" / "VarSetTaskPanel.svg")
        )
        icon_label = QtWidgets.QLabel(self.header)
        icon_label.setPixmap(icon.pixmap(QtCore.QSize(icon_size, icon_size)))
        icon_label.setFixedSize(icon_size, icon_size)
        header_layout.addWidget(icon_label)

        title = QtWidgets.QLabel("VarSet Properties", self.header)
        title.setProperty("class", "header")
        title_font = title.font()
        title_font.setBold(True)
        title.setFont(title_font)
        title.setSizePolicy(
            QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Preferred
        )
        header_layout.addWidget(title)
        header_layout.addStretch(1)

        self.arrow_label = QtWidgets.QLabel(self.header)
        self.arrow_label.setObjectName(_EDITOR_ARROW_OBJECT_NAME)
        self.arrow_label.setFixedSize(icon_size, icon_size)
        self.arrow_label.setProperty("fold", True)
        header_layout.addWidget(self.arrow_label)
        panel_layout.addWidget(self.header)

        separator = QtWidgets.QFrame(self.widget)
        separator.setFrameShape(QtWidgets.QFrame.HLine)
        separator.setFrameShadow(QtWidgets.QFrame.Raised)
        separator.setFixedHeight(1)
        separator.setContentsMargins(8, 0, 8, 0)
        separator.setProperty("class", "separator")
        panel_layout.addWidget(separator)

        self.content_widget = QtWidgets.QFrame(self.widget)
        self.content_widget.setObjectName(_EDITOR_CONTENT_OBJECT_NAME)
        self.content_widget.setProperty("class", "content")
        self.content_widget.setProperty("header", "true")
        panel_layout.addWidget(self.content_widget)
        self.header.clicked.connect(
            lambda: self._set_expanded(not self._expanded)
        )

        self.layout = QtWidgets.QVBoxLayout(self.content_widget)
        self.layout.setContentsMargins(4, 4, 4, 4)
        self.layout.setSpacing(0)

    def _set_expanded(self, expanded):
        self._expanded = expanded
        self.arrow_label.setProperty("fold", expanded)
        self.arrow_label.style().unpolish(self.arrow_label)
        self.arrow_label.style().polish(self.arrow_label)
        self._refresh_arrow()
        self.content_widget.setVisible(expanded)

    def _apply_theme(self):
        stylesheet = _native_taskbox_stylesheet()
        if self.widget.styleSheet() != stylesheet:
            self.widget.setStyleSheet(stylesheet)

    def _refresh_arrow(self):
        if _native_taskbox_stylesheet():
            self.arrow_label.setPixmap(QtGui.QPixmap())
            return

        size = self.arrow_label.width()
        icon = QtGui.QPixmap(size, size)
        icon.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(icon)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        pen_width = size / 14.0
        left_y = 0.64 if self._expanded else 0.4
        middle_y = 0.4 if self._expanded else 0.64
        left = QtCore.QPoint(round(size * 0.25), round(size * left_y))
        middle = QtCore.QPoint(round(size * 0.5), round(size * middle_y))
        right = QtCore.QPoint(round(size * 0.75), round(size * left_y))
        points = QtGui.QPolygon([left, middle, right])

        painter.setBrush(QtCore.Qt.NoBrush)
        button_color = self.arrow_label.palette().color(QtGui.QPalette.Button)
        painter.setPen(
            QtGui.QPen(
                button_color,
                pen_width * 3,
                QtCore.Qt.SolidLine,
                QtCore.Qt.RoundCap,
                QtCore.Qt.RoundJoin,
            )
        )
        painter.drawPolyline(points)

        text_color = self.arrow_label.palette().color(QtGui.QPalette.Text)
        painter.setPen(
            QtGui.QPen(
                text_color,
                pen_width,
                QtCore.Qt.SolidLine,
                QtCore.Qt.RoundCap,
                QtCore.Qt.RoundJoin,
            )
        )
        painter.drawPolyline(points)
        painter.end()
        self.arrow_label.setPixmap(icon)

    def _set_object(self, obj):
        key = "" if obj is None else "{}/{}".format(obj.Document.Name, obj.Name)
        if key == self.current_key:
            return

        self.current_key = key
        self.widget.setProperty("varsetTaskPanelCurrentKey", key)
        self._clear_layout()
        if obj is None:
            return

        view_properties = set(obj.ViewObject.PropertiesList)
        grouped_properties = {}
        for name in obj.PropertiesList:
            if name in view_properties:
                continue
            if obj.getEditorMode(name) in (2, 3):
                continue
            if "Hidden" in obj.getTypeOfProperty(name):
                continue
            if "Hidden" in obj.getPropertyStatus(name):
                continue
            group = obj.getGroupOfProperty(name) or "General"
            grouped_properties.setdefault(group, []).append(name)

        for group, names in grouped_properties.items():
            box = QtWidgets.QGroupBox(group)
            form = QtWidgets.QFormLayout(box)
            form.setFieldGrowthPolicy(QtWidgets.QFormLayout.AllNonFixedFieldsGrow)
            for name in names:
                editor = self._create_editor(obj, name)
                documentation = obj.getDocumentationOfProperty(name)
                tooltip = documentation or obj.getTypeIdOfProperty(name)
                editor.setToolTip(tooltip)
                form.addRow(name, editor)
            self.layout.addWidget(box)

        self.layout.addStretch(1)

    def _clear_layout(self):
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
            del item

    def _create_editor(self, obj, name):
        property_type = obj.getTypeIdOfProperty(name)
        mode = obj.getEditorMode(name)
        editable = mode not in (1, 2, 3)
        value = getattr(obj, name)
        enumerations = obj.getEnumerationsOfProperty(name)

        if hasattr(value, "getUserPreferred"):
            editor = QtWidgets.QLineEdit(value.getUserPreferred()[0])
            editor.setEnabled(editable)
            editor.editingFinished.connect(
                lambda property_name=name, control=editor: self._write_quantity_property(
                    obj, property_name, control.text(), control
                )
            )
            return editor

        if enumerations:
            editor = QtWidgets.QComboBox()
            editor.addItems(enumerations)
            editor.setCurrentText(str(value))
            editor.setEnabled(editable)
            editor.currentTextChanged.connect(
                lambda new_value, property_name=name: self._write_property(
                    obj, property_name, new_value
                )
            )
            return editor

        if property_type == "App::PropertyBool":
            editor = QtWidgets.QCheckBox()
            editor.setChecked(bool(value))
            editor.setEnabled(editable)
            editor.toggled.connect(
                lambda new_value, property_name=name: self._write_property(
                    obj, property_name, new_value
                )
            )
            return editor

        if property_type.startswith("App::PropertyInteger"):
            editor = QtWidgets.QSpinBox()
            editor.setRange(-2147483648, 2147483647)
            editor.setValue(int(value))
            editor.setEnabled(editable)
            editor.editingFinished.connect(
                lambda property_name=name, control=editor: self._write_property(
                    obj, property_name, control.value()
                )
            )
            return editor

        if property_type in {
            "App::PropertyFloat",
            "App::PropertyDistance",
            "App::PropertyLength",
            "App::PropertyAngle",
            "App::PropertyPercent",
        }:
            editor = QtWidgets.QDoubleSpinBox()
            editor.setDecimals(2)
            editor.setRange(-1e12, 1e12)
            editor.setValue(float(value))
            editor.setEnabled(editable)
            editor.editingFinished.connect(
                lambda property_name=name, control=editor: self._write_property(
                    obj, property_name, control.value()
                )
            )
            return editor

        if property_type in ("App::PropertyVector", "App::PropertyVectorDistance"):
            editor = QtWidgets.QWidget()
            row = QtWidgets.QHBoxLayout(editor)
            row.setContentsMargins(0, 0, 0, 0)
            controls = []
            for component in (value.x, value.y, value.z):
                spin = QtWidgets.QDoubleSpinBox()
                spin.setDecimals(2)
                spin.setRange(-1e12, 1e12)
                spin.setValue(float(component))
                spin.setEnabled(editable)
                row.addWidget(spin)
                controls.append(spin)
            for spin in controls:
                spin.editingFinished.connect(
                    lambda property_name=name, fields=controls: self._write_property(
                        obj,
                        property_name,
                        App.Vector(*(field.value() for field in fields)),
                    )
                )
            return editor

        if property_type.startswith("App::PropertyString"):
            editor = QtWidgets.QLineEdit(str(value))
            editor.setEnabled(editable)
            editor.editingFinished.connect(
                lambda property_name=name, control=editor: self._write_property(
                    obj, property_name, control.text()
                )
            )
            return editor

        editor = QtWidgets.QLabel(str(value))
        editor.setEnabled(False)
        return editor

    @staticmethod
    def _write_quantity_property(obj, name, text, editor):
        try:
            quantity = App.Units.Quantity(text)
            if quantity.Unit == App.Units.Unit():
                current_value = getattr(obj, name)
                quantity = App.Units.Quantity(quantity.Value, current_value.Unit)
            VarSetTaskPanel._write_property(obj, name, quantity)
        except Exception as error:
            editor.setText(getattr(obj, name).getUserPreferred()[0])
            App.Console.PrintError(
                "VarSet Task Panel: could not parse '{}': {}\n".format(name, error)
            )

    @staticmethod
    def _write_property(obj, name, value):
        if getattr(obj, name) == value:
            return

        document = obj.Document
        document.openTransaction("Edit VarSet parameter")
        try:
            setattr(obj, name, value)
            document.recompute()
            document.commitTransaction()
        except Exception as error:
            document.abortTransaction()
            App.Console.PrintError(
                "VarSet Task Panel: could not edit '{}': {}\n".format(name, error)
            )


def start():
    global _task_panel_monitor

    if _task_panel_monitor is None:
        _task_panel_monitor = QtCore.QTimer(Gui.getMainWindow())
        _task_panel_monitor.setInterval(250)
        _task_panel_monitor.timeout.connect(_update_task_panel)
        _task_panel_monitor.start()
        _update_task_panel()


def _show_task_watchers_enabled():
    preferences = App.ParamGet("User parameter:BaseApp/Preferences/General")
    return preferences.GetBool("ShowTaskWatcher", True)


def _get_task_view():
    main_window = Gui.getMainWindow()
    if main_window is None:
        return None

    dock = main_window.findChild(QtWidgets.QDockWidget, _TASK_PANEL_DOCK_NAME)
    if dock is not None:
        return dock.widget()

    for candidate in main_window.findChildren(QtWidgets.QDockWidget):
        task_view = candidate.widget()
        if (
            task_view is not None
            and task_view.metaObject().className().rsplit("::", 1)[-1] == "TaskView"
        ):
            return task_view
    return None


def _is_task_panel(widget):
    return widget.metaObject().className().rsplit("::", 1)[-1] == "TaskPanel"


def _get_editor_layout(task_panel):
    suggestion_area = task_panel.findChild(QtWidgets.QScrollArea)
    if suggestion_area is None:
        return None
    suggestion_panel = suggestion_area.widget()
    return suggestion_panel.layout() if suggestion_panel is not None else None


def _is_editor_widget(widget):
    header = widget.findChild(_TaskPanelHeader, _EDITOR_HEADER_OBJECT_NAME)
    arrow_label = widget.findChild(QtWidgets.QLabel, _EDITOR_ARROW_OBJECT_NAME)
    content_widget = widget.findChild(
        QtWidgets.QWidget, _EDITOR_CONTENT_OBJECT_NAME
    )
    return (
        header is not None
        and arrow_label is not None
        and content_widget is not None
        and content_widget.layout() is not None
    )


def _set_task_panel_visible(task_panel, visible, obj=None):
    editor_widget = task_panel.findChild(QtWidgets.QWidget, _EDITOR_OBJECT_NAME)

    if editor_widget is not None and not _is_editor_widget(editor_widget):
        editor_layout = _get_editor_layout(task_panel)
        if editor_layout is not None:
            editor_layout.removeWidget(editor_widget)
        editor_widget.hide()
        editor_widget.setParent(None)
        editor_widget.deleteLater()
        editor_widget = None

    if visible:
        if editor_widget is None:
            editor_layout = _get_editor_layout(task_panel)
            if editor_layout is None:
                return
            editor = VarSetTaskPanel()
            editor_widget = editor.widget
            editor_layout.insertWidget(0, editor_widget)
        else:
            editor = VarSetTaskPanel(editor_widget)

        editor._set_object(obj)
        editor_widget.show()
        return

    if editor_widget is not None:
        VarSetTaskPanel(editor_widget)._set_object(None)
        editor_widget.hide()


def _update_task_panel():
    task_view = _get_task_view()
    if task_view is None:
        return

    current_panel = task_view.currentWidget()
    if current_panel is None or not _is_task_panel(current_panel):
        current_panel = None

    selected_varsets = [
        obj
        for obj in Gui.Selection.getSelection()
        if obj.TypeId == "App::VarSet" or obj.isDerivedFrom("App::VarSet")
    ]
    selected_varset = selected_varsets[0] if len(selected_varsets) == 1 else None
    show_editor = (
        current_panel is not None
        and selected_varset is not None
        and not Gui.Control.activeDialog()
        and _show_task_watchers_enabled()
    )

    task_panels = [
        widget
        for widget in task_view.findChildren(QtWidgets.QWidget)
        if _is_task_panel(widget)
    ]
    if current_panel is not None and current_panel not in task_panels:
        task_panels.append(current_panel)

    for task_panel in task_panels:
        _set_task_panel_visible(
            task_panel,
            show_editor and task_panel == current_panel,
            selected_varset if task_panel == current_panel else None,
        )
