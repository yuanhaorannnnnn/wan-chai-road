"""Make the fixed off-axis test starts portable, without reusing contact samples."""
from hk5.base import OUT,STUDY,read,write,digest,D
def write_probes():
    road=read(STUDY/'physics/roadside/across.json')
    fleet=set(v['id']for v in read(OUT/'D/vehicle-fixtures.json'))
    tests=[{k:r[k]for k in ('aim','s_m','side','spawn','yaw_rad')}for r in road['checks'] if r['aim']in fleet]
    assert len(tests)==len(fleet)==11 and set(v['aim']for v in tests)==fleet
    write(OUT/'D/roadside/probes.json',dict(district=digest(D/'district.json'),tests=tests))
if __name__=='__main__':write_probes()
