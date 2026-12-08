# VarSet Task Panel

A FreeCAD addon that shows the selected `App::VarSet` properties in the Tasks
panel when the Tasks panel is otherwise available.

The editor uses FreeCAD task watchers, so it behaves like suggested actions:
it does not replace an active command's task dialog and is hidden when the
Data property view is visible. The task-watcher display also follows FreeCAD's
**Show Task Watchers** preference.

Visible Data properties are grouped by their FreeCAD property category;
View-only and hidden properties are excluded. Unit-bearing properties display
using FreeCAD's preferred units and can be edited with unit-aware input.
Numeric editors use two decimal places. Common scalar, boolean, enumeration,
string, and vector properties can be edited directly. Other property types are
shown read-only. Property edits create an undoable document transaction and
recompute the document.

Requires FreeCAD 1.0 or later (where `App::VarSet` is available). Install this
repository through FreeCAD's Addon Manager, then restart FreeCAD. The watcher is
registered automatically when the addon loads.
The watcher re-registers after a workbench switch, since FreeCAD replaces the
active task-watcher set when another workbench installs its own watchers.

The addon uses FreeCAD's namespaced layout: Python modules are in
`freecad/VarsetTask/`, and the workbench icon is in
`freecad/VarsetTask/Resources/icons/`. The repository root contains the README
and `package.xml`.