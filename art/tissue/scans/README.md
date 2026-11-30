# Scans of real painted tissue (optional)

Drop photos here to replace the procedural placeholder textures. File name = texture role:

board, paper, paper-ochre, paper-red, paper-blue, paper-ink, grass, meadow, sage, forest, sand, beach, rock, snow, sea, shallow

- .png / .jpg / .webp, at least 800 px on the short side
- photograph flat, in daylight, no shadows, fill the frame with the paint
- one sheet per role; the script crops the centre square and makes it tile

Then run:

    python3 tools/tissue/tissue.py all && python3 tools/tissue/pictures.py && python3 tools/tissue/inject.py && python3 tools/csp.py

Every map, panel, button, strip and picture is rebuilt from the scans. `art/tissue/tex/SOURCES.txt` lists which role came from a scan.
