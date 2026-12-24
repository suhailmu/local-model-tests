"""The PubMed index request for one more abstract (lorundrostat, PMID 42778148)."""
import sys,json
from metadata import *
r=[x for x in json.load(open(ROOT/"data/roles.json")) if x["pmid"]=="42778148"][0]
run("tagexample",sys.argv[1],"low",[dict(r,id=r["pmid"])],make,12000,Meta.model_json_schema())
