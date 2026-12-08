import FreeCAD as App
import FreeCADGui as Gui

try:
    from PySide import QtCore, QtWidgets
except ImportError:
    from PySide import QtCore, QtGui as QtWidgets


_task_panel_monitor = None
_TASK_PANEL_DOCK_NAME = "Std_TaskView"
_EDITOR_OBJECT_NAME = "varsetTaskPanelEditor"
_WATCHER_AREA_HIDDEN_PROPERTY = "varsetTaskPanelHidWatcherArea"


def _property_view_is_visible():
    main_window = Gui.getMainWindow()
    if main_window is None:
        return False

    editors = main_window.findChildren(QtWidgets.QWidget, "propertyEditorData")
    for editor in editors:
        property_view = editor.parentWidget()
        if property_view is not None:
            property_view = property_view.parentWidget()
        if property_view is not None and property_view.isVisibleTo(main_window):
            return True
    return False


class VarSetTaskPanel:
    def __init__(self, widget=None):
        self.widget = widget if widget is not None else QtWidgets.QWidget()
        self.widget.setObjectName(_EDITOR_OBJECT_NAME)
        self.layout = self.widget.layout()
        if self.layout is None:
            self.layout = QtWidgets.QVBoxLayout(self.widget)
            self.layout.setContentsMargins(6, 6, 6, 6)
            self.layout.setSpacing(4)
        self.current_key = self.widget.property("varsetTaskPanelCurrentKey") or ""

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
    return dock.widget() if dock is not None else None


def _is_task_panel(widget):
    return widget.metaObject().className().rsplit("::", 1)[-1] == "TaskPanel"


def _get_contextual_layout(task_panel):
    layout = task_panel.layout()
    if layout is None or layout.count() == 0:
        return None
    return layout.itemAt(0).layout()


def _set_task_panel_visible(task_panel, visible, obj=None):
    editor_widget = task_panel.findChild(QtWidgets.QWidget, _EDITOR_OBJECT_NAME)
    scroll_area = task_panel.findChild(QtWidgets.QScrollArea)

    if visible:
        if editor_widget is None:
            contextual_layout = _get_contextual_layout(task_panel)
            if contextual_layout is None:
                return
            editor = VarSetTaskPanel()
            editor_widget = editor.widget
            contextual_layout.insertWidget(0, editor_widget)
        else:
            editor = VarSetTaskPanel(editor_widget)

        editor._set_object(obj)
        editor_widget.show()

        if scroll_area is not None and not task_panel.property(
            _WATCHER_AREA_HIDDEN_PROPERTY
        ):
            if not scroll_area.isHidden():
                task_panel.setProperty(_WATCHER_AREA_HIDDEN_PROPERTY, True)
                scroll_area.hide()
        return

    if editor_widget is not None:
        VarSetTaskPanel(editor_widget)._set_object(None)
        editor_widget.hide()

    if task_panel.property(_WATCHER_AREA_HIDDEN_PROPERTY):
        task_panel.setProperty(_WATCHER_AREA_HIDDEN_PROPERTY, False)
        if scroll_area is not None:
            scroll_area.show()


def _update_task_panel():
    task_view = _get_task_view()
    if task_view is None:
        return

    current_panel = task_view.currentWidget()
    if current_panel is None or not _is_task_panel(current_panel):
        current_panel = None

    selection = Gui.Selection.getSelection()
    selected_varset = (
        selection[0]
        if len(selection) == 1 and selection[0].TypeId == "App::VarSet"
        else None
    )
    show_editor = (
        current_panel is not None
        and selected_varset is not None
        and not Gui.Control.activeDialog()
        and not _property_view_is_visible()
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
