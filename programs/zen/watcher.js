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
        const { label, urls, sync } = await IOUtils.readJSON(path);
        if (sync) {
          await syncFolder(label, urls);
          record(`synced ${label} to ${urls.length} tabs`);
        } else {
          await replaceFolder(label, urls);
          record(`built ${label} with ${urls.length} tabs`);
        }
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

  // A standing folder: wherever the human has moved it, it stays, and so do the tabs still wanted (unreloaded, even
  // if they've navigated within the page). Only missing tabs are added, unwanted ones closed, and the rest reordered.
  async function syncFolder(label, urls) {
    const folder = gBrowser.tabGroups.find(group => group.isZenFolder && group.label === label);
    if (!folder) {
      if (urls.length) await replaceFolder(label, urls);
      return;
    }

    try {
      const triggeringPrincipal = Services.scriptSecurityManager.getSystemPrincipal();
      const wanted = new Map(urls.map(url => [pageKey(url), url]));
      const kept = new Map();
      for (const tab of [...folder.tabs]) {
        const key = pageKey(tab.linkedBrowser?.currentURI?.spec ?? "");
        if (wanted.has(key) && !kept.has(key)) kept.set(key, tab);
        else gBrowser.removeTab(tab, { animate: false });
      }
      if (!urls.length) return; // the folder may go with its last tab; the next sync with members builds it again

      const ordered = [...wanted].map(
        ([key, url]) => kept.get(key) ?? gBrowser.addTab(url, { triggeringPrincipal, skipAnimation: true }),
      );
      const fresh = ordered.filter(tab => tab.group !== folder);
      if (fresh.length) folder.addTabs(fresh);
      for (let index = 1; index < ordered.length; index++) gBrowser.moveTabAfter(ordered[index], ordered[index - 1]);
    } catch (error) {
      record(`sync of ${label} failed, rebuilding it: ${error}`);
      await replaceFolder(label, urls);
    }
  }

  // A pull request stays itself on its Files or Commits tab, so a page is keyed by its path up to the number.
  function pageKey(url) {
    const pull_request = url.match(/^https:\/\/github\.com\/[^/]+\/[^/]+\/pull\/\d+/);
    return pull_request ? pull_request[0] : url.split(/[?#]/)[0];
  }

  function record(message) {
    IOUtils.writeUTF8(log, `${new Date().toISOString()} ${message}\n`, { mode: "appendOrCreate" });
  }
})();
