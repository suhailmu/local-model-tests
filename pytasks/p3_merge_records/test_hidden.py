import time
from solution import merge_records as f
L="A very long title about sepsis outcomes"
def test_pmid(): assert f([{"pmid":" 12"},{"pmid":12},{"pmid":"13"},{"pmid":None},{"pmid":""}])==[[0,1],[2],[3],[4]]
def test_doi(): assert f([{"doi":"https://doi.org/10.1/AbC"},{"doi":"doi:10.1/abc"},{"doi":" 10.1/ABC "},{"doi":"http://dx.doi.org/10.1/abc"},{"doi":""},{"doi":None}])==[[0,1,2,3],[4],[5]]
def test_title(): assert f([{"title":L,"year":2025},{"title":"a VERY long títle: about sepsis-outcomes!","year":"2026"},{"title":L,"year":2027},{"title":L},{"title":"Short","year":2025},{"title":"short","year":2025}])==[[0,1,2],[3],[4],[5]]
def test_year_gap(): assert f([{"title":L,"year":2020},{"title":L,"year":2022}])==[[0],[1]]
def test_pmid_conflict(): assert f([{"pmid":"1","title":L,"year":2025},{"pmid":"2","title":L,"year":2025}])==[[0],[1]]
def test_transitive(): assert f([{"pmid":"1","title":L,"year":2025},{"pmid":"2","title":L,"year":2025},{"title":L,"year":2025}])==[[0,1,2]] and f([{"pmid":"1","doi":"10.1/x"},{"doi":"10.1/X","title":L,"year":2025},{"title":L,"year":2026}])==[[0,1,2]]
def test_speed():
    t=time.time(); r=f([{"pmid":str(i%40000),"title":L+str(i%30000),"year":2000+i%20} for i in range(50000)]); assert time.time()-t<20 and sum(map(len,r))==50000
