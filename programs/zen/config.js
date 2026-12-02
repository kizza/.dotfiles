// Firefox skips this first line. Installed into Zen.app by `zen-folders-install`; loads the watcher from the dotfiles.
try {
  const folder = Services.dirsvc.get("Home", Ci.nsIFile);
  folder.append(".config");
  folder.append("zen-folders");

  // `loadSubScript` refuses `file://`, so the folder is served as `resource://zen-folders/` instead.
  Services.io.getProtocolHandler("resource").QueryInterface(Ci.nsIResProtocolHandler)
    .setSubstitution("zen-folders", Services.io.newFileURI(folder));

  // Into each browser window, where Zen's folder code and the file APIs live; `ignoreCache` picks up a `switch`.
  Services.obs.addObserver(window => {
    Services.scriptloader.loadSubScriptWithOptions("resource://zen-folders/watcher.js", { target: window, ignoreCache: true });
  }, "browser-delayed-startup-finished");
} catch (error) {
  Components.utils.reportError(error);
}
