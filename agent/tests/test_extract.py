"""Tests for turning job ad text into requirements. Uses the real data/skills.json."""
from extract import clean, extract, load_skills

SKILLS = load_skills()

AD = """
<p>Requirements:</p>
<ul>
<li>Strong programming foundation in Python and Java, and experience with RESTful APIs.</li>
<li>Working knowledge of MongoDB or SQL.</li>
<li>Familiarity with Git, Docker/containers, and basic CI/CD concepts.</li>
<li>Exposure to Azure, AWS or OpenShift is a strong advantage.</li>
<li>Fluent in English and Cantonese.</li>
<li>Mandarin is a plus.</li>
<li>1-3 years of experience in software development.</li>
</ul>
"""


def test_finds_must_have_skills():
    result = extract(AD, SKILLS)
    for skill in ["Python", "Java", "REST APIs", "MongoDB", "SQL", "Git", "Docker", "CI/CD"]:
        assert skill in result["mustHave"], skill


def test_advantage_and_plus_lines_are_nice_to_have():
    result = extract(AD, SKILLS)
    assert {"Azure", "AWS", "Kubernetes"} <= set(result["niceToHave"])
    assert "Docker" not in result["niceToHave"]


def test_required_languages_but_not_nice_ones():
    result = extract(AD, SKILLS)
    assert result["languagesRequired"] == ["English", "Cantonese"]


def test_years_of_experience():
    assert extract(AD, SKILLS)["minYears"] == 1


def test_fresh_graduates_welcome_means_zero_years():
    ad = "2 years of experience preferred. Fresh graduates are welcome."
    assert extract(ad, SKILLS)["minYears"] == 0


def test_java_does_not_match_javascript():
    result = extract("Must know JavaScript and React.", SKILLS)
    assert "JavaScript" in result["mustHave"]
    assert "Java" not in result["mustHave"]


def test_putonghua_counts_as_mandarin():
    assert extract("Proficient in Putonghua.", SKILLS)["languagesRequired"] == ["Mandarin"]


def test_clean_strips_html():
    assert clean("<b>Python</b> &amp; SQL") == " Python  & SQL"
