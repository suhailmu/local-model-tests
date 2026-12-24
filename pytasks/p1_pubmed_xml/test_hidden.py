X="""<PubmedArticleSet>
<PubmedArticle><MedlineCitation><PMID>111</PMID><Article><Journal><JournalIssue><PubDate><MedlineDate>2025 Dec-2026 Jan</MedlineDate></PubDate></JournalIssue></Journal><ArticleTitle>Role of <i>BRCA1</i> in
 H<sub>2</sub>O uptake.</ArticleTitle><ELocationID EIdType="doi" ValidYN="N">10.1/bad</ELocationID><ELocationID EIdType="pii">S1</ELocationID><ELocationID EIdType="doi" ValidYN="Y">10.1/good</ELocationID><Abstract><AbstractText Label="AIM">To test <b>x</b> now.</AbstractText><AbstractText>Plain  text.</AbstractText></Abstract><AuthorList><Author ValidYN="Y"><LastName>de la Cruz</LastName><ForeName>Ana</ForeName><Initials>AM</Initials></Author><Author ValidYN="N"><LastName>Wrong</LastName><Initials>W</Initials></Author><Author ValidYN="Y"><CollectiveName>The XYZ Group</CollectiveName></Author></AuthorList></Article><CommentsCorrectionsList><CommentsCorrections><PMID>999</PMID></CommentsCorrections></CommentsCorrectionsList></MedlineCitation><PubmedData><ReferenceList><Reference><ArticleIdList><ArticleId IdType="doi">10.9/cited</ArticleId></ArticleIdList></Reference></ReferenceList><ArticleIdList><ArticleId IdType="pubmed">111</ArticleId></ArticleIdList></PubmedData></PubmedArticle>
<PubmedArticle><MedlineCitation><PMID>222</PMID><Article><Journal><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue></Journal><ArticleTitle><i>All italic</i></ArticleTitle></Article></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.2/own</ArticleId></ArticleIdList><ReferenceList><Reference><ArticleIdList><ArticleId IdType="doi">10.9/c2</ArticleId></ArticleIdList></Reference></ReferenceList></PubmedData></PubmedArticle></PubmedArticleSet>"""
from solution import parse_pubmed
r=parse_pubmed(X); a,b=r
def test_ids(): assert [x["pmid"] for x in r]==["111","222"]
def test_title(): assert a["title"]=="Role of BRCA1 in H2O uptake." and b["title"]=="All italic"
def test_abstract(): assert a["abstract"]=="AIM: To test x now. Plain text." and b["abstract"]==""
def test_doi(): assert a["doi"]=="10.1/good" and b["doi"]=="10.2/own"
def test_authors(): assert a["authors"]==["de la Cruz AM","The XYZ Group"] and b["authors"]==[]
def test_year(): assert a["year"]==2025 and b["year"]==2024
