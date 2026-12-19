// Plasma 6. Keep the original menu and system tray. Only touch the stock single panel.
(function () {
    var current = panels();
    if (current.length !== 1 || current[0].location !== "bottom") return;
    var top = current[0];
    var tasks = top.widgets().filter(function(w) { return w.type === "org.kde.plasma.icontasks"; });
    if (tasks.length !== 1) return;
    var task = tasks[0];
    var pos = task.index;
    var dock = new Panel;
    dock.location = "bottom";
    dock.alignment = "center";
    dock.height = 58;
    dock.lengthMode = "fit";
    dock.floating = true;
    dock.hiding = "none";
    top.location = "top";
    top.height = 36;
    top.lengthMode = "fill";
    top.floating = false;
    var moved = dock.addWidget(task);
    if (moved) task = moved;
    task.currentConfigGroup = ["General"];
    // Pass separate launchers to the live Plasma widget, not one joined URL.
    task.writeConfig("launchers", [
        "applications:sanuos-home.desktop",
        "applications:sanuos-workspace.desktop",
        "applications:org.kde.dolphin.desktop",
        "applications:org.kde.konsole.desktop",
        "applications:firefox-esr.desktop",
        "applications:sanuos-pulse.desktop",
        "applications:sanuos-info.desktop",
        "applications:systemsettings.desktop"
    ]);
    task.reloadConfig();
    var spacer = top.addWidget("org.kde.plasma.panelspacer");
    if (spacer) spacer.index = pos;
    var menus = top.widgets().filter(function(w) { return w.type === "org.kde.plasma.kickoff"; });
    if (menus.length) {
        menus[0].currentConfigGroup = ["General"];
        menus[0].writeConfig("icon", "sanuos-home");
        menus[0].reloadConfig();
    }
})();
