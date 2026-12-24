import pytest
from solution import matches
D={"title":"Beta-blockers in heart failure: a randomized trial","abstract":"Carvedilol reduced mortality in 1,200 patients with reduced ejection fraction.","mesh":["Heart Failure","Adrenergic beta-Antagonists","Carvedilol"],"year":2024}
def t(q): return matches(q,D)
def test_terms(): assert t("carvedilol") and t('"heart failure"') and not t('"failure heart"') and t('"beta blockers"') and not t("block") and t("BLOCK*") and t('"reduced eject*"')
def test_tags(): assert t("carvedilol[ab]") and not t("carvedilol[ti]") and t("carvedilol [TIAB]") and t("heart[ti]") and not t("heart[ab]") and t("mortality randomized[ti]") and not t("mortality[ti]")
def test_mesh(): assert t('"heart failure"[mh]') and not t("heart[mh]") and t("heart*[mh]") and t('"adrenergic beta antagonists"[mh]') and not t("failure*[mh]") and t("antagonists")
def test_dates(): assert t("2024[dp]") and t("2020:2024[dp]") and not t("2020:2023[dp]") and t("heart 2024[dp]")
def test_left_to_right(): assert not t("carvedilol OR aspirin AND warfarin") and t("carvedilol OR (aspirin AND warfarin)") and t("aspirin AND warfarin OR carvedilol") and not t("carvedilol OR aspirin NOT heart") and not t("carvedilol OR heart aspirin")
def test_nested(): assert t('((carvedilol[mh] OR metoprolol) AND ("heart failure"[ti] NOT review[ti])) 2020:2025[dp]') and not t("(carvedilol) NOT (heart AND failure)")
def test_errors():
    for q in ("","   ","(heart","heart)","heart AND","AND heart","heart OR OR failure","()"):
        with pytest.raises(ValueError): t(q)
