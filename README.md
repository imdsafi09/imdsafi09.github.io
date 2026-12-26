# Website

The website at https://imdsafi09.github.io: free desktop apps for Windows and open-source robotics tools.

Plain HTML and CSS. `build.py` puts the shared menu and footer around the texts in `content/`. It needs only Python 3.

| To do this | Change this, then run `python build.py` |
|---|---|
| Change a text | the page in `content/` |
| Change the name of the site | `site` in `settings.json` |
| Add a page to the menu | `MENU` in `build.py` |
| Add news | the list "News" in `content/index.html` |
| Show the Microsoft Store button for Folio | `msStoreUrl` in `settings.json` |

Do not edit the pages next to `build.py` by hand; they are overwritten.

The downloads are the files of the GitHub releases of each app. Visitors get the newest release
automatically. `python build.py --update` also writes the new version numbers into the pages.
