// Reduce idle work on the 1 GiB H3. All settings can be overridden by the user.
pref("browser.newtab.preload", false);
pref("browser.tabs.min_inactive_duration_before_unload", 300000);
pref("browser.sessionstore.max_tabs_undo", 4);
pref("browser.sessionstore.max_windows_undo", 1);
pref("browser.cache.memory.capacity", 16384);
pref("dom.ipc.processPrelaunch.enabled", false);
pref("network.prefetch-next", false);
pref("intl.locale.requested", "");
