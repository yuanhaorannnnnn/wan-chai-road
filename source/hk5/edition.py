"""Registered R5 pictures in the Roadworld viewer."""

from hashlib import sha256
import json
import numpy as np
from .base import A, OUT, STUDY, read, write, digest

TITLES = {
    "0000": "克街站前",
    "shelter": "巴士站",
    "sign": "站牌和座椅",
    "letter": "檐下灯箱",
    "coffee": "冰室吊牌",
    "reverse_west": "回望起点",
    "oblique": "街口侧看",
    "west": "向东入弯",
    "flag": "路口信号",
    "heung": "高层住宅",
    "corner": "黄格路口",
    "cross": "横街开口",
    "grille": "窗格和冷气机",
    "driving": "球场外侧",
    "forward": "停靠的士",
    "clear": "同机位移车",
    "cab": "的士后侧",
    "door": "车门与中柱",
    "tyre": "轮毂与轮胎",
    "corner_drains": "路缘积水",
    "nose": "前灯和中网",
    "junction": "侧街纵深",
    "crowns": "树冠下",
    "course": "铁网球场",
    "street": "街角楼群",
    "head": "弧形转角",
    "table": "冰室橱窗",
    "optician": "眼镜铺",
    "terrace": "檐下街道",
    "pawn": "押店铜牌",
    "arcade": "街角回望",
    "reverse": "逆向视角",
    "asphalt": "路面修补",
    "seam": "航测分块交界",
    "brick": "路砖与接缝",
    "holdout": "东段的街铺",
    "window": "橱窗反射",
    "fruit": "果栏",
    "clock": "钟表铺",
    "east": "东段前视",
    "east_offset": "东段横移",
    "junction_end": "路口近侧",
    "end": "终段侧看",
    "0527": "天乐里路口",
}


def relevant(doc):
    # Exclude only the book, cover and the container digests that change when binding the book.
    return {
        k: doc[k]
        for k in [
            "schema",
            "id",
            "origin",
            "layers",
            "trees",
            "light",
            "instances",
            "survey",
            "tracks",
            "textures",
            "chapters",
            "experiment",
            "summary",
        ]
    }


def signature(doc):
    return sha256(
        json.dumps(relevant(doc), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def station(s):
    camera = read(A / "review/drive.json")["poses"]
    path = np.stack([np.asarray(c["world_from_camera"])[:2, 3] for c in camera])
    distance = np.r_[0.0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    length = read(A / "world/manifest.json")["route_length_m"]
    return float(
        np.interp(s, [c["s_m"] for c in camera], distance / distance[-1] * length)
    )


def frame(name):
    folder = OUT / "outputs" / "plates"
    a = d = read(folder / "D" / (name + ".json"))
    matrix = np.asarray(d["world_from_camera"])
    xyz = matrix[:3, 3]
    k = np.array(a["K"])
    assert np.allclose(k[:2, 2], [a["width"] * 0.5, a["height"] * 0.5])
    assert np.isclose(k[0, 0], k[1, 1])
    return dict(
        station=station(a["s_m"]),
        s_m=d["s_m"],
        seconds=d["seconds"],
        obstacle=d["taxi_present"],
        pose=dict(
            eye=list(xyz),
            target=list(xyz + matrix[:3, 2] * 16),
            lens=float(36 * k[0, 0] / a["width"]),
            shift=0.0,
        ),
        medium="cycles",
        size=[a["width"], a["height"]],
    )


def bind(doc, w, root):
    from tools.city_compiler.geometry import jpeg
    from PIL import Image

    directory = OUT / "outputs" / "plates"
    from .album import PLATES
    book = {}
    for name,title in PLATES.items():
        pose=frame(name)
        source=directory/"D"/(name+".png")
        assert digest(source) == read(source.with_suffix(".json"))["sha256"],source
        key=name if book else "cover"
        with Image.open(source) as image:
            assert image.size==(3840,2160)
            full=jpeg(image)
            book[key]=dict(
                w.asset("plates/"+key+".jpg",full),
                name=title,**pose,thumbnail=w.asset("stills/"+key+".jpg",jpeg(image,380)))
            if key=="cover":
                (root/"poster.jpg").write_bytes(full)
    doc["plates"] = book


def seal(doc, final=False, refined=False):
    directory = STUDY / "catalogue"
    runtime = signature(doc)
    directory.mkdir(exist_ok=True, parents=True)
    if refined:
        w=read(directory/"working.district.json")
        proof=read(STUDY/"physics/sampling/summary.json")
        if signature(w)!=runtime:
            raise ValueError('optical scene changed during LiDAR refinement')
        expected=dict(w["bindings"])
        assert expected['visible_surface.npz']==proof['before']
        expected['visible_surface.npz']=proof['after']
        assert doc["bindings"]==expected
        for old,new in proof['tests'].values():
            assert old['reference_rays']==new['reference_rays']
            assert new['fraction']>old['fraction']
    if final:
        work = read(directory / "refined.district.json")
        if signature(work) != runtime:
            raise ValueError("geometry or timeline changed while rendering")
        if work["bindings"] != doc["bindings"]:
            raise ValueError("sensor or contact bindings changed")
        assert read(OUT / "outputs/plates/D/rig.json")["package_sha256"] == digest(
            directory / "working.district.json"
        )
        write(
            directory / "identity.json",
            dict(
                registered_components=list(relevant(doc)),
                sha256=runtime,
                working_district=digest(directory / "working.district.json"),
                refined_district=digest(directory/"refined.district.json"),
                old_sensor=proof['before'],new_sensor=proof['after'],
                note="Plate staging, dense LiDAR staging and final package share the same optical assets, coordinate frame, camera, road support and timeline. Only the synthetic surface binding was refined after the photography staging build. Final registered inputs match the dense LiDAR build.",
            ),
        )
    return runtime


if __name__ == "__main__":
    print(" ".join(TITLES))
