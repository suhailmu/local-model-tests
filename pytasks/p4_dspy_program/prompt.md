Write a Python module for DSPy 3.x (the current release line) that extracts study metadata from PubMed abstracts. It must define exactly these names:

- `StudyMeta`: a pydantic BaseModel with `study_type` (one of the literal strings "rct", "observational", "review", "other"), `sample_size` (an int or None, default None) and `species` (list of strings, default empty).
- `ExtractMeta`: a dspy.Signature with one input field `abstract` (str) and one output field `meta` (StudyMeta), and a docstring that is the instruction.
- `Extractor`: a dspy.Module holding a `dspy.ChainOfThought(ExtractMeta)` predictor in the attribute `extract`. Its forward takes `abstract` and returns a dspy.Prediction with the field `meta`.
- `metric(...)`: a metric usable directly by dspy.GEPA (use the argument names and count that GEPA requires). `gold.meta` and `pred.meta` are StudyMeta objects. The score is the mean of three parts: study_type equal (1 or 0), sample_size equal (1 or 0), and the Jaccard overlap of the species lists compared case-insensitively as sets (1.0 when both are empty). It must return a dspy.Prediction with a float `score` and a string `feedback`; the feedback must name every field that was wrong and include its expected value.
- `optimize(student, trainset, valset, reflection_lm)`: runs dspy.GEPA with this metric, a budget of exactly 60 metric calls and the given reflection model, and returns the optimised program.

Importing the module must not configure an LM or call one.
