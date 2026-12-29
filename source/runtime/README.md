# Wan Chai Road · 灣仔道 R5

Open a terminal here and run `python3 open_world.py --check`, then `python3 open_world.py`. No Blender installation is required. Set `HK_MAIN` to an installed [Roadworld](https://github.com/yuanhaorannnnnn/road-world-model) checkout with its Python adapters and PhysX Vehicle2 library. The launcher registers [the static geometry component](D/drive-components.json). Loading only the world directory skips these additional contacts.

- [World manifest](D/world/manifest.json), [origins and camera calibration](D/world/calibration.json), [provenance](D/world/provenance.json). Local right-handed metres, +Z up, left-hand traffic, 282.034 m. Add [835500, 815900, 0] to local coordinates for the EPSG:2326 grid and the original vertical frame.
- [Roadside collision inventory](D/roadside/index.json). Road support and validity use contact_mesh.npz and coverage.npz. Add the roadside shell once. The optional taxi is absent by default. Geometry IDs in the shell map to the [primitive table](study/surfaces_D.json).
- [Verification](verification.json). Run `./D/check.sh mounted` for the 11 parked-vehicle tests, `./D/check.sh both` for taxi absence and presence, and `./D/check.sh lidar` for the optional stationary triangle queries. Use `sha256sum --quiet -c SHA256SUMS` to check the package.
- Native RGB uses the Roadworld renderer. LiDAR uses sampled geometry. No measured intensity or wet-road coefficient is supplied. Unknown areas are not certified clear. Storefronts and traffic are synthetic. See [data credits and rights](NOTICE.md).
