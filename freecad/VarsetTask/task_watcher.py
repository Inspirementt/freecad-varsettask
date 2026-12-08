import FreeCAD as App
import FreeCADGui as Gui

try:
    from PySide import QtCore, QtWidgets
except ImportError:
    from PySide import QtCore, QtGui as QtWidgets


_watcher = None
_workbench_monitor = None
_active_workbench_name = None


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


class VarSetTaskWatcher:
    title = "Edit VarSet parameters"
    icon = "VarSet"

    def __init__(self):
        self.widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.widget)
        self.layout.setContentsMargins(6, 6, 6, 6)
        self.layout.setSpacing(4)
        self.current_key = None
        self.current_object = None

    @property
    def widgets(self):
        return [self.widget]

    def shouldShow(self):
        selection = Gui.Selection.getSelection()
        if len(selection) != 1 or selection[0].TypeId != "App::VarSet":
            self._set_object(None)
            return False

        obj = selection[0]
        if _property_view_is_visible():
            self._set_object(None)
            return False

        self._set_object(obj)
        return True

    def _set_object(self, obj):
        key = None if obj is None else (obj.Document.Name, obj.Name)
        if key == self.current_key:
            return

        self.current_key = key
        self.current_object = obj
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
            VarSetTaskWatcher._write_property(obj, name, quantity)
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
    global _watcher, _workbench_monitor, _active_workbench_name

    if _watcher is None:
        _register_watcher()
        _active_workbench_name = _get_active_workbench_name()

    if _workbench_monitor is None:
        _workbench_monitor = QtCore.QTimer(Gui.getMainWindow())
        _workbench_monitor.setInterval(500)
        _workbench_monitor.timeout.connect(_restore_watcher_after_workbench_change)
        _workbench_monitor.start()


def _register_watcher():
    global _watcher

    watcher = VarSetTaskWatcher()
    Gui.Control.addTaskWatcher([watcher])
    _watcher = watcher


def _get_active_workbench_name():
    workbench = Gui.activeWorkbench()
    return workbench.name() if workbench is not None else None


def _restore_watcher_after_workbench_change():
    global _active_workbench_name

    workbench_name = _get_active_workbench_name()
    if workbench_name == _active_workbench_name:
        return

    _active_workbench_name = workbench_name
    if workbench_name is not None:
        _register_watcher()
