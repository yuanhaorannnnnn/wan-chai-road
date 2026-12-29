# Third-party notices · 灣仔道

## Hong Kong open data

The **Government of the Hong Kong Special Administrative Region**, the **Planning Department** (PlanD), the **Transport Department** (TD) and **DATA.GOV.HK** are credited for their respective data. Intellectual property rights in the original data and copies remain with the Government and the relevant organisations. Reuse is subject to the [DATA.GOV.HK Terms and Conditions](https://data.gov.hk/en/terms-and-conditions), including source and ownership acknowledgment. These data are provided for reference, without warranty. This independent reconstruction is not endorsed by the Government.

- [PlanD, 3D photo-realistic model](https://data.gov.hk/en-data/dataset/hk-pland-pland1-3d-photo-realistic-model). The build uses the index and the OBJ survey tiles [28_25](https://pdmap.pland.gov.hk/PLANDWEB/public/3d_photo_realistic_models/OBJ/tile_28_25_OBJ.zip) and [29_25](https://pdmap.pland.gov.hk/PLANDWEB/public/3d_photo_realistic_models/OBJ/tile_29_25_OBJ.zip). The aerial source is cropped and processed. The visible foreground and road alignment incorporate substantial modelling and inference.
- [TD, Headway information of public transport services](https://data.gov.hk/en-data/dataset/hk-td-tis_11-pt-headway-en/resource/7a4b097d-a7ac-46ad-a2df-912acd69ed98). The Traditional Chinese GTFS snapshot is used to cross-check stop labels and positions. It does not establish historical service, road geometry or signal timing.

## Materials

The following texture and HDRI assets are by [Poly Haven](https://polyhaven.com/license), released under CC0. The low-resolution sky JPEG is tone-mapped from Kloppenheim 03 Pure Sky. Other surface maps include procedurally generated features.

[Clean Asphalt](https://polyhaven.com/a/clean_asphalt) · [Asphalt 02](https://polyhaven.com/a/asphalt_02) · [Worn Asphalt](https://polyhaven.com/a/worn_asphalt) · [Concrete Pavement](https://polyhaven.com/a/concrete_pavement) · [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) · [Bark Willow 02](https://polyhaven.com/a/bark_willow_02) · [Brown Planks 04](https://polyhaven.com/a/brown_planks_04) · [Oak Veneer 01](https://polyhaven.com/a/oak_veneer_01) · [Worn Plaster Wall](https://polyhaven.com/a/worn_plaster_wall) · [Aerial Grass Rock](https://polyhaven.com/a/aerial_grass_rock) · [Kloppenheim 03 Pure Sky](https://polyhaven.com/a/kloppenheim_03_puresky).

## Code and tools

The [Roadworld project](https://github.com/yuanhaorannnnnn/road-world-model) supplies the district compiler, runtime and supporting tools. The repository license applies only to the author's original work. No third-party data is relicensed. Blender, NVIDIA libraries, fonts, external reference photography and third-party Python wheels are not redistributed. The reconstruction uses local Linux font installations for signs. No claim of on-site accuracy or physical sensor calibration is made.
