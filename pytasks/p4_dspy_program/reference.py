from typing import Literal, Optional
import dspy
from pydantic import BaseModel, Field
class StudyMeta(BaseModel):
    study_type: Literal["rct","observational","review","other"]
    sample_size: Optional[int]=None
    species: list[str]=Field(default_factory=list)
class ExtractMeta(dspy.Signature):
    """Extract study metadata from the abstract."""
    abstract: str=dspy.InputField()
    meta: StudyMeta=dspy.OutputField()
class Extractor(dspy.Module):
    def __init__(self):
        super().__init__(); self.extract=dspy.ChainOfThought(ExtractMeta)
    def forward(self, abstract): return dspy.Prediction(meta=self.extract(abstract=abstract).meta)
def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    g,p=gold.meta,pred.meta; a,b={x.lower() for x in g.species},{x.lower() for x in p.species}
    j=1.0 if not a|b else len(a&b)/len(a|b); f=[]
    if g.study_type!=p.study_type: f.append(f"study_type should be {g.study_type}")
    if g.sample_size!=p.sample_size: f.append(f"sample_size should be {g.sample_size}")
    if j<1: f.append(f"species should be {g.species}")
    return dspy.Prediction(score=float(((g.study_type==p.study_type)+(g.sample_size==p.sample_size)+j)/3),feedback="; ".join(f) or "All correct")
def optimize(student, trainset, valset, reflection_lm):
    return dspy.GEPA(metric=metric,max_metric_calls=60,reflection_lm=reflection_lm).compile(student,trainset=trainset,valset=valset)
