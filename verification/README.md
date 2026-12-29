# R5 · Reconstruction check

The public downloads come from a new offline build. The original review scene was opened for comparison after building. [Per-file and per-image measurements](comparison.json) compare the reference with the published build. [Runtime tests](tests.json) cover the reconstructed district. [Release digests](SHA256SUMS) apply to the three downloadable archives.

## What reproduced

| Comparison | Result |
|---|---|
| Two separate empty geometry builds | All 397 pre-bake meshes, 9 generated tables and the lane response map matched byte for byte |
| Blender data | Inspected fields matched across 365 meshes, 668 object transforms, 332 materials, 188 lights, 69 cameras, 38 animation actions and two timelines |
| Packed images | 284 of 285 matched exactly. The remaining image was the newly rendered gallery cover |
| Six 4K selections | Maximum absolute difference of one code value per RGB channel on an 8-bit scale |
| Runtime models | 378 of 397 GLBs matched byte for byte. The other 19 retained their authoring geometry, UVs, normals, materials and original colors. 24 baked color channels differed by one code value |
| Trajectory and physics | All 528 camera poses, intrinsics, times and signal states matched. Calibration, support, coverage, static collision geometry, vehicle placements, pursuit table and sensor surface files matched byte for byte |

The build used a new workspace, regenerated intermediate geometry, no network and no access to the previous Blender file, delivered world or earlier render caches. The first run was executed in stages while the build scripts were being assembled. The photo wrapper exited with a shell error after all 16 images had been written. A rerun of the corrected stage validated all 16 PNGs and 17 parameter files without changing any digests. A second empty build tested the geometry entry point using the packaged inputs. The full GPU build was not repeated a second time.

## What the tests cover

The packaged simulator was opened in Roadworld. The driver camera and the geometric LiDAR reported observations from the same session after seven advances. They have separate sampling windows. All 11 targeted vehicle contacts were reproduced. Removing the roadside extension with the ego collider held constant removed those contacts. The clear-road replay reached the end zone. With the taxi in place the first body contact was with the taxi at 17.14 seconds.

These are tests of the model under the specified controls. The 528-pose track is a prescribed camera path. It does not certify an autonomous driving policy, real-world alignment, road friction or sensor intensity. Scene identifiers change when the generated gallery, data credits and related hashes change.

## Shared compiler check after R5

The current source retrieves common compiler tools from the same pinned Roadworld commit as the Python package. The unneeded general GIS reader is excluded. After applying the Hong Kong assembly patch, all 11 shared files used here (including the plan) matched their original R5 bytes. A new isolated geometry build reproduced the [397-mesh inventory digest](repeat.json). The platform verifier also passed on the intermediate district and the local R5 reference. This packaging change did not rerun the GPU bake or regenerate the release archives.
