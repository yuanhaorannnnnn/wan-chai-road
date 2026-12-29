# Wan Chai Road · 灣仔道 R5.1

This dataset contains no executable loader. Use a Roadworld reader supporting road package v2. From an installed platform run `python -m roadworld.api --worlds-dir /absolute/path/to/Roadworld/D`. No component override is required. To verify the archive here, run `sha256sum --quiet -c SHA256SUMS`.

- [Manifest](D/world/manifest.json), [calibration](D/world/calibration.json), [provenance](D/world/provenance.json). Right-handed metres, +Z up, left-hand traffic, 282.034 m. Add [835500, 815900, 0] for the EPSG:2326 grid and the original vertical frame.
- [Static collision inventory](D/world/static/index.json). Use contact_mesh.npz and coverage.npz for road support. Append the static shell once. Read full box dimensions and exclude inactive IDs. The optional taxi is absent by default. D/bodies.json is a baseline only, never stack it with the fixtures. Shell geometry IDs map to the [primitive table](study/surfaces_D.json).
- [Checks](verification.json) include native Session contacts, a controlled clear and obstructed drive and separate triangle query tests. The live LiDAR uses sampled geometry. No measured intensity or wet-road coefficient is supplied. Unknown areas are not certified clear. Storefronts and traffic are synthetic. See [credits and rights](NOTICE.md).
