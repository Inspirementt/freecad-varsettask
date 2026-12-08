# VarSet Task Panel

A FreeCAD addon that shows the selected `App::VarSet` properties in the Tasks
panel when the Tasks panel is otherwise available.

The editor appears in the Tasks panel when a VarSet is selected and no command
task dialog is active. It follows FreeCAD's **Show Task Watchers** preference.
Native workbench task watchers and their suggestions remain visible alongside
the VarSet editor.

Data properties are grouped by their FreeCAD property category; View-only
properties are excluded. Properties marked read-only or hidden by FreeCAD are
still shown, but remain non-editable. Unit-bearing properties display using
FreeCAD's preferred units and can be edited with unit-aware input. Numeric
editors use two decimal places. Common scalar, boolean, enumeration, string,
and vector properties can be edited directly. Other property types are shown
read-only. Property edits create an undoable document transaction and recompute
the document.

Requires FreeCAD 1.0 or later (where `App::VarSet` is available). Install this
repository through FreeCAD's Addon Manager. The manager prompts you to restart
FreeCAD after installing or updating the workbench so the changes can load. The
Tasks panel integration starts automatically and survives workbench changes
without replacing the active workbench's task watchers.

The addon uses FreeCAD's namespaced layout: Python modules are in
`freecad/VarsetTask/`, and the workbench icon is in
`freecad/VarsetTask/Resources/icons/`. The repository root contains the README
and `package.xml`.
