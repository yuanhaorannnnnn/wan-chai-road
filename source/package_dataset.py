"""Build a data-only district from the verified road and side geometry."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from hk5.base import digest, read, write

HERE = Path(__file__).resolve().parent


def package(source, target):
    root = target / 'D'
    world = root / 'world'
    static = world / 'static'
    shutil.copytree(HERE / 'dataset', target)
    shutil.copytree(source / 'D/world', world)
    shutil.copytree(source / 'D/roadside', static)
    (target / 'study').mkdir()
    shutil.copyfile(source / 'study/surfaces_D.json', target / 'study/surfaces_D.json')
    for name in ('drive.json', 'vehicle-fixtures.json', 'bodies.json'):
        shutil.copyfile(source / 'D' / name, root / name)
    assert len(read(root / 'drive.json')['poses']) == 528
    spec = read(static / 'index.json')
    for path, key in ((world / 'district.json', 'district'), (world / 'contact_mesh.npz', 'contact_sha256'),
                      (static / 'shell.npz', 'shell_sha256'), (static / 'fixtures.json', 'fixture_sha256'),
                      (target / 'study/surfaces_D.json', 'table_sha256')):
        if digest(path) != spec[key]:
            raise ValueError(f'Unmatched asset {path.name}')
    manifest = read(world / 'manifest.json')
    assert manifest['schema_version'] == 1 and not spec['default_cab']
    manifest['schema_version'] = 2
    manifest['contact']['static'] = dict(shell='static/shell.npz', boxes='static/fixtures.json',
                                         inactive_ids=[spec['optional_cab_id']])
    for name in ('static/shell.npz', 'static/fixtures.json'):
        manifest['derived_sha256'][name] = digest(world / name)
    write(world / 'manifest.json', manifest)
    allowed = {'.json', '.jpg', '.npz', '.glb', '.md', '.bin', '.png', '.webp', '.hdr'}
    for p in target.rglob('*'):
        if p.is_symlink() or (p.is_file() and p.name != 'LICENSE' and p.suffix not in allowed):
            raise ValueError(f'Unexpected data file {p}')
    subprocess.run([sys.executable, '-m', 'tools.verify_district', str(world),
                    '--out', str(target / 'verification.json')], check=True)
    verification = read(target / 'verification.json')
    assert verification['verified'] and verification['version'] == digest(world / 'manifest.json')

    def check(script):
        return json.loads(subprocess.check_output([os.environ['GP'], str(HERE / 'checks' / script)],
                          env=dict(os.environ, WAN_CHAI_DATA=str(root.resolve()))))

    mounted = check('test_drive.py')
    taxi = check('replay.py')
    lidar = check('observe.py')
    assert len(mounted['mounted_vs_stock']) == 11
    assert all(r['mounted']['body'] == r['aim'] and r['matched_without_geometry']['body'] is None
               for r in mounted['mounted_vs_stock'])
    assert len(taxi) == 2 and all(r['ok'] for r in taxi)
    assert taxi[0]['first_body'] is None and taxi[1]['first_body'] == 'taxi'
    assert len(lidar['sampled_hits']) == 11 and min(lidar['sampled_hits'].values()) > 0
    write(target / 'verification.json', dict(world=verification,
          checks=dict(mounted=mounted, clear_and_obstructed=taxi, lidar=lidar),
          scope='Native Session contact probes, separate controlled replay and offline triangle queries. Synthetic geometry.'))
    files = sorted(p for p in target.rglob('*') if p.is_file())
    (target / 'SHA256SUMS').write_text(''.join(f'{digest(f)}  {f.relative_to(target)}\n' for f in files))


if __name__ == '__main__':
    package(Path(sys.argv[1]), Path(sys.argv[2]))
