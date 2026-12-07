# VarSet Task Panel

A FreeCAD addon that shows the selected `App::VarSet` properties in the Tasks
panel when the Tasks panel is otherwise available.

The editor uses FreeCAD task watchers, so it behaves like suggested actions:
it does not replace an active command's task dialog and is hidden when the
Data property view is visible. The task-watcher display also follows FreeCAD's
**Show Task Watchers** preference.

Properties are grouped by their FreeCAD property category. Common scalar,
boolean, enumeration, string, and vector properties can be edited directly.
Other property types are shown read-only. Property edits create an undoable
document transaction and recompute the document.

Install this repository through FreeCAD's Addon Manager, then restart FreeCAD.
The watcher is registered automatically when the addon loads.