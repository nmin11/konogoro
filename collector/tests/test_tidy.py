from konogoro_collector.core.models import Aliases
from konogoro_collector.core.tidy import strip_source_label, tidy_jobs

ALIASES = Aliases(
    stack={"Google Cloud": "GCP", "React.js": "React"},
    entity={"株式会社Acme": "Acme", "プロダクト開発本部": ""},
)


class Jobs:
    def __init__(self, jobs):
        self.jobs, self.saved = jobs, []

    def ids(self):
        return sorted(self.jobs)

    def load(self, job_id):
        return self.jobs.get(job_id)

    def save(self, job_id, job):
        self.saved.append(job_id)


def job(entity, required, any_of=(), lines=(), title=("엔지니어", "エンジニア")):
    return {
        "extracted": {
            "title_ja": title[1],
            "hiring_entity": entity,
            "stack_required": list(required),
            "stack_preferred": [],
            "stack_any_of": [list(group) for group in any_of],
        },
        "translation": {
            "title_ko": f"{title[0]} ({title[1]})",
            "required_ko": list(lines),
            "preferred_ko": [],
        },
    }


def test_names_are_unified_and_a_division_is_no_hiring_entity():
    jobs = Jobs(
        {
            "a": job(
                "プロダクト開発本部",
                ["Google Cloud", "GCP", "Go"],
                any_of=[["React.js", "Vue"]],
                lines=["설계 경험 (원문: 設計)", "운용 (原文：運用) 경험"],
            ),
            "b": job("株式会社Acme", ["Go"]),
            "c": job(None, ["Go"], lines=["원문 그대로 읽을 수 있는 분"]),
        }
    )
    lines = []
    assert tidy_jobs(jobs, ALIASES, report=lines.append) == 2

    extracted = jobs.jobs["a"]["extracted"]
    assert extracted["stack_required"] == ["GCP", "Go"]
    assert extracted["stack_any_of"] == [["React", "Vue"]]
    assert extracted["hiring_entity"] is None
    assert jobs.jobs["a"]["translation"]["required_ko"] == ["설계 경험 (設計)", "운용 (運用) 경험"]
    assert jobs.jobs["b"]["extracted"]["hiring_entity"] == "Acme"
    # Untouched jobs are not rewritten, and a second pass finds nothing left.
    assert jobs.saved == ["a", "b"]
    assert tidy_jobs(jobs, ALIASES, report=lines.append) == 0
    assert lines == ["tidied 2 jobs", "tidied 0 jobs"]


def test_the_source_label_goes_whatever_the_spacing():
    assert strip_source_label("협업 (원문 : チーム開発)") == "협업 (チーム開発)"
    assert strip_source_label("(원문에 가까운 표현)") == "(원문에 가까운 표현)"


def test_title_marks_are_unified_and_leftover_kana_is_reported():
    jobs = Jobs(
        {
            "a": job(None, [], title=("【iOS 엔지니어】AI・데이터_도쿄", "【iOSエンジニア】AI・データ_東京")),
            "b": job(None, [], title=("머니포워드 케ッサイ로 전출", "マネーフォワードケッサイへ出向")),
            "c": job(None, [], lines=["가상 머신(VM) 운영 경험 (バーチャルマシン（VM)の運用経験)"]),
            "d": job(None, [], title=("SRE", "SRE")),
        }
    )
    jobs.jobs["d"]["translation"]["title_ko"] = "SRE"
    jobs.jobs["e"] = job(None, [], title=("[시니어] 데이터 그룹", "【シニア】データG"))
    jobs.jobs["e"]["translation"]["title_ko"] = "[시니어] 데이터 그룹 ([シニア]データG)"
    jobs.jobs["f"] = job(None, [], title=("QA 리드", "QAリード"))
    jobs.jobs["f"]["translation"]["title_ko"] = "QA 리드 (품질 보증)"
    lines = []
    assert tidy_jobs(jobs, ALIASES, report=lines.append) == 3

    title = jobs.jobs["a"]["translation"]["title_ko"]
    assert title == "[iOS 엔지니어]AI·데이터_도쿄 (【iOSエンジニア】AI・データ_東京)"
    # A title given without its original, or with the original's marks rewritten, gets it back.
    assert jobs.jobs["d"]["translation"]["title_ko"] == "SRE"
    assert jobs.jobs["e"]["translation"]["title_ko"] == "[시니어] 데이터 그룹 (【シニア】データG)"
    assert jobs.jobs["f"]["translation"]["title_ko"] == "QA 리드 (품질 보증) (QAリード)"
    assert lines == ["kana left in b: title_ko", "tidied 3 jobs"]


def test_a_job_without_translation_has_its_names_unified():
    jobs = Jobs({"a": {**job("株式会社Acme", ["React.js"]), "translation": None}})
    lines = []
    assert tidy_jobs(jobs, ALIASES, report=lines.append) == 1
    assert jobs.jobs["a"]["extracted"]["stack_required"] == ["React"]
    assert jobs.jobs["a"]["extracted"]["hiring_entity"] == "Acme"
    assert jobs.jobs["a"]["translation"] is None
    assert lines == ["tidied 1 jobs"]
