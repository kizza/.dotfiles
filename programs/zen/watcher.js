// Builds Zen folders from the requests `zen-folder` drops in the inbox. Loaded into each browser window by `config.js`.
(function () {
  const state = PathUtils.join(Services.dirsvc.get("Home", Ci.nsIFile).path, ".local", "state", "zen-folders");
  const inbox = PathUtils.join(state, "inbox");
  const log = PathUtils.join(state, "watcher.log");

  record("watching");
  checkInboxEveryTenSeconds();

  async function checkInboxEveryTenSeconds() {
    if (window.closed) return;

    try {
      await checkInbox();
    } catch (error) {
      record(`error: ${error}`);
    }
    setTimeout(checkInboxEveryTenSeconds, 10_000); // after the last check settles, so a request is never built twice
  }

  async function checkInbox() {
    if (Services.wm.getMostRecentWindow("navigator:browser") !== window) return; // one window answers, not each
    if (!(await IOUtils.exists(inbox))) return;

    for (const path of await IOUtils.getChildren(inbox)) {
      if (!path.endsWith(".json")) continue;

      try {
        const { label, urls } = await IOUtils.readJSON(path);
        await replaceFolder(label, urls);
        record(`built ${label} with ${urls.length} tabs`);
      } catch (error) {
        await IOUtils.writeUTF8(path.replace(/\.json$/, ".failed"), String(error));
        record(`failed: ${error}`);
      }
      await IOUtils.remove(path);
    }
  }

  // A folder already called `label` is closed first, so a second request re-sequences the stack.
  async function replaceFolder(label, urls) {
    const stale_folders = gBrowser.tabGroups.filter(group => group.isZenFolder && group.label === label);
    for (const folder of stale_folders) await folder.delete();

    const triggeringPrincipal = Services.scriptSecurityManager.getSystemPrincipal();
    const tabs = urls.map(url => gBrowser.addTab(url, { triggeringPrincipal, skipAnimation: true }));
    gZenFolders.createFolder(tabs, { label });
  }

  function record(message) {
    IOUtils.writeUTF8(log, `${new Date().toISOString()} ${message}\n`, { mode: "appendOrCreate" });
  }
})();
