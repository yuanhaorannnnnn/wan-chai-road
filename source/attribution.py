"""Attach public source notices before binding the visual and physics receipts."""
from hk5.base import D, read, digest
from tools.build_city_district import write_json
from roadworld.worlds import read_package

notice = ('Hong Kong SAR Government, Planning Department (3D photo-realistic model) '
          'and Transport Department (headway information), via DATA.GOV.HK. '
          'The original data and copies remain the intellectual property of the Government '
          'and respective organisations. https://data.gov.hk/en/terms-and-conditions')
p=D/'provenance.json'
w=D/'manifest.json'
d=D/'district.json'
meta,world,scene=map(read,(p,w,d))
assert digest(p)==world['source']['sha256']==scene['proof']['source_inventory_sha256']
meta['license']=meta['plan']['license']=meta['raw_survey_tiles']['license']=notice
meta['attribution']={
    'source':'DATA.GOV.HK',
    'PlanD':'https://data.gov.hk/en-data/dataset/hk-pland-pland1-3d-photo-realistic-model',
    'TD':'https://data.gov.hk/en-data/dataset/hk-td-tis_11-pt-headway-en',
    'materials':'Poly Haven (CC0) https://polyhaven.com/license',
    'scope':'Synthetic reconstruction. Government data is provided for reference without endorsement.'}
write_json(p,meta)
world['source']['sha256']=world['derived_sha256']['provenance.json']=scene['proof']['source_inventory_sha256']=digest(p)
write_json(d,scene)
world['derived_sha256']['district.json']=digest(d)
write_json(w,world)
read_package(D,None)
