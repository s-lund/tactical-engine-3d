# What is in the packed game, and whose it is

First list, as of the trial of step 2. **Nothing here is settled by the one who wrote it down.** Points marked ⚠ have to be answered by the owner before the game is passed on to anybody.

| Part | Origin | Licence | May it be passed on? |
|---|---|---|---|
| Rules | SRD 5.2, see `NOTICE` | CC-BY-4.0 | yes, with the text of `NOTICE` word for word |
| Server, Godot scripts, story texts | this project | the owner's | the owner decides |
| ⚠ Sprites of all 80 kinds, portraits, pictures of spells and projectiles | `assets/sprites`; `ASSETS.md` says nothing about where they come from | not written down | **unclear** |
| ⚠ 12 figures in 3D | made in `workshop-3d/`, the bodies on the MakeHuman base mesh and its sliders; faces, hair, clothes and movements by the workshop | the workshop names MakeHuman, but no licence text lies there | **to be confirmed**, with the licence text of the version that was used |
| ⚠ Bodies, faces, hair, clothes and weapons of the creator (`heroes/`) | made from `workshop-3d/`: bodies and sliders on the MakeHuman base mesh, faces, hair, clothes, weapons and movements by the workshop | as the figures above | **to be confirmed** together with them |
| ⚠ Things copied from photos of shops | single weapons, shields and clothes were modelled after such photos (`photos-to-assets`). The photos are not in the package | own models after foreign goods | **to be confirmed**, item by item, for those that the figures wear |
| 11 pieces of scenery in 3D | made in `workshop-3d/` after the sprites | as the sprites | as the sprites |
| Ground textures | `scripts/generate_terrain_pbr.mjs` | project original, CC0 (`ASSETS.md`) | yes |
| ⚠ Sounds (in the package, not played yet) | Mixkit; three from OpenGameArt | Mixkit Sound Effects Free License; CC0 | as part of a game probably, not as single files. The files lie in the `.pck`; to be read again before publishing |
| Fonts: Alegreya SC Bold, Alegreya Sans Medium and Bold | Google Fonts, in `fonts/` | SIL Open Font License 1.1 | yes, with the licence texts, which lie beside them and are in the package |
| Godot 4.7.2 | godotengine.org | MIT, with parts under other free licences | yes, with its licence texts in the credits (`Engine.get_license_text()`, `Engine.get_copyright_info()`) |
| Python 3.12 | python-build-standalone, as uv installs it | PSF licence, with OpenSSL, SQLite and others | yes, with `server/python/LICENSE.txt` |
| 17 Python packages: annotated-doc, annotated-types, anyio, fastapi, h11, pydantic, pydantic_core, PyYAML, typing-inspection (MIT) · click, colorama, idna, networkx, numpy, starlette, uvicorn (BSD, numpy with parts under other free licences) · typing_extensions (PSF) | PyPI | as named | yes; the licence texts lie in `server/python/Lib/site-packages/*.dist-info` |

The game opens with the text of `NOTICE`, word for word. The complete list of credits comes with step 10.
