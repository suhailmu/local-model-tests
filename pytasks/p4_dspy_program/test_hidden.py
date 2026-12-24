import dspy, pytest
from dspy.utils import DummyLM
import solution as s
def ex(**k): return dspy.Example(abstract="x",meta=s.StudyMeta(**k)).with_inputs("abstract")
def pr(**k): return dspy.Prediction(meta=s.StudyMeta(**k))
def test_model():
    m=s.StudyMeta(study_type="rct"); assert m.sample_size is None and m.species==[]
    with pytest.raises(Exception): s.StudyMeta(study_type="cohort")
def test_signature(): assert list(s.ExtractMeta.input_fields)==["abstract"] and list(s.ExtractMeta.output_fields)==["meta"] and s.ExtractMeta.output_fields["meta"].annotation is s.StudyMeta and s.ExtractMeta.instructions.strip()
def test_module_runs():
    e=s.Extractor(); assert hasattr(e,"extract") and len(e.predictors())==1
    out=None  # DSPy 3.5 names ChainOfThought's hidden field "plan" for models without native reasoning
    for hidden in ("reasoning","plan"):
        lm=DummyLM([{hidden:"r","meta":'{"study_type":"rct","sample_size":12,"species":["humans"]}'}])
        try:
            with dspy.context(lm=lm): out=e(abstract="t"); break
        except Exception as err: last=err
    if out is None: raise last
    assert isinstance(out,dspy.Prediction) and out.meta.sample_size==12
def test_metric_scores():
    r=s.metric(ex(study_type="rct",sample_size=10,species=["Humans"]),pr(study_type="rct",sample_size=10,species=["humans"]),None,None,None); assert abs(r.score-1)<1e-9 and isinstance(r.feedback,str)
    r=s.metric(ex(study_type="rct",sample_size=10,species=["humans","mice"]),pr(study_type="review",sample_size=None,species=["mice"]),None,None,None); assert abs(r.score-(0.5/3))<1e-6
    assert "study_type" in r.feedback and "rct" in r.feedback and "sample_size" in r.feedback and "10" in r.feedback and "species" in r.feedback
    assert abs(s.metric(ex(study_type="other"),pr(study_type="other"),None,None,None).score-1)<1e-9
def test_optimize(monkeypatch):
    seen={}
    def fake(self,student,**k): seen.update(k,student=student,gepa=self); return "optimised"
    monkeypatch.setattr(dspy.GEPA,"compile",fake); lm=DummyLM([{"x":"y"}]); st=s.Extractor(); tr=[ex(study_type="rct")]; va=[ex(study_type="review")]
    assert s.optimize(st,tr,va,lm)=="optimised"
    assert seen["student"] is st and seen["trainset"]==tr and seen["valset"]==va and seen["gepa"].max_metric_calls==60 and seen["gepa"].reflection_lm is not None
