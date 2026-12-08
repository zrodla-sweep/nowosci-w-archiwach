# genealogie-kresowe credit: 4 files to replace

Unzip `kresowe-update.zip`. In the repo on GitHub:

1. **Top folder:** Add file > Upload files. Drag in `README.md` and `collect.py`. Commit changes.
2. **`docs` folder:** Add file > Upload files. Drag in `index.html`. Commit changes.
3. **`connector` folder:** Add file > Upload files. Drag in `server.py`. Commit changes.

Do not upload any items.json: the site reads the new labels at once (1 to 2 minutes),
and the next daily refresh adds `hosted_by` and `support_url` to these items in the data.
