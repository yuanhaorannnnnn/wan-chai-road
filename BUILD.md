# Build Wan Chai Road from an empty scene

The build does not need an earlier scene, exported world, reference image or lighting cache. The 282.034 m alignment is inferred. All checks are against the model, without a claim of survey-grade accuracy.

## Environment

Tested on Linux x86-64 with an RTX 4090, OptiX, Blender 4.3.0 as a Python module and Bubblewrap. Use a writable local disk with 25 GiB free and a machine with ample RAM. The scripts use GNU utilities. Install Bash, Git, Bubblewrap, the NVIDIA driver, DejaVu, Liberation including Narrow, Noto CJK including Black and Arphic UKai. Check font filenames against `source/hk5/signs.py` and `ground.py`. The fonts are read locally. Changes in font versions, numerical libraries, GPU kernels and drivers can affect generated geometry or pixel values.

The build expects an installed [Roadworld checkout](https://github.com/yuanhaorannnnnn/road-world-model/tree/9d997cd8e4ddb2cbf8e1687014442796790720f9) at `HK_MAIN`. Use the linked revision on `feat/static-contact-assets` for both loading and rebuilding the district. It reads the shared city tools and the base Hong Kong plan from the same local Git object. The platform working tree stays untouched. A shallow checkout must contain the pinned commit before starting offline.

### Ownership of the scene compiler

- Roadworld provides the street prop generator, mesh baker, city compiler modules and district verifier. Only the required modules are extracted. The generic GIS reader is not used for this survey.
- This repository owns the [Hong Kong preparation code](source/compiler/tools/hk_pilot), [R5 model](source/hk5) and [assembly patch](source/wan-chai-assembly.patch). The patch lets the builder select Hong Kong's survey profile and catalogue and populate the scene before exporting the sensor surface. It applies only to the disposable build tree.
- Viewing the Blender scene needs none of these tools. Running the simulation still requires Roadworld.

### Tool environments

| Location | Tested environment |
|---|---|
| `CONDA_BASE/bin/python3` | Python 3.11.7, NumPy 1.26.4, SciPy 1.15.3, Pillow 9.2.0, OpenCV 4.11.0, Numba 0.59.1, fontTools 4.25.0 |
| `$HK_MAIN/.artifacts/horizon-20261215/blender` | venv of that interpreter with bpy 4.3.0 and NumPy 1.26.4 |
| `$HK_MAIN/.deps/gsplat-env` | Platform Python 3.10.19, NumPy 1.26.4, SciPy 1.15.3, Pillow 12.3.0, Numba 0.61.2, OpenCV 4.10.0 |
| `$HK_MAIN/.deps/adapters-env`, `gis-env` | Platform venvs using the 3.10 interpreter, with pyproj 3.7.1 in the GIS environment |
| `$HK_MAIN/.deps/roadworld-physx-build/libroadworld_physx.so` | PhysX Vehicle2 adapter from Roadworld's `tools/build_physx.sh` |

## Prepare once

Use the input archive attached to the release. Unzip it in this repository. It provides `assets/survey` and `assets/textures`. The two external wheels are obtained directly from the package index before entering offline mode. No editor caches, application binaries or proprietary SDKs are bundled.

```bash
export HK_MAIN=/absolute/path/to/road-world-model
export CONDA_BASE=/absolute/path/to/conda-prefix
"$CONDA_BASE/bin/python3" -m pip download --no-deps --only-binary=:all: --require-hashes \
  -r source/requirements-wheels.txt -d assets/wheels
sha256sum --quiet -c inputs.sha256
```

See [NOTICE.md](NOTICE.md) for survey, timetable and material credits. The frozen GTFS data keeps stop selection independent of changes to live transit feeds. The two OBJ tiles are 28_25 and 29_25. Twenty textures and environment maps come from Poly Haven. The sky JPEG uses tone mapping of the 1K sky. No external project directory is required.

## Reconstruct

```bash
scratch=$(mktemp -d)
bash source/rebuild.sh "$scratch/build"
ls "$scratch/build/result"
```

The destination must be new and outside this checkout. Run the entry point once. Every stage writes a dedicated log under the destination. No network access is needed during the reconstruction. The sandbox mounts the declared source, data and installed toolchain read-only. Only the new build tree and private temporary locations are writable.

1. Regenerate the city props in an empty Blender scene. Decode the aerial tiles, infer the street alignment and build the intermediate survey, support, placement and camera tables. The `hk-pilot` directory is generated inside the run. The 528 calibrated poses are recomputed without replaying an old video.
2. Generate 397 model assets, including all levels of detail. Bake sky and indirect light at 192 samples. Transfer light into the runtime representation while retaining modelling attributes.
3. Derive sensor geometry and refine the stationary vehicle samples. Independently render 16 Cycles plates for the embedded Roadworld camera gallery. The six selected images use frames 1, 2, 3, 6, 10 and 14 of the same 4K morning shoot at up to 224 samples, seed 329, AgX, exposure 0.744. There is no post-render retouching.
4. Bind the verified inputs. Build the static collision assets, check support and replay controls. Build the two Blender timelines, inspect poses, pack the images and apply the final preview settings. The second timeline opens on a 240-frame preview at 24 fps. Persistent Data is disabled on both scenes.
5. Read the two independent outputs under `result/Visual` and `result/Roadworld`. See `Roadworld/README.md` for operating the platform. The Blender file contains no simulator or startup script.

## Check an existing dataset independently

Only the platform is required to drive. For the optional regression tests below use this source checkout, the unpacked dataset and an installed v2 platform. These scripts are test clients. Keep them outside the dataset.

```bash
export PYTHONPATH="$HK_MAIN"
export ROADWORLD_PHYSX_LIB="$HK_MAIN/.deps/roadworld-physx-build/libroadworld_physx.so"
export WAN_CHAI_DATA=/absolute/path/to/Roadworld/D
for check in test_drive replay observe; do
  "$HK_MAIN/.deps/adapters-env/bin/python" -B "source/checks/$check.py"
done
```

The native contact pairs exercise Session. The separate low-level replay toggles the taxi for a physics-only control. Triangle probes are offline LiDAR checks. For live camera and scanner readback use the API check below.

## Compare after the build

Unpack the release files into a reference directory with the same two child directories. The following command opens the reference only after the reconstruction. Use the same platform checkout and Python environment as above.

```bash
export BP="$HK_MAIN/.artifacts/horizon-20261215/blender/bin/python"
"$CONDA_BASE/bin/python3" -B source/compare.py /absolute/path/to/reference \
  "$scratch/build/result" "$scratch/comparison.json"
```

The comparison inspects the actual geometry and animation data, shading, cameras, lights, frame settings, packed images, original mesh attributes, road and sensor bindings, camera calibrations and six 4K RGB images. Container hashes, archive timestamps, embedded cover compression and metadata may vary between builds. The verification record reports observations for a particular build. It is not a cross-device accuracy guarantee.

## Smaller checks

Use `bash source/rebuild.sh "$scratch/geometry" --geometry-only` with a fresh path to stop after procedural modelling. This does not prove a full reconstruction. The complete build regenerates both the 192-sample vertex bake and the 4K gallery.

To test the new platform scene in a local session, keep the same `HK_MAIN`, then run

```bash
export HK_AD_ROOT="$scratch/build/result/Roadworld"
"$CONDA_BASE/bin/python3" -B source/launch_audit.py "$scratch/readback"
```

The test advances a temporary solo session seven times and reads a driver JPEG and the geometric scan. Sampling windows and delivery times differ. Retain both clocks when interpreting the data.
