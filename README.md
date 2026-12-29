# Wan Chai Road · 灣仔道

A code-built, 282-metre street in Hong Kong. Shopfronts, wet patches, market stalls, parked vehicles and traffic lights share the same street geometry with a driveable [Roadworld](https://github.com/yuanhaorannnnnn/road-world-model) district.

![Morning on Wan Chai Road, looking past the bus stop](docs/wan-chai.jpg)

<p align="center">
  <img width="32%" src="docs/coffeehouse.jpg" alt="Coffee shop sign seen from the pavement">
  <img width="32%" src="docs/delivery.jpg" alt="Two parked delivery scooters">
  <img width="32%" src="docs/citrus.jpg" alt="Fruit stall at opening time">
</p>

## Download R5.1

| File | Use |
|---|---|
| [Visual](https://github.com/yuanhaorannnnnn/wan-chai-road/releases/download/r5/WanChai-Visual.zip) | Editable Blender 4.3 scene and six 3840 × 2160 Cycles images |
| [Dataset](https://github.com/yuanhaorannnnnn/wan-chai-road/releases/download/r5.1/WanChai-Dataset.zip) | Road mesh, coverage, static collisions, calibrated camera trajectory, LiDAR proxy and verification results. No executable code |
| [Build inputs](https://github.com/yuanhaorannnnnn/wan-chai-road/releases/download/r5/WanChai-Inputs.zip) | Two aerial survey tiles, grid index, transit snapshot and texture sources for the [offline build](BUILD.md) |
| [SHA256SUMS](https://github.com/yuanhaorannnnnn/wan-chai-road/releases/download/r5.1/SHA256SUMS) | Release checksums |

### Use the scene as data

Extract the dataset and open the Roadworld directory. No simulator is needed to inspect the files. The package uses a Roadworld-specific layout, with coordinates in metres, a right-handed frame and +Z up. The data describe a synthetic street, not a recorded drive.

| Inside the archive | What it contains |
|---|---|
| `D/world/manifest.json`, `district.json`, `city/` | Spatial reference, asset index, GLB meshes, placements and levels of detail |
| `D/world/calibration.json`, `D/drive.json` | Calibration, trajectory, timed camera poses and signal states |
| `D/world/contact_mesh.npz`, `coverage.npz` | Road support mesh and valid area |
| `D/world/static/`, `D/vehicle-fixtures.json`, `study/surfaces_D.json` | Roadside collision boxes, shell geometry, placements and surface mapping |
| `D/world/visible_surface.npz`, `provenance.json` | Synthetic LiDAR surface samples, source information and limitations |

Use the district index when assembling the scene. Loading every GLB at once would stack alternative detail levels. Read the collision geometry from `contact.static` in the manifest. Skip inactive IDs and load each shape once. The baseline bodies table is a control, not an additional layer. The [build pipeline](BUILD.md) is only needed to regenerate assets.

### Look around in Blender

Open `Visual/WanChai.blend`. All required images are packed. Leave automatic script execution disabled. Use camera view and **F12** for the lighting and materials shown in the stills.

- Scene 01, frames **1, 2, 3, 6, 10, 14** cover the bus stop, café, courier scooter, upper façade, red taxi and fruit stall.
- Switch between frames **17 and 18** to see what the taxi occludes. Frames **60–587** follow the 528-pose driving line.
- Scene 02 holds nine camera moves. The first ten seconds are set as the preview range.

### Drive in Roadworld

Use [Roadworld with road package v2 support](https://github.com/yuanhaorannnnnn/road-world-model/tree/9d997cd8e4ddb2cbf8e1687014442796790720f9). From that installed checkout with the GPU and PhysX libraries built, run

```bash
.deps/adapters-env/bin/python -m roadworld.api --worlds-dir /absolute/path/to/Roadworld/D
```

Select Wan Chai in the platform. The built-in PhysX provider reads the static shell and 365 active boxes directly. The optional taxi stays off the route. Vehicle dynamics, sensor simulation and recording run in Roadworld. The live camera uses a different renderer from the Cycles stills.

Older installations reject v2. Use [R5](https://github.com/yuanhaorannnnnn/wan-chai-road/releases/tag/r5) only for the legacy launcher. R5.1 reuses the exact R5 visual archive and build inputs.

### Rebuild and inspect

[Build instructions](BUILD.md) · [Verification](verification/README.md) · [Model generators](source/hk5) · [Data format](https://github.com/yuanhaorannnnnn/road-world-model/blob/9d997cd8e4ddb2cbf8e1687014442796790720f9/docs/static-contact.md)

The pipeline starts with an empty Blender scene and the source data. It reconstructs the alignment and props, builds the district, bakes lighting, generates sensor surfaces, checks collisions and renders the gallery. The separate comparison step opens the reference outputs only after reconstruction.

### What is real?

The backdrop uses two Hong Kong Planning Department photogrammetry tiles. The lane alignment, street-level architecture, shop names and displays, vehicles, signal timing and morning light are authored or inferred. Station data helps locate the bus stops. The wet appearance does not specify a measured coefficient of friction. The LiDAR surface has no calibrated intensity response. The work supports repeatable synthetic tests, without a claim of ground truth for real-world driving.

Original work © 2026 yuanhaorannnnnn · [MIT + NO CLAUDE (MITNC-1.0)](LICENSE). Original data and copies remain the intellectual property of the Hong Kong SAR Government and relevant organisations. Data from the Planning Department and Transport Department via [DATA.GOV.HK](https://data.gov.hk/en/terms-and-conditions). Materials by [Poly Haven](https://polyhaven.com/license). See [credits and third-party terms](NOTICE.md).
