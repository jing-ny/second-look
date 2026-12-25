# Fonts

The site serves its own fonts, so no page loads anything from another server. All three are under the SIL Open Font
License 1.1; each licence text is beside the files.

| File | Typeface | Changes |
|---|---|---|
| `Archivo.woff2` | Archivo, by Omnibus-Type | Latin subset; weight 500 to 900, width 100 to 125 |
| `SourceSerif4.woff2` | Source Serif 4, by Adobe | Latin subset; weight 400 to 700, optical size fixed at 16 |
| `IBMPlexMono-400.woff2`, `IBMPlexMono-500.woff2` | IBM Plex Mono, by IBM | none: the Latin files as Google Fonts serves them |

The two changed files were cut from the variable fonts in the `google/fonts` repository with fontTools
(`varLib.instancer`, then `subset`).
