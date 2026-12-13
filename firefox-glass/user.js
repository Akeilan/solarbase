// Firefox Glass (Commodore Solar): settings for the glass browser profile.
// Page backgrounds show the desktop, blurred by Cinnamon, through a tint.
user_pref("browser.tabs.allow_transparent_browser", true);   // pages may be see-through
user_pref("mozilla.widget.use-argb-visuals", true);          // see-through window on X11
user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true); // load chrome/*.css
user_pref("browser.display.background_color", "#00000000");
user_pref("browser.display.background_color.dark", "#00000000");
user_pref("browser.display.use_system_colors", false);
user_pref("browser.display.document_color_use", 0);
user_pref("layout.css.prefers-color-scheme.content-override", 0); // sites in dark mode
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.startup.homepage", "http://giggle.local:4242/"); // Giggle, the home search engine
// Save dialogs through the desktop portal: Filescape shows where the file will go
user_pref("widget.use-xdg-desktop-portal.file-picker", 1);
