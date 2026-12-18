// Test the algorithm with a minimal Plasma API double. Actual Plasma still needs a VM.
const assert = require("node:assert/strict");
const source = require("node:fs").readFileSync(__dirname + "/../image/layout.js", "utf8");
const vm = require("node:vm");
const all = [];
class Widget {
  constructor(type, index) { this.type = type; this.index = index; this.options = {}; }
  writeConfig(key, value) { this.options[key] = value; }
  reloadConfig() { this.reloaded = true; }
}
class Panel {
  constructor() { this.items = []; this.location = "bottom"; all.push(this); }
  widgets(type) { return this.items.filter(item => !type || item.type === type); }
  addWidget(item) {
    if (typeof item === "string") item = new Widget(item, this.items.length);
    for (const panel of all) panel.items = panel.items.filter(other => other !== item);
    this.items.push(item);
    return item;
  }
}
function apply() { vm.runInNewContext(source, { panels: () => all, Panel }); }
apply();
assert.equal(all.length, 0);
const first = new Panel();
apply();
assert.equal(all.length, 1);
const menu = first.addWidget("org.kde.plasma.kickoff");
const tasks = first.addWidget("org.kde.plasma.icontasks");
const tray = first.addWidget("org.kde.plasma.systemtray");
apply();
assert.equal(all.length, 2);
assert.equal(first.location, "top");
assert.equal(first.widgets("org.kde.plasma.systemtray")[0], tray);
assert.equal(menu.options.icon, "sanuos-home");
assert.equal(all[1].items[0], tasks);
assert.equal(all[1].alignment, "center");
assert.equal(all[1].lengthMode, "fit");
assert.equal(tasks.options.launchers.split(",")[0], "applications:sanuos-home.desktop");
apply();
assert.equal(all.length, 2);
console.log("Panel model passed. Default, custom, empty and repeat cases checked.");
